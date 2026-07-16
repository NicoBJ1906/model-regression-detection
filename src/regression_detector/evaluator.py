"""Motor de evaluación: corre el golden dataset contra la tarea y agrega métricas.

Genérico respecto al dominio: no conoce categorías ni campos específicos, solo el
contrato `Task` (schema de salida + campos de slicing).
"""

from __future__ import annotations

import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from pydantic import BaseModel

from .dataset import GoldenCase
from .prompt_loader import PromptConfig
from .providers.base import LLMClient
from .tasks.base import Task, evaluate_case


class CaseResult(BaseModel):
    case_id: str
    expected: dict[str, str | None]
    predicted: dict[str, str | None] | None
    field_correct: dict[str, bool]
    all_correct: bool
    parse_error: str | None
    difficulty: str
    cost_usd: float
    latency_ms: float


class RunMetrics(BaseModel):
    prompt_id: str
    prompt_version: int
    prompt_fingerprint: str
    dataset_fingerprint: str
    model: str
    created_at: str
    n_cases: int
    accuracy: float
    per_field_accuracy: dict[str, float]
    parse_error_rate: float
    per_slice: dict[str, float]
    per_difficulty: dict[str, float]
    total_cost_usd: float
    latency_p50_ms: float
    latency_p95_ms: float


def run_eval(
    cases: list[GoldenCase],
    prompt_config: PromptConfig,
    task: Task,
    client: LLMClient,
    model: str,
    dataset_fingerprint: str,
    max_workers: int = 4,
) -> tuple[RunMetrics, list[CaseResult]]:
    def evaluate(case: GoldenCase) -> CaseResult:
        outcome = evaluate_case(case.text, prompt_config, task, client, model)
        predicted = outcome.predicted
        field_correct = (
            {k: predicted.get(k) == v for k, v in case.expected.items()} if predicted else {}
        )
        return CaseResult(
            case_id=case.id,
            expected=case.expected,
            predicted=predicted,
            field_correct=field_correct,
            all_correct=bool(predicted) and all(field_correct.values()),
            parse_error=outcome.parse_error,
            difficulty=case.expected_difficulty,
            cost_usd=outcome.response.cost_usd,
            latency_ms=outcome.response.latency_ms,
        )

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        results = list(pool.map(evaluate, cases))

    return _aggregate(results, cases, task, prompt_config, model, dataset_fingerprint), results


def _accuracy_of(results: list[CaseResult]) -> float:
    return sum(r.all_correct for r in results) / len(results) if results else 0.0


def _aggregate(
    results: list[CaseResult],
    cases: list[GoldenCase],
    task: Task,
    prompt_config: PromptConfig,
    model: str,
    dataset_fingerprint: str,
) -> RunMetrics:
    latencies = sorted(r.latency_ms for r in results)
    difficulties = sorted({r.difficulty for r in results})

    field_names = sorted({k for r in results for k in r.field_correct})
    per_field_accuracy = {
        field: (
            sum(r.field_correct.get(field, False) for r in results) / len(results)
            if results
            else 0.0
        )
        for field in field_names
    }

    per_slice: dict[str, float] = {}
    for field in task.slice_fields:
        values = sorted({str(c.expected.get(field)) for c in cases if field in c.expected})
        for value in values:
            ids = {c.id for c in cases if str(c.expected.get(field)) == value}
            subset = [r for r in results if r.case_id in ids]
            per_slice[f"{field}={value}"] = (
                sum(r.field_correct.get(field, False) for r in subset) / len(subset)
                if subset
                else 0.0
            )

    return RunMetrics(
        prompt_id=prompt_config.id,
        prompt_version=prompt_config.version,
        prompt_fingerprint=prompt_config.fingerprint,
        dataset_fingerprint=dataset_fingerprint,
        model=model,
        created_at=datetime.now(UTC).isoformat(timespec="seconds"),
        n_cases=len(results),
        accuracy=_accuracy_of(results),
        per_field_accuracy=per_field_accuracy,
        parse_error_rate=(
            sum(1 for r in results if r.parse_error) / len(results) if results else 0.0
        ),
        per_slice=per_slice,
        per_difficulty={
            d: _accuracy_of([r for r in results if r.difficulty == d]) for d in difficulties
        },
        total_cost_usd=sum(r.cost_usd for r in results),
        latency_p50_ms=statistics.median(latencies) if latencies else 0.0,
        latency_p95_ms=latencies[max(0, int(len(latencies) * 0.95) - 1)] if latencies else 0.0,
    )
