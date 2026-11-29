"""Open-Meteo API clients: Air Quality and Weather.

Both are free, no API key required.
Implements: TTL cache, retries with exponential backoff + jitter,
circuit breaker, 5s connect / 10s read timeouts, freshness metadata.
"""

from __future__ import annotations

import asyncio
import json
import random
from pathlib import Path

import httpx
import structlog

from app.core.security import assert_allowed_host
from app.data.cache import CachedValue, CircuitBreaker, TTLCache
from app.engine.units import coarsen_coordinate

log = structlog.get_logger(__name__)

_AQ_BASE = "https://air-quality-api.open-meteo.com/v1/air-quality"
_WX_BASE = "https://api.open-meteo.com/v1/forecast"
_FIXTURE_PATH = Path(__file__).parent / "fixtures" / "delhi_winter_smog.json"

# Global caches and circuit breakers
_aq_cache: TTLCache[dict] = TTLCache(ttl_seconds=10 * 60)  # 10 min
_wx_cache: TTLCache[dict] = TTLCache(ttl_seconds=60 * 60)  # 60 min
_aq_cb = CircuitBreaker(max_failures=5, reset_seconds=60.0)
_wx_cb = CircuitBreaker(max_failures=5, reset_seconds=60.0)

_MAX_PM25_UGMM3 = 2000.0  # above this = sensor error
_CONNECT_TIMEOUT = 5.0
_READ_TIMEOUT = 10.0


def _load_fixture() -> dict:
    with open(_FIXTURE_PATH, encoding="utf-8") as f:
        return json.load(f)


def _validate_pm25(values: list[float | None]) -> list[float]:
    """Reject NaN, negative, absurd values."""
    result = []
    for v in values:
        if v is None or v != v:  # None or NaN
            result.append(0.0)
        elif v < 0 or v > _MAX_PM25_UGMM3:
            log.warning("pm25_out_of_range", value=v)
            result.append(0.0)
        else:
            result.append(float(v))
    return result


async def _fetch_with_retry(
    url: str,
    params: dict,
    circuit_breaker: CircuitBreaker,
    max_retries: int = 3,
) -> dict:
    """Fetch with exponential backoff + jitter; raises on all failures."""
    assert_allowed_host(url)
    if circuit_breaker.is_open:
        raise RuntimeError(f"Circuit breaker is open (state={circuit_breaker.state})")

    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(
                    connect=_CONNECT_TIMEOUT, read=_READ_TIMEOUT, write=5.0, pool=5.0
                )
            ) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
                circuit_breaker.record_success()
                return data
        except Exception as exc:
            last_exc = exc
            circuit_breaker.record_failure()
            if attempt < max_retries - 1:
                wait = (2**attempt) + random.uniform(0, 1)
                log.warning("fetch_retry", attempt=attempt, wait=wait, error=str(exc))
                await asyncio.sleep(wait)

    raise RuntimeError(f"All {max_retries} attempts failed: {last_exc}") from last_exc


async def get_air_quality(
    lat: float,
    lon: float,
    demo_mode: bool = False,
) -> CachedValue[dict]:
    """Return hourly PM2.5, PM10 for the next 48 hours + current values."""
    lat_c = coarsen_coordinate(lat)
    lon_c = coarsen_coordinate(lon)
    cache_key = f"aq_{lat_c}_{lon_c}"

    # Check cache first
    cached = _aq_cache.get(cache_key)
    if cached and not cached.is_stale:
        return cached

    if demo_mode:
        fixture = _load_fixture()
        return _aq_cache.set(cache_key, fixture, source="demo")

    # Try live fetch
    try:
        params = {
            "latitude": lat_c,
            "longitude": lon_c,
            "hourly": "pm2_5,pm10",
            "forecast_days": 2,
            "timezone": "auto",
        }
        raw = await _fetch_with_retry(_AQ_BASE, params, _aq_cb)
        # Validate PM2.5
        if "hourly" in raw and "pm2_5" in raw["hourly"]:
            raw["hourly"]["pm2_5"] = _validate_pm25(raw["hourly"]["pm2_5"])
        result = _aq_cache.set(cache_key, raw, source="open_meteo")
        return result
    except Exception as exc:
        log.error("air_quality_fetch_failed", error=str(exc))
        # Fall back to stale cache or demo
        if cached:
            log.warning("using_stale_cache", key=cache_key)
            return cached
        log.warning("falling_back_to_demo_fixture")
        fixture = _load_fixture()
        return _aq_cache.set(cache_key, fixture, source="demo")


async def get_weather_forecast(
    lat: float,
    lon: float,
    demo_mode: bool = False,
) -> CachedValue[dict]:
    """Return hourly temperature, wind_speed_10m, relative_humidity_2m, boundary_layer_height."""
    lat_c = coarsen_coordinate(lat)
    lon_c = coarsen_coordinate(lon)
    cache_key = f"wx_{lat_c}_{lon_c}"

    cached = _wx_cache.get(cache_key)
    if cached and not cached.is_stale:
        return cached

    if demo_mode:
        fixture = _load_fixture()
        return _wx_cache.set(cache_key, fixture, source="demo")

    try:
        params = {
            "latitude": lat_c,
            "longitude": lon_c,
            "hourly": "temperature_2m,wind_speed_10m,relative_humidity_2m,boundary_layer_height",
            "forecast_days": 2,
            "timezone": "auto",
        }
        raw = await _fetch_with_retry(_WX_BASE, params, _wx_cb)
        result = _wx_cache.set(cache_key, raw, source="open_meteo")
        return result
    except Exception as exc:
        log.error("weather_fetch_failed", error=str(exc))
        if cached:
            return cached
        fixture = _load_fixture()
        return _wx_cache.set(cache_key, fixture, source="demo")
