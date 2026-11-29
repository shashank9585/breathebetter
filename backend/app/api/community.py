"""Community impact endpoint."""

from fastapi import APIRouter, Request

from app.api.schemas import CommunityImpactRequest, CommunityImpactResponse
from app.core.rate_limit import limiter
from app.engine.community import compute_community_impact

router = APIRouter()


@router.post("/impact", response_model=CommunityImpactResponse)
@limiter.limit("60/minute")
async def community_impact(request: Request, req: CommunityImpactRequest):
    result = compute_community_impact(habits=req.habits, num_flats=req.num_flats)
    return CommunityImpactResponse(
        co2_reduction_low_kg_per_day=result.co2_low_kg_per_day,
        co2_reduction_central_kg_per_day=result.co2_central_kg_per_day,
        co2_reduction_high_kg_per_day=result.co2_high_kg_per_day,
        per_flat_low_kg=result.per_flat_low_kg,
        per_flat_central_kg=result.per_flat_central_kg,
        per_flat_high_kg=result.per_flat_high_kg,
        assumptions=result.assumptions,
        habits=result.habits,
        num_flats=result.num_flats,
    )
