"""Registry de tareas evaluables: única fuente de verdad de qué task_id existen."""

from __future__ import annotations

from . import email_classifier, whatsapp_intent
from .base import Task

TASKS: dict[str, Task] = {
    email_classifier.TASK.task_id: email_classifier.TASK,
    whatsapp_intent.TASK.task_id: whatsapp_intent.TASK,
}


def get_task(task_id: str) -> Task:
    try:
        return TASKS[task_id]
    except KeyError:
        disponibles = sorted(TASKS)
        raise KeyError(
            f"Tarea '{task_id}' no está en el registry. Disponibles: {disponibles}"
        ) from None
