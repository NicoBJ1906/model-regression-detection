from regression_detector.dataset import GoldenCase
from regression_detector.evaluator import run_eval
from regression_detector.feature import classify_email
from regression_detector.providers.fake import FakeClient

CASES = [
    GoldenCase(
        id="c1",
        text="me cobraron doble la factura",
        expected_category="billing",
        expected_urgency="normal",
        expected_difficulty="easy",
    ),
    GoldenCase(
        id="c2",
        text="la app tiene un error y crashea",
        expected_category="technical",
        expected_urgency="normal",
        expected_difficulty="easy",
    ),
    GoldenCase(
        id="c3",
        text="olvidé mi contraseña",
        expected_category="account",
        expected_urgency="normal",
        expected_difficulty="medium",
    ),
]


def keyword_responder(prompt: str) -> str:
    # Solo el email final; los few-shots del prompt también contienen keywords.
    text = prompt.split("Email:")[-1].lower()
    if "factura" in text or "cobr" in text:
        cat = "billing"
    elif "error" in text or "crashea" in text:
        cat = "technical"
    elif "contraseña" in text:
        cat = "account"
    else:
        cat = "other"
    return f'{{"category": "{cat}", "urgency": "normal"}}'


def test_classify_email_parsea_json(prompt_v1):
    client = FakeClient(fixed_response='{"category": "billing", "urgency": "high"}')
    outcome = classify_email("me cobraron doble", prompt_v1, client, "fake-model")
    assert outcome.result is not None
    assert outcome.result.category == "billing"
    assert outcome.result.urgency == "high"
    assert outcome.parse_error is None


def test_classify_email_reporta_parse_error(prompt_v1):
    client = FakeClient(fixed_response="no soy JSON")
    outcome = classify_email("hola", prompt_v1, client, "fake-model")
    assert outcome.result is None
    assert outcome.parse_error is not None


def test_classify_email_categoria_invalida_es_parse_error(prompt_v1):
    client = FakeClient(fixed_response='{"category": "spam", "urgency": "high"}')
    outcome = classify_email("hola", prompt_v1, client, "fake-model")
    assert outcome.result is None


def test_run_eval_agrega_metricas(prompt_v1):
    client = FakeClient(responder=keyword_responder)
    metrics, results = run_eval(CASES, prompt_v1, client, "fake-model", "ds-fp", max_workers=2)
    assert metrics.n_cases == 3
    assert metrics.accuracy == 1.0
    assert metrics.parse_error_rate == 0.0
    assert metrics.per_category["billing"] == 1.0
    assert len(results) == 3
    assert metrics.dataset_fingerprint == "ds-fp"


def test_run_eval_detecta_fallos(prompt_v1):
    client = FakeClient(fixed_response='{"category": "other", "urgency": "low"}')
    metrics, _ = run_eval(CASES, prompt_v1, client, "fake-model", "ds-fp")
    assert metrics.accuracy == 0.0
