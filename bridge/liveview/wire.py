"""28-byte 360Stream header and payload checks. This module does not open a socket."""
import struct
from collections import namedtuple


HEADER = struct.Struct('>IBBHHHIIII')
MAGIC = 0x48593337
MAX_PAYLOAD = 2 * 1024 * 1024
MAX_JPEG = 1024 * 1024
HANDSHAKE = b'DQTWZK~LLO'
STATUSES = frozenset((
    'AV_STREAM_V38_CONNECTED',
    'AUDIO_HOOK_INSTALLED',
    'STOPPING_AUDIO',
    'STOPPING_WORKERS',
    'SAFE_TO_UNLOAD',
))
PCM_RATES = frozenset((12000, 24000, 44100, 48000))
Header = namedtuple(
    'Header',
    'codec mode width height quality length frame_no capture_us encode_us',
)


def handshake(audio_enabled):
    if audio_enabled:
        return HANDSHAKE.replace(b'K', b'J', 1)
    return HANDSHAKE


def parse_header(raw):
    if len(raw) != HEADER.size:
        return None
    magic, codec, mode, width, height, quality, length, frame_no, capture_us, encode_us = HEADER.unpack(raw)
    if magic != MAGIC or codec not in (0, 1, 2, 3) or length > MAX_PAYLOAD:
        return None
    return Header(codec, mode, width, height, quality, length, frame_no, capture_us, encode_us)


def jpeg_slot(payload, width, height):
    """Return hold, keep, or invalid for a codec-1 body.

    hold stores this JPEG. keep leaves the previous JPEG in place because the
    body is a JPEG larger than the 1 MiB browser slot. invalid leaves the
    previous JPEG in place because the body or the dimensions are not a frame.
    """
    if width < 1 or width > 1920 or height < 1 or height > 1080:
        return 'invalid'
    if len(payload) < 4 or payload[:2] != b'\xff\xd8' or payload[-2:] != b'\xff\xd9':
        return 'invalid'
    if len(payload) > MAX_JPEG:
        return 'keep'
    return 'hold'


def valid_pcm(payload, width, height, quality):
    if width != 2 or height not in (8, 16) or quality not in PCM_RATES or not payload:
        return False
    return len(payload) % (2 * (height // 8)) == 0
