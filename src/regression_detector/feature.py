"""La feature LLM bajo prueba: clasificador de emails de soporte.

Devuelve categoría + urgencia como modelo tipado. El prompt es un parámetro
(PromptConfig), nunca un string embebido.
"""

from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import BaseModel, ValidationError

from .prompt_loader import PromptConfig, render_user_prompt
from .providers.base import LLMClient, LLMResponse

Category = Literal["billing", "technical", "account", "other"]
Urgency = Literal["low", "normal", "high"]


class ClassificationResult(BaseModel):
    category: Category
    urgency: Urgency


class ClassificationOutcome(BaseModel):
    """Resultado + telemetría de la llamada; parse_error si el LLM no devolvió JSON válido."""

    result: ClassificationResult | None
    parse_error: str | None = None
    response: LLMResponse


_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def classify_email(
    text: str,
    prompt_config: PromptConfig,
    client: LLMClient,
    model: str,
) -> ClassificationOutcome:
    response = client.complete(
        render_user_prompt(prompt_config, text),
        system=prompt_config.system,
        model=model,
        max_tokens=int(prompt_config.params.get("max_tokens", 256)),
    )
    result, error = _parse(response.text)
    return ClassificationOutcome(result=result, parse_error=error, response=response)


def _parse(text: str) -> tuple[ClassificationResult | None, str | None]:
    match = _JSON_RE.search(text)
    if not match:
        return None, f"sin JSON en la respuesta: {text[:120]!r}"
    try:
        return ClassificationResult.model_validate(json.loads(match.group())), None
    except (json.JSONDecodeError, ValidationError) as exc:
        return None, f"JSON inválido: {exc}"
