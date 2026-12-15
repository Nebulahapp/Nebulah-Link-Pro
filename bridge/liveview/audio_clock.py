"""Opt-in PCM clock. capture_us is the XAudio driver id."""
from collections import deque


MAX_BROWSER_AUDIO = 16 * 1024
QUEUE_DEPTH = 4


class AudioClock:
    def __init__(self):
        self.enabled = False
        self.packets = 0
        self.sequence = 0
        self.queue = deque(maxlen=QUEUE_DEPTH)
        self._have_driver = False
        self.active_driver = None
        self.rate = None
        self.bits = None

    def reset(self):
        self.enabled = False
        self.packets = 0
        self.sequence = 0
        self.clear_playback()

    def stop_playback(self):
        self.enabled = False
        self.clear_playback()

    def clear_playback(self):
        self.queue.clear()
        self._have_driver = False
        self.active_driver = None
        self.rate = None
        self.bits = None

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.queue.clear()

    def push(self, driver, rate, bits, payload):
        """Count one valid packet. Queue it only for the active driver.

        The first driver becomes active. A later driver id or a rate/bits
        change clears the queue and does not store the packet that changed
        it. Payloads above 16 KiB stay out of the browser queue.
        """
        self.packets += 1
        changed = False
        if not self._have_driver:
            self._have_driver = True
            self.active_driver = driver
            self.rate = rate
            self.bits = bits
        elif driver != self.active_driver or rate != self.rate or bits != self.bits:
            self.queue.clear()
            self.active_driver = driver
            self.rate = rate
            self.bits = bits
            changed = True
        if changed or not self.enabled or len(payload) > MAX_BROWSER_AUDIO:
            return
        self.sequence += 1
        self.queue.append((self.sequence, rate, bits, payload))

    def since(self, after):
        return [packet for packet in self.queue if packet[0] > after]
