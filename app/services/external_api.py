import time
import requests
from pipeline.exceptions import ExternalServiceError


class ExternalAPI:
    def __init__(self, ttl_seconds=300):
        self.ttl_seconds = ttl_seconds
        self._cache = {}

    def _cached_get(self, url, params):
        key = (url, tuple(sorted(params.items())))
        now = time.time()
        cached = self._cache.get(key)
        if cached and now - cached["timestamp"] < self.ttl_seconds:
            return cached["data"]
        try:
            for attempt in range(2):
                try:
                    response = requests.get(url, params=params, timeout=5)
                    response.raise_for_status()
                    break
                except requests.HTTPError as exc:
                    status = getattr(exc.response, "status_code", None)
                    if status == 429:
                        raise ExternalServiceError("External API rate limit reached. Please try again later.") from exc
                    if status is not None:
                        raise ExternalServiceError(f"External API returned HTTP {status}.") from exc
                    raise
                except requests.RequestException:
                    if attempt == 1:
                        raise
        except requests.RequestException as exc:
            raise ExternalServiceError("External service is temporarily unavailable. Please try again later.") from exc
        try:
            data = response.json()
        except (ValueError, requests.JSONDecodeError) as exc:
            raise ExternalServiceError("External API returned an invalid response.") from exc
        if not isinstance(data, dict):
            raise ExternalServiceError("External API returned an invalid response.")
        self._cache[key] = {"timestamp": now, "data": data}
        return data

    def weather(self, latitude, longitude, start_date, end_date):
        data = self._cached_get(
            "https://archive-api.open-meteo.com/v1/archive",
            {
                "latitude": latitude,
                "longitude": longitude,
                "start_date": start_date,
                "end_date": end_date,
                "daily": "temperature_2m_mean,rain_sum",
                "timezone": "Asia/Manila",
            },
        )
        daily = data.get("daily", {})
        rain = daily.get("rain_sum") or []
        temperatures = daily.get("temperature_2m_mean") or []
        return {
            "source": "Open-Meteo",
            "days": len(rain),
            "total_rain_mm": round(sum(value or 0 for value in rain), 2),
            "average_temperature_c": round(sum(value or 0 for value in temperatures) / len(temperatures), 2) if temperatures else None,
        }

    def lookup_species(self, name):
        data = self._cached_get(
            "https://api.gbif.org/v1/species/match",
            {"name": name},
        )
        return {
            "source": "GBIF",
            "name": data.get("scientificName"),
            "status": data.get("status"),
            "match": bool(data.get("matchType") and data.get("matchType") != "NONE"),
        }
