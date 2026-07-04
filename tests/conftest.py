from pathlib import Path

import pytest

from regression_detector.prompt_loader import PromptConfig, load_prompt

ROOT = Path(__file__).parent.parent


@pytest.fixture
def prompt_v1() -> PromptConfig:
    return load_prompt(ROOT / "prompts" / "email_classifier" / "v1.yaml")


@pytest.fixture
def dataset_path() -> Path:
    return ROOT / "datasets" / "golden_v1.jsonl"
