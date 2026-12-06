import math
import unittest

from command_guard import CommandGuard
from data_freshness import DataFreshness
from policy_constants import (
    CO2_MAX_PPM,
    CO2_MIN_PPM,
    COMMAND_MAX_AGE_SECONDS,
    EXPECTED_MEASUREMENTS,
    FRESHNESS_MAX_AGE_SECONDS,
    MINIMUM_MEASUREMENTS,
)
from reception_rate import ReceptionRate
from sensor_validation import SensorValidator


class SensorValidationTests(unittest.TestCase):
    def test_accepts_inclusive_valid_ranges(self):
        validate = SensorValidator().validate
        self.assertTrue(validate(350, -40, 0)[0])
        self.assertTrue(validate(5000, 80, 100)[0])

    def test_rejects_non_finite_boolean_and_non_numeric_values(self):
        for value in (float("nan"), float("inf"), True, "350", None):
            with self.subTest(value=value):
                self.assertFalse(SensorValidator().validate(value, 20, 50)[0])

    def test_optional_frozen_sensor_check_is_disabled_by_default(self):
        validator = SensorValidator()
        self.assertTrue(validator.validate(800, 20, 50)[0])
        self.assertTrue(validator.validate(800, 20, 50)[0])

    def test_optional_frozen_sensor_check_rejects_n_identical_samples(self):
        validator = SensorValidator(frozen_limit=3)
        self.assertTrue(validator.validate(800, 20, 50)[0])
        self.assertTrue(validator.validate(800, 20, 50)[0])
        self.assertFalse(validator.validate(800, 20, 50)[0])
        self.assertTrue(validator.validate(801, 20, 50)[0])


class CommandGuardTests(unittest.TestCase):
    def command(self, command_id="one", timestamp=100, origin="manual_remote"):
        return {"id": command_id, "timestamp": timestamp, "origin": origin}

    def test_expiration_boundary_and_future_tolerance(self):
        guard = CommandGuard()
        self.assertTrue(guard.validate(
            self.command(timestamp=100), now=130, clock_synced=True,
            measurement_valid=True,
        )[0])
        self.assertFalse(guard.validate(
            self.command("late", timestamp=100), now=130.01, clock_synced=True,
            measurement_valid=True,
        )[0])
        self.assertTrue(guard.validate(
            self.command("future-ok", timestamp=132), now=130, clock_synced=True,
            measurement_valid=True,
        )[0])
        self.assertFalse(guard.validate(
            self.command("future-bad", timestamp=132.01), now=130,
            clock_synced=True, measurement_valid=True,
        )[0])

    def test_rejects_replay_and_unsynchronized_clock(self):
        guard = CommandGuard()
        command = self.command()
        self.assertTrue(guard.validate(
            command, now=100, clock_synced=True, measurement_valid=True
        )[0])
        self.assertFalse(guard.validate(
            command, now=101, clock_synced=True, measurement_valid=True
        )[0])
        self.assertFalse(guard.validate(
            self.command("clock"), now=100, clock_synced=False,
            measurement_valid=True,
        )[0])

    def test_rejects_auto_with_invalid_measurement_and_unknown_origin(self):
        guard = CommandGuard()
        self.assertFalse(guard.validate(
            self.command(origin="auto"), now=100, clock_synced=True,
            measurement_valid=False,
        )[0])
        self.assertFalse(guard.validate(
            self.command(origin="unknown"), now=100, clock_synced=True,
            measurement_valid=True,
        )[0])

    def test_local_action_has_thirty_second_priority(self):
        guard = CommandGuard()
        guard.record_local_action(at=100)
        self.assertFalse(guard.validate(
            self.command(), now=130, clock_synced=True, measurement_valid=True
        )[0])
        self.assertTrue(guard.validate(
            self.command("after-priority", timestamp=130.01),
            now=130.01, clock_synced=True,
            measurement_valid=True,
        )[0])

    def test_replay_cache_is_purged(self):
        guard = CommandGuard()
        self.assertTrue(guard.validate(
            self.command(), now=100, clock_synced=True, measurement_valid=True
        )[0])
        self.assertTrue(guard.validate(
            self.command(timestamp=133), now=133, clock_synced=True,
            measurement_valid=True
        )[0])
        self.assertEqual(len(guard._seen), 1)


class ReceptionRateTests(unittest.TestCase):
    @staticmethod
    def full_window():
        return [i * 5 for i in range(120)]

    def test_114_of_120_passes_and_113_fails(self):
        passing = ReceptionRate()
        failing = ReceptionRate()
        for timestamp in self.full_window()[:114]:
            passing.record(timestamp)
        for timestamp in self.full_window()[:113]:
            failing.record(timestamp)
        self.assertTrue(passing.is_compliant(600))
        self.assertFalse(failing.is_compliant(600))

    def test_two_fifteen_second_outages_are_exactly_at_the_threshold(self):
        rate = ReceptionRate()
        missing = {3, 4, 5, 60, 61, 62}
        for index, timestamp in enumerate(self.full_window()):
            if index not in missing:
                rate.record(timestamp)
        self.assertEqual(rate.count(600), 114)
        self.assertTrue(rate.is_compliant(600))

    def test_old_arrivals_fall_out_of_sliding_window(self):
        rate = ReceptionRate()
        rate.record(0)
        rate.record(10)
        self.assertEqual(rate.count(600), 2)
        self.assertEqual(rate.count(600.01), 1)


class SharedPolicyTests(unittest.TestCase):
    def test_python_thresholds_match_shared_policy_constants(self):
        self.assertEqual(DataFreshness().max_age_seconds, FRESHNESS_MAX_AGE_SECONDS)
        self.assertEqual(CommandGuard().max_age_seconds, COMMAND_MAX_AGE_SECONDS)
        self.assertEqual((CO2_MIN_PPM, CO2_MAX_PPM), (350, 5000))
        self.assertEqual((EXPECTED_MEASUREMENTS, MINIMUM_MEASUREMENTS), (120, 114))
        self.assertTrue(math.isfinite(float(FRESHNESS_MAX_AGE_SECONDS)))


if __name__ == "__main__":
    unittest.main()
