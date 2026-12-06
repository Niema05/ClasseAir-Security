import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_Availability"))
from app_logic import measurement_status, visible_estimate


class MeasurementStatusTests(unittest.TestCase):
    def test_fresh_valid_measurement_is_displayable(self):
        measurement = {
            "co2": 500,
            "temperature": 22.5,
            "humidity": 40,
            "received_at": 100,
            "estimate": 12,
        }
        status = measurement_status(measurement, now=115)
        self.assertEqual(status, {"valid": True, "fresh": True, "age_seconds": 15})
        self.assertEqual(visible_estimate(measurement, status), 12)

    def test_stale_or_invalid_measurement_is_not_displayable(self):
        stale = {
            "co2": 500,
            "temperature": 22,
            "humidity": 40,
            "received_at": 99,
        }
        invalid = {
            "co2": 5001,
            "temperature": 22,
            "humidity": 40,
            "received_at": 100,
        }
        stale_status = measurement_status(stale, now=115)
        invalid_status = measurement_status(invalid, now=100)
        self.assertFalse(stale_status["fresh"])
        self.assertFalse(invalid_status["valid"])
        self.assertIsNone(visible_estimate(stale, stale_status))
        self.assertIsNone(visible_estimate(invalid, invalid_status))
        self.assertFalse(measurement_status(None, now=100)["fresh"])


if __name__ == "__main__":
    unittest.main()
