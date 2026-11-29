"""IAQ ladder endpoint."""

from fastapi import APIRouter

from app.api.schemas import IAQPlanRequest, IAQTierResponse
from app.engine.iaq import compute_iaq_ladder

router = APIRouter()


@router.post("/plan", response_model=list[IAQTierResponse])
async def iaq_plan(req: IAQPlanRequest):
    tiers = compute_iaq_ladder(
        outdoor_pm25_ugm3=req.outdoor_pm25_ugm3,
        room_length_m=req.room_length_m,
        room_width_m=req.room_width_m,
        room_height_m=req.room_height_m,
        existing_purifier_cadr_m3_per_h=req.existing_purifier_cadr_m3_per_h,
        indoor_source_ugph=req.indoor_source_ugph,
        home_state=req.home_state,
    )
    return [
        IAQTierResponse(
            tier=t.tier,
            label=t.label,
            cost_inr_approx=t.cost_inr_approx,
            description=t.description,
            actions=t.actions,
            cadr_m3_per_h=t.cadr_m3_per_h,
            ach_computed=t.ach_computed,
            indoor_pm25_low_ugm3=t.indoor_pm25_low_ugm3,
            indoor_pm25_central_ugm3=t.indoor_pm25_central_ugm3,
            indoor_pm25_high_ugm3=t.indoor_pm25_high_ugm3,
            formula_note=t.formula_note,
        )
        for t in tiers
    ]
