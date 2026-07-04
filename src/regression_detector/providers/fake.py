"""Cliente fake para tests unitarios: sin red, respuestas programables."""

from __future__ import annotations

from collections.abc import Callable

from .base import LLMResponse


class FakeClient:
    """Devuelve respuestas fijas o generadas por una función del prompt.

    Uso:
        client = FakeClient(responder=lambda prompt: '{"category": "billing"}')
    """

    def __init__(
        self,
        responder: Callable[[str], str] | None = None,
        fixed_response: str = "",
    ) -> None:
        self._responder = responder
        self._fixed = fixed_response
        self.calls: list[dict[str, str]] = []

    def complete(
        self,
        prompt: str,
        *,
        system: str = "",
        model: str = "fake-model",
        max_tokens: int = 1024,
    ) -> LLMResponse:
        self.calls.append({"prompt": prompt, "system": system, "model": model})
        text = self._responder(prompt) if self._responder else self._fixed
        return LLMResponse(
            text=text,
            model=model,
            provider="fake",
            input_tokens=len(prompt) // 4,
            output_tokens=len(text) // 4,
            cost_usd=0.0,
            latency_ms=0.1,
        )
