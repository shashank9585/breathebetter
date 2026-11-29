"""Anthropic Claude provider implementation using httpx."""

from __future__ import annotations

import httpx

from app.llm.providers.base import LLMProvider


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-3-5-haiku-20241022"):
        self.api_key = api_key
        self.model = model
        self.endpoint = "https://api.anthropic.com/v1/messages"

    async def generate_plan(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        timeout_seconds: float = 15.0,
    ) -> str:
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set.")

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 1000,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            resp = await client.post(self.endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("content", [])
            if not content:
                raise RuntimeError("No content returned from Anthropic.")
            return content[0].get("text", "")
