"""Configurable OSRM routing client."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.security import assert_allowed_host
from app.core.settings import settings


async def get_osrm_routes(
    origin_lat: float,
    origin_lon: float,
    destination_lat: float,
    destination_lon: float,
) -> list[dict[str, Any]]:
    """Fetch up to two OSRM alternatives; returns [] on failure."""
    base = settings.osrm_base_url.rstrip("/")
    assert_allowed_host(base)
    url = (
        f"{base}/route/v1/driving/"
        f"{origin_lon:.2f},{origin_lat:.2f};"
        f"{destination_lon:.2f},{destination_lat:.2f}"
    )
    params = {"alternatives": "true", "geometries": "geojson", "overview": "full"}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, read=10.0)) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
    except Exception:
        return []

    routes = payload.get("routes", [])
    if not isinstance(routes, list):
        return []
    return [route for route in routes[:2] if isinstance(route, dict)]
