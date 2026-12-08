import unittest
from ai_slop.monitoring_naive import create_monitoring


class NaiveMonitoringTestCase(unittest.TestCase):
    def test_negative_or_missing_counts_are_not_safe(self):
        with self.assertRaises(ValueError):
            create_monitoring({"alive": -1, "dead": 100, "missing": 100, "planted": 100})


if __name__ == "__main__":
    unittest.main()
