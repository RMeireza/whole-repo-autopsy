"""A timed guard around a critical section."""

import time

from hold.tuning import SETTLEMENT_WINDOW


class Guard:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._expires_at = None

    def acquire(self):
        now = self._clock()
        if self._expires_at is not None and now < self._expires_at:
            return False
        self._expires_at = now + SETTLEMENT_WINDOW
        return True

    def release(self):
        self._expires_at = None
