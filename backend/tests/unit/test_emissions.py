"""Unit tests for engine/emissions.py"""

import pytest

from app.engine.emissions import compute_emission_delta


def test_two_wheeler_to_metro_reduces_co2():
    result = compute_emission_delta("two_wheeler", "metro", distance_km=10.0)
    assert result.co2_central_kg < 0.0


def test_car_to_walk_reduces_co2():
    result = compute_emission_delta("car_solo", "walk", distance_km=5.0)
    assert result.co2_central_kg < 0.0


def test_walk_zero_emission():
    result = compute_emission_delta("walk", "walk", distance_km=5.0)
    assert result.co2_central_kg == pytest.approx(0.0, abs=1e-9)


def test_range_ordered():
    result = compute_emission_delta("two_wheeler", "metro", distance_km=10.0)
    assert result.co2_low_kg <= result.co2_central_kg <= result.co2_high_kg


def test_zero_distance():
    result = compute_emission_delta("two_wheeler", "metro", distance_km=0.0)
    assert result.co2_central_kg == pytest.approx(0.0, abs=1e-9)


def test_invalid_mode():
    with pytest.raises(ValueError):
        compute_emission_delta("rocket", "metro", 10.0)


def test_negative_distance():
    with pytest.raises(ValueError):
        compute_emission_delta("two_wheeler", "metro", -1.0)
