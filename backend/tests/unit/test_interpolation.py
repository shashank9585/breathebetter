"""Unit tests for spatial IDW interpolation (Section 7.6)."""

import pytest

from app.engine.interpolation import Point, generate_city_grid, haversine_km, idw_interpolate_point


def test_haversine_distance():
    # Distance between CP (28.636, 77.224) and JLN (28.580, 77.234) is ~6.3 km
    d = haversine_km(28.636, 77.224, 28.580, 77.234)
    assert 5.5 <= d <= 7.0


def test_idw_exact_at_station_location():
    stations = [
        Point(lat=28.636, lon=77.224, pm25_ugm3=285.0, name="CP", station_id="S1"),
        Point(lat=28.580, lon=77.234, pm25_ugm3=340.0, name="JLN", station_id="S2"),
    ]
    # Exact coordinates of S1 should yield exactly 285.0
    res = idw_interpolate_point(28.636, 77.224, stations)
    assert res.pm25_ugm3 == pytest.approx(285.0, abs=0.1)
    assert res.distance_to_nearest_station_km == pytest.approx(0.0, abs=0.01)
    assert res.nearest_station_id == "S1"


def test_idw_bounded_within_min_max():
    stations = [
        Point(lat=28.60, lon=77.20, pm25_ugm3=150.0),
        Point(lat=28.70, lon=77.30, pm25_ugm3=350.0),
    ]
    # Midpoint should be between 150 and 350
    res = idw_interpolate_point(28.65, 77.25, stations)
    assert 150.0 <= res.pm25_ugm3 <= 350.0


def test_extrapolation_flag_for_distant_points():
    stations = [
        Point(lat=28.60, lon=77.20, pm25_ugm3=200.0, station_id="S1"),
    ]
    # Target 30 km away should be marked extrapolated
    res = idw_interpolate_point(28.90, 77.50, stations, max_distance_km=5.0)
    assert res.is_extrapolated is True
    assert res.distance_to_nearest_station_km > 5.0


def test_generate_city_grid():
    stations = [
        Point(lat=28.60, lon=77.20, pm25_ugm3=200.0),
        Point(lat=28.70, lon=77.30, pm25_ugm3=300.0),
    ]
    grid = generate_city_grid((28.60, 77.20, 28.70, 77.30), stations, grid_size=4)
    assert len(grid) == 16
    for cell in grid:
        assert 200.0 <= cell.pm25_ugm3 <= 300.0
