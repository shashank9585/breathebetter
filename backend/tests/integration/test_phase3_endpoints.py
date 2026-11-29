"""Integration tests for Phase 3 WOW endpoints."""

from datetime import UTC, datetime

import pytest
from starlette.testclient import TestClient

from app.api import map as map_api
from app.data.cache import CachedValue
from app.main import app

client = TestClient(app)


def test_map_grid_endpoint(monkeypatch):
    monkeypatch.setattr(map_api.settings, "demo_mode", True)
    resp = client.get("/api/v1/map/grid")
    assert resp.status_code == 200
    data = resp.json()
    assert data["label"] == "Interpolated estimate"
    assert "stations" in data
    assert len(data["stations"]) > 0
    assert "grid" in data
    assert len(data["grid"]) == 64  # 8x8 grid
    if data["freshness"] == "demo":
        assert "synthetic" in data["source"].lower()
        assert data["timestamp"] is None
    first_cell = data["grid"][0]
    assert "distance_to_nearest_station_km" in first_cell
    assert "is_extrapolated" in first_cell


@pytest.mark.asyncio
async def test_live_map_uses_only_valid_points_inside_city_bounds(monkeypatch):
    monkeypatch.setattr(map_api.settings, "demo_mode", False)

    async def fake_ground_stations(lat: float, lon: float, radius_m: int = 35000):
        return CachedValue(
            data=[
                {
                    "id": "inside",
                    "name": "Inside Delhi",
                    "coordinates": {"latitude": 28.6, "longitude": 77.2},
                    "pm25": 80,
                    "is_stale": False,
                },
                {
                    "id": "stale",
                    "name": "Stale Delhi",
                    "coordinates": {"latitude": 28.61, "longitude": 77.21},
                    "pm25": 200,
                    "is_stale": True,
                },
                {
                    "id": "outside",
                    "name": "Outside map",
                    "coordinates": {"latitude": 29.0, "longitude": 77.2},
                    "pm25": 80,
                },
                {
                    "id": "invalid",
                    "name": "Invalid reading",
                    "coordinates": {"latitude": 28.6, "longitude": 77.2},
                    "pm25": 2501,
                },
            ],
            fetched_at=datetime.now(UTC).timestamp(),
            source="openaq",
            ttl_seconds=900,
        )

    monkeypatch.setattr(map_api, "get_ground_stations", fake_ground_stations)
    data = await map_api.get_interpolated_grid()

    assert data["source"] == "OpenAQ station measurements"
    assert data["data_status"] == "live"
    assert [station["name"] for station in data["stations"]] == ["Inside Delhi", "Stale Delhi"]
    assert data["stations"][1]["is_stale"] is True
    assert {cell["pm25_ugm3"] for cell in data["grid"]} == {80.0}


@pytest.mark.asyncio
async def test_live_map_does_not_substitute_demo_values_without_readings(monkeypatch):
    monkeypatch.setattr(map_api.settings, "demo_mode", False)

    async def no_live_stations(lat: float, lon: float, radius_m: int = 35000):
        return CachedValue(data=[], fetched_at=0, source="unavailable", ttl_seconds=0)

    monkeypatch.setattr(map_api, "get_ground_stations", no_live_stations)
    data = await map_api.get_interpolated_grid()

    assert data["data_status"] == "unavailable"
    assert data["stations"] == []
    assert data["grid"] == []
    assert "OPENAQ_API_KEY" in data["source"]


def test_route_compare_endpoint():
    payload = {
        "origin_name": "Noida Sector 62",
        "destination_name": "Connaught Place",
        "baseline_pm25_ugm3": 280.0,
        "distance_km": 18.0,
        "age_band": "adult_18_59",
    }
    resp = client.post("/api/v1/route/compare", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "fastest_route" in data
    assert "lowest_dose_route" in data
    assert len(data["routes"]) >= 2
    assert "dose_reduction_pct" in data
    assert "privacy_notice" in data


def test_share_card_svg_endpoint():
    resp = client.get(
        "/api/v1/share/card.svg?community_name=GreenPark&num_flats=50&co2_saved_kg=12.5"
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/svg+xml")
    svg_text = resp.text
    assert "<svg" in svg_text
    assert "GreenPark" in svg_text
    assert "BREATHEBETTER" in svg_text
