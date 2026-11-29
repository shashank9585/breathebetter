"""OpenAQ ground-station client for current PM2.5 readings."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import structlog

from app.core.security import assert_allowed_host
from app.core.settings import settings
from app.data.cache import CachedValue, CircuitBreaker, TTLCache
from app.engine.units import coarsen_coordinate

log = structlog.get_logger(__name__)

_BASE = "https://api.openaq.org/v3"
_CACHE_TTL_SECONDS = 15 * 60
_MAX_LOCATIONS = 20
_MAX_READING_AGE = timedelta(hours=24)
_cache: TTLCache[list[dict[str, Any]]] = TTLCache(ttl_seconds=_CACHE_TTL_SECONDS)
_cb = CircuitBreaker()


def _utc_datetime(value: Any) -> datetime | None:
    if not isinstance(value, dict):
        return None
    utc_value = value.get("utc")
    if not isinstance(utc_value, str):
        return None
    try:
        parsed = datetime.fromisoformat(utc_value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _pm25_sensor_ids(location: dict[str, Any]) -> set[str]:
    sensors = location.get("sensors")
    if not isinstance(sensors, list):
        return set()
    return {
        str(sensor["id"])
        for sensor in sensors
        if isinstance(sensor, dict)
        and sensor.get("id") is not None
        and isinstance(sensor.get("parameter"), dict)
        and sensor["parameter"].get("id") == 2
    }


async def _get_location_reading(
    client: httpx.AsyncClient,
    location: dict[str, Any],
    sensor_ids: set[str],
    semaphore: asyncio.Semaphore,
    headers: dict[str, str],
) -> dict[str, Any] | None:
    location_id = location.get("id")
    if location_id is None or not sensor_ids:
        return None
    async with semaphore:
        response = await client.get(
            f"{_BASE}/locations/{location_id}/latest",
            headers=headers,
        )
        response.raise_for_status()

    results = response.json().get("results", [])
    if not isinstance(results, list):
        return None
    readings = [
        reading
        for reading in results
        if isinstance(reading, dict) and str(reading.get("sensorsId")) in sensor_ids
    ]
    readings.sort(key=lambda reading: _utc_datetime(reading.get("datetime")) or datetime.min.replace(tzinfo=UTC))
    for reading in reversed(readings):
        value = reading.get("value")
        observed_at = _utc_datetime(reading.get("datetime"))
        coordinates = reading.get("coordinates") or location.get("coordinates")
        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and observed_at is not None
            and isinstance(coordinates, dict)
        ):
            age = datetime.now(UTC) - observed_at
            if age < timedelta(minutes=-5):
                continue
            if age > timedelta(days=7):
                return None
            licenses = location.get("licenses")
            license_info = licenses[0] if isinstance(licenses, list) and licenses else {}
            attribution = (
                license_info.get("attribution")
                if isinstance(license_info, dict)
                else {}
            )
            provider = location.get("provider")
            return {
                "id": str(location_id),
                "name": location.get("name") or "OpenAQ monitoring station",
                "coordinates": coordinates,
                "pm25": float(value),
                "observed_at": observed_at.isoformat(),
                "is_stale": age > _MAX_READING_AGE,
                "provider": provider.get("name") if isinstance(provider, dict) else None,
                "license": license_info.get("name") if isinstance(license_info, dict) else None,
                "attribution": (
                    attribution.get("name") if isinstance(attribution, dict) else None
                ),
            }
    return None


async def get_ground_stations(
    lat: float,
    lon: float,
    radius_m: int = 35000,
) -> CachedValue[list[dict[str, Any]]]:
    """Fetch cached PM2.5 station readings and their source timestamps."""
    api_key = settings.openaq_api_key
    if not api_key:
        log.info("openaq_no_key_skipping")
        return CachedValue(data=[], fetched_at=0.0, source="unavailable", ttl_seconds=0)

    lat_c = coarsen_coordinate(lat)
    lon_c = coarsen_coordinate(lon)
    cache_key = f"openaq_{lat_c}_{lon_c}_{radius_m}"

    cached = _cache.get(cache_key)
    if cached and not cached.is_stale:
        return cached

    if _cb.is_open:
        if cached:
            return cached
        return CachedValue(data=[], fetched_at=0.0, source="circuit_open", ttl_seconds=0)

    try:
        assert_allowed_host(_BASE)
        headers = {"X-API-Key": api_key}
        params = {
            "coordinates": f"{lat_c},{lon_c}",
            "radius": radius_m,
            "limit": _MAX_LOCATIONS,
            "parameters_id": 2,
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, read=10.0)) as client:
            response = await client.get(f"{_BASE}/locations", params=params, headers=headers)
            response.raise_for_status()
            locations = response.json().get("results", [])
            if not isinstance(locations, list):
                raise ValueError("OpenAQ locations response has no results list")

            semaphore = asyncio.Semaphore(5)
            tasks = [
                _get_location_reading(
                    client,
                    location,
                    _pm25_sensor_ids(location),
                    semaphore,
                    headers,
                )
                for location in locations[:_MAX_LOCATIONS]
                if isinstance(location, dict)
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        normalized: list[dict[str, Any]] = []
        failures = 0
        for result in results:
            if isinstance(result, Exception):
                failures += 1
                log.warning("openaq_location_latest_failed", error=str(result))
            elif result is not None:
                normalized.append(result)

        if failures and not normalized and tasks:
            _cb.record_failure()
            log.error("openaq_latest_requests_failed", failed_locations=failures)
            if cached:
                return cached
            return CachedValue(data=[], fetched_at=0.0, source="error", ttl_seconds=0)

        _cb.record_success()
        return _cache.set(cache_key, normalized, source="openaq")
    except (httpx.HTTPError, ValueError) as exc:
        _cb.record_failure()
        log.error("openaq_fetch_failed", error=str(exc))
        if cached:
            return cached
        return CachedValue(data=[], fetched_at=0.0, source="error", ttl_seconds=0)
