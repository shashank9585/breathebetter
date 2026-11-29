"""Unit conversion helpers. All functions are pure and typed."""

from __future__ import annotations


def ugm3_to_mgm3(value_ugm3: float) -> float:
    return value_ugm3 / 1000.0


def mgm3_to_ugm3(value_mgm3: float) -> float:
    return value_mgm3 * 1000.0


def ug_per_kg_bw(dose_ug: float, body_weight_kg: float) -> float:
    """Return dose normalised per kg body weight."""
    if body_weight_kg <= 0:
        raise ValueError("body_weight_kg must be positive")
    return dose_ug / body_weight_kg


def km_to_m(km: float) -> float:
    return km * 1000.0


def m_to_km(m: float) -> float:
    return m / 1000.0


def h_to_min(hours: float) -> float:
    return hours * 60.0


def min_to_h(minutes: float) -> float:
    return minutes / 60.0


def room_volume_m3(length_m: float, width_m: float, height_m: float) -> float:
    if any(d <= 0 for d in (length_m, width_m, height_m)):
        raise ValueError("Room dimensions must be positive")
    return length_m * width_m * height_m


def ach(cadr_m3_per_h: float, volume_m3: float) -> float:
    """Air changes per hour from CADR and room volume."""
    if volume_m3 <= 0:
        raise ValueError("volume_m3 must be positive")
    return cadr_m3_per_h / volume_m3


def coarsen_coordinate(coord: float, decimals: int = 2) -> float:
    """Round coordinate to given decimals (~1 km precision at equator with 2 decimals)."""
    return round(coord, decimals)
