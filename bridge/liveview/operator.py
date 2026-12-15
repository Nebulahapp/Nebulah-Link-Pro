"""Peer-mismatch record, listen wait, and this PC's private LAN IPv4 list.

The list is a best-effort lookup for the human to type into PC_IP. This module
does not write an INI, an XEX, or any console path.
"""
import ipaddress
import socket
import threading
import time


_PRIVATE = (
    ipaddress.ip_network('10.0.0.0/8'),
    ipaddress.ip_network('172.16.0.0/12'),
    ipaddress.ip_network('192.168.0.0/16'),
)
_cache_lock = threading.Lock()
_cache_at = 0.0
_cache_ips = []


def _remember(found, text):
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return
    if address.version != 4 or not any(address in network for network in _PRIVATE):
        return
    rendered = str(address)
    if rendered not in found:
        found.append(rendered)


def _route_ipv4():
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # UDP connect selects a local address and does not send a datagram.
        probe.connect(('192.168.0.1', 9))
        return probe.getsockname()[0]
    finally:
        probe.close()


def _lookup_private_lan_ipv4():
    found = []
    try:
        _remember(found, _route_ipv4())
    except OSError:
        pass
    try:
        hostname = socket.gethostname()
    except OSError:
        return found
    try:
        infos = socket.getaddrinfo(hostname, None, socket.AF_INET, socket.SOCK_STREAM)
    except OSError:
        infos = []
    for info in infos:
        try:
            _remember(found, info[4][0])
        except (IndexError, TypeError):
            continue
    try:
        _host, _aliases, addresses = socket.gethostbyname_ex(hostname)
    except OSError:
        addresses = []
    for item in addresses:
        _remember(found, item)
    return found


def private_lan_ipv4():
    global _cache_at, _cache_ips
    now = time.monotonic()
    with _cache_lock:
        if _cache_at and now - _cache_at < 5:
            return list(_cache_ips)
    try:
        found = _lookup_private_lan_ipv4()
    except Exception:
        found = []
    with _cache_lock:
        _cache_at = time.monotonic()
        _cache_ips = list(found)
        return list(_cache_ips)


class Operator:
    def __init__(self):
        self.peer_mismatch = False
        self.listening_since = None

    def clear(self):
        self.peer_mismatch = False
        self.listening_since = None

    def note_peer_mismatch(self):
        self.peer_mismatch = True

    def begin_wait(self):
        self.listening_since = time.monotonic()

    def end_wait(self):
        self.listening_since = None

    def waiting_seconds(self, listening):
        if not listening or self.listening_since is None:
            return 0
        return max(0, int(time.monotonic() - self.listening_since))
