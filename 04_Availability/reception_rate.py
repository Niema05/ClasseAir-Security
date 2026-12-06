from collections import deque

from policy_constants import (
    EXPECTED_MEASUREMENTS,
    MINIMUM_MEASUREMENTS,
    RECEPTION_WINDOW_SECONDS,
)


class ReceptionRate:
    def __init__(
        self,
        window_seconds=RECEPTION_WINDOW_SECONDS,
        expected=EXPECTED_MEASUREMENTS,
        minimum=MINIMUM_MEASUREMENTS,
    ):
        if window_seconds <= 0 or expected <= 0 or not 0 <= minimum <= expected:
            raise ValueError("invalid reception-rate policy")
        self.window_seconds = window_seconds
        self.expected = expected
        self.minimum = minimum
        self._received_at = deque()

    def record(self, timestamp):
        self._received_at.append(timestamp)

    def count(self, now):
        start = now - self.window_seconds
        while self._received_at and self._received_at[0] < start:
            self._received_at.popleft()
        return sum(timestamp <= now for timestamp in self._received_at)

    def is_compliant(self, now):
        return self.count(now) >= self.minimum
