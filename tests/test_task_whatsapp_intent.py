"""Prueba de generalización: la misma maquinaria genérica evalúa una segunda tarea de negocio."""

from regression_detector.dataset import load_dataset
from regression_detector.evaluator import run_eval
from regression_detector.providers.fake import FakeClient
from regression_detector.tasks.base import evaluate_case
from regression_detector.tasks.whatsapp_intent import TASK as WHATSAPP_TASK


def test_dataset_whatsapp_carga_y_tiene_los_5_intents(whatsapp_dataset_path):
    cases = load_dataset(whatsapp_dataset_path)
    assert len(cases) >= 30
    intents = {c.expected["intent"] for c in cases}
    assert intents == {"confirma", "cancela", "cambia_direccion", "duda", "otro"}


def test_evaluate_case_parsea_intent_y_direccion(whatsapp_prompt):
    client = FakeClient(
        fixed_response='{"intent": "cambia_direccion", "direccion_nueva": "Calle 1 #2-3"}'
    )
    outcome = evaluate_case(
        "cambien la direccion", whatsapp_prompt, WHATSAPP_TASK, client, "fake-model"
    )
    assert outcome.predicted == {"intent": "cambia_direccion", "direccion_nueva": "Calle 1 #2-3"}
    assert outcome.parse_error is None


def test_evaluate_case_intent_invalido_es_parse_error(whatsapp_prompt):
    client = FakeClient(fixed_response='{"intent": "no_existe", "direccion_nueva": null}')
    outcome = evaluate_case("hola", whatsapp_prompt, WHATSAPP_TASK, client, "fake-model")
    assert outcome.predicted is None
    assert outcome.parse_error is not None


def test_run_eval_sobre_whatsapp_con_fake_responder(whatsapp_prompt, whatsapp_dataset_path):
    cases = load_dataset(whatsapp_dataset_path)
    client = FakeClient(responder=WHATSAPP_TASK.fake_responder)
    metrics, results = run_eval(
        cases, whatsapp_prompt, WHATSAPP_TASK, client, "fake-model", "ds-fp-whatsapp", max_workers=4
    )
    assert metrics.n_cases == len(cases)
    assert len(results) == len(cases)
    assert 0.0 <= metrics.accuracy <= 1.0
    assert any(k.startswith("intent=") for k in metrics.per_slice)
