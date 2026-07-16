import pytest
from pydantic import ValidationError

from regression_detector.prompt_loader import PromptConfig, render_user_prompt


def test_carga_prompt_v1(prompt_v1):
    assert prompt_v1.id == "email_classifier"
    assert prompt_v1.version == 1
    assert "billing" in prompt_v1.system
    assert len(prompt_v1.few_shots) == 3


def test_fingerprint_estable_e_ignora_description(prompt_v1):
    clone = prompt_v1.model_copy(update={"description": "otra descripción"})
    assert clone.fingerprint == prompt_v1.fingerprint
    changed = prompt_v1.model_copy(update={"system": prompt_v1.system + "x"})
    assert changed.fingerprint != prompt_v1.fingerprint


def test_render_incluye_few_shots_y_email(prompt_v1):
    rendered = render_user_prompt(prompt_v1, "mi email de prueba")
    assert rendered.count("<ejemplo>") == 3
    assert rendered.rstrip().endswith("Respuesta:")
    assert "mi email de prueba" in rendered


def test_version_invalida_falla():
    with pytest.raises(ValidationError):
        PromptConfig(id="x", version=0, task="email_classifier", system="s")
