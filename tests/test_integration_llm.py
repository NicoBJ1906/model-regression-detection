"""Integración real contra la API de Anthropic. Correr con: uv run pytest -m llm

Usa claude-haiku-4-5 (el más barato) y solo 5 casos fáciles.
"""

import os

import pytest

from regression_detector.dataset import load_dataset
from regression_detector.evaluator import run_eval
from regression_detector.tasks.email_classifier import TASK as EMAIL_TASK

pytestmark = pytest.mark.llm


@pytest.mark.skipif(not os.getenv("ANTHROPIC_API_KEY"), reason="requiere ANTHROPIC_API_KEY")
def test_haiku_clasifica_casos_faciles(prompt_v1, dataset_path):
    from regression_detector.providers.anthropic_client import AnthropicClient

    easy_cases = [c for c in load_dataset(dataset_path) if c.expected_difficulty == "easy"][:5]
    metrics, results = run_eval(
        easy_cases,
        prompt_v1,
        EMAIL_TASK,
        AnthropicClient(),
        "claude-haiku-4-5",
        "test",
        max_workers=2,
    )
    assert metrics.parse_error_rate == 0.0, [r.parse_error for r in results]
    assert metrics.accuracy >= 0.8
    assert metrics.total_cost_usd < 0.01
