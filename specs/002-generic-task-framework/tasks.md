# Tasks 002 — Framework de tareas genérico + WhatsApp intent

> Fase AI-DLC: **Construction (ejecución)**

## Fase 1 — Dataset y prompt genéricos
- [x] T1.1 `GoldenCase` genérico (`input`, `expected: dict`, `expected_difficulty`, `lang`)
- [x] T1.2 `PromptConfig` gana campo `task: str`

## Fase 2 — Paquete `tasks/`
- [x] T2.1 `tasks/base.py`: dataclass `Task` (task_id, output_model, slice_fields, fake_responder)
- [x] T2.2 `tasks/email_classifier.py`: migra `ClassificationResult` desde `feature.py`
- [x] T2.3 `tasks/whatsapp_intent.py`: `IntentResult` (intent + direccion_nueva) + fake_responder
- [x] T2.4 `tasks/registry.py`: `get_task(task_id)`
- [x] T2.5 `evaluate_case()` genérico reemplaza `classify_email()`; elimina `feature.py`

## Fase 3 — Motor y regresión
- [x] T3.1 `evaluator.py`: `CaseResult`/`RunMetrics` genéricos, `per_slice` vía `Task.slice_fields`
- [x] T3.2 `regression.py`: `per_category` → `per_slice`

## Fase 4 — CLI y datos del segundo caso de uso
- [x] T4.1 `cli.py`: `--task` opcional, resuelve fake_responder por tarea
- [x] T4.2 `prompts/whatsapp_intent/v1.yaml`
- [x] T4.3 `datasets/whatsapp_intent_v1.jsonl` (≥30 casos escritos a mano)

## Fase 5 — Tests
- [x] T5.1 Actualizar `conftest.py`, `test_dataset.py`, `test_regression.py`, `test_prompt_loader.py`
- [x] T5.2 `test_task_whatsapp_intent.py` (mismo patrón que los de email)

## Fase 6 — Documentación
- [x] T6.1 `README.md`: framework genérico, 2 ejemplos, cómo agregar una tarea

## Verificación end-to-end
- [x] `uv run pytest` en verde (sin red), ambas tareas
- [x] `regdetect run --fake` para `email_classifier` y `whatsapp_intent`
- [x] Ciclo baseline → regresión deliberada → `regdetect compare` exit 1 en `whatsapp_intent`
- [ ] Pendiente (bloqueado por cuota/API key): corrida real con modelo real para ambas tareas
