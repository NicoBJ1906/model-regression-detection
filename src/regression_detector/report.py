"""Reportes en markdown (comentario de PR) y JSON (consumo programático)."""

from __future__ import annotations

from .evaluator import RunMetrics
from .regression import Finding, is_regression


def to_markdown(
    current: RunMetrics,
    baseline: RunMetrics | None = None,
    findings: list[Finding] | None = None,
) -> str:
    lines = [
        "## Reporte de evaluación — regression detector",
        "",
        f"**Prompt**: `{current.prompt_id}` v{current.prompt_version} "
        f"(`{current.prompt_fingerprint}`) · **Modelo**: `{current.model}` · "
        f"**Casos**: {current.n_cases}",
        "",
        "| Métrica | Actual" + (" | Baseline |" if baseline else " |"),
        "|---|---" + ("|---|" if baseline else "|"),
    ]

    def row(name: str, cur: str, base: str | None) -> str:
        return f"| {name} | {cur} |" + (f" {base} |" if baseline else "")

    b = baseline
    lines += [
        row("Accuracy global", f"{current.accuracy:.1%}", f"{b.accuracy:.1%}" if b else None),
    ]
    for field, acc in current.per_field_accuracy.items():
        base_acc = b.per_field_accuracy.get(field) if b else None
        base_str = f"{base_acc:.1%}" if base_acc is not None else None
        lines.append(row(f"Accuracy campo `{field}`", f"{acc:.1%}", base_str))
    lines += [
        row(
            "Errores de parseo",
            f"{current.parse_error_rate:.1%}",
            f"{b.parse_error_rate:.1%}" if b else None,
        ),
        row(
            "Costo total",
            f"${current.total_cost_usd:.4f}",
            f"${b.total_cost_usd:.4f}" if b else None,
        ),
        row(
            "Latencia p95",
            f"{current.latency_p95_ms:.0f} ms",
            f"{b.latency_p95_ms:.0f} ms" if b else None,
        ),
    ]

    lines += ["", "### Accuracy por slice", ""]
    slices_by_title = [
        ("Dominio", current.per_slice),
        ("Dificultad", current.per_difficulty),
    ]
    for title, slices in slices_by_title:
        detail = " · ".join(f"`{k}` {v:.0%}" for k, v in slices.items())
        lines.append(f"- **{title}**: {detail}")

    if findings is not None:
        lines += ["", "### Veredicto", ""]
        if not findings:
            lines.append("Sin regresiones detectadas.")
        else:
            for f in findings:
                icon = "[FAIL]" if f.severity == "fail" else "[WARN]"
                lines.append(f"- {icon} **{f.rule}**: {f.message}")
            if is_regression(findings):
                lines += ["", "**Resultado: REGRESIÓN — bloquear merge.**"]
            else:
                lines += ["", "**Resultado: advertencias, sin bloqueo.**"]

    return "\n".join(lines)


def to_json_payload(
    current: RunMetrics,
    baseline: RunMetrics | None,
    findings: list[Finding],
) -> dict:
    return {
        "current": current.model_dump(),
        "baseline": baseline.model_dump() if baseline else None,
        "findings": [f.model_dump() for f in findings],
        "regression": is_regression(findings),
    }
