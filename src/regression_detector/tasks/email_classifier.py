"""Tarea: clasificador de emails de soporte de un e-commerce."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from .base import Task

Category = Literal["billing", "technical", "account", "other"]
Urgency = Literal["low", "normal", "high"]


class ClassificationResult(BaseModel):
    category: Category
    urgency: Urgency


def _fake_responder(prompt: str) -> str:
    """Clasificador de juguete por keywords — permite demo/CI sin API keys."""
    # Solo el email final; los few-shots del prompt también contienen keywords.
    text = prompt.rsplit("Mensaje:", 1)[-1].lower()
    if any(w in text for w in ("factura", "cobro", "pago", "invoice", "charge", "refund")):
        category = "billing"
    elif any(w in text for w in ("error", "crash", "bug", "falla", "no funciona", "down")):
        category = "technical"
    elif any(w in text for w in ("contraseña", "password", "cuenta", "login", "account")):
        category = "account"
    else:
        category = "other"
    urgency = "high" if any(w in text for w in ("urgente", "urgent", "ya", "asap")) else "normal"
    return f'{{"category": "{category}", "urgency": "{urgency}"}}'


TASK = Task(
    task_id="email_classifier",
    output_model=ClassificationResult,
    slice_fields=("category",),
    fake_responder=_fake_responder,
)
