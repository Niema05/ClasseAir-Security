import unittest

from data_freshness import DataFreshness


class DataFreshnessTests(unittest.TestCase):
    def test_measurement_is_stale_until_first_update(self):
        freshness = DataFreshness()
        self.assertFalse(freshness.is_fresh())
        self.assertIsNone(freshness.age_seconds())

    def test_measurement_expires_after_maximum_age(self):
        now = [100.0]
        freshness = DataFreshness(max_age_seconds=15, clock=lambda: now[0])
        freshness.update_measurement()
        self.assertTrue(freshness.is_fresh())

        now[0] = 115.0
        self.assertTrue(freshness.is_fresh())

        now[0] = 115.01
        self.assertFalse(freshness.is_fresh())

    def test_new_measurement_resets_age(self):
        now = [100.0]
        freshness = DataFreshness(max_age_seconds=15, clock=lambda: now[0])
        freshness.update_measurement()
        now[0] = 120.0
        self.assertFalse(freshness.is_fresh())

        freshness.update_measurement()
        self.assertTrue(freshness.is_fresh())


if __name__ == "__main__":
    unittest.main()
