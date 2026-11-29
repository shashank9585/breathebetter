"""Inverse Distance Weighting (IDW) interpolation engine.

Pure Python, side-effect free, fully typed.
Honesty principle:
- Exact value returned at observation points.
- Output always bounded within [min(inputs), max(inputs)].
- Cells farther than max_distance_km from any station are marked with low confidence / faded.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import NamedTuple


class Point(NamedTuple):
    lat: float
    lon: float
    pm25_ugm3: float
    name: str = ""
    station_id: str = ""


@dataclass(frozen=True)
class GridCell:
    lat: float
    lon: float
    pm25_ugm3: float
    distance_to_nearest_station_km: float
    nearest_station_id: str
    is_extrapolated: bool  # True if beyond confidence radius (faded/hatched)
    category: str


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance in kilometers between two coordinates."""
    r = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c


def get_cpcb_category(pm25: float) -> str:
    """Return the CPCB PM2.5 AQI category name."""
    if pm25 <= 30:
        return "Good"
    elif pm25 <= 60:
        return "Satisfactory"
    elif pm25 <= 90:
        return "Moderate"
    elif pm25 <= 120:
        return "Poor"
    elif pm25 <= 250:
        return "Very Poor"
    else:
        return "Severe"


def idw_interpolate_point(
    target_lat: float,
    target_lon: float,
    observations: list[Point],
    power: float = 2.0,
    max_distance_km: float = 8.0,
) -> GridCell:
    """Interpolate PM2.5 at target coordinates using inverse distance weighting."""
    if not observations:
        raise ValueError("observations list must not be empty")

    min_val = min(p.pm25_ugm3 for p in observations)
    max_val = max(p.pm25_ugm3 for p in observations)

    nearest_dist = float("inf")
    nearest_station = ""

    # Check for direct point coincidence
    for p in observations:
        d = haversine_km(target_lat, target_lon, p.lat, p.lon)
        if d < nearest_dist:
            nearest_dist = d
            nearest_station = p.station_id or p.name or "Station"

        if d < 1e-4:  # Exact station match (< 10 cm)
            return GridCell(
                lat=target_lat,
                lon=target_lon,
                pm25_ugm3=p.pm25_ugm3,
                distance_to_nearest_station_km=0.0,
                nearest_station_id=p.station_id or p.name,
                is_extrapolated=False,
                category=get_cpcb_category(p.pm25_ugm3),
            )

    # Standard IDW formula: w_i = 1 / d_i^p; C = sum(w_i * c_i) / sum(w_i)
    weights_sum = 0.0
    weighted_pm25 = 0.0

    for p in observations:
        d = haversine_km(target_lat, target_lon, p.lat, p.lon)
        w = 1.0 / (d**power)
        weights_sum += w
        weighted_pm25 += w * p.pm25_ugm3

    interpolated = weighted_pm25 / weights_sum

    # Clamp mathematically within bounds of inputs (prevents overshoot)
    clamped = max(min_val, min(max_val, interpolated))

    return GridCell(
        lat=target_lat,
        lon=target_lon,
        pm25_ugm3=round(clamped, 1),
        distance_to_nearest_station_km=round(nearest_dist, 2),
        nearest_station_id=nearest_station,
        is_extrapolated=nearest_dist > max_distance_km,
        category=get_cpcb_category(clamped),
    )


def generate_city_grid(
    bbox: tuple[float, float, float, float],  # (min_lat, min_lon, max_lat, max_lon)
    observations: list[Point],
    grid_size: int = 8,  # 8x8 = 64 cells
    power: float = 2.0,
    max_distance_km: float = 6.0,
) -> list[GridCell]:
    """Generate a 2D regular grid over a bounding box with IDW values and distance metadata."""
    min_lat, min_lon, max_lat, max_lon = bbox
    lat_step = (max_lat - min_lat) / max(1, grid_size - 1)
    lon_step = (max_lon - min_lon) / max(1, grid_size - 1)

    cells: list[GridCell] = []
    for i in range(grid_size):
        lat = min_lat + i * lat_step
        for j in range(grid_size):
            lon = min_lon + j * lon_step
            cell = idw_interpolate_point(
                target_lat=round(lat, 4),
                target_lon=round(lon, 4),
                observations=observations,
                power=power,
                max_distance_km=max_distance_km,
            )
            cells.append(cell)

    return cells
