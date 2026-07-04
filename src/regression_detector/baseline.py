"""Persistencia de runs y baseline en SQLite (zero-infra, git-friendly vía export)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path

from .evaluator import CaseResult, RunMetrics

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    metrics_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS case_results (
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    case_id TEXT NOT NULL,
    result_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class RunStore:
    def __init__(self, db_path: str | Path = "runs.db") -> None:
        self._conn = sqlite3.connect(str(db_path))
        self._conn.executescript(_SCHEMA)

    def save_run(self, metrics: RunMetrics, results: list[CaseResult]) -> str:
        run_id = uuid.uuid4().hex[:10]
        with self._conn:
            self._conn.execute(
                "INSERT INTO runs VALUES (?, ?, ?)",
                (run_id, metrics.created_at, metrics.model_dump_json()),
            )
            self._conn.executemany(
                "INSERT INTO case_results VALUES (?, ?, ?)",
                [(run_id, r.case_id, r.model_dump_json()) for r in results],
            )
        return run_id

    def get_run(self, run_id: str) -> RunMetrics:
        row = self._conn.execute(
            "SELECT metrics_json FROM runs WHERE run_id = ?", (run_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"Run '{run_id}' no existe")
        return RunMetrics.model_validate_json(row[0])

    def latest_run_id(self) -> str | None:
        row = self._conn.execute(
            "SELECT run_id FROM runs ORDER BY created_at DESC, rowid DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else None

    def list_runs(self) -> list[tuple[str, RunMetrics]]:
        rows = self._conn.execute(
            "SELECT run_id, metrics_json FROM runs ORDER BY created_at DESC"
        ).fetchall()
        return [(run_id, RunMetrics.model_validate_json(m)) for run_id, m in rows]

    def set_baseline(self, run_id: str) -> None:
        self.get_run(run_id)  # valida existencia
        with self._conn:
            self._conn.execute(
                "INSERT INTO meta VALUES ('baseline', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (run_id,),
            )

    def baseline_run_id(self) -> str | None:
        row = self._conn.execute("SELECT value FROM meta WHERE key = 'baseline'").fetchone()
        return row[0] if row else None

    def failed_cases(self, run_id: str) -> list[CaseResult]:
        rows = self._conn.execute(
            "SELECT result_json FROM case_results WHERE run_id = ?", (run_id,)
        ).fetchall()
        results = [CaseResult.model_validate_json(r[0]) for r in rows]
        return [r for r in results if not r.category_correct]

    def export_run_json(self, run_id: str, path: str | Path) -> None:
        """Exporta métricas a JSON plano (útil para versionar el baseline en git)."""
        Path(path).write_text(
            json.dumps(self.get_run(run_id).model_dump(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
