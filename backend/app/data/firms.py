"""Optional NASA FIRMS hotspot client."""

from __future__ import annotations

import csv
import io
from typing import Any

import httpx

from app.core.security import assert_allowed_host
from app.core.settings import settings

_BASE = "https://firmsapi.modaps.eosdis.nasa.gov"


async def get_firms_hotspots(
    bbox: tuple[float, float, float, float],
) -> list[dict[str, Any]]:
    """Fetch VIIRS hotspots in CSV mode; returns [] without a key or on failure."""
    if not settings.firms_api_key:
        return []
    assert_allowed_host(_BASE)
    west, south, east, north = bbox
    url = f"{_BASE}/api/area/csv/{settings.firms_api_key}/VIIRS_NOAA20_NRT/{west},{south},{east},{north}/1"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, read=10.0)) as client:
            response = await client.get(url)
            response.raise_for_status()
    except Exception:
        return []

    hotspots: list[dict[str, Any]] = []
    reader = csv.DictReader(io.StringIO(response.text))
    for row in reader:
        try:
            hotspots.append(
                {
                    "lat": float(row["latitude"]),
                    "lon": float(row["longitude"]),
                    "confidence": row.get("confidence", ""),
                    "brightness": float(row["bright_ti4"]),
                    "acq_date": row.get("acq_date", ""),
                    "acq_time": row.get("acq_time", ""),
                }
            )
        except (KeyError, TypeError, ValueError):
            continue
    return hotspots[:500]
