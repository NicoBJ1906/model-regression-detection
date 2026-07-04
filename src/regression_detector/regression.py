"""Reglas de detección de regresión: baseline vs run actual, umbrales configurables."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel

from .evaluator import RunMetrics


class Thresholds(BaseModel):
    max_accuracy_drop: float = 0.05  # caída absoluta de accuracy global
    max_slice_accuracy_drop: float = 0.10  # caída absoluta en cualquier slice
    max_parse_error_rate: float = 0.05  # tasa absoluta de errores de parseo
    max_cost_increase_pct: float = 50.0  # % de aumento de costo total
    max_latency_p95_increase_pct: float = 100.0


def load_thresholds(path: str | Path = "regression.yaml") -> Thresholds:
    p = Path(path)
    if not p.exists():
        return Thresholds()
    return Thresholds.model_validate(yaml.safe_load(p.read_text(encoding="utf-8")) or {})


class Finding(BaseModel):
    rule: str
    severity: Literal["fail", "warn"]
    message: str


def compare(baseline: RunMetrics, current: RunMetrics, t: Thresholds) -> list[Finding]:
    findings: list[Finding] = []

    drop = baseline.accuracy - current.accuracy
    if drop > t.max_accuracy_drop:
        findings.append(
            Finding(
                rule="accuracy_drop",
                severity="fail",
                message=(
                    f"Accuracy cayó {drop:.1%} (baseline {baseline.accuracy:.1%} → "
                    f"actual {current.accuracy:.1%}); umbral {t.max_accuracy_drop:.1%}"
                ),
            )
        )

    for slice_name, base_slices, cur_slices in [
        ("categoría", baseline.per_category, current.per_category),
        ("dificultad", baseline.per_difficulty, current.per_difficulty),
    ]:
        for key, base_acc in base_slices.items():
            cur_acc = cur_slices.get(key)
            if cur_acc is None:
                continue
            slice_drop = base_acc - cur_acc
            if slice_drop > t.max_slice_accuracy_drop:
                findings.append(
                    Finding(
                        rule="slice_accuracy_drop",
                        severity="fail",
                        message=(
                            f"Slice {slice_name}={key}: cayó {slice_drop:.1%} "
                            f"({base_acc:.1%} → {cur_acc:.1%}); umbral "
                            f"{t.max_slice_accuracy_drop:.1%}"
                        ),
                    )
                )

    if current.parse_error_rate > t.max_parse_error_rate:
        findings.append(
            Finding(
                rule="parse_errors",
                severity="fail",
                message=(
                    f"Tasa de errores de parseo {current.parse_error_rate:.1%} supera "
                    f"el umbral {t.max_parse_error_rate:.1%}"
                ),
            )
        )

    if baseline.total_cost_usd > 0:
        cost_pct = (current.total_cost_usd / baseline.total_cost_usd - 1) * 100
        if cost_pct > t.max_cost_increase_pct:
            findings.append(
                Finding(
                    rule="cost_increase",
                    severity="warn",
                    message=(
                        f"Costo subió {cost_pct:.0f}% (${baseline.total_cost_usd:.4f} → "
                        f"${current.total_cost_usd:.4f}); umbral {t.max_cost_increase_pct:.0f}%"
                    ),
                )
            )

    if baseline.latency_p95_ms > 0:
        lat_pct = (current.latency_p95_ms / baseline.latency_p95_ms - 1) * 100
        if lat_pct > t.max_latency_p95_increase_pct:
            findings.append(
                Finding(
                    rule="latency_increase",
                    severity="warn",
                    message=(
                        f"Latencia p95 subió {lat_pct:.0f}% ({baseline.latency_p95_ms:.0f}ms → "
                        f"{current.latency_p95_ms:.0f}ms); umbral "
                        f"{t.max_latency_p95_increase_pct:.0f}%"
                    ),
                )
            )

    return findings


def is_regression(findings: list[Finding]) -> bool:
    return any(f.severity == "fail" for f in findings)
