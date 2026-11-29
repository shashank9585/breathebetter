"""Emission computations: CO2 per transport swap.

Exposure and emissions are ALWAYS computed separately and returned separately.
Never combine them or imply that lower emissions means lower personal exposure.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.config.loader import get_emission_factor


@dataclass(frozen=True)
class EmissionDelta:
    co2_low_kg: float
    co2_central_kg: float
    co2_high_kg: float
    source_mode: str
    dest_mode: str
    distance_km: float
    formula: str = "delta_CO2 = (EF_dest - EF_src) * distance_km [per passenger]"
    assumptions: list[str] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "assumptions",
            self.assumptions
            or [
                "Emission factors are per passenger-km",
                "Car carpool assumes 4 passengers",
                "All EF values are marked 'assumption' in config",
            ],
        )


TRANSPORT_EF_KEY: dict[str, str] = {
    "two_wheeler": "two_wheeler_petrol",
    "car_solo": "car_petrol_solo",
    "car_carpool": "car_petrol_carpool_4",
    "metro": "metro",
    "bus": "bus_public",
    "bicycle": "bicycle",
    "walk": "walk",
}


def compute_emission_delta(
    from_mode: str,
    to_mode: str,
    distance_km: float,
) -> EmissionDelta:
    """Compute CO2 emission delta (negative = reduction) for a transport swap."""
    if distance_km < 0:
        raise ValueError("distance_km must be non-negative")
    if from_mode not in TRANSPORT_EF_KEY:
        raise ValueError(f"Unknown from_mode: {from_mode}. Valid: {list(TRANSPORT_EF_KEY)}")
    if to_mode not in TRANSPORT_EF_KEY:
        raise ValueError(f"Unknown to_mode: {to_mode}. Valid: {list(TRANSPORT_EF_KEY)}")

    deltas = {}
    for variant in ("low", "central", "high"):
        ef_from = get_emission_factor(TRANSPORT_EF_KEY[from_mode], variant)
        ef_to = get_emission_factor(TRANSPORT_EF_KEY[to_mode], variant)
        # Positive delta = MORE CO2 (bad); negative = LESS CO2 (good)
        deltas[variant] = (ef_to - ef_from) * distance_km

    vals = sorted([deltas["low"], deltas["central"], deltas["high"]])
    return EmissionDelta(
        co2_low_kg=vals[0],
        co2_central_kg=vals[1],
        co2_high_kg=vals[2],
        source_mode=from_mode,
        dest_mode=to_mode,
        distance_km=distance_km,
    )
