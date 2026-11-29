"""API router aggregator."""

from fastapi import APIRouter

from app.api import air, community, dose, iaq, methodology, plan, share, swaps, ventilation
from app.api import map as air_map
from app.api import route as route_api

router = APIRouter()
router.include_router(air.router, prefix="/air", tags=["air"])
router.include_router(dose.router, prefix="/dose", tags=["dose"])
router.include_router(ventilation.router, prefix="/ventilation", tags=["ventilation"])
router.include_router(swaps.router, prefix="/swaps", tags=["swaps"])
router.include_router(iaq.router, prefix="/iaq", tags=["iaq"])
router.include_router(community.router, prefix="/community", tags=["community"])
router.include_router(plan.router, prefix="/plan", tags=["plan"])
router.include_router(air_map.router, prefix="/map", tags=["map"])
router.include_router(route_api.router, prefix="/route", tags=["route"])
router.include_router(share.router, prefix="/share", tags=["share"])
router.include_router(methodology.router, prefix="", tags=["methodology"])
