"""Unit tests for route dose comparison (Section 7.7)."""

from app.engine.route_dose import compare_routes, compute_route_dose


def test_compute_route_dose():
    low, central, high = compute_route_dose(
        "two_wheeler", distance_km=10.0, travel_time_min=30.0, ambient_pm25_ugm3=200.0
    )
    assert low <= central <= high
    assert central > 0.0


def test_compare_routes_returns_options():
    res = compare_routes(
        origin_name="Dwarka",
        destination_name="Connaught Place",
        baseline_pm25_ugm3=220.0,
        distance_km=15.0,
    )
    # Must return at least 2 routes
    assert len(res.routes) >= 2
    assert res.fastest_route is not None
    assert res.lowest_dose_route is not None
    # Lowest dose should have strictly lower or equal dose than fastest
    assert res.lowest_dose_route.dose_central_ug <= res.fastest_route.dose_central_ug
    assert res.dose_reduction_pct >= 0.0
    assert len(res.recommendation) > 0
