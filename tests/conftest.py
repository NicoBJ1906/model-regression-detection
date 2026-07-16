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


@pytest.fixture
def whatsapp_prompt() -> PromptConfig:
    return load_prompt(ROOT / "prompts" / "whatsapp_intent" / "v1.yaml")


@pytest.fixture
def whatsapp_dataset_path() -> Path:
    return ROOT / "datasets" / "whatsapp_intent_v1.jsonl"
