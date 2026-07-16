"""Contrato de una tarea LLM evaluable: qué schema de salida espera y cómo segmentar métricas.

Todo lo específico de un dominio (emails, WhatsApp, lo que sea) vive en un módulo
`tasks/<nombre>.py` que expone un `Task`. El motor de evaluación (`evaluator.py`)
nunca importa nada de un dominio particular.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from ..prompt_loader import PromptConfig, render_user_prompt
from ..providers.base import LLMClient, LLMResponse


@dataclass(frozen=True)
class Task:
    task_id: str
    output_model: type[BaseModel]
    slice_fields: tuple[str, ...]
    fake_responder: Callable[[str], str]


class CaseOutcome(BaseModel):
    """Resultado + telemetría de la llamada; parse_error si el LLM no devolvió JSON válido."""

    predicted: dict[str, str | None] | None
    parse_error: str | None = None
    response: LLMResponse


_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def evaluate_case(
    text: str,
    prompt_config: PromptConfig,
    task: Task,
    client: LLMClient,
    model: str,
) -> CaseOutcome:
    response = client.complete(
        render_user_prompt(prompt_config, text),
        system=prompt_config.system,
        model=model,
        max_tokens=int(prompt_config.params.get("max_tokens", 256)),
    )
    predicted, error = _parse(response.text, task.output_model)
    return CaseOutcome(predicted=predicted, parse_error=error, response=response)


def _parse(
    text: str, output_model: type[BaseModel]
) -> tuple[dict[str, str | None] | None, str | None]:
    match = _JSON_RE.search(text)
    if not match:
        return None, f"sin JSON en la respuesta: {text[:120]!r}"
    try:
        validated = output_model.model_validate(json.loads(match.group()))
        return validated.model_dump(), None
    except (json.JSONDecodeError, ValidationError) as exc:
        return None, f"JSON inválido: {exc}"
