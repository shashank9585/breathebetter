"""Methodology endpoint: returns all parameters with sources and status."""

from fastapi import APIRouter

from app.config.loader import get_all_parameters

router = APIRouter()


@router.get("/methodology")
async def methodology():
    return {
        "parameters": get_all_parameters(),
        "note": "All parameters marked verified or assumption. See docs/METHODOLOGY.md for formulas.",
    }
