"""Coaching plan API endpoint: executes engine computations + grounded LLM coaching."""

from pathlib import Path

from fastapi import APIRouter, Request

from app.core.rate_limit import limiter
from app.core.settings import settings
from app.data.open_meteo import get_air_quality, get_weather_forecast
from app.engine.dose import ScheduleSegment, compute_day_dose
from app.engine.swaps import evaluate_transport_swap
from app.engine.ventilation import VentilationWindow, find_ventilation_window
from app.llm.schemas import CoachPlanRequest, CoachPlanResponse
from app.llm.service import generate_coaching_plan

router = APIRouter()


@router.get("/llm-eval")
async def llm_eval_report():
    report_path = Path(__file__).resolve().parents[3] / "docs" / "EVAL_RESULTS.md"
    if not report_path.exists():
        return {"available": False, "report": ""}
    return {"available": True, "report": report_path.read_text(encoding="utf-8")}


@router.post("/coach", response_model=CoachPlanResponse)
@limiter.limit("10/minute")
async def coach_plan(request: Request, req: CoachPlanRequest):
    lat = req.location.get("lat", 28.63)
    lon = req.location.get("lon", 77.22)

    # 1. Fetch air and weather
    aq = await get_air_quality(lat, lon, demo_mode=settings.demo_mode)
    wx = await get_weather_forecast(lat, lon, demo_mode=settings.demo_mode)

    aq_data = aq.data
    wx_data = wx.data

    pm25_series = [
        float(x)
        for x in aq_data.get("hourly_air_quality", aq_data.get("hourly", {})).get("pm2_5", [])
    ]
    blh_series = [
        float(x)
        for x in wx_data.get("hourly_weather", wx_data.get("hourly", {})).get(
            "boundary_layer_height", []
        )
    ]
    wind_series = [
        float(x)
        for x in wx_data.get("hourly_weather", wx_data.get("hourly", {})).get("wind_speed_10m", [])
    ]
    current_pm25 = pm25_series[0] if pm25_series else 0.0

    # 2. Compute household dose
    profile = req.household_profile
    members = profile.get("members", [{"age_band": "adult_18_59"}])
    primary_age = members[0].get("age_band", "adult_18_59")
    commute_mode = profile.get("commute_mode", "two_wheeler")
    commute_time = float(profile.get("commute_time_h", 0.5))

    # Basic typical schedule
    transit_me_map = {
        "two_wheeler": "transit_two_wheeler",
        "car_solo": "transit_car",
        "car_carpool": "transit_car",
        "metro": "transit_metro",
        "bus": "transit_bus",
        "bicycle": "outdoor_walk",
        "walk": "outdoor_walk",
    }
    transit_me = transit_me_map.get(commute_mode, "transit_two_wheeler")
    schedule = [
        ScheduleSegment(
            microenv="home_closed",
            duration_h=max(0.0, 24.0 - commute_time * 2 - 8.0),
            outdoor_pm25_ugm3=current_pm25,
            home_state=profile.get("home_state", "leaky_closed"),
            room_length_m=float(profile.get("room_length_m", 4.0)),
            room_width_m=float(profile.get("room_width_m", 3.0)),
            room_height_m=float(profile.get("room_height_m", 2.7)),
            cadr_m3_per_h=float(profile.get("purifier_cadr_m3_per_h", 0.0))
            if profile.get("has_purifier")
            else 0.0,
        ),
        ScheduleSegment(
            microenv=transit_me,
            duration_h=commute_time * 2,
            outdoor_pm25_ugm3=current_pm25 * 1.2,
        ),
        ScheduleSegment(
            microenv="school_or_office",
            duration_h=8.0,
            outdoor_pm25_ugm3=current_pm25,
        ),
    ]
    dose_res = compute_day_dose(primary_age, schedule)

    # 3. Compute ventilation window
    vent_res = find_ventilation_window(
        pm25_forecast_ugm3=pm25_series,
        blh_forecast_m=blh_series,
        wind_forecast_ms=wind_series,
        current_indoor_pm25_ugm3=current_pm25 * 0.7,
        data_freshness=aq.freshness_label,
    )

    # 4. Routine Swapper evaluations
    swaps_eval = []
    if commute_mode in ("two_wheeler", "car_solo"):
        swap_name = "two_wheeler_to_metro" if commute_mode == "two_wheeler" else "car_to_metro"
        sw = evaluate_transport_swap(
            swap_type=swap_name,
            age_band=primary_age,
            distance_km=float(profile.get("commute_distance_km", 10.0)),
            travel_time_h=commute_time,
            outdoor_pm25_ugm3=current_pm25,
        )
        swaps_eval.append(
            {
                "swap_type": sw.swap_type,
                "exposure_delta_central_ug": sw.exposure_delta.dose_central_ug,
                "co2_delta_central_kg": sw.emission_delta.co2_central_kg,
                "description": sw.description,
            }
        )

    # Assemble comprehensive engine payload
    engine_data = {
        "current_outdoor_pm25_ugm3": round(current_pm25),
        "dose": {
            "total_low_ug": round(dose_res.total_low_ug),
            "central_ug": round(dose_res.total_central_ug),
            "total_high_ug": round(dose_res.total_high_ug),
            "microenv_share": {k: round(v, 2) for k, v in dose_res.microenv_share.items()},
        },
        "ventilation": {
            "has_window": isinstance(vent_res, VentilationWindow),
            "start_hour": vent_res.start_hour_index
            if isinstance(vent_res, VentilationWindow)
            else None,
            "end_hour": vent_res.end_hour_index
            if isinstance(vent_res, VentilationWindow)
            else None,
            "outdoor_pm25_ugm3": round(vent_res.outdoor_pm25_ugm3)
            if isinstance(vent_res, VentilationWindow)
            else None,
            "reason": vent_res.reason if not isinstance(vent_res, VentilationWindow) else None,
        },
        "swaps": swaps_eval,
    }

    return await generate_coaching_plan(
        engine_data=engine_data,
        household_profile=profile,
        user_notes=req.user_notes,
        rwa_name=req.rwa_name,
        language=req.language,
    )
