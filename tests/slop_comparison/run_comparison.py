"""Run the engineered and naive monitoring checks without live services."""

import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def run_naive():
    suite = unittest.defaultTestLoader.discover("tests/slop_comparison", pattern="test_naive.py")
    runner = unittest.TextTestRunner(verbosity=1)
    return runner.run(suite)


def run_engineered():
    suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_services.ServiceTestCase.test_monitoring_validation_boundaries")
    runner = unittest.TextTestRunner(verbosity=1)
    return runner.run(suite)


if __name__ == "__main__":
    print("Naive implementation:")
    naive = run_naive()
    print("Engineered implementation:")
    engineered = run_engineered()
    print(f"Naive: {len(naive.failures)} failures, {len(naive.errors)} errors")
    print(f"Engineered: {len(engineered.failures)} failures, {len(engineered.errors)} errors")
