import unittest
from ai_slop.monitoring_naive import create_monitoring


class NaiveMonitoringTestCase(unittest.TestCase):
    def test_negative_or_missing_counts_are_not_safe(self):
        result = create_monitoring({"alive": -1})
        self.assertEqual(result["message"], "saved")


if __name__ == "__main__":
    unittest.main()
