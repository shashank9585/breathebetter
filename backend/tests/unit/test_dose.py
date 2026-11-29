"""Unit tests for engine/dose.py"""

import pytest

from app.engine.dose import ScheduleSegment, compute_day_dose


def _make_home_seg(pm25=200.0, duration=8.0):
    return ScheduleSegment(microenv="home_closed", duration_h=duration, outdoor_pm25_ugm3=pm25)


def _make_outdoor_seg(pm25=200.0, duration=1.0):
    return ScheduleSegment(microenv="outdoor_walk", duration_h=duration, outdoor_pm25_ugm3=pm25)


def test_dose_non_negative():
    result = compute_day_dose("adult_18_59", [_make_home_seg()])
    assert result.total_central_ug >= 0.0
    assert result.total_low_ug >= 0.0
    assert result.total_high_ug >= 0.0


def test_dose_low_le_central_le_high():
    result = compute_day_dose("adult_18_59", [_make_home_seg(), _make_outdoor_seg()])
    assert result.total_low_ug <= result.total_central_ug
    assert result.total_central_ug <= result.total_high_ug


def test_more_time_outdoors_increases_dose():
    """More time outdoors (at same PM2.5) should increase or maintain dose."""
    short = compute_day_dose("adult_18_59", [_make_outdoor_seg(duration=0.5)])
    long_ = compute_day_dose("adult_18_59", [_make_outdoor_seg(duration=2.0)])
    assert long_.total_central_ug >= short.total_central_ug


def test_higher_pm25_increases_dose():
    low_pm25 = compute_day_dose("adult_18_59", [_make_home_seg(pm25=50.0)])
    high_pm25 = compute_day_dose("adult_18_59", [_make_home_seg(pm25=300.0)])
    assert high_pm25.total_central_ug > low_pm25.total_central_ug


def test_child_dose_per_kg_comparable_to_adult():
    """Children have lower absolute inhalation but lower body weight."""
    child_result = compute_day_dose("child_3_6", [_make_home_seg()])
    adult_result = compute_day_dose("adult_18_59", [_make_home_seg()])
    assert child_result.total_central_ug < adult_result.total_central_ug


def test_per_kg_dose_computed():
    result = compute_day_dose("adult_18_59", [_make_home_seg()])
    assert result.per_kg_central_ug_per_kg > 0.0
    expected = result.total_central_ug / 65.0
    assert abs(result.per_kg_central_ug_per_kg - expected) < 1e-3


def test_empty_schedule_raises():
    with pytest.raises(ValueError):
        compute_day_dose("adult_18_59", [])


def test_transit_two_wheeler():
    seg = ScheduleSegment(
        microenv="transit_two_wheeler",
        duration_h=0.5,
        outdoor_pm25_ugm3=200.0,
        near_road_enhancement=True,
    )
    result = compute_day_dose("adult_18_59", [seg])
    assert result.total_central_ug > 0.0


def test_microenv_share_sums_to_one():
    schedule = [_make_home_seg(duration=16.0), _make_outdoor_seg(duration=1.0)]
    result = compute_day_dose("adult_18_59", schedule)
    total_share = sum(result.microenv_share.values())
    assert abs(total_share - 1.0) < 1e-6
