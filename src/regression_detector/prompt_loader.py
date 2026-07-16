"""Carga y validación de prompts versionados en YAML.

El prompt es el "código" que este CI evalúa: cada versión es un archivo
inmutable en prompts/<feature>/vN.yaml.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class FewShot(BaseModel):
    input: str
    output: str


class PromptConfig(BaseModel):
    id: str
    version: int = Field(ge=1)
    task: str
    description: str = ""
    system: str
    few_shots: list[FewShot] = []
    params: dict[str, float | int | str] = {}

    @property
    def fingerprint(self) -> str:
        """Hash estable del contenido — clave de cache y de comparación entre runs."""
        raw = self.model_dump_json(exclude={"description"})
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


def load_prompt(path: str | Path) -> PromptConfig:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return PromptConfig.model_validate(data)


def render_user_prompt(config: PromptConfig, text: str) -> str:
    """Construye el prompt de usuario con few-shots incluidos."""
    parts: list[str] = []
    for shot in config.few_shots:
        parts.append(f"<ejemplo>\nMensaje: {shot.input}\nRespuesta: {shot.output}\n</ejemplo>")
    parts.append(f"Mensaje: {text}\nRespuesta:")
    return "\n\n".join(parts)
