"""Community multiplier engine: collective habit emission reductions.

Always returns ranges, never single precise figures.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.config.loader import get_community_param


@dataclass(frozen=True)
class CommunityImpact:
    co2_low_kg_per_day: float
    co2_central_kg_per_day: float
    co2_high_kg_per_day: float
    per_flat_low_kg: float
    per_flat_central_kg: float
    per_flat_high_kg: float
    assumptions: list[str]
    habits: list[str]
    num_flats: int


def compute_community_impact(
    habits: list[str],
    num_flats: int,
) -> CommunityImpact:
    """Compute collective CO2 reduction from neighbourhood habits (with ranges)."""
    if num_flats < 1:
        raise ValueError("num_flats must be >= 1")

    total_low = 0.0
    total_central = 0.0
    total_high = 0.0
    assumptions = [
        f"Number of flats: {num_flats}",
        f"Average vehicles per flat: {get_community_param('avg_vehicles_per_flat', 'low'):.1f}–{get_community_param('avg_vehicles_per_flat', 'high'):.1f}",
        "All CO2 figures are estimates with significant uncertainty ranges",
        "Actual impact depends on local behaviour and vehicle types",
    ]

    for habit in habits:
        if habit == "no_idling":
            # Reduction = idling_minutes * emission_rate_per_min * vehicles_per_flat * flats
            for variant in ("low", "central", "high"):
                mins = get_community_param("avg_idling_min_per_vehicle_per_day", variant)
                rate = get_community_param("idling_emission_rate_g_co2_per_min", variant)
                vehicles = get_community_param("avg_vehicles_per_flat", variant)
                kg = mins * rate * vehicles * num_flats / 1000.0
                if variant == "low":
                    total_low += min(kg, kg * 1)  # min of range
                elif variant == "central":
                    total_central += kg
                else:
                    total_high += kg
            assumptions.append(
                f"No-idling: assumes {get_community_param('avg_idling_min_per_vehicle_per_day'):.0f} min/vehicle/day avoided "
                f"at {get_community_param('idling_emission_rate_g_co2_per_min'):.0f} gCO2/min"
            )

        elif habit == "school_carpool":
            # Reduction = 1 car trip replaced per 4 families, school distance
            dist = get_community_param("school_carpool_avg_distance_km")
            from app.config.loader import get_emission_factor

            for variant in ("low", "central", "high"):
                ef_car = get_emission_factor("car_petrol_solo", variant)
                ef_cpool = get_emission_factor("car_petrol_carpool_4", variant)
                # Assume 1 car per 4 flats now shares
                carpools = num_flats / 4
                kg = (ef_car - ef_cpool) * dist * carpools * 2  # round trip
                if variant == "low":
                    total_low += kg
                elif variant == "central":
                    total_central += kg
                else:
                    total_high += kg
            assumptions.append(
                f"School carpool: 1 car per 4 flats shares, {dist:.0f} km each way (round trip)"
            )

        elif habit == "zero_waste_burning":
            # Reduction = waste_per_flat * co2_per_kg * flats
            for variant in ("low", "central", "high"):
                waste = get_community_param("avg_waste_per_flat_kg_per_day", variant)
                co2_rate = get_community_param("waste_burning_co2_per_kg", variant)
                kg = waste * co2_rate * num_flats
                if variant == "low":
                    total_low += kg
                elif variant == "central":
                    total_central += kg
                else:
                    total_high += kg
            assumptions.append(
                f"Zero waste burning: assumes {get_community_param('avg_waste_per_flat_kg_per_day'):.1f} kg waste/flat/day avoided"
            )

    # Sort so low <= central <= high
    vals = sorted([total_low, total_central, total_high])
    total_low, total_central, total_high = vals

    return CommunityImpact(
        co2_low_kg_per_day=total_low,
        co2_central_kg_per_day=total_central,
        co2_high_kg_per_day=total_high,
        per_flat_low_kg=total_low / num_flats,
        per_flat_central_kg=total_central / num_flats,
        per_flat_high_kg=total_high / num_flats,
        assumptions=assumptions,
        habits=habits,
        num_flats=num_flats,
    )
