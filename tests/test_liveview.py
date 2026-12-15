"""Loopback tests for the live view receiver. No console module is executed."""
import os
import socket
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bridge'))
from liveview import Receiver
from liveview.wire import HEADER, MAGIC, MAX_PAYLOAD


def packet(codec, payload=b'', width=0, height=0, quality=0, capture_us=0):
    return HEADER.pack(MAGIC, codec, 0, width, height, quality, len(payload), 1, capture_us, 0) + payload


class LiveViewTests(unittest.TestCase):
    def setUp(self):
        self.receiver = Receiver()
        self.addCleanup(lambda: self.receiver.stop(force=True))
        self.receiver.start('127.0.0.1', bind_host='127.0.0.1', port=0)

    def connect(self):
        client = socket.create_connection(('127.0.0.1', self.receiver.status()['port']), timeout=2)
        client.settimeout(2)
        self.addCleanup(client.close)
        self.assertEqual(client.recv(10), b'DQTWZK~LLO')
        return client

    def wait_for(self, predicate):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            state = self.receiver.status()
            if predicate(state):
                return state
            time.sleep(.01)
        self.fail('Receiver did not reach expected state: ' + str(self.receiver.status()))

    def test_construct_does_not_listen_and_peer_mismatch_counts_no_frame(self):
        idle = Receiver()
        self.addCleanup(lambda: idle.stop(force=True))
        self.assertEqual(idle.status()['state'], 'stopped')
        self.assertIsNone(idle.status()['port'])
        self.assertIsInstance(idle.status()['pc_lan_ips'], list)
        self.receiver.stop(force=True)
        self.receiver.start('192.168.1.2', bind_host='127.0.0.1', port=0)
        client = socket.create_connection(('127.0.0.1', self.receiver.status()['port']), timeout=2)
        client.settimeout(2)
        self.addCleanup(client.close)
        try:
            client.sendall(packet(1, b'\xff\xd8no\xff\xd9', 16, 16))
        except OSError:
            pass
        try:
            observed = client.recv(10)
        except OSError:
            observed = b''
        self.assertNotEqual(observed, b'DQTWZK~LLO')
        state = self.wait_for(lambda s: s['last_error'] == 'peer-mismatch' and s['peer_mismatch'] and s['state'] == 'listening')
        self.assertEqual(state['video_frames'], 0)
        self.assertFalse(state['connected'])
        self.assertFalse(state['safe_to_unload'])
        self.assertIsInstance(state['pc_lan_ips'], list)

    def test_jpeg_bounds_and_oversize_do_not_replace_preview(self):
        client = self.connect()
        held = b'\xff\xd8frame\xff\xd9'
        client.sendall(packet(1, b'\xff\xd8tiny\xff\xd9', 1, 1))
        self.wait_for(lambda s: s['video_frames'] == 1 and s['browser_frame_available'])
        client.sendall(packet(1, held, 1920, 1080))
        self.wait_for(lambda s: s['video_frames'] == 2)
        self.assertEqual(self.receiver.frame(0)[1], held)
        client.sendall(packet(1, b'\xff\xd8x\xff\xd9', 1921, 1080))
        client.sendall(packet(1, b'\xff\xd8x\xff\xd9', 640, 0))
        client.sendall(packet(1, b'\xff\xd8x\xff\xd9', 640, 1081))
        client.sendall(packet(1, b'not-jpeg-body', 320, 240))
        client.sendall(packet(0, b'AV_STREAM_V38_CONNECTED'))
        self.wait_for(lambda s: s['last_status'] == 'AV_STREAM_V38_CONNECTED' and s['last_error'] == 'invalid-packet')
        self.assertEqual(self.receiver.frame(0)[1], held)
        self.assertEqual(self.receiver.status()['video_frames'], 2)
        client.sendall(packet(2, b'\x00' * 6, 2, 2))
        client.sendall(packet(0, b'AUDIO_HOOK_INSTALLED'))
        self.wait_for(lambda s: s['last_status'] == 'AUDIO_HOOK_INSTALLED')
        self.assertEqual(self.receiver.frame(0)[1], held)
        self.assertEqual(self.receiver.status()['video_codec'], 'jpeg')
        self.assertEqual(self.receiver.status()['video_frames'], 2)
        client.sendall(HEADER.pack(MAGIC, 1, 0, 640, 480, 60, MAX_PAYLOAD + 1, 1, 0, 0))
        self.wait_for(lambda s: s['state'] == 'listening' and s['last_error'] == 'invalid-packet')
        self.assertEqual(self.receiver.frame(0)[1], held)
        self.assertTrue(self.receiver.status()['browser_frame_available'])

    def test_safe_flag_survives_close_and_next_peer(self):
        client = self.connect()
        with self.assertRaises(ValueError):
            self.receiver.stop()
        self.receiver.prepare_unload()
        self.assertEqual(client.recv(1), b'X')
        client.sendall(packet(0, b'SAFE_TO_UNLOAD'))
        self.wait_for(lambda s: s['safe_to_unload'])
        client.sendall(packet(0, b'0'))
        client.sendall(packet(0, b'0x00000000'))
        client.sendall(packet(0, b'STOPPING_AUDIO'))
        self.wait_for(lambda s: s['last_status'] == 'STOPPING_AUDIO')
        self.assertTrue(self.receiver.status()['safe_to_unload'])
        client.close()
        self.wait_for(lambda s: s['state'] == 'listening')
        self.assertTrue(self.receiver.status()['safe_to_unload'])
        self.assertIsNone(self.receiver.status()['last_error'])
        second = self.connect()
        self.wait_for(lambda s: s['connected'])
        self.assertTrue(self.receiver.status()['safe_to_unload'])
        self.assertFalse(self.receiver.note_module_absent()['safe_to_unload'])
        self.assertTrue(self.receiver.status()['connected'])
        with self.assertRaises(ValueError):
            self.receiver.stop()
        second.sendall(packet(0, b'SAFE_TO_UNLOAD'))
        self.wait_for(lambda s: s['safe_to_unload'])
        self.assertEqual(self.receiver.stop()['state'], 'stopped')
        self.assertFalse(self.receiver.status()['safe_to_unload'])
        with self.assertRaises(ValueError):
            self.receiver.prepare_unload()

    def test_close_without_safe_clears_media_and_writes_no_file(self):
        before = set(os.listdir(os.getcwd()))
        client = self.connect()
        self.assertTrue(self.receiver.set_audio(True)['audio_enabled'])
        self.assertEqual(client.recv(1), b'J')
        client.sendall(packet(1, b'\xff\xd8a\xff\xd9', 16, 16))
        pcm = b'\x00\x40\x00\xc0' * 8
        client.sendall(packet(3, pcm, 2, 16, 48000, capture_us=7))
        self.wait_for(lambda s: s['video_frames'] == 1 and s['audio_packets'] == 1 and s['browser_frame_available'])
        self.assertEqual(len(self.receiver.audio(0)[1]), 1)
        client.close()
        state = self.wait_for(lambda s: s['last_error'] == 'connection-closed' and s['state'] == 'listening')
        self.assertFalse(state['browser_frame_available'])
        self.assertFalse(state['safe_to_unload'])
        self.assertIsNone(self.receiver.frame(0)[1])
        self.assertEqual(self.receiver.audio(0)[1], [])
        self.assertEqual(set(os.listdir(os.getcwd())), before)

    def test_handshake_and_audio_queue_only_after_enable(self):
        client = self.connect()
        pcm = b'\x00\x40\x00\xc0' * 8
        client.sendall(packet(3, pcm, 2, 16, 48000, capture_us=4))
        self.wait_for(lambda s: s['audio_packets'] == 1)
        self.assertEqual(self.receiver.audio(0)[1], [])
        self.assertFalse(self.receiver.status()['audio_enabled'])
        self.assertTrue(self.receiver.set_audio(True)['audio_enabled'])
        self.assertEqual(client.recv(1), b'J')
        for _ in range(5):
            client.sendall(packet(3, pcm, 2, 16, 48000, capture_us=4))
        self.wait_for(lambda s: s['audio_packets'] == 6)
        queued = self.receiver.audio(0)[1]
        self.assertEqual(len(queued), 4)
        self.assertEqual([item[0] for item in queued], [2, 3, 4, 5])
        client.sendall(packet(3, b'\x00' * (16 * 1024 + 4), 2, 16, 48000, capture_us=4))
        self.wait_for(lambda s: s['audio_packets'] == 7)
        self.assertEqual(len(self.receiver.audio(0)[1]), 4)
        client.sendall(packet(3, pcm, 2, 16, 24000, capture_us=4))
        self.wait_for(lambda s: s['audio_packets'] == 8)
        self.assertEqual(self.receiver.audio(0)[1], [])
        client.sendall(packet(3, pcm, 2, 16, 24000, capture_us=4))
        self.wait_for(lambda s: s['audio_packets'] == 9)
        queued = self.receiver.audio(0)[1]
        self.assertEqual([(item[1], item[2], item[3]) for item in queued], [(24000, 16, pcm)])
        client.sendall(packet(3, pcm, 2, 16, 24000, capture_us=9))
        self.wait_for(lambda s: s['audio_packets'] == 10)
        self.assertEqual(self.receiver.audio(0)[1], [])
        self.receiver.stop(force=True)
        self.receiver.start('127.0.0.1', bind_host='127.0.0.1', port=0)
        self.receiver.set_audio(True)
        enabled = socket.create_connection(('127.0.0.1', self.receiver.status()['port']), timeout=2)
        enabled.settimeout(2)
        self.addCleanup(enabled.close)
        self.assertEqual(enabled.recv(10), b'DQTWZJ~LLO')
