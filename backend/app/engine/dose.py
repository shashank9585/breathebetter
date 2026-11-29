"""Daily personal inhaled dose engine.

Dose_ug = SUM_e_i ( C_e_i [ug/m3] * IR_(age,activity) [m3/h] * t_i [h] )

All inputs/outputs have units in their names. Pure, typed, side-effect free.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.config.loader import get_body_weight, get_inhalation_rate, get_transit_factor
from app.engine.microenv import compute_indoor_concentration
from app.engine.units import room_volume_m3

AgeBand = Literal[
    "infant_0_2", "child_3_6", "child_7_12", "teen_13_17", "adult_18_59", "senior_60_plus"
]
Activity = Literal["resting", "light", "moderate", "heavy"]
Microenv = Literal[
    "home_closed",
    "home_ventilating",
    "home_with_purifier",
    "outdoor_walk",
    "outdoor_exercise",
    "transit_two_wheeler",
    "transit_car",
    "transit_metro",
    "transit_bus",
    "school_or_office",
]
TransitMode = Literal["two_wheeler", "car_recirculation", "car_fresh_air", "metro", "bus"]

MICROENV_ACTIVITY: dict[str, Activity] = {
    "home_closed": "resting",
    "home_ventilating": "resting",
    "home_with_purifier": "resting",
    "outdoor_walk": "moderate",
    "outdoor_exercise": "heavy",
    "transit_two_wheeler": "light",
    "transit_car": "light",
    "transit_metro": "light",
    "transit_bus": "light",
    "school_or_office": "light",
}

MICROENV_TRANSIT_MODE: dict[str, TransitMode | None] = {
    "home_closed": None,
    "home_ventilating": None,
    "home_with_purifier": None,
    "outdoor_walk": None,
    "outdoor_exercise": None,
    "transit_two_wheeler": "two_wheeler",
    "transit_car": "car_recirculation",
    "transit_metro": "metro",
    "transit_bus": "bus",
    "school_or_office": None,
}


@dataclass(frozen=True)
class DoseSegment:
    microenv: str
    duration_h: float
    concentration_low_ugm3: float
    concentration_central_ugm3: float
    concentration_high_ugm3: float
    inhalation_rate_m3_per_h: float
    dose_low_ug: float
    dose_central_ug: float
    dose_high_ug: float


@dataclass
class ScheduleSegment:
    """Input: one time segment in the user's day."""

    microenv: Microenv
    duration_h: float
    outdoor_pm25_ugm3: float
    # For home segments: room config
    home_state: str = "leaky_closed"  # "leaky_closed" | "sealed" | "windows_open"
    room_length_m: float = 4.0
    room_width_m: float = 3.0
    room_height_m: float = 2.7
    indoor_source_ugph: float = 0.0
    cadr_m3_per_h: float = 0.0  # 0 = no purifier
    # For transit: near-road enhancement applied separately
    near_road_enhancement: bool = True


@dataclass
class DayDoseResult:
    total_low_ug: float
    total_central_ug: float
    total_high_ug: float
    segments: list[DoseSegment]
    microenv_share: dict[str, float]  # fraction of central dose by microenv
    dose_per_hour_ranking: list[tuple[str, float]]  # (microenv, ug/h central) desc
    per_kg_low_ug_per_kg: float
    per_kg_central_ug_per_kg: float
    per_kg_high_ug_per_kg: float
    formula: str = "Dose_ug = SUM_e_i(C_e_i [ug/m3] * IR_(age,activity) [m3/h] * t_i [h])"


def _concentration_for_segment(
    seg: ScheduleSegment,
    variant: str,
) -> float:
    """Return PM2.5 concentration (ug/m3) experienced in the microenv."""
    me = seg.microenv
    C_out = seg.outdoor_pm25_ugm3

    if me in ("home_closed", "home_ventilating", "home_with_purifier", "school_or_office"):
        home_state_map = {
            "home_closed": "leaky_closed",
            "home_ventilating": "windows_open",
            "home_with_purifier": "leaky_closed",
            "school_or_office": "leaky_closed",
        }
        cadr = seg.cadr_m3_per_h if me == "home_with_purifier" else 0.0
        V = room_volume_m3(seg.room_length_m, seg.room_width_m, seg.room_height_m)
        result = compute_indoor_concentration(
            outdoor_pm25_ugm3=C_out,
            home_state=home_state_map[me],
            room_volume_m3=V,
            indoor_source_ugph=seg.indoor_source_ugph,
            cadr_m3_per_h=cadr,
        )
        return float(getattr(result, f"{variant}_ugm3"))

    elif me in ("outdoor_walk", "outdoor_exercise"):
        return C_out  # direct outdoor exposure, no factor

    else:
        # Transit: outdoor * near-road enhancement * in-vehicle factor
        transit_mode = MICROENV_TRANSIT_MODE[me]
        if transit_mode is None:
            return C_out
        near_road = (
            get_transit_factor("near_road_enhancement", variant)
            if seg.near_road_enhancement
            else 1.0
        )
        in_veh = get_transit_factor(transit_mode, variant)
        return C_out * near_road * in_veh


def compute_day_dose(
    age_band: AgeBand,
    schedule: list[ScheduleSegment],
) -> DayDoseResult:
    """Compute total daily inhaled dose across all microenvironments."""
    if not schedule:
        raise ValueError("schedule must not be empty")

    body_weight_kg = get_body_weight(age_band)
    computed_segments: list[DoseSegment] = []

    for seg in schedule:
        if seg.duration_h < 0:
            raise ValueError(f"duration_h must be non-negative, got {seg.duration_h}")
        if seg.outdoor_pm25_ugm3 < 0:
            raise ValueError("outdoor_pm25_ugm3 must be non-negative")

        activity = MICROENV_ACTIVITY[seg.microenv]

        concentrations = {}
        doses = {}
        for variant in ("low", "central", "high"):
            C = _concentration_for_segment(seg, variant)
            IR = get_inhalation_rate(age_band, activity, variant)
            dose_ug = C * IR * seg.duration_h
            concentrations[variant] = C
            doses[variant] = dose_ug

        # Ensure low <= central <= high
        c_vals = sorted([concentrations["low"], concentrations["central"], concentrations["high"]])
        d_vals = sorted([doses["low"], doses["central"], doses["high"]])

        computed_segments.append(
            DoseSegment(
                microenv=seg.microenv,
                duration_h=seg.duration_h,
                concentration_low_ugm3=c_vals[0],
                concentration_central_ugm3=c_vals[1],
                concentration_high_ugm3=c_vals[2],
                inhalation_rate_m3_per_h=get_inhalation_rate(age_band, activity),
                dose_low_ug=d_vals[0],
                dose_central_ug=d_vals[1],
                dose_high_ug=d_vals[2],
            )
        )

    total_low = sum(s.dose_low_ug for s in computed_segments)
    total_central = sum(s.dose_central_ug for s in computed_segments)
    total_high = sum(s.dose_high_ug for s in computed_segments)

    # Share by microenv
    microenv_central: dict[str, float] = {}
    for s in computed_segments:
        microenv_central[s.microenv] = microenv_central.get(s.microenv, 0.0) + s.dose_central_ug

    total_c = total_central if total_central > 0 else 1.0
    microenv_share = {k: v / total_c for k, v in microenv_central.items()}

    # Dose per hour ranking
    dose_per_hour: dict[str, float] = {}
    duration_by_me: dict[str, float] = {}
    for s in computed_segments:
        dose_per_hour[s.microenv] = dose_per_hour.get(s.microenv, 0.0) + s.dose_central_ug
        duration_by_me[s.microenv] = duration_by_me.get(s.microenv, 0.0) + s.duration_h

    ranking = sorted(
        [(me, dose_per_hour[me] / max(duration_by_me[me], 1e-9)) for me in dose_per_hour],
        key=lambda x: x[1],
        reverse=True,
    )

    return DayDoseResult(
        total_low_ug=total_low,
        total_central_ug=total_central,
        total_high_ug=total_high,
        segments=computed_segments,
        microenv_share=microenv_share,
        dose_per_hour_ranking=ranking,
        per_kg_low_ug_per_kg=total_low / body_weight_kg,
        per_kg_central_ug_per_kg=total_central / body_weight_kg,
        per_kg_high_ug_per_kg=total_high / body_weight_kg,
    )
