"""Pydantic schemas for the LLM coaching response."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ScheduleBlock(BaseModel):
    model_config = {"extra": "forbid"}
    time_block: str = Field(..., description="e.g. '06:00 - 09:00' or 'Morning'")
    action: str = Field(..., description="Recommended action during this window")
    why: str = Field(..., description="Reasoning grounded strictly in provided engine numbers")


class SwapExplanation(BaseModel):
    model_config = {"extra": "forbid"}
    swap_name: str
    exposure_impact: str
    emissions_impact: str
    divergence_note: str | None = None


class CoachingPlan(BaseModel):
    model_config = {"extra": "forbid"}
    summary: str = Field(
        ..., description="Brief 1-2 sentence assessment of today's pollution and exposure"
    )
    schedule: list[ScheduleBlock] = Field(..., min_length=1)
    indoor_tips: list[str] = Field(..., min_length=1)
    swap_explanations: list[SwapExplanation] = Field(default_factory=list)
    caution_note: str = Field(..., description="Health advisory or consult a doctor statement")
    rwa_message: str = Field(
        ..., description="Actionable message to share on community/RWA WhatsApp group"
    )


class CoachPlanRequest(BaseModel):
    model_config = {"extra": "forbid"}
    location: dict = Field(..., description="Lat/lon coarsened")
    household_profile: dict = Field(..., description="Household members, room dims, habits")
    user_notes: str | None = Field(default="", max_length=200)
    rwa_name: str | None = Field(default="", max_length=60)
    language: Literal["en", "hi", "hinglish"] = "en"


class CoachPlanResponse(BaseModel):
    model_config = {"extra": "forbid"}
    plan: CoachingPlan
    source: Literal["llm", "fallback"]
    language: str
    engine_summary: dict
