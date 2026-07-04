# Plan 001 — Pipeline de detección de regresiones

> Fase AI-DLC: **Construction (diseño)** · Deriva de spec.md aprobado

## Stack y decisiones
| Decisión | Elección | Por qué |
|---|---|---|
| Lenguaje | Python 3.12 + uv | estándar ML, lockfile reproducible |
| Contratos | Pydantic v2 | validación en boundaries (constitution §2) |
| Storage | SQLite | zero-infra, portable, suficiente para runs |
| Proveedores | anthropic + google-genai tras `LLMClient` Protocol | comparar modelos sin tocar el motor |
| CLI | Typer + Rich | DX de producción, exit codes para CI |
| CI | GitHub Actions | corre en cada PR, free tier |
| Alertas | Slack incoming webhook (urllib) | lo que usan equipos reales, sin dependencia extra |

## Arquitectura
```
prompts/*.yaml ──> prompt_loader ──┐
datasets/*.jsonl ─> dataset ───────┼──> evaluator (ThreadPool) ──> RunMetrics + CaseResults
providers/{anthropic,gemini,fake} ─┘            │
                                                v
regression.yaml ─> regression.compare <── baseline.RunStore (SQLite)
                          │
                          ├─> report (markdown/JSON, comentario de PR)
                          └─> alerting (Slack) + exit code para CI
```

## Modelo de datos
- `PromptConfig`: id, version, system, few_shots, params; `fingerprint` = sha256 del contenido.
- `GoldenCase`: id, text, expected_category, expected_urgency, expected_difficulty, lang.
- `CaseResult` / `RunMetrics`: ver evaluator.py (accuracy global + slices, costo, p50/p95).
- SQLite: `runs(run_id, created_at, metrics_json)`, `case_results`, `meta(baseline)`.

## Contratos
- `LLMClient.complete(prompt, *, system, model, max_tokens) -> LLMResponse`
- `run_eval(cases, prompt_config, client, model, dataset_fp) -> (RunMetrics, list[CaseResult])`
- `compare(baseline, current, thresholds) -> list[Finding]`; `is_regression(findings) -> bool`
- CLI: `regdetect run|compare|set-baseline|runs` (compare sale con 1 si hay regresión).

## Estrategia de testing
- Unitarios con `FakeClient` (responder programable): loader, dataset, evaluator, regression,
  store, report. Sin red, corren en CI.
- Integración `-m llm`: 5 casos fáciles contra claude-haiku-4-5, asserts laxos (accuracy ≥ 0.8).
- E2E manual: correr con `--fake`, fijar baseline, degradar el prompt (v2 rota), verificar exit 1.

## Riesgos técnicos
- No determinismo → umbrales con margen (5% global, 10% slice).
- Rate limits en CI → concurrencia 4, dataset de 60 casos con Haiku (≈ segundos, centavos).
