import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_Availability"))
from mqtt_subscriber import measurement_point, parse_measurement


class MqttSubscriberTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "schema_version": 1,
            "room": "salle1",
            "sequence": 7,
            "co2": 820,
            "temperature": 23.5,
            "humidity": 45,
            "estimate": 18.5,
        }

    def test_valid_payload_is_normalized_for_dashboard_and_influx(self):
        measurement = parse_measurement(
            "classeair/salle1/mesures",
            json.dumps(self.payload).encode(),
            received_at=1_700_000_000,
        )

        self.assertEqual(measurement["room"], "salle1")
        self.assertEqual(measurement["co2"], 820.0)
        self.assertEqual(measurement["temperature"], 23.5)
        self.assertEqual(measurement["humidity"], 45.0)
        self.assertEqual(measurement["received_at"], 1_700_000_000)
        self.assertEqual(measurement["estimate"], 18.5)
        point = measurement_point(measurement).to_line_protocol()
        self.assertIn(",room=salle1 ", point)
        self.assertIn("co2=820", point)

    def test_test_broker_topic_is_supported_but_room_must_match(self):
        test_topic = "classeair/salletest/salle1/mesures"
        measurement = parse_measurement(
            test_topic, json.dumps(self.payload).encode(), received_at=10
        )
        self.assertEqual(measurement["room"], "salle1")

        mismatched = {**self.payload, "room": "salle2"}
        with self.assertRaisesRegex(ValueError, "does not match"):
            parse_measurement(test_topic, json.dumps(mismatched).encode())

    def test_invalid_topic_schema_and_sensor_values_are_rejected(self):
        encoded = json.dumps(self.payload).encode()
        with self.assertRaisesRegex(ValueError, "topic"):
            parse_measurement("classeair/salle1/co2", encoded)

        wrong_schema = {**self.payload, "schema_version": 2}
        with self.assertRaisesRegex(ValueError, "schema_version"):
            parse_measurement(
                "classeair/salle1/mesures", json.dumps(wrong_schema).encode()
            )
        boolean_schema = {**self.payload, "schema_version": True}
        with self.assertRaisesRegex(ValueError, "schema_version"):
            parse_measurement(
                "classeair/salle1/mesures", json.dumps(boolean_schema).encode()
            )

        invalid_co2 = {**self.payload, "co2": 5001}
        with self.assertRaisesRegex(ValueError, "invalid sensor values"):
            parse_measurement(
                "classeair/salle1/mesures", json.dumps(invalid_co2).encode()
            )

    def test_malformed_json_and_invalid_estimate_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "UTF-8 JSON"):
            parse_measurement("classeair/salle1/mesures", b"{")

        invalid_estimate = {**self.payload, "estimate": float("nan")}
        with self.assertRaisesRegex(ValueError, "estimate"):
            parse_measurement(
                "classeair/salle1/mesures",
                json.dumps(invalid_estimate).encode(),
            )


if __name__ == "__main__":
    unittest.main()
