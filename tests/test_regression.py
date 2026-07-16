from regression_detector.evaluator import RunMetrics
from regression_detector.regression import Thresholds, compare, is_regression


def make_metrics(**overrides) -> RunMetrics:
    base = {
        "prompt_id": "email_classifier",
        "prompt_version": 1,
        "prompt_fingerprint": "abc",
        "dataset_fingerprint": "ds",
        "model": "fake-model",
        "created_at": "2026-07-03T00:00:00+00:00",
        "n_cases": 60,
        "accuracy": 0.90,
        "per_field_accuracy": {"category": 0.92, "urgency": 0.85},
        "parse_error_rate": 0.0,
        "per_slice": {"category=billing": 0.95, "category=technical": 0.90},
        "per_difficulty": {"easy": 0.98, "hard": 0.75},
        "total_cost_usd": 0.05,
        "latency_p50_ms": 500.0,
        "latency_p95_ms": 1200.0,
    }
    base.update(overrides)
    return RunMetrics.model_validate(base)


T = Thresholds()


def test_sin_cambios_no_hay_regresion():
    m = make_metrics()
    assert compare(m, m, T) == []


def test_caida_de_accuracy_global_falla():
    findings = compare(make_metrics(), make_metrics(accuracy=0.80), T)
    assert any(f.rule == "accuracy_drop" and f.severity == "fail" for f in findings)
    assert is_regression(findings)


def test_caida_dentro_del_umbral_pasa():
    findings = compare(make_metrics(), make_metrics(accuracy=0.87), T)
    assert not is_regression(findings)


def test_caida_en_slice_falla_aunque_global_pase():
    current = make_metrics(per_slice={"category=billing": 0.70, "category=technical": 0.90})
    findings = compare(make_metrics(), current, T)
    assert any(f.rule == "slice_accuracy_drop" for f in findings)
    assert is_regression(findings)


def test_parse_errors_altos_fallan():
    findings = compare(make_metrics(), make_metrics(parse_error_rate=0.10), T)
    assert any(f.rule == "parse_errors" for f in findings)


def test_aumento_de_costo_es_warning_no_bloqueante():
    findings = compare(make_metrics(), make_metrics(total_cost_usd=0.20), T)
    assert any(f.rule == "cost_increase" and f.severity == "warn" for f in findings)
    assert not is_regression(findings)


def test_slice_nuevo_en_actual_no_rompe():
    current = make_metrics(
        per_slice={"category=billing": 0.95, "category=technical": 0.90, "category=account": 0.5}
    )
    assert compare(make_metrics(), current, T) == []
