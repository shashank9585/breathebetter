"""Unit tests for engine/community.py"""

import pytest

from app.engine.community import compute_community_impact


def test_no_idling_reduces_co2():
    result = compute_community_impact(["no_idling"], num_flats=50)
    assert result.co2_central_kg_per_day > 0.0


def test_multiple_habits_sum():
    single = compute_community_impact(["no_idling"], 50)
    multi = compute_community_impact(["no_idling", "school_carpool"], 50)
    assert multi.co2_central_kg_per_day >= single.co2_central_kg_per_day


def test_range_ordered():
    result = compute_community_impact(["no_idling", "zero_waste_burning"], 100)
    assert result.co2_low_kg_per_day <= result.co2_central_kg_per_day
    assert result.co2_central_kg_per_day <= result.co2_high_kg_per_day


def test_per_flat_consistent():
    result = compute_community_impact(["no_idling"], 50)
    expected = result.co2_central_kg_per_day / 50
    assert abs(result.per_flat_central_kg - expected) < 1e-6


def test_assumptions_present():
    result = compute_community_impact(["no_idling"], 50)
    assert len(result.assumptions) >= 2


def test_invalid_flats():
    with pytest.raises(ValueError):
        compute_community_impact(["no_idling"], 0)
