"""Unit tests for engine/units.py"""

import pytest

from app.engine.units import (
    ach,
    coarsen_coordinate,
    h_to_min,
    km_to_m,
    m_to_km,
    mgm3_to_ugm3,
    min_to_h,
    room_volume_m3,
    ug_per_kg_bw,
    ugm3_to_mgm3,
)


def test_ugm3_to_mgm3_roundtrip():
    assert abs(mgm3_to_ugm3(ugm3_to_mgm3(100.0)) - 100.0) < 1e-9


def test_ug_per_kg_bw_basic():
    assert abs(ug_per_kg_bw(100.0, 50.0) - 2.0) < 1e-9


def test_ug_per_kg_bw_zero_weight():
    with pytest.raises(ValueError):
        ug_per_kg_bw(100.0, 0.0)


def test_room_volume():
    assert abs(room_volume_m3(4.0, 3.0, 2.7) - 32.4) < 1e-6


def test_room_volume_negative():
    with pytest.raises(ValueError):
        room_volume_m3(-1.0, 3.0, 2.7)


def test_ach_basic():
    # 180 m3/h CADR in 36 m3 room -> 5 ACH
    assert abs(ach(180.0, 36.0) - 5.0) < 1e-6


def test_ach_zero_volume():
    with pytest.raises(ValueError):
        ach(180.0, 0.0)


def test_coarsen_coordinate():
    assert coarsen_coordinate(28.6358, 2) == 28.64
    assert coarsen_coordinate(77.2273, 2) == 77.23


def test_time_conversions():
    assert abs(h_to_min(1.5) - 90.0) < 1e-9
    assert abs(min_to_h(90.0) - 1.5) < 1e-9


def test_distance_conversions():
    assert abs(km_to_m(5.0) - 5000.0) < 1e-9
    assert abs(m_to_km(5000.0) - 5.0) < 1e-9
