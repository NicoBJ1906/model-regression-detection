# Tasks 001 — Pipeline de detección de regresiones

> Fase AI-DLC: **Construction (ejecución)**

## Fase 1 — Feature bajo prueba (Día 1–2)
- [x] T1.1 Contrato `LLMClient` + clientes Anthropic/Gemini/Fake + registry de precios
- [x] T1.2 `PromptConfig` Pydantic + loader YAML + fingerprint
- [x] T1.3 `classify_email` con parseo estricto a `ClassificationResult`
- [x] T1.4 Prompt v1 en `prompts/email_classifier/v1.yaml`

## Fase 2 — Golden dataset (Día 2–4)
- [x] T2.1 60+ casos escritos a mano (ES/EN, typos, ambiguos) con expected_difficulty
- [x] T2.2 Loader con validación de IDs únicos + fingerprint del archivo

## Fase 3 — Motor de evaluación (Día 4–7)
- [x] T3.1 `run_eval` con ThreadPool y métricas agregadas (global, slices, costo, p50/p95)
- [x] T3.2 `RunStore` SQLite: save/get/list, baseline, failed_cases, export JSON

## Fase 4 — Regresión + alertas
- [x] T4.1 Umbrales en `regression.yaml` + `compare` con findings fail/warn
- [x] T4.2 Reporte markdown/JSON
- [x] T4.3 Alerta Slack por webhook

## Fase 5 — CI/CD
- [x] T5.1 CLI `regdetect` (run / compare / set-baseline / runs) con exit codes
- [x] T5.2 `ci.yml` (lint+tests) y `eval.yml` (eval en PR + comentario + bloqueo)
- [x] T5.3 Dockerfile multi-stage

## Verificación end-to-end
- [x] Tests unitarios en verde (`uv run pytest`)
- [x] Lint limpio (`uv run ruff check .`)
- [x] Demo sin red: `regdetect run --fake` + `set-baseline` + regresión deliberada → exit 1
- [ ] Corrida real con claude-haiku-4-5 (`uv run pytest -m llm`) — requiere ANTHROPIC_API_KEY
- [ ] PR de prueba en GitHub tocando el prompt → workflow comenta y bloquea
