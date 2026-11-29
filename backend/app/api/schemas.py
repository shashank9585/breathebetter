"""Request/response Pydantic schemas for all API endpoints.

All fields: extra='forbid', bounded numerics, enums for categoricals.
Location always coarsened server-side.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class StrictModel(BaseModel):
    model_config = {"extra": "forbid"}


# ── Location ───────────────────────────────────────────────────────────────────


class CoarseLocation(StrictModel):
    lat: float = Field(..., ge=-90.0, le=90.0, description="Latitude (will be coarsened)")
    lon: float = Field(..., ge=-180.0, le=180.0, description="Longitude (will be coarsened)")

    @model_validator(mode="after")
    def coarsen(self) -> CoarseLocation:
        self.lat = round(self.lat, 2)
        self.lon = round(self.lon, 2)
        return self


# ── Household profile ──────────────────────────────────────────────────────────

AgeBand = Literal[
    "infant_0_2", "child_3_6", "child_7_12", "teen_13_17", "adult_18_59", "senior_60_plus"
]
CommuteMode = Literal["two_wheeler", "car_solo", "car_carpool", "metro", "bus", "bicycle", "walk"]
BudgetTier = Literal["tier0", "tier1", "tier1_5", "tier2", "tier3"]
HomeState = Literal["leaky_closed", "sealed", "windows_open"]
Language = Literal["en", "hi", "hinglish"]


class HouseholdMember(StrictModel):
    age_band: AgeBand
    health_flags: list[Literal["asthma", "copd", "heart_disease", "none"]] = Field(
        default_factory=lambda: ["none"]
    )


class HouseholdProfile(StrictModel):
    members: list[HouseholdMember] = Field(..., min_length=1, max_length=10)
    commute_mode: CommuteMode = "two_wheeler"
    commute_distance_km: float = Field(default=10.0, ge=0.0, le=200.0)
    commute_time_h: float = Field(default=0.5, ge=0.0, le=4.0)
    budget_tier: BudgetTier = "tier1"
    room_length_m: float = Field(default=4.0, ge=1.0, le=20.0)
    room_width_m: float = Field(default=3.0, ge=1.0, le=20.0)
    room_height_m: float = Field(default=2.7, ge=2.0, le=5.0)
    has_purifier: bool = False
    purifier_cadr_m3_per_h: float = Field(default=0.0, ge=0.0, le=1000.0)
    indoor_sources: list[Literal["incense", "cooking", "none"]] = Field(
        default_factory=lambda: ["none"]
    )
    home_state: HomeState = "leaky_closed"
    language: Language = "en"


# ── Schedule segment ───────────────────────────────────────────────────────────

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


class ScheduleSegmentRequest(StrictModel):
    microenv: Microenv
    duration_h: float = Field(..., ge=0.0, le=24.0)
    outdoor_pm25_ugm3: float = Field(..., ge=0.0, le=2000.0)
    indoor_source_ugph: float = Field(default=0.0, ge=0.0, le=10000.0)
    cadr_m3_per_h: float = Field(default=0.0, ge=0.0, le=1000.0)
    home_state: HomeState = "leaky_closed"
    room_length_m: float = Field(default=4.0, ge=1.0, le=20.0)
    room_width_m: float = Field(default=3.0, ge=1.0, le=20.0)
    room_height_m: float = Field(default=2.7, ge=2.0, le=5.0)
    near_road_enhancement: bool = True


# ── Dose ───────────────────────────────────────────────────────────────────────


class DoseComputeRequest(StrictModel):
    location: CoarseLocation
    age_band: AgeBand
    schedule: list[ScheduleSegmentRequest] = Field(..., min_length=1, max_length=50)


class DoseRangeResponse(StrictModel):
    low_ug: float
    central_ug: float
    high_ug: float
    per_kg_low: float
    per_kg_central: float
    per_kg_high: float
    microenv_share: dict[str, float]
    dose_per_hour_ranking: list[list[Any]]
    formula: str
    source: str
    freshness: str


# ── Ventilation ────────────────────────────────────────────────────────────────


class VentilationRequest(StrictModel):
    location: CoarseLocation
    current_indoor_pm25_ugm3: float = Field(..., ge=0.0, le=2000.0)


class VentilationResponse(StrictModel):
    has_window: bool
    start_hour_index: int | None = None
    end_hour_index: int | None = None
    outdoor_pm25_ugm3: float | None = None
    confidence: str | None = None
    reason: str | None = None
    caveat: str
    formula: str | None = None
    freshness: str


# ── Swaps ──────────────────────────────────────────────────────────────────────

SwapType = Literal[
    "two_wheeler_to_metro",
    "car_to_metro",
    "car_to_carpool",
    "outdoor_exercise_to_indoor",
    "dry_sweep_to_damp_mop",
    "incense_off",
]


class SwapEvaluateRequest(StrictModel):
    swap_type: SwapType
    age_band: AgeBand
    distance_km: float = Field(default=10.0, ge=0.0, le=200.0)
    travel_time_h: float = Field(default=0.5, ge=0.0, le=4.0)
    outdoor_pm25_ugm3: float = Field(..., ge=0.0, le=2000.0)
    duration_h: float = Field(default=1.0, ge=0.0, le=24.0)
    room_length_m: float = Field(default=4.0, ge=1.0, le=20.0)
    room_width_m: float = Field(default=3.0, ge=1.0, le=20.0)
    room_height_m: float = Field(default=2.7, ge=2.0, le=5.0)


class SwapResponse(StrictModel):
    swap_type: str
    exposure_delta_low_ug: float
    exposure_delta_central_ug: float
    exposure_delta_high_ug: float
    exposure_pct_central: float
    co2_delta_low_kg: float
    co2_delta_central_kg: float
    co2_delta_high_kg: float
    explanation_flags: list[str]
    description: str


# ── IAQ ────────────────────────────────────────────────────────────────────────


class IAQPlanRequest(StrictModel):
    outdoor_pm25_ugm3: float = Field(..., ge=0.0, le=2000.0)
    room_length_m: float = Field(default=4.0, ge=1.0, le=20.0)
    room_width_m: float = Field(default=3.0, ge=1.0, le=20.0)
    room_height_m: float = Field(default=2.7, ge=2.0, le=5.0)
    existing_purifier_cadr_m3_per_h: float = Field(default=0.0, ge=0.0, le=1000.0)
    indoor_source_ugph: float = Field(default=0.0, ge=0.0, le=10000.0)
    home_state: HomeState = "leaky_closed"


class IAQTierResponse(StrictModel):
    tier: str
    label: str
    cost_inr_approx: str
    description: str
    actions: list[str]
    cadr_m3_per_h: float
    ach_computed: float
    indoor_pm25_low_ugm3: float
    indoor_pm25_central_ugm3: float
    indoor_pm25_high_ugm3: float
    formula_note: str


# ── Community ──────────────────────────────────────────────────────────────────

CommunityHabit = Literal["no_idling", "school_carpool", "zero_waste_burning"]


class CommunityImpactRequest(StrictModel):
    habits: list[CommunityHabit] = Field(..., min_length=1, max_length=3)
    num_flats: int = Field(default=50, ge=10, le=500)


class CommunityImpactResponse(StrictModel):
    co2_reduction_low_kg_per_day: float
    co2_reduction_central_kg_per_day: float
    co2_reduction_high_kg_per_day: float
    per_flat_low_kg: float
    per_flat_central_kg: float
    per_flat_high_kg: float
    assumptions: list[str]
    habits: list[str]
    num_flats: int


# ── Air current ────────────────────────────────────────────────────────────────


class AirCurrentRequest(StrictModel):
    location: CoarseLocation


class AirCurrentResponse(StrictModel):
    pm25_ugm3: float
    source: str
    freshness: str
    is_stale: bool


# ── Air forecast ───────────────────────────────────────────────────────────────


class AirForecastRequest(StrictModel):
    location: CoarseLocation


class AirForecastResponse(StrictModel):
    time: list[str]
    pm25_forecast: list[float]
    blh_forecast: list[float]
    wind_forecast: list[float]
    source: str
    freshness: str
