"""Unit tests for engine/ventilation.py"""

import pytest

from app.engine.ventilation import NoSafeWindow, VentilationWindow, find_ventilation_window


def _make_forecast(pattern="all_high"):
    if pattern == "all_high":
        pm25 = [350.0] * 24
        blh = [100.0] * 24
        wind = [0.5] * 24
    elif pattern == "afternoon_dip":
        # Keep afternoon low below safe_threshold (60) and current indoor (200)
        pm25 = [300.0] * 10 + [40.0] * 4 + [280.0] * 10
        blh = [100.0] * 10 + [1200.0] * 4 + [100.0] * 10
        wind = [0.5] * 10 + [5.0] * 4 + [0.5] * 10
    return pm25, blh, wind


def test_all_high_no_window():
    pm25, blh, wind = _make_forecast("all_high")
    result = find_ventilation_window(pm25, blh, wind, current_indoor_pm25_ugm3=200.0)
    assert isinstance(result, NoSafeWindow)


def test_afternoon_dip_finds_window():
    pm25, blh, wind = _make_forecast("afternoon_dip")
    result = find_ventilation_window(pm25, blh, wind, current_indoor_pm25_ugm3=200.0)
    assert isinstance(result, VentilationWindow)
    assert result.outdoor_pm25_ugm3 < 200.0


def test_empty_forecast_no_window():
    result = find_ventilation_window([], [], [], current_indoor_pm25_ugm3=100.0)
    assert isinstance(result, NoSafeWindow)


def test_outdoor_worse_than_indoor_no_window():
    pm25 = [300.0] * 24
    blh = [1500.0] * 24
    wind = [6.0] * 24
    result = find_ventilation_window(pm25, blh, wind, current_indoor_pm25_ugm3=100.0)
    assert isinstance(result, NoSafeWindow)


def test_confidence_low_for_stale():
    pm25 = [300.0] * 10 + [30.0] * 4 + [280.0] * 10
    blh = [100.0] * 10 + [1200.0] * 4 + [100.0] * 10
    wind = [0.5] * 10 + [5.0] * 4 + [0.5] * 10
    result = find_ventilation_window(pm25, blh, wind, 200.0, data_freshness="stale")
    if isinstance(result, VentilationWindow):
        assert result.confidence == "low"


def test_mismatched_arrays_raises():
    with pytest.raises(ValueError):
        find_ventilation_window([100.0] * 5, [100.0] * 3, [1.0] * 5, 100.0)
