"""Motor de evaluación: corre el golden dataset contra la feature y agrega métricas."""

from __future__ import annotations

import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from pydantic import BaseModel

from .dataset import GoldenCase
from .feature import classify_email
from .prompt_loader import PromptConfig
from .providers.base import LLMClient


class CaseResult(BaseModel):
    case_id: str
    expected_category: str
    predicted_category: str | None
    expected_urgency: str
    predicted_urgency: str | None
    category_correct: bool
    urgency_correct: bool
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
    urgency_accuracy: float
    parse_error_rate: float
    per_category: dict[str, float]
    per_difficulty: dict[str, float]
    total_cost_usd: float
    latency_p50_ms: float
    latency_p95_ms: float


def run_eval(
    cases: list[GoldenCase],
    prompt_config: PromptConfig,
    client: LLMClient,
    model: str,
    dataset_fingerprint: str,
    max_workers: int = 4,
) -> tuple[RunMetrics, list[CaseResult]]:
    def evaluate(case: GoldenCase) -> CaseResult:
        outcome = classify_email(case.text, prompt_config, client, model)
        predicted = outcome.result
        return CaseResult(
            case_id=case.id,
            expected_category=case.expected_category,
            predicted_category=predicted.category if predicted else None,
            expected_urgency=case.expected_urgency,
            predicted_urgency=predicted.urgency if predicted else None,
            category_correct=bool(predicted and predicted.category == case.expected_category),
            urgency_correct=bool(predicted and predicted.urgency == case.expected_urgency),
            parse_error=outcome.parse_error,
            difficulty=case.expected_difficulty,
            cost_usd=outcome.response.cost_usd,
            latency_ms=outcome.response.latency_ms,
        )

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        results = list(pool.map(evaluate, cases))

    return _aggregate(results, prompt_config, model, dataset_fingerprint), results


def _accuracy_of(results: list[CaseResult]) -> float:
    return sum(r.category_correct for r in results) / len(results) if results else 0.0


def _aggregate(
    results: list[CaseResult],
    prompt_config: PromptConfig,
    model: str,
    dataset_fingerprint: str,
) -> RunMetrics:
    latencies = sorted(r.latency_ms for r in results)
    categories = sorted({r.expected_category for r in results})
    difficulties = sorted({r.difficulty for r in results})
    return RunMetrics(
        prompt_id=prompt_config.id,
        prompt_version=prompt_config.version,
        prompt_fingerprint=prompt_config.fingerprint,
        dataset_fingerprint=dataset_fingerprint,
        model=model,
        created_at=datetime.now(UTC).isoformat(timespec="seconds"),
        n_cases=len(results),
        accuracy=_accuracy_of(results),
        urgency_accuracy=(
            sum(r.urgency_correct for r in results) / len(results) if results else 0.0
        ),
        parse_error_rate=(
            sum(1 for r in results if r.parse_error) / len(results) if results else 0.0
        ),
        per_category={
            c: _accuracy_of([r for r in results if r.expected_category == c]) for c in categories
        },
        per_difficulty={
            d: _accuracy_of([r for r in results if r.difficulty == d]) for d in difficulties
        },
        total_cost_usd=sum(r.cost_usd for r in results),
        latency_p50_ms=statistics.median(latencies) if latencies else 0.0,
        latency_p95_ms=latencies[max(0, int(len(latencies) * 0.95) - 1)] if latencies else 0.0,
    )
