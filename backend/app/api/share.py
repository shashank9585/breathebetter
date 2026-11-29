"""Share card endpoints: server-side rendering of sanitized community cards."""

from fastapi import APIRouter, Query, Response

from app.share.card_generator import generate_rwa_share_card_svg

router = APIRouter()


@router.get("/card.svg")
async def get_share_card_svg(
    community_name: str = Query(..., max_length=45),
    num_flats: int = Query(..., ge=1, le=1000),
    co2_saved_kg: float = Query(..., ge=0.0),
):
    habits = ["no_idling", "school_carpool", "zero_waste_burning"]
    svg_content = generate_rwa_share_card_svg(
        community_name=community_name,
        habits=habits,
        num_flats=num_flats,
        co2_saved_kg=co2_saved_kg,
    )
    return Response(content=svg_content, media_type="image/svg+xml")
