"""LLM coaching service: orchestrates prompt generation, provider calls, validation, and fallback."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import structlog

from app.core.settings import settings
from app.llm.fallback import build_fallback_plan
from app.llm.prompts.builder import build_user_prompt
from app.llm.prompts.system import SYSTEM_PROMPT
from app.llm.providers.anthropic import AnthropicProvider
from app.llm.providers.base import LLMProvider
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.mock import MockProvider
from app.llm.schemas import CoachingPlan, CoachPlanResponse
from app.llm.validator import validate_coaching_numbers

log = structlog.get_logger(__name__)

# In-memory response cache keyed by hash(engine_data + language)
_response_cache: dict[str, CoachingPlan] = {}


def _get_provider(provider_name: str | None = None) -> LLMProvider:
    name = (provider_name or settings.llm_provider).lower()
    if name == "anthropic":
        return AnthropicProvider(api_key=settings.anthropic_api_key)
    elif name == "gemini":
        return GeminiProvider(api_key=settings.gemini_api_key)
    elif name == "mock":
        return MockProvider()
    else:
        # Default fallback to mock or gemini
        if settings.gemini_api_key:
            return GeminiProvider(api_key=settings.gemini_api_key)
        elif settings.anthropic_api_key:
            return AnthropicProvider(api_key=settings.anthropic_api_key)
        return MockProvider()


def _is_vulnerable(profile: dict[str, Any]) -> bool:
    """Check if household contains infants, seniors, or respiratory illness flags."""
    members = profile.get("members", [])
    for m in members:
        band = m.get("age_band", "")
        flags = m.get("health_flags", [])
        if band in ("infant_0_2", "child_3_6", "senior_60_plus"):
            return True
        if any(f in ("asthma", "copd", "heart_disease") for f in flags):
            return True
    return False


async def generate_coaching_plan(
    engine_data: dict[str, Any],
    household_profile: dict[str, Any],
    user_notes: str | None = None,
    rwa_name: str | None = None,
    language: str = "en",
    provider_override: LLMProvider | None = None,
) -> CoachPlanResponse:
    """Generate validated daily coaching plan with graceful fallback."""
    has_vulnerable = _is_vulnerable(household_profile)

    # Cache key
    cache_str = json.dumps(
        {
            "engine": engine_data,
            "lang": language,
            "notes": user_notes,
            "rwa": rwa_name,
            "has_vulnerable": has_vulnerable,
        },
        sort_keys=True,
    )
    cache_key = hashlib.sha256(cache_str.encode("utf-8")).hexdigest()

    if cache_key in _response_cache:
        log.info("coaching_plan_cache_hit", key=cache_key)
        return CoachPlanResponse(
            plan=_response_cache[cache_key],
            source="llm",
            language=language,
            engine_summary=engine_data,
        )

    provider = provider_override or _get_provider()
    user_prompt = build_user_prompt(
        engine_data=engine_data,
        user_notes=user_notes,
        rwa_name=rwa_name,
        language=language,
        has_vulnerable=has_vulnerable,
    )

    try:
        raw_response = await provider.generate_plan(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.1,
            timeout_seconds=15.0,
        )

        # 1. Strip markdown code fence if present
        clean_json_str = raw_response.strip()
        if clean_json_str.startswith("```json"):
            clean_json_str = clean_json_str[7:]
        if clean_json_str.startswith("```"):
            clean_json_str = clean_json_str[3:]
        if clean_json_str.endswith("```"):
            clean_json_str = clean_json_str[:-3]
        clean_json_str = clean_json_str.strip()

        # 2. Schema validation with Pydantic
        parsed_dict = json.loads(clean_json_str)
        plan = CoachingPlan(**parsed_dict)

        # 3. Number validator check
        all_text = f"{plan.summary} {' '.join(b.action + ' ' + b.why for b in plan.schedule)} {' '.join(plan.indoor_tips)} {plan.caution_note} {plan.rwa_message}"
        valid_nums, ungrounded = validate_coaching_numbers(all_text, engine_data)
        if not valid_nums:
            log.warning("llm_rejected_ungrounded_numbers", ungrounded=ungrounded)
            raise ValueError(f"Ungrounded numbers detected: {ungrounded}")

        # Ensure medical caution note is present if vulnerable members exist
        if (
            has_vulnerable
            and "doctor" not in plan.caution_note.lower()
            and "चिकित्सक" not in plan.caution_note
            and "डॉक्टर" not in plan.caution_note
        ):
            plan.caution_note += (
                " (Please consult a qualified doctor regarding specific health advisories)."
            )

        _response_cache[cache_key] = plan
        return CoachPlanResponse(
            plan=plan,
            source="llm",
            language=language,
            engine_summary=engine_data,
        )

    except Exception as exc:
        log.warning("llm_failed_falling_back_to_template", error=str(exc))
        fallback_plan = build_fallback_plan(
            engine_data=engine_data,
            has_vulnerable=has_vulnerable,
            language=language,
        )
        return CoachPlanResponse(
            plan=fallback_plan,
            source="fallback",
            language=language,
            engine_summary=engine_data,
        )
