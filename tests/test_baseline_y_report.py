import pytest

from regression_detector.baseline import RunStore
from regression_detector.evaluator import CaseResult
from regression_detector.regression import Finding
from regression_detector.report import to_json_payload, to_markdown
from tests.test_regression import make_metrics


def make_result(case_id: str = "c1", correct: bool = True) -> CaseResult:
    expected = {"category": "billing", "urgency": "normal"}
    predicted = {"category": "billing" if correct else "other", "urgency": "normal"}
    return CaseResult(
        case_id=case_id,
        expected=expected,
        predicted=predicted,
        field_correct={k: predicted[k] == v for k, v in expected.items()},
        all_correct=correct,
        parse_error=None,
        difficulty="easy",
        cost_usd=0.001,
        latency_ms=300.0,
    )


def test_store_guarda_y_recupera_run(tmp_path):
    store = RunStore(tmp_path / "runs.db")
    metrics = make_metrics()
    run_id = store.save_run(metrics, [make_result()])
    assert store.get_run(run_id) == metrics
    assert store.latest_run_id() == run_id


def test_baseline_set_y_get(tmp_path):
    store = RunStore(tmp_path / "runs.db")
    run_id = store.save_run(make_metrics(), [])
    assert store.baseline_run_id() is None
    store.set_baseline(run_id)
    assert store.baseline_run_id() == run_id


def test_set_baseline_run_inexistente_falla(tmp_path):
    store = RunStore(tmp_path / "runs.db")
    with pytest.raises(KeyError):
        store.set_baseline("nope")


def test_failed_cases(tmp_path):
    store = RunStore(tmp_path / "runs.db")
    run_id = store.save_run(make_metrics(), [make_result("ok", True), make_result("bad", False)])
    failed = store.failed_cases(run_id)
    assert [r.case_id for r in failed] == ["bad"]


def test_markdown_sin_baseline():
    md = to_markdown(make_metrics())
    assert "Accuracy global" in md
    assert "Baseline" not in md


def test_markdown_con_regresion_bloquea():
    findings = [Finding(rule="accuracy_drop", severity="fail", message="cayó")]
    md = to_markdown(make_metrics(accuracy=0.7), make_metrics(), findings)
    assert "REGRESIÓN" in md
    assert "[FAIL]" in md


def test_json_payload_marca_regresion():
    findings = [Finding(rule="accuracy_drop", severity="fail", message="cayó")]
    payload = to_json_payload(make_metrics(), make_metrics(), findings)
    assert payload["regression"] is True
    assert payload["baseline"] is not None
