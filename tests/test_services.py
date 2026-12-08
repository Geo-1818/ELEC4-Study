import unittest
from unittest.mock import patch
import requests
from app.services.survival_service import calculate_survival_rate, validate_monitoring_counts
from app.services.external_api import ExternalAPI
from pipeline.exceptions import ExternalServiceError
from app.utils.validation import required_string, integer, parse_date


class ServiceTestCase(unittest.TestCase):
    def test_survival_calculation(self):
        self.assertEqual(calculate_survival_rate(100, 100), 100.0)
        self.assertEqual(calculate_survival_rate(50, 100), 50.0)
        self.assertEqual(calculate_survival_rate(0, 0), 0.0)
        with self.assertRaises(ValueError):
            calculate_survival_rate(-1, 100)

    def test_monitoring_validation_boundaries(self):
        validate_monitoring_counts(50, 30, 20, 100)
        with self.assertRaises(ValueError):
            validate_monitoring_counts(60, 30, 20, 100)
        with self.assertRaises(ValueError):
            validate_monitoring_counts(-1, 0, 0, 100)

    def test_validation_helpers(self):
        self.assertEqual(required_string({"name": " Site "}, "name"), "Site")
        self.assertEqual(integer({"value": 5}, "value"), 5)
        self.assertEqual(str(parse_date("2026-01-01", "date")), "2026-01-01")
        with self.assertRaises(ValueError):
            parse_date("bad-date", "date")

    @patch("app.services.external_api.requests.get")
    def test_external_api_success(self, get):
        get.return_value.raise_for_status.return_value = None
        get.return_value.json.return_value = {
            "daily": {"rain_sum": [1, 2], "temperature_2m_mean": [25, 27]}
        }
        result = ExternalAPI(ttl_seconds=1).weather(16.0, 120.0, "2026-01-01", "2026-01-02")
        self.assertEqual(result["total_rain_mm"], 3.0)

    @patch("app.services.external_api.requests.get")
    def test_external_api_failure(self, get):
        get.side_effect = __import__("requests").RequestException("timeout")
        with self.assertRaises(ExternalServiceError):
            ExternalAPI().weather(16.0, 120.0, "2026-01-01", "2026-01-02")

    @patch("app.services.external_api.requests.get")
    def test_external_api_timeout(self, get):
        get.side_effect = requests.Timeout("timed out")
        with self.assertRaises(ExternalServiceError):
            ExternalAPI().weather(16.0, 120.0, "2026-01-01", "2026-01-02")

    @patch("app.services.external_api.requests.get")
    def test_external_api_rate_limit(self, get):
        response = requests.Response()
        response.status_code = 429
        get.return_value.raise_for_status.side_effect = requests.HTTPError("429", response=response)
        with self.assertRaises(ExternalServiceError):
            ExternalAPI().lookup_species("Narra")

    @patch("app.services.external_api.requests.get")
    def test_external_api_invalid_json(self, get):
        get.return_value.raise_for_status.return_value = None
        get.return_value.json.side_effect = ValueError("invalid json")
        with self.assertRaises(ExternalServiceError):
            ExternalAPI().lookup_species("Narra")

    @patch("app.services.external_api.requests.get")
    def test_external_api_cache(self, get):
        get.return_value.raise_for_status.return_value = None
        get.return_value.json.return_value = {"daily": {"rain_sum": [2], "temperature_2m_mean": [26]}}
        api = ExternalAPI(ttl_seconds=60)
        first = api.weather(16.0, 120.0, "2026-01-01", "2026-01-01")
        second = api.weather(16.0, 120.0, "2026-01-01", "2026-01-01")
        self.assertEqual(first["total_rain_mm"], 2.0)
        self.assertEqual(second["total_rain_mm"], 2.0)
        get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
