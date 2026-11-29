"""Route comparison endpoints: evaluates fastest vs lowest-dose paths."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.core.rate_limit import limiter
from app.data.routing import get_osrm_routes
from app.engine.route_dose import RouteComparisonResult, compare_routes

router = APIRouter()


class RouteCompareRequest(BaseModel):
    model_config = {"extra": "forbid"}
    origin_name: str = Field(default="Home (Dwarka)")
    destination_name: str = Field(default="Office (Connaught Place)")
    baseline_pm25_ugm3: float = Field(..., ge=0.0, le=2000.0)
    distance_km: float = Field(..., ge=1.0, le=100.0)
    age_band: str = Field(default="adult_18_59")
    origin_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    origin_lon: float | None = Field(default=None, ge=-180.0, le=180.0)
    destination_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    destination_lon: float | None = Field(default=None, ge=-180.0, le=180.0)


@router.post("/compare")
@limiter.limit("10/minute")
async def route_compare(request: Request, req: RouteCompareRequest):
    result: RouteComparisonResult = compare_routes(
        origin_name=req.origin_name,
        destination_name=req.destination_name,
        baseline_pm25_ugm3=req.baseline_pm25_ugm3,
        distance_km=req.distance_km,
        age_band=req.age_band,
    )
    live_routes: list[dict] = []
    if all(
        value is not None
        for value in (
            req.origin_lat,
            req.origin_lon,
            req.destination_lat,
            req.destination_lon,
        )
    ):
        live_routes = await get_osrm_routes(
            origin_lat=round(float(req.origin_lat), 2),
            origin_lon=round(float(req.origin_lon), 2),
            destination_lat=round(float(req.destination_lat), 2),
            destination_lon=round(float(req.destination_lon), 2),
        )

    return {
        "fastest_route": result.fastest_route.__dict__,
        "lowest_dose_route": result.lowest_dose_route.__dict__,
        "routes": [r.__dict__ for r in result.routes],
        "dose_reduction_pct": result.dose_reduction_pct,
        "time_penalty_min": result.time_penalty_min,
        "recommendation": result.recommendation,
        "routing_source": "osrm_live" if live_routes else "configured_estimate",
        "candidate_geometries": live_routes,
        "privacy_notice": "Origin and destination are coarsened client-side and never stored or logged.",
    }
