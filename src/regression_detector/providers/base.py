"""Contrato común para clientes LLM (Anthropic, Gemini, fakes de test)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from pydantic import BaseModel, Field


class LLMResponse(BaseModel):
    """Respuesta estandarizada de cualquier proveedor."""

    text: str
    model: str
    provider: str
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0)
    latency_ms: float = Field(ge=0)


@runtime_checkable
class LLMClient(Protocol):
    """Interfaz mínima que implementa todo proveedor."""

    def complete(
        self,
        prompt: str,
        *,
        system: str = "",
        model: str,
        max_tokens: int = 1024,
    ) -> LLMResponse: ...
