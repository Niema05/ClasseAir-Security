import unittest

from ml_split_guard import (
    assert_no_group_leakage,
    mean_absolute_error,
    split_by_group,
)
from privacy_guard import validate_record


class PrivacyGuardTests(unittest.TestCase):
    def test_accepts_aggregate_measurement_record(self):
        self.assertTrue(validate_record({
            "room": "S1",
            "student_count": 24,
            "co2": 850,
            "temperature": 21,
        })[0])

    def test_rejects_personal_fields_case_and_accent_insensitively(self):
        for record in (
            {"Prénom": "Alice"},
            {"contact": {"EMAIL": "person@example.invalid"}},
            {"class": [{"studentName": "Alice"}]},
            {"nom_eleve": "Alice"},
        ):
            with self.subTest(record=record):
                self.assertFalse(validate_record(record)[0])

    def test_rejects_non_object_record(self):
        self.assertFalse(validate_record(["student"])[0])


class MlSplitGuardTests(unittest.TestCase):
    def test_splits_by_session_without_leakage(self):
        rows = [
            {"session_id": session, "value": index}
            for session in ("a", "b", "c", "d", "e")
            for index in range(3)
        ]
        train, test = split_by_group(rows, group_by="session_id", seed=3)
        self.assertTrue(assert_no_group_leakage(train, test, "session_id"))
        self.assertEqual(len(train) + len(test), len(rows))

    def test_detects_session_leakage(self):
        with self.assertRaisesRegex(ValueError, "leakage"):
            assert_no_group_leakage(
                [{"session": "same"}], [{"session": "same"}], "session"
            )

    def test_rejects_single_group(self):
        with self.assertRaises(ValueError):
            split_by_group([{"room": "S1"}], group_by="room")

    def test_calculates_mae(self):
        self.assertEqual(mean_absolute_error([1, 3, 5], [2, 1, 5]), 1.0)


if __name__ == "__main__":
    unittest.main()
