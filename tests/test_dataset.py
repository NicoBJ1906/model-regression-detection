import pytest

from regression_detector.dataset import dataset_fingerprint, load_dataset


def test_dataset_carga_y_tiene_minimo_60_casos(dataset_path):
    cases = load_dataset(dataset_path)
    assert len(cases) >= 60
    categories = {c.expected_category for c in cases}
    assert categories == {"billing", "technical", "account", "other"}
    difficulties = {c.expected_difficulty for c in cases}
    assert difficulties == {"easy", "medium", "hard"}


def test_ids_duplicados_fallan(tmp_path):
    p = tmp_path / "dup.jsonl"
    line = (
        '{"id": "x1", "text": "t", "expected_category": "other", '
        '"expected_urgency": "low", "expected_difficulty": "easy"}'
    )
    p.write_text(line + "\n" + line, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicados"):
        load_dataset(p)


def test_fingerprint_cambia_con_el_contenido(tmp_path, dataset_path):
    original = dataset_fingerprint(dataset_path)
    copy = tmp_path / "copy.jsonl"
    copy.write_text(dataset_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert dataset_fingerprint(copy) != original
