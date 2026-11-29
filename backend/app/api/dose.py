"""Dose computation endpoint."""

from fastapi import APIRouter

from app.api.schemas import DoseComputeRequest, DoseRangeResponse
from app.core.settings import settings
from app.data.open_meteo import get_air_quality
from app.engine.dose import ScheduleSegment, compute_day_dose

router = APIRouter()


@router.post("/compute", response_model=DoseRangeResponse)
async def dose_compute(req: DoseComputeRequest):
    aq = await get_air_quality(req.location.lat, req.location.lon, demo_mode=settings.demo_mode)
    schedule = [
        ScheduleSegment(
            microenv=s.microenv,
            duration_h=s.duration_h,
            outdoor_pm25_ugm3=s.outdoor_pm25_ugm3,
            home_state=s.home_state,
            room_length_m=s.room_length_m,
            room_width_m=s.room_width_m,
            room_height_m=s.room_height_m,
            indoor_source_ugph=s.indoor_source_ugph,
            cadr_m3_per_h=s.cadr_m3_per_h,
            near_road_enhancement=s.near_road_enhancement,
        )
        for s in req.schedule
    ]
    result = compute_day_dose(req.age_band, schedule)
    return DoseRangeResponse(
        low_ug=result.total_low_ug,
        central_ug=result.total_central_ug,
        high_ug=result.total_high_ug,
        per_kg_low=result.per_kg_low_ug_per_kg,
        per_kg_central=result.per_kg_central_ug_per_kg,
        per_kg_high=result.per_kg_high_ug_per_kg,
        microenv_share=result.microenv_share,
        dose_per_hour_ranking=[[item[0], item[1]] for item in result.dose_per_hour_ranking],
        formula=result.formula,
        source=aq.source,
        freshness=aq.freshness_label,
    )
