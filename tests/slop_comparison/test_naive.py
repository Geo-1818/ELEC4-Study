import unittest
from ai_slop.monitoring_naive import create_monitoring


class NaiveMonitoringTestCase(unittest.TestCase):
    def test_invalid_counts_are_accepted_without_validation(self):
        for record in (
            {"alive": -1, "dead": 100, "missing": 100, "planted": 100},
            {"planted": 100},
        ):
            with self.subTest(record=record):
                self.assertEqual(create_monitoring(record), {"message": "saved"})


if __name__ == "__main__":
    unittest.main()
