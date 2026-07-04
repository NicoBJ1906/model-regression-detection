"""Registry de modelos: única fuente de verdad de IDs, precios y tiers.

Precios en USD por millón de tokens. Anthropic verificado 2026-07 (docs oficiales).
Gemini: verificar precios vigentes en https://ai.google.dev/pricing antes de
usar en cálculos de negocio.
"""

from __future__ import annotations

from pydantic import BaseModel


class ModelInfo(BaseModel):
    provider: str
    model_id: str
    input_per_mtok: float
    output_per_mtok: float
    tier: str  # cheap | balanced | frontier


MODELS: dict[str, ModelInfo] = {
    m.model_id: m
    for m in [
        ModelInfo(
            provider="anthropic",
            model_id="claude-haiku-4-5",
            input_per_mtok=1.00,
            output_per_mtok=5.00,
            tier="cheap",
        ),
        ModelInfo(
            provider="anthropic",
            model_id="claude-sonnet-5",
            input_per_mtok=3.00,
            output_per_mtok=15.00,
            tier="balanced",
        ),
        ModelInfo(
            provider="google",
            model_id="gemini-2.5-flash",
            input_per_mtok=0.30,
            output_per_mtok=2.50,
            tier="cheap",
        ),
        ModelInfo(
            provider="google",
            model_id="gemini-2.5-pro",
            input_per_mtok=1.25,
            output_per_mtok=10.00,
            tier="balanced",
        ),
    ]
}


def get_model(model_id: str) -> ModelInfo:
    try:
        return MODELS[model_id]
    except KeyError:
        raise KeyError(
            f"Modelo '{model_id}' no está en el registry. Disponibles: {sorted(MODELS)}"
        ) from None


def compute_cost(model_id: str, input_tokens: int, output_tokens: int) -> float:
    info = get_model(model_id)
    return (input_tokens * info.input_per_mtok + output_tokens * info.output_per_mtok) / 1_000_000
