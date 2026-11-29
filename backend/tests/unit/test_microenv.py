"""Unit tests for engine/microenv.py"""

import pytest

from app.engine.microenv import compute_indoor_concentration


def test_basic_leaky_closed():
    result = compute_indoor_concentration(
        outdoor_pm25_ugm3=200.0,
        home_state="leaky_closed",
        room_volume_m3=32.4,
    )
    # Indoor should be less than outdoor (penetration < 1, deposition > 0)
    assert result.central_ugm3 < 200.0
    assert result.low_ugm3 >= 0.0
    assert result.low_ugm3 <= result.central_ugm3 <= result.high_ugm3


def test_windows_open_approaches_outdoor():
    result = compute_indoor_concentration(
        outdoor_pm25_ugm3=200.0,
        home_state="windows_open",
        room_volume_m3=32.4,
    )
    # With windows open, indoor should approach outdoor
    assert result.central_ugm3 > 100.0  # much closer to outdoor than sealed


def test_cadr_reduces_indoor():
    no_purifier = compute_indoor_concentration(
        outdoor_pm25_ugm3=200.0,
        home_state="leaky_closed",
        room_volume_m3=32.4,
        cadr_m3_per_h=0.0,
    )
    with_purifier = compute_indoor_concentration(
        outdoor_pm25_ugm3=200.0,
        home_state="leaky_closed",
        room_volume_m3=32.4,
        cadr_m3_per_h=180.0,
    )
    # Higher CADR never raises indoor concentration
    assert with_purifier.central_ugm3 <= no_purifier.central_ugm3


def test_indoor_source_raises_concentration():
    no_source = compute_indoor_concentration(
        outdoor_pm25_ugm3=100.0,
        home_state="leaky_closed",
        room_volume_m3=32.4,
        indoor_source_ugph=0.0,
    )
    with_source = compute_indoor_concentration(
        outdoor_pm25_ugm3=100.0,
        home_state="leaky_closed",
        room_volume_m3=32.4,
        indoor_source_ugph=400.0,
    )
    assert with_source.central_ugm3 > no_source.central_ugm3


def test_zero_outdoor_zero_source():
    result = compute_indoor_concentration(
        outdoor_pm25_ugm3=0.0,
        home_state="leaky_closed",
        room_volume_m3=32.4,
        indoor_source_ugph=0.0,
    )
    assert result.central_ugm3 == pytest.approx(0.0, abs=1e-6)


def test_invalid_home_state():
    with pytest.raises(ValueError):
        compute_indoor_concentration(100.0, "invalid_state", 32.4)


def test_negative_outdoor():
    with pytest.raises(ValueError):
        compute_indoor_concentration(-1.0, "leaky_closed", 32.4)
