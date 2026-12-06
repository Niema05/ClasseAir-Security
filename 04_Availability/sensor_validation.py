import math
from numbers import Real

from policy_constants import (
    CO2_MAX_PPM,
    CO2_MIN_PPM,
    HUMIDITY_MAX_PERCENT,
    HUMIDITY_MIN_PERCENT,
    TEMPERATURE_MAX_C,
    TEMPERATURE_MIN_C,
)


def _is_finite_number(value):
    if not isinstance(value, Real) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


class SensorValidator:
    def __init__(self, frozen_limit=None):
        if frozen_limit is not None and (
            not isinstance(frozen_limit, int)
            or isinstance(frozen_limit, bool)
            or frozen_limit < 2
        ):
            raise ValueError("frozen_limit must be an integer of at least 2")
        # A constant reading is normal in Wokwi while its simulated control is unchanged.
        self.frozen_limit = frozen_limit
        self._previous_values = None
        self._identical_count = 0

    def validate(self, co2, temperature, humidity):
        fields = (
            ("CO2", co2, CO2_MIN_PPM, CO2_MAX_PPM),
            ("temperature", temperature, TEMPERATURE_MIN_C, TEMPERATURE_MAX_C),
            ("humidity", humidity, HUMIDITY_MIN_PERCENT, HUMIDITY_MAX_PERCENT),
        )
        for name, value, minimum, maximum in fields:
            if not _is_finite_number(value):
                return False, f"{name}: valeur non numérique finie"
            if not minimum <= value <= maximum:
                return False, f"{name}: valeur hors plage [{minimum}, {maximum}]"

        values = (co2, temperature, humidity)
        if self.frozen_limit is not None:
            if values == self._previous_values:
                self._identical_count += 1
            else:
                self._previous_values = values
                self._identical_count = 1
            if self._identical_count >= self.frozen_limit:
                return False, "capteur figé: valeurs identiques consécutives"
        return True, "valeurs valides"
