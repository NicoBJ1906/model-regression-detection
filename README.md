# model-regression-detection

**CI/CD para prompts** — detecta regresiones de calidad antes de que lleguen a usuarios.

Framework genérico que evalúa cualquier tarea LLM con salida JSON estructurada contra un golden
dataset verificado por humanos cada vez que cambia el prompt o el modelo, compara contra un
baseline y bloquea el merge si la calidad cae, con reporte en el PR y alerta a Slack.

Incluye dos tareas de ejemplo que prueban que el framework es plug-and-play, no un demo de un
solo uso:

| Tarea | Qué clasifica | Caso de negocio |
|---|---|---|
| `email_classifier` | categoría + urgencia de un email de soporte | triage de soporte e-commerce |
| `whatsapp_intent` | intención (confirma/cancela/cambia dirección/duda/otro) de la respuesta de un cliente | confirmación de pedidos contra-entrega (COD), mismo problema que resuelve en producción el workflow n8n `dropi-confirmacion-respuestas` de Shopi Bot |

## Arquitectura

```
prompts/<task>/*.yaml ──> prompt_loader (PromptConfig.task) ──┐
datasets/*.jsonl ────────> dataset (GoldenCase genérico) ─────┼──> evaluator ──> RunMetrics
tasks/registry.py (output_model, slice_fields por tarea) ──────┤
providers (anthropic/gemini/fake) ─────────────────────────────┘
                                                v
regression.yaml ──> compare (per_slice)  <── baseline (SQLite)
                       │
                       ├─> reporte markdown (comentario de PR) / JSON
                       └─> Slack + exit code (bloquea merge)
```

- Metodología spec-kit + AI-DLC: ver `specs/001-regression-pipeline/`,
  `specs/002-generic-task-framework/` y `.specify/memory/constitution.md`.
- Proveedores: Anthropic (`claude-haiku-4-5`, `claude-sonnet-5`) y Gemini
  (`gemini-2.5-flash/pro`) detrás del contrato `LLMClient`; precios en `providers/registry.py`.

## Cómo agregar una tarea nueva

Sin tocar el motor de evaluación, solo 3 archivos:

1. `prompts/<tarea>/v1.yaml` — prompt versionado con `task: <tarea>`.
2. `datasets/<tarea>_v1.jsonl` — casos con `input`, `expected: {...}` (dict libre) y `expected_difficulty`.
3. `src/regression_detector/tasks/<tarea>.py` — define un `Task` con:
   - `output_model`: schema Pydantic que valida el JSON de salida del LLM.
   - `slice_fields`: qué campos de `expected` se reportan por segmento.
   - `fake_responder`: heurística de juguete para correr `--fake` sin red/API keys.

   Y lo registras en `tasks/registry.py`.

## Quickstart

```bash
uv sync --all-groups
cp .env.example .env        # completar ANTHROPIC_API_KEY / GOOGLE_API_KEY

# Demo sin API keys (cliente fake por keywords)
uv run regdetect run --prompt prompts/email_classifier/v1.yaml \
                     --dataset datasets/golden_v1.jsonl --fake
uv run regdetect run --prompt prompts/whatsapp_intent/v1.yaml \
                     --dataset datasets/whatsapp_intent_v1.jsonl --fake

# Evaluación real (≈ $0.02 con Haiku)
uv run regdetect run --prompt prompts/email_classifier/v1.yaml \
                     --dataset datasets/golden_v1.jsonl --model claude-haiku-4-5

# Fijar baseline y comparar runs posteriores
uv run regdetect runs
uv run regdetect set-baseline <run_id>
uv run regdetect compare            # exit code 1 si hay regresión
```

## Tests

```bash
uv run pytest            # unitarios, sin red
uv run pytest -m llm     # integración real (Haiku, ~$0.005)
uv run ruff check .
```

## CI

- `ci.yml`: lint + tests en cada PR.
- `eval.yml`: en PRs que tocan `prompts/**`, `datasets/**` o `regression.yaml`, corre la
  evaluación real, comenta el reporte en el PR y falla si hay regresión.

## Umbrales (regression.yaml)

| Regla | Umbral | Severidad |
|---|---|---|
| Caída de accuracy global | > 5 pts | fail |
| Caída de accuracy por slice (dominio o dificultad) | > 10 pts | fail |
| Parse errors | > 5% | fail |
| Aumento de costo | > 50% | warn |
| Aumento de latencia p95 | > 100% | warn |
