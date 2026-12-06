import math
import time

from policy_constants import FRESHNESS_MAX_AGE_SECONDS
from sensor_validation import SensorValidator


def measurement_status(measurement, *, now=None):
    now = time.time() if now is None else now
    if not isinstance(measurement, dict):
        return {"valid": False, "fresh": False, "age_seconds": None}
    valid, _reason = SensorValidator().validate(
        measurement.get("co2"),
        measurement.get("temperature"),
        measurement.get("humidity"),
    )
    received_at = measurement.get("received_at")
    if (
        not isinstance(received_at, (int, float))
        or isinstance(received_at, bool)
        or not math.isfinite(received_at)
    ):
        return {"valid": valid, "fresh": False, "age_seconds": None}
    age = now - received_at
    fresh = 0 <= age <= FRESHNESS_MAX_AGE_SECONDS
    return {
        "valid": valid,
        "fresh": fresh,
        "age_seconds": age if age >= 0 else None,
    }


def visible_estimate(measurement, status):
    if (
        not isinstance(measurement, dict)
        or not status.get("valid")
        or not status.get("fresh")
    ):
        return None
    return measurement.get("estimate")
