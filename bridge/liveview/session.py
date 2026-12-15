"""One TCP listener, one console client, and one JPEG slot."""
import ipaddress
import os
import socket
import threading

from .audio_clock import AudioClock
from .operator import Operator, private_lan_ipv4
from .unload import Unload
from .wire import HEADER, STATUSES, handshake, jpeg_slot, parse_header, valid_pcm


class Receiver:
    def __init__(self):
        self.lock = threading.Lock()
        self.write_lock = threading.Lock()
        self.stop_event = threading.Event()
        self.listener = None
        self.client = None
        self.thread = None
        self.expected_ip = None
        self.port = None
        self.state = 'stopped'
        self.last_status = None
        self.last_error = None
        self.video_frames = 0
        self.video_codec = None
        self.frame_sequence = 0
        self.latest_jpeg = None
        self.audio_clock = AudioClock()
        self.unload = Unload()
        self.operator = Operator()

    def status(self):
        with self.lock:
            snapshot = self._snapshot()
        return self._publish(snapshot)

    def note_module_absent(self):
        with self.lock:
            self.unload.clear()
            snapshot = self._snapshot()
        return self._publish(snapshot)

    def frame(self, after):
        if type(after) is not int or after < 0:
            raise ValueError('Valid frame sequence required.')
        with self.lock:
            jpeg = self.latest_jpeg if self.frame_sequence > after else None
            return self.frame_sequence, jpeg, self.video_codec

    def audio(self, after):
        if type(after) is not int or after < 0:
            raise ValueError('Valid audio sequence required.')
        with self.lock:
            return self.audio_clock.sequence, self.audio_clock.since(after)

    def set_audio(self, enabled):
        if type(enabled) is not bool:
            raise ValueError('Choose whether browser audio is enabled.')
        with self.lock:
            if self.listener is None:
                raise ValueError('Start the receiver before changing audio.')
            client = self.client
            token = b'J' if enabled else b'K'
        if client is not None:
            try:
                self._write(client, token)
            except OSError:
                raise ValueError('Could not change console audio streaming.') from None
        with self.lock:
            if self.listener is None:
                raise ValueError('Start the receiver before changing audio.')
            self.audio_clock.set_enabled(enabled)
            snapshot = self._snapshot()
        return self._publish(snapshot)

    def start(self, expected_ip, bind_host='0.0.0.0', port=36000):
        address = ipaddress.ip_address(expected_ip)
        if address.version != 4:
            raise ValueError('Choose a console IPv4 address.')
        with self.lock:
            if self.listener is not None:
                raise ValueError('Live view receiver is already running.')
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                if os.name == 'nt':
                    # SO_REUSEADDR lets a second Windows listener take the same port.
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                else:
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                listener.bind((bind_host, port))
                listener.listen(1)
                listener.settimeout(0.5)
            except OSError as error:
                listener.close()
                raise ValueError(f'Could not bind {bind_host}:{port}: {error}') from None
            self.stop_event.clear()
            self.listener = listener
            self.client = None
            self.expected_ip = str(address)
            self.port = listener.getsockname()[1]
            self.state = 'listening'
            self.last_status = None
            self.last_error = None
            self.video_frames = 0
            self.video_codec = None
            self.frame_sequence = 0
            self.latest_jpeg = None
            self.unload.clear()
            self.audio_clock.reset()
            self.operator.clear()
            self.operator.begin_wait()
            self.thread = threading.Thread(target=self._run, name='liveview-receiver', daemon=True)
            self.thread.start()
            snapshot = self._snapshot()
        return self._publish(snapshot)

    def prepare_unload(self):
        with self.lock:
            self.unload.require_client(self.client is not None)
            client = None if self.unload.safe else self.client
            snapshot = self._snapshot() if client is None else None
        if client is not None:
            try:
                self._write(client, b'X')
            except OSError:
                raise ValueError('Live view prepare-unload command failed.') from None
            return self.status()
        return self._publish(snapshot)

    def stop(self, force=False):
        with self.lock:
            if self.listener is None:
                self.unload.clear()
                snapshot = self._snapshot()
                sockets = ()
                thread = None
            else:
                self.unload.block_stop(self.client is not None, force)
                self.stop_event.set()
                sockets = (self.client, self.listener)
                thread = self.thread
                self.client = None
                self.listener = None
                self.thread = None
                self.state = 'stopped'
                self.port = None
                self.operator.clear()
                self.unload.clear()
                self.latest_jpeg = None
                self.video_codec = None
                self.audio_clock.stop_playback()
                snapshot = None
        self._close_all(sockets)
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)
        if snapshot is not None:
            return self._publish(snapshot)
        return self.status()

    def _publish(self, snapshot):
        snapshot['pc_lan_ips'] = private_lan_ipv4()
        return snapshot

    def _snapshot(self):
        listening = self.state == 'listening' and self.client is None
        return {
            'state': self.state,
            'port': self.port,
            'connected': self.client is not None,
            'video_frames': self.video_frames,
            'audio_packets': self.audio_clock.packets,
            'last_status': self.last_status,
            'last_error': self.last_error,
            'waiting_seconds': self.operator.waiting_seconds(listening),
            'safe_to_unload': self.unload.safe,
            'video_codec': self.video_codec,
            'browser_frame_available': self.latest_jpeg is not None,
            'audio_enabled': self.audio_clock.enabled,
            'peer_mismatch': self.operator.peer_mismatch,
        }

    def _write(self, sock, payload):
        data = bytes(payload)
        with self.write_lock:
            sock.sendall(data)

    def _close_all(self, sockets):
        for sock in sockets:
            if sock is None:
                continue
            try:
                sock.close()
            except OSError:
                pass

    def _run(self):
        while not self.stop_event.is_set():
            with self.lock:
                listener = self.listener
            if listener is None:
                break
            try:
                client, peer = listener.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            if not self._accept_peer(client, peer):
                continue
            self._serve(client)

    def _accept_peer(self, client, peer):
        with self.lock:
            stopped = self.stop_event.is_set()
            expected = self.expected_ip
        if stopped:
            self._close_all((client,))
            return False
        if not self._same_ip(peer[0], expected):
            self._close_all((client,))
            with self.lock:
                if not self.stop_event.is_set():
                    self.operator.note_peer_mismatch()
                    self.last_error = 'peer-mismatch'
            return False
        return True

    def _same_ip(self, host, expected):
        try:
            return ipaddress.ip_address(host) == ipaddress.ip_address(expected)
        except ValueError:
            return False

    def _serve(self, client):
        reason = 'close'
        try:
            with self.lock:
                if self.stop_event.is_set() or self.listener is None:
                    raise EOFError()
                self.client = client
                self.state = 'connected'
                self.operator.end_wait()
                token = handshake(self.audio_clock.enabled)
            client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            client.settimeout(0.5)
            self._write(client, token)
            self._receive(client)
        except ValueError:
            reason = 'invalid'
        except (OSError, EOFError):
            reason = 'close'
        finally:
            self._close_all((client,))
            self._detach(client, reason)

    def _receive(self, client):
        while not self.stop_event.is_set():
            header = parse_header(self._read(client, HEADER.size))
            if header is None:
                raise ValueError('invalid packet')
            payload = self._read(client, header.length)
            self._handle(client, header, payload)

    def _read(self, client, count):
        chunks = bytearray()
        while len(chunks) < count and not self.stop_event.is_set():
            try:
                chunk = client.recv(count - len(chunks))
            except socket.timeout:
                continue
            if not chunk:
                raise EOFError()
            chunks.extend(chunk)
        if len(chunks) != count:
            raise EOFError()
        return bytes(chunks)

    def _handle(self, client, header, payload):
        if header.codec == 0:
            message = payload.decode('ascii', 'replace')
            if message not in STATUSES:
                return
            with self.lock:
                if self.stop_event.is_set() or self.client is not client:
                    return
                self.last_status = message
                if message == 'SAFE_TO_UNLOAD':
                    self.unload.mark_safe()
            return
        if header.codec == 2:
            return
        if header.codec == 1:
            kind = jpeg_slot(payload, header.width, header.height)
            with self.lock:
                if self.stop_event.is_set() or self.client is not client:
                    return
                if kind == 'invalid':
                    self.last_error = 'invalid-packet'
                    return
                self.video_frames += 1
                self.video_codec = 'jpeg'
                self.state = 'receiving'
                if kind == 'hold':
                    self.latest_jpeg = payload
                    self.frame_sequence += 1
            return
        if not valid_pcm(payload, header.width, header.height, header.quality):
            with self.lock:
                if self.stop_event.is_set() or self.client is not client:
                    return
                self.last_error = 'invalid-packet'
            return
        with self.lock:
            if self.stop_event.is_set() or self.client is not client:
                return
            self.audio_clock.push(header.capture_us, header.quality, header.height, payload)
            self.state = 'receiving'

    def _detach(self, client, reason):
        with self.lock:
            if self.client is client:
                self.client = None
            if self.stop_event.is_set() or self.listener is None:
                return
            if reason == 'invalid':
                self.last_error = 'invalid-packet'
                self.audio_clock.clear_playback()
            else:
                if not self.unload.safe:
                    self.last_error = 'connection-closed'
                self.latest_jpeg = None
                self.video_codec = None
                self.audio_clock.clear_playback()
            self.state = 'listening'
            self.operator.begin_wait()
