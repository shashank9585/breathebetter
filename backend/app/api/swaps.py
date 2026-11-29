"""Swap evaluation endpoint."""

from fastapi import APIRouter, HTTPException

from app.api.schemas import SwapEvaluateRequest, SwapResponse
from app.engine.swaps import TRANSPORT_SWAP_MAP, evaluate_indoor_swap, evaluate_transport_swap

router = APIRouter()

INDOOR_SWAP_TYPES = {"dry_sweep_to_damp_mop", "incense_off"}


@router.post("/evaluate", response_model=SwapResponse)
async def evaluate_swap(req: SwapEvaluateRequest):
    swap_type = req.swap_type
    if swap_type in TRANSPORT_SWAP_MAP:
        result = evaluate_transport_swap(
            swap_type=swap_type,
            age_band=req.age_band,
            distance_km=req.distance_km,
            travel_time_h=req.travel_time_h,
            outdoor_pm25_ugm3=req.outdoor_pm25_ugm3,
        )
    elif swap_type in INDOOR_SWAP_TYPES:
        result = evaluate_indoor_swap(
            swap_type=swap_type,
            age_band=req.age_band,
            duration_h=req.duration_h,
            outdoor_pm25_ugm3=req.outdoor_pm25_ugm3,
            room_length_m=req.room_length_m,
            room_width_m=req.room_width_m,
            room_height_m=req.room_height_m,
        )
    else:
        raise HTTPException(422, f"Unknown swap_type: {swap_type}")

    return SwapResponse(
        swap_type=result.swap_type,
        exposure_delta_low_ug=result.exposure_delta.dose_low_ug,
        exposure_delta_central_ug=result.exposure_delta.dose_central_ug,
        exposure_delta_high_ug=result.exposure_delta.dose_high_ug,
        exposure_pct_central=result.exposure_delta.pct_central,
        co2_delta_low_kg=result.emission_delta.co2_low_kg,
        co2_delta_central_kg=result.emission_delta.co2_central_kg,
        co2_delta_high_kg=result.emission_delta.co2_high_kg,
        explanation_flags=result.explanation_flags,
        description=result.description,
    )
