"""Tarea: intención del cliente en la respuesta de WhatsApp a una confirmación de pedido COD.

Mismo problema que resuelve en producción el workflow n8n `dropi-confirmacion-respuestas`
de Shopi Bot: el cliente responde al mensaje de confirmación de pedido contra-entrega y hay
que decidir si confirma, cancela, quiere cambiar la dirección de envío, tiene una duda, u
otra cosa no accionable.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from .base import Task

Intent = Literal["confirma", "cancela", "cambia_direccion", "duda", "otro"]


class IntentResult(BaseModel):
    intent: Intent
    direccion_nueva: str | None = None


def _fake_responder(prompt: str) -> str:
    """Clasificador de juguete por keywords — permite demo/CI sin API keys."""
    text = prompt.rsplit("Mensaje:", 1)[-1].lower()
    if any(w in text for w in ("cancela", "cancelar", "no quiero", "ya no")):
        intent = "cancela"
    elif any(w in text for w in ("direccion", "dirreccion", "barrio", "calle", "carrera")):
        intent = "cambia_direccion"
    elif any(w in text for w in ("si", "sisi", "confirmo", "listo", "dale", "ya pague")):
        intent = "confirma"
    elif "?" in text or any(w in text for w in ("cuanto", "cuando", "que es")):
        intent = "duda"
    else:
        intent = "otro"
    return f'{{"intent": "{intent}", "direccion_nueva": null}}'


TASK = Task(
    task_id="whatsapp_intent",
    output_model=IntentResult,
    slice_fields=("intent",),
    fake_responder=_fake_responder,
)
