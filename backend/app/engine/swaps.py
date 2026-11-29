"""Routine Swapper engine: computes exposure_delta and emissions_delta SEPARATELY.

Principle: Never conflate lower emissions with lower personal exposure.
A cyclist may emit less but breathe more (outdoor, elevated inhalation rate).
The UI must display both meters and explain divergences.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, cast

from app.engine.dose import AgeBand, ScheduleSegment, compute_day_dose
from app.engine.emissions import EmissionDelta, compute_emission_delta

SwapType = Literal[
    "two_wheeler_to_metro",
    "car_to_metro",
    "car_to_carpool",
    "outdoor_exercise_to_indoor",
    "dry_sweep_to_damp_mop",
    "incense_off",
    "no_idling",
]

TRANSPORT_SWAP_MAP: dict[str, tuple[str, str, str, str]] = {
    # (from_transit_microenv, to_transit_microenv, from_emission_mode, to_emission_mode)
    "two_wheeler_to_metro": ("transit_two_wheeler", "transit_metro", "two_wheeler", "metro"),
    "car_to_metro": ("transit_car", "transit_metro", "car_solo", "metro"),
    "car_to_carpool": ("transit_car", "transit_car", "car_solo", "car_carpool"),
}


@dataclass(frozen=True)
class ExposureDelta:
    dose_low_ug: float
    dose_central_ug: float
    dose_high_ug: float
    # Percentage relative to baseline
    pct_low: float
    pct_central: float
    pct_high: float


@dataclass(frozen=True)
class SwapResult:
    swap_type: str
    exposure_delta: ExposureDelta  # negative = exposure reduced
    emission_delta: EmissionDelta  # negative CO2 = CO2 reduced
    explanation_flags: list[str]  # e.g. ["emissions_down_exposure_up"]
    description: str


def _make_explanation_flags(exp_delta: ExposureDelta, em_delta: EmissionDelta) -> list[str]:
    flags = []
    # Exposure direction
    if exp_delta.dose_central_ug < -1e-9:
        flags.append("exposure_reduced")
    elif exp_delta.dose_central_ug > 1e-9:
        flags.append("exposure_increased")
    else:
        flags.append("exposure_neutral")

    # Emissions direction
    if em_delta.co2_central_kg < -1e-9:
        flags.append("emissions_reduced")
    elif em_delta.co2_central_kg > 1e-9:
        flags.append("emissions_increased")
    else:
        flags.append("emissions_neutral")

    # Divergence: emissions down but exposure up (or vice versa)
    if "emissions_reduced" in flags and "exposure_increased" in flags:
        flags.append("emissions_down_exposure_up")
    if "emissions_increased" in flags and "exposure_reduced" in flags:
        flags.append("emissions_up_exposure_down")

    return flags


def evaluate_transport_swap(
    swap_type: str,
    age_band: str,
    distance_km: float,
    travel_time_h: float,
    outdoor_pm25_ugm3: float,
    near_road_enhancement: bool = True,
) -> SwapResult:
    """Evaluate a transport mode swap: returns separate exposure and emission deltas."""
    if swap_type not in TRANSPORT_SWAP_MAP:
        raise ValueError(f"swap_type must be one of {list(TRANSPORT_SWAP_MAP)}")

    from_me, to_me, from_em_mode, to_em_mode = TRANSPORT_SWAP_MAP[swap_type]

    # Build before/after schedules (single segment each)
    before_microenv = cast(
        Literal[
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
        ],
        from_me,
    )
    after_microenv = cast(
        Literal[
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
        ],
        to_me,
    )
    before_seg = ScheduleSegment(
        microenv=before_microenv,
        duration_h=travel_time_h,
        outdoor_pm25_ugm3=outdoor_pm25_ugm3,
        near_road_enhancement=near_road_enhancement,
    )
    after_seg = ScheduleSegment(
        microenv=after_microenv,
        duration_h=travel_time_h,
        outdoor_pm25_ugm3=outdoor_pm25_ugm3,
        near_road_enhancement=near_road_enhancement,
    )

    typed_age_band = cast(AgeBand, age_band)
    before_dose = compute_day_dose(typed_age_band, [before_seg])
    after_dose = compute_day_dose(typed_age_band, [after_seg])

    # Exposure delta (positive = worse, negative = better)
    d_low = after_dose.total_low_ug - before_dose.total_high_ug  # most conservative
    d_central = after_dose.total_central_ug - before_dose.total_central_ug
    d_high = after_dose.total_high_ug - before_dose.total_low_ug  # least conservative

    base = before_dose.total_central_ug if before_dose.total_central_ug > 0 else 1.0
    exp_delta = ExposureDelta(
        dose_low_ug=d_low,
        dose_central_ug=d_central,
        dose_high_ug=d_high,
        pct_low=d_low / base * 100,
        pct_central=d_central / base * 100,
        pct_high=d_high / base * 100,
    )

    em_delta = compute_emission_delta(from_em_mode, to_em_mode, distance_km)
    flags = _make_explanation_flags(exp_delta, em_delta)

    desc = f"Swap from {from_me} to {to_me} for {distance_km:.1f} km."
    if "emissions_down_exposure_up" in flags:
        desc += (
            " NOTE: Emissions are reduced but personal exposure may increase. "
            "Metro has lower in-cabin PM2.5 than two-wheelers in some scenarios, "
            "but check the separate meters above."
        )

    return SwapResult(
        swap_type=swap_type,
        exposure_delta=exp_delta,
        emission_delta=em_delta,
        explanation_flags=flags,
        description=desc,
    )


def evaluate_indoor_swap(
    swap_type: Literal["dry_sweep_to_damp_mop", "incense_off"],
    age_band: str,
    duration_h: float,
    outdoor_pm25_ugm3: float,
    room_length_m: float = 4.0,
    room_width_m: float = 3.0,
    room_height_m: float = 2.7,
) -> SwapResult:
    """Evaluate a household habit swap affecting indoor air quality."""

    if swap_type == "dry_sweep_to_damp_mop":
        source_before = 300.0  # estimate: dry sweeping resuspends dust
        source_after = 50.0  # damp mopping suppresses resuspension
        desc = "Damp mopping instead of dry sweeping reduces PM2.5 resuspension."
    elif swap_type == "incense_off":
        from app.config.loader import _RAW

        source_before = _RAW["indoor_model"]["indoor_sources"]["incense_agarbatti"]["value"]
        source_after = 0.0
        desc = "Turning off incense/agarbatti on severe days eliminates that indoor source."
    else:
        raise ValueError(f"Unknown indoor swap_type: {swap_type}")

    before_seg = ScheduleSegment(
        microenv="home_closed",
        duration_h=duration_h,
        outdoor_pm25_ugm3=outdoor_pm25_ugm3,
        indoor_source_ugph=source_before,
        room_length_m=room_length_m,
        room_width_m=room_width_m,
        room_height_m=room_height_m,
    )
    after_seg = ScheduleSegment(
        microenv="home_closed",
        duration_h=duration_h,
        outdoor_pm25_ugm3=outdoor_pm25_ugm3,
        indoor_source_ugph=source_after,
        room_length_m=room_length_m,
        room_width_m=room_width_m,
        room_height_m=room_height_m,
    )

    typed_age_band = cast(AgeBand, age_band)
    before_dose = compute_day_dose(typed_age_band, [before_seg])
    after_dose = compute_day_dose(typed_age_band, [after_seg])

    d_central = after_dose.total_central_ug - before_dose.total_central_ug
    d_low = after_dose.total_low_ug - before_dose.total_high_ug
    d_high = after_dose.total_high_ug - before_dose.total_low_ug
    base = before_dose.total_central_ug if before_dose.total_central_ug > 0 else 1.0

    exp_delta = ExposureDelta(
        dose_low_ug=d_low,
        dose_central_ug=d_central,
        dose_high_ug=d_high,
        pct_low=d_low / base * 100,
        pct_central=d_central / base * 100,
        pct_high=d_high / base * 100,
    )
    # Indoor habit swaps have zero transport CO2 delta
    from app.engine.emissions import EmissionDelta

    em_delta = EmissionDelta(
        co2_low_kg=0.0,
        co2_central_kg=0.0,
        co2_high_kg=0.0,
        source_mode=swap_type,
        dest_mode=swap_type,
        distance_km=0.0,
    )
    flags = _make_explanation_flags(exp_delta, em_delta)
    return SwapResult(
        swap_type=swap_type,
        exposure_delta=exp_delta,
        emission_delta=em_delta,
        explanation_flags=flags,
        description=desc,
    )
