"""Lowest-dose route comparison engine.

Evaluates candidate travel paths between origin and destination.
Samples spatial PM2.5, applies mode-specific inhalation rates and vehicle cabin factors,
and integrates personal inhaled dose across the journey.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.config.loader import (
    get_emission_factor,
    get_inhalation_rate,
    get_route_param,
    get_transit_factor,
)


@dataclass(frozen=True)
class RouteOption:
    route_id: str
    name: str
    mode: str  # "two_wheeler" | "car_solo" | "metro" | "bicycle" | "walk"
    distance_km: float
    travel_time_min: float
    avg_pm25_ugm3: float
    dose_low_ug: float
    dose_central_ug: float
    dose_high_ug: float
    trade_off_summary: str
    co2_kg: float


@dataclass(frozen=True)
class RouteComparisonResult:
    fastest_route: RouteOption
    lowest_dose_route: RouteOption
    routes: list[RouteOption]
    dose_reduction_pct: float
    time_penalty_min: float
    recommendation: str


def compute_route_dose(
    mode: str,
    distance_km: float,
    travel_time_min: float,
    ambient_pm25_ugm3: float,
    age_band: str = "adult_18_59",
    is_arterial: bool = True,
) -> tuple[float, float, float]:
    """Calculate low, central, high dose (ug) for a specific route leg."""
    duration_h = travel_time_min / 60.0

    # Determine activity for inhalation rate
    if mode in ("bicycle", "walk"):
        activity = "heavy" if mode == "bicycle" else "moderate"
    else:
        activity = "light"

    results = {}
    for variant in ("low", "central", "high"):
        ir = get_inhalation_rate(age_band, activity, variant)
        if mode in ("two_wheeler", "car_solo", "metro", "bus"):
            in_veh_key = (
                "car_recirculation"
                if mode == "car_solo"
                else ("two_wheeler" if mode == "two_wheeler" else "metro")
            )
            in_veh = get_transit_factor(in_veh_key, variant)
            near_road = get_transit_factor("near_road_enhancement", variant) if is_arterial else 1.0
            eff_pm25 = ambient_pm25_ugm3 * near_road * in_veh
        else:
            # Pedestrian / cyclist directly outdoors
            eff_pm25 = ambient_pm25_ugm3 * (1.2 if is_arterial else 0.9)

        results[variant] = eff_pm25 * ir * duration_h

    vals = sorted([results["low"], results["central"], results["high"]])
    return (vals[0], vals[1], vals[2])


def compare_routes(
    origin_name: str,
    destination_name: str,
    baseline_pm25_ugm3: float,
    distance_km: float = 12.0,
    age_band: str = "adult_18_59",
) -> RouteComparisonResult:
    """Compare fastest route vs clean-air secondary route vs public transit option."""
    arterial_pm25 = get_route_param("arterial_pm25_multiplier").value
    clean_pm25 = get_route_param("clean_route_pm25_multiplier").value
    metro_pm25 = get_route_param("metro_pm25_multiplier").value

    two_wheeler_speed = get_route_param("two_wheeler_speed_km_per_h").value
    clean_speed = get_route_param("clean_route_speed_km_per_h").value
    metro_speed = get_route_param("metro_speed_km_per_h").value

    # 1. Fastest Route (Ring Road / Expressway, fast but high traffic fumes)
    r1_dist = distance_km
    r1_time = r1_dist / two_wheeler_speed * 60.0
    r1_pm25 = baseline_pm25_ugm3 * arterial_pm25
    r1_low, r1_central, r1_high = compute_route_dose(
        "two_wheeler", r1_dist, r1_time, r1_pm25, age_band, is_arterial=True
    )

    route_fastest = RouteOption(
        route_id="route_fastest",
        name="Route A: Major Arterial Corridor (Ring Road)",
        mode="two_wheeler",
        distance_km=r1_dist,
        travel_time_min=r1_time,
        avg_pm25_ugm3=round(r1_pm25, 1),
        dose_low_ug=round(r1_low, 1),
        dose_central_ug=round(r1_central, 1),
        dose_high_ug=round(r1_high, 1),
        trade_off_summary=(
            "Fastest nominal travel time, with an arterial-route PM2.5 exposure assumption "
            "marked as uncertain in the methodology."
        ),
        co2_kg=round(r1_dist * get_emission_factor("two_wheeler_petrol"), 2),
    )

    # 2. Clean-Air Route (Greenway / Residential arterials, less traffic, +6 mins)
    r2_dist = distance_km * 1.15
    r2_time = r2_dist / clean_speed * 60.0
    r2_pm25 = baseline_pm25_ugm3 * clean_pm25
    r2_low, r2_central, r2_high = compute_route_dose(
        "two_wheeler", r2_dist, r2_time, r2_pm25, age_band, is_arterial=False
    )

    route_clean = RouteOption(
        route_id="route_clean",
        name="Route B: Secondary Greenery Corridor",
        mode="two_wheeler",
        distance_km=round(r2_dist, 1),
        travel_time_min=r2_time,
        avg_pm25_ugm3=round(r2_pm25, 1),
        dose_low_ug=round(r2_low, 1),
        dose_central_ug=round(r2_central, 1),
        dose_high_ug=round(r2_high, 1),
        trade_off_summary=(
            f"Nominally slower but uses a configured lower-PM2.5 route estimate "
            f"({clean_pm25:.2f}x baseline)."
        ),
        co2_kg=round(r2_dist * get_emission_factor("two_wheeler_petrol"), 2),
    )

    # 3. Metro Corridor (Subway / Underground transit)
    r3_dist = distance_km * 1.1
    r3_time = r3_dist / metro_speed * 60.0
    r3_pm25 = baseline_pm25_ugm3 * metro_pm25
    r3_low, r3_central, r3_high = compute_route_dose(
        "metro", r3_dist, r3_time, r3_pm25, age_band, is_arterial=False
    )

    route_metro = RouteOption(
        route_id="route_metro",
        name="Route C: Metro Transit Line",
        mode="metro",
        distance_km=round(r3_dist, 1),
        travel_time_min=r3_time,
        avg_pm25_ugm3=round(r3_pm25, 1),
        dose_low_ug=round(r3_low, 1),
        dose_central_ug=round(r3_central, 1),
        dose_high_ug=round(r3_high, 1),
        trade_off_summary="Filtered train coaches protect your lungs from outdoor winter smog.",
        co2_kg=round(r3_dist * get_emission_factor("metro"), 2),
    )

    all_routes = [route_fastest, route_clean, route_metro]
    lowest_dose = min(all_routes, key=lambda r: r.dose_central_ug)

    dose_reduction = (
        (route_fastest.dose_central_ug - lowest_dose.dose_central_ug)
        / route_fastest.dose_central_ug
    ) * 100
    time_penalty = lowest_dose.travel_time_min - route_fastest.travel_time_min

    rec = (
        f"Switching from {route_fastest.name} to {lowest_dose.name} cuts your inhaled PM2.5 dose by "
        f"{dose_reduction:.0f}% for a {time_penalty:.0f}-minute time difference."
    )

    return RouteComparisonResult(
        fastest_route=route_fastest,
        lowest_dose_route=lowest_dose,
        routes=all_routes,
        dose_reduction_pct=round(dose_reduction, 1),
        time_penalty_min=round(time_penalty, 1),
        recommendation=rec,
    )
