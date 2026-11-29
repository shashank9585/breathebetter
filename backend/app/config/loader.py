"""Config loader: validates parameters.yaml with Pydantic, exposes typed helpers."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import BaseModel, field_validator, model_validator

_CONFIG_PATH = Path(__file__).parent / "parameters.yaml"


class ParameterEntry(BaseModel):
    value: float
    range_low: float
    range_high: float
    unit: str
    source: str
    status: str  # "verified" | "assumption"

    @field_validator("value", "range_low", "range_high")
    @classmethod
    def finite_number(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("parameter value must be finite")
        return v

    @model_validator(mode="after")
    def range_valid(self) -> ParameterEntry:
        if self.range_low > self.value or self.value > self.range_high:
            raise ValueError(
                f"value {self.value} must be within [{self.range_low}, {self.range_high}]"
            )
        return self

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        if v not in ("verified", "assumption"):
            raise ValueError("status must be 'verified' or 'assumption'")
        return v


def _load_raw() -> dict[str, Any]:
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        loaded = yaml.safe_load(f)
    if not isinstance(loaded, dict):
        raise ValueError("parameters.yaml must contain a mapping")
    return cast(dict[str, Any], loaded)


_RAW: dict[str, Any] = _load_raw()


def get_inhalation_rate(age_band: str, activity: str, variant: str = "central") -> float:
    """Return inhalation rate in m3/h for given age band and activity."""
    entry_dict = _RAW["inhalation_rates"][age_band][activity]
    entry = ParameterEntry(**entry_dict)
    if variant == "low":
        return entry.range_low
    elif variant == "high":
        return entry.range_high
    return entry.value


def get_body_weight(age_band: str) -> float:
    return float(_RAW["reference_body_weights"][age_band]["value"])


def get_indoor_param(key: str, sub: str, variant: str = "central") -> float:
    entry_dict = _RAW["indoor_model"][key][sub]
    entry = ParameterEntry(**entry_dict)
    if variant == "low":
        return entry.range_low
    elif variant == "high":
        return entry.range_high
    return entry.value


def get_transit_factor(mode: str, variant: str = "central") -> float:
    entry_dict = _RAW["transit_factors"][mode]
    entry = ParameterEntry(**entry_dict)
    if variant == "low":
        return entry.range_low
    elif variant == "high":
        return entry.range_high
    return entry.value


def get_emission_factor(mode: str, variant: str = "central") -> float:
    entry_dict = _RAW["emission_factors"][mode]
    entry = ParameterEntry(**entry_dict)
    if variant == "low":
        return entry.range_low
    elif variant == "high":
        return entry.range_high
    return entry.value


def get_ventilation_param(key: str) -> ParameterEntry:
    return ParameterEntry(**_RAW["ventilation_window"][key])


def get_cpcb_breakpoints() -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], _RAW["cpcb_aqi_breakpoints"])


def get_community_param(key: str, variant: str = "central") -> float:
    entry_dict = _RAW["community"][key]
    entry = ParameterEntry(**entry_dict)
    if variant == "low":
        return entry.range_low
    elif variant == "high":
        return entry.range_high
    return entry.value


def get_corsi_rosenthal_cadr(variant: str = "central") -> float:
    entry_dict = _RAW["corsi_rosenthal"]["cadr_m3_per_h"]
    entry = ParameterEntry(**entry_dict)
    if variant == "low":
        return entry.range_low
    elif variant == "high":
        return entry.range_high
    return entry.value


def get_route_param(key: str) -> ParameterEntry:
    return ParameterEntry(**_RAW["route_planning"][key])


def get_all_parameters() -> dict[str, Any]:
    """Return the full raw config (for the /methodology endpoint)."""
    return _RAW


def aqi_to_pm25(aqi: float) -> float:
    """Convert CPCB AQI to PM2.5 ug/m3 using breakpoint linear interpolation."""
    for bp in get_cpcb_breakpoints():
        if bp["aqi_low"] <= aqi <= bp["aqi_high"]:
            aqi_low = float(bp["aqi_low"])
            aqi_high = float(bp["aqi_high"])
            ratio = (aqi - aqi_low) / (aqi_high - aqi_low)
            return float(bp["pm25_low"]) + ratio * (float(bp["pm25_high"]) - float(bp["pm25_low"]))
    raise ValueError(f"AQI {aqi} out of range [0, 500]")
