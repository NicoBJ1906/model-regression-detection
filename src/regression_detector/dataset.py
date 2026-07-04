"""Golden dataset: casos escritos a mano con etiqueta verificada por humano."""

from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import BaseModel

from .feature import Category, Urgency


class GoldenCase(BaseModel):
    id: str
    text: str
    expected_category: Category
    expected_urgency: Urgency
    expected_difficulty: str  # easy | medium | hard
    lang: str = "es"


def load_dataset(path: str | Path) -> list[GoldenCase]:
    cases = [
        GoldenCase.model_validate_json(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("IDs duplicados en el golden dataset")
    return cases


def dataset_fingerprint(path: str | Path) -> str:
    """Hash del archivo — permite rastrear cuándo cambió la vara de evaluación."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]
