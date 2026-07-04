"""Cliente Anthropic detrás del contrato LLMClient."""

from __future__ import annotations

import time

import anthropic

from .base import LLMResponse
from .registry import compute_cost


class AnthropicClient:
    def __init__(self, api_key: str | None = None) -> None:
        # api_key=None deja que el SDK resuelva ANTHROPIC_API_KEY del entorno.
        self._client = anthropic.Anthropic(api_key=api_key)

    def complete(
        self,
        prompt: str,
        *,
        system: str = "",
        model: str,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        start = time.perf_counter()
        message = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system or anthropic.NOT_GIVEN,
            messages=[{"role": "user", "content": prompt}],
        )
        latency_ms = (time.perf_counter() - start) * 1000

        text = "".join(block.text for block in message.content if block.type == "text")
        return LLMResponse(
            text=text,
            model=model,
            provider="anthropic",
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
            cost_usd=compute_cost(model, message.usage.input_tokens, message.usage.output_tokens),
            latency_ms=latency_ms,
        )
