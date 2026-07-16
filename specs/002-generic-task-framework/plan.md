# Plan 002 — Framework de tareas genérico + WhatsApp intent

> Fase AI-DLC: **Construction (diseño)** · Deriva de spec.md aprobado

## Stack y decisiones

| Decisión | Elección | Por qué |
|---|---|---|
| Abstracción de dominio | `Task` (dataclass simple, sin Protocol) con `output_model` + `slice_fields` | mínimo necesario; mismo espíritu que `providers/registry.py` |
| Registro de tareas | `dict[str, Task]` en `tasks/registry.py` | mismo patrón ya validado en `providers/registry.py` |
| Dataset genérico | `expected: dict[str, str]` en vez de campos fijos | permite cualquier schema de salida sin tocar `GoldenCase` |
| Fake responders | uno por módulo de tarea (`tasks/<x>.py::fake_responder`) | mantiene `--fake` sin red y sin acoplar el CLI a los dominios |
| Segundo caso de uso | `whatsapp_intent` (confirmación de pedido COD) | reusa dominio conocido (Shopi Bot / n8n), datos sintéticos, valor de negocio real |

## Arquitectura (post-cambio)

```
prompts/<task>/*.yaml ──> prompt_loader (PromptConfig.task) ──┐
datasets/*.jsonl ────────> dataset (GoldenCase genérico) ─────┼──> evaluator ──> RunMetrics + CaseResults
tasks/registry.py (Task: output_model, slice_fields) ─────────┤        (usa Task.output_model / slice_fields)
providers/{anthropic,gemini,fake} ─────────────────────────────┘
                                                v
regression.yaml ─> regression.compare (per_slice) <── baseline.RunStore (SQLite)
```

## Modelo de datos (cambios)

- `GoldenCase`: `id`, `input: str`, `expected: dict[str, str]`, `expected_difficulty`, `lang`.
- `PromptConfig`: agrega `task: str` (task_id).
- `Task`: `task_id: str`, `output_model: type[BaseModel]`, `slice_fields: list[str]`,
  `fake_responder: Callable[[str], str]`.
- `CaseResult`: `expected: dict`, `predicted: dict | None`, `field_correct: dict[str, bool]`,
  `all_correct: bool`, `parse_error`, `difficulty`, `cost_usd`, `latency_ms`.
- `RunMetrics`: `per_slice: dict[str, float]` (clave `"campo=valor"`) reemplaza `per_category`.

## Contratos

- `Task.output_model.model_validate(json_obj) -> BaseModel` — igual patrón que `ClassificationResult` hoy.
- `evaluate_case(text, prompt_config, task, client, model) -> CaseOutcome` (reemplaza `classify_email`).
- `run_eval(cases, prompt_config, task, client, model, dataset_fp) -> (RunMetrics, list[CaseResult])`
  — firma gana el parámetro `task`.
- `compare(baseline, current, thresholds) -> list[Finding]` — sin cambios de firma, cambia la clave
  interna `per_category`→`per_slice`.
- CLI: `regdetect run --prompt --dataset [--task] [--model] [--fake]` — `--task` opcional, default
  = `prompt_config.task`.

## Estrategia de testing

- Unitarios con `FakeClient`: se actualizan fixtures de `email_classifier` al nuevo shape de
  `GoldenCase`/`CaseResult`; se agregan equivalentes para `whatsapp_intent` (mismo patrón, otro
  `task_id`).
- Regresión: test que introduce una tarea con un prompt "roto" a propósito y confirma que
  `is_regression()` da `True` — corrido para ambas tareas (no solo email).
- E2E manual (verificación del plan padre): `--fake` para las dos tareas + ciclo baseline/compare
  con regresión deliberada en `whatsapp_intent`.

## Riesgos técnicos

- Cambiar `GoldenCase` invalida cualquier `runs.db` previo con el schema viejo — aceptable, no hay
  baseline real en producción todavía (ver spec.md).
- Mantener `per_difficulty` sin cambios evita tocar dos conceptos a la vez (slice de dominio vs.
  dificultad, que es transversal a cualquier tarea).
