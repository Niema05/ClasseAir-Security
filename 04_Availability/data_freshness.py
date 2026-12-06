import time

from policy_constants import FRESHNESS_MAX_AGE_SECONDS


class DataFreshness:
    def __init__(
        self, max_age_seconds=FRESHNESS_MAX_AGE_SECONDS, clock=time.monotonic
    ):
        if max_age_seconds <= 0:
            raise ValueError("max_age_seconds must be greater than zero")
        self.max_age_seconds = max_age_seconds
        self._clock = clock
        self._last_measurement_at = None

    def update_measurement(self):
        self._last_measurement_at = self._clock()

    def age_seconds(self):
        if self._last_measurement_at is None:
            return None
        return max(0.0, self._clock() - self._last_measurement_at)

    def is_fresh(self):
        age = self.age_seconds()
        return age is not None and age <= self.max_age_seconds
