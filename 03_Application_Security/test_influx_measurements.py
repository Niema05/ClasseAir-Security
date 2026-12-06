import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from influx_measurements import measurement_from_record


class InfluxMeasurementTests(unittest.TestCase):
    def test_record_becomes_dashboard_measurement(self):
        timestamp = datetime.fromtimestamp(1_700_000_000, timezone.utc)
        record = SimpleNamespace(
            values={
                "room": "salle1",
                "co2": 820.0,
                "temperature": 23.5,
                "humidity": 45.0,
                "estimate": 18.5,
            },
            get_time=lambda: timestamp,
        )

        self.assertEqual(
            measurement_from_record(record),
            {
                "room": "salle1",
                "co2": 820.0,
                "temperature": 23.5,
                "humidity": 45.0,
                "received_at": 1_700_000_000.0,
                "estimate": 18.5,
            },
        )

    def test_incomplete_record_is_rejected(self):
        record = SimpleNamespace(
            values={"co2": 820.0, "temperature": 23.5},
            get_time=lambda: datetime.now(timezone.utc),
        )
        with self.assertRaisesRegex(ValueError, "incomplete"):
            measurement_from_record(record)


if __name__ == "__main__":
    unittest.main()
