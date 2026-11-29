"""Property-based tests using Hypothesis."""

import hypothesis.strategies as st
from hypothesis import given, settings

from app.engine.dose import ScheduleSegment, compute_day_dose
from app.engine.emissions import compute_emission_delta
from app.engine.microenv import compute_indoor_concentration
from app.engine.units import ach, room_volume_m3

MICROENVS = ["home_closed", "home_ventilating", "outdoor_walk"]
AGE_BANDS = ["infant_0_2", "child_3_6", "adult_18_59", "senior_60_plus"]


@given(
    pm25=st.floats(min_value=0.0, max_value=500.0),
    duration=st.floats(min_value=0.01, max_value=12.0),
    age_band=st.sampled_from(AGE_BANDS),
)
@settings(max_examples=50)
def test_dose_non_negative_property(pm25, duration, age_band):
    seg = ScheduleSegment(microenv="home_closed", duration_h=duration, outdoor_pm25_ugm3=pm25)
    result = compute_day_dose(age_band, [seg])
    assert result.total_central_ug >= 0.0
    assert result.total_low_ug >= 0.0
    assert result.total_high_ug >= 0.0


@given(
    pm25=st.floats(min_value=0.0, max_value=500.0),
    duration=st.floats(min_value=0.01, max_value=12.0),
    age_band=st.sampled_from(AGE_BANDS),
)
@settings(max_examples=50)
def test_dose_sensitivity_ordered(pm25, duration, age_band):
    """low <= central <= high always."""
    seg = ScheduleSegment(microenv="home_closed", duration_h=duration, outdoor_pm25_ugm3=pm25)
    result = compute_day_dose(age_band, [seg])
    assert result.total_low_ug <= result.total_central_ug + 1e-6
    assert result.total_central_ug <= result.total_high_ug + 1e-6


@given(
    pm25=st.floats(min_value=0.0, max_value=500.0),
    cadr1=st.floats(min_value=0.0, max_value=400.0),
    cadr2=st.floats(min_value=0.0, max_value=400.0),
    volume=st.floats(min_value=5.0, max_value=200.0),
)
@settings(max_examples=50)
def test_higher_cadr_never_raises_indoor(pm25, cadr1, cadr2, volume):
    """A higher CADR never raises indoor concentration."""
    higher_cadr = max(cadr1, cadr2)
    lower_cadr = min(cadr1, cadr2)
    r_high = compute_indoor_concentration(pm25, "leaky_closed", volume, 0.0, higher_cadr)
    r_low = compute_indoor_concentration(pm25, "leaky_closed", volume, 0.0, lower_cadr)
    assert r_high.central_ugm3 <= r_low.central_ugm3 + 1e-6


@given(
    length=st.floats(min_value=1.0, max_value=20.0),
    width=st.floats(min_value=1.0, max_value=20.0),
    height=st.floats(min_value=2.0, max_value=5.0),
    cadr=st.floats(min_value=0.0, max_value=1000.0),
)
@settings(max_examples=50)
def test_ach_non_negative(length, width, height, cadr):
    V = room_volume_m3(length, width, height)
    result = ach(cadr, V)
    assert result >= 0.0


@given(
    dist=st.floats(min_value=0.0, max_value=100.0),
)
@settings(max_examples=30)
def test_emission_delta_ordered(dist):
    result = compute_emission_delta("two_wheeler", "metro", dist)
    assert result.co2_low_kg <= result.co2_central_kg + 1e-9
    assert result.co2_central_kg <= result.co2_high_kg + 1e-9
