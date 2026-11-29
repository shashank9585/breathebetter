"""Mock provider for unit tests, property tests, and evaluation without live API keys."""

from __future__ import annotations

import json

from app.llm.providers.base import LLMProvider


class MockProvider(LLMProvider):
    def __init__(self, mode: str = "valid"):
        self.mode = mode

    async def generate_plan(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        timeout_seconds: float = 15.0,
    ) -> str:
        if self.mode == "error":
            raise RuntimeError("Simulated provider failure")
        elif self.mode == "invalid_json":
            return "{ Not valid JSON ... "
        elif self.mode == "ungrounded_number":
            return json.dumps(
                {
                    "summary": "Today's pollution is high with 9999.9 ug/m3 ungrounded figure.",
                    "schedule": [{"time_block": "All day", "action": "Stay inside", "why": "Smog"}],
                    "indoor_tips": ["Close windows"],
                    "swap_explanations": [],
                    "caution_note": "Consult a doctor if symptomatic.",
                    "rwa_message": "Turn off idling.",
                }
            )
        else:
            # Valid mode: parse engine data out of user_prompt or construct valid response
            plan = {
                "summary": "Today's air quality indicates elevated particulate exposure across peak commute hours.",
                "schedule": [
                    {
                        "time_block": "06:00 - 10:00",
                        "action": "Seal windows and avoid vigorous outdoor activity.",
                        "why": "Morning temperature inversion concentrates particulates near ground level.",
                    }
                ],
                "indoor_tips": [
                    "Damp mop rather than dry sweep to limit particulate resuspension.",
                    "Keep incense and coils extinguished on poor air days.",
                ],
                "swap_explanations": [],
                "caution_note": "Vulnerable groups and children should avoid heavy outdoor exertion. Not medical advice.",
                "rwa_message": "Please observe zero idling at society gates today.",
            }
            return json.dumps(plan)
