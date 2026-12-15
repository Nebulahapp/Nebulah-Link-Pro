"""One safe-unload flag. Kernel status codes are not this flag."""


class Unload:
    def __init__(self):
        self.safe = False

    def mark_safe(self):
        self.safe = True

    def clear(self):
        """Drop the flag. Call this from stop or note_module_absent only."""
        self.safe = False

    def require_client(self, connected):
        if not connected:
            raise ValueError('Connect the live view module before preparing unload.')

    def block_stop(self, connected, force):
        if connected and not self.safe and not force:
            raise ValueError('Prepare unload and wait for SAFE_TO_UNLOAD before stopping the receiver.')
