"""Cliente Google Gemini detrás del contrato LLMClient."""

from __future__ import annotations

import time

from google import genai
from google.genai import types

from .base import LLMResponse
from .registry import compute_cost


class GeminiClient:
    def __init__(self, api_key: str | None = None) -> None:
        # api_key=None deja que el SDK resuelva GOOGLE_API_KEY / GEMINI_API_KEY.
        self._client = genai.Client(api_key=api_key) if api_key else genai.Client()

    def complete(
        self,
        prompt: str,
        *,
        system: str = "",
        model: str,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        start = time.perf_counter()
        response = self._client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system or None,
                max_output_tokens=max_tokens,
            ),
        )
        latency_ms = (time.perf_counter() - start) * 1000

        usage = response.usage_metadata
        input_tokens = usage.prompt_token_count or 0
        output_tokens = usage.candidates_token_count or 0
        return LLMResponse(
            text=response.text or "",
            model=model,
            provider="google",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=compute_cost(model, input_tokens, output_tokens),
            latency_ms=latency_ms,
        )
