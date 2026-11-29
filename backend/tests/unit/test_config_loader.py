"""Unit tests for config/loader.py"""

import pytest

from app.config.loader import (
    aqi_to_pm25,
    get_all_parameters,
    get_body_weight,
    get_emission_factor,
    get_inhalation_rate,
)


def test_adult_resting_inhalation():
    rate = get_inhalation_rate("adult_18_59", "resting")
    assert 0.3 <= rate <= 0.7


def test_child_lower_than_adult():
    child = get_inhalation_rate("child_3_6", "resting")
    adult = get_inhalation_rate("adult_18_59", "resting")
    assert child < adult


def test_heavy_gt_resting():
    resting = get_inhalation_rate("adult_18_59", "resting")
    heavy = get_inhalation_rate("adult_18_59", "heavy")
    assert heavy > resting


def test_body_weight_positive():
    for age_band in ["infant_0_2", "child_3_6", "adult_18_59", "senior_60_plus"]:
        assert get_body_weight(age_band) > 0.0


def test_emission_factor_metro_lt_car():
    metro = get_emission_factor("metro")
    car = get_emission_factor("car_petrol_solo")
    assert metro < car


def test_aqi_to_pm25_boundaries():
    assert aqi_to_pm25(0) == pytest.approx(0.0, abs=1.0)
    assert aqi_to_pm25(50) == pytest.approx(30.0, abs=1.0)
    assert aqi_to_pm25(100) == pytest.approx(60.0, abs=1.0)


def test_aqi_out_of_range():
    with pytest.raises(ValueError):
        aqi_to_pm25(600)


def test_all_parameters_loads():
    params = get_all_parameters()
    assert "inhalation_rates" in params
    assert "emission_factors" in params
