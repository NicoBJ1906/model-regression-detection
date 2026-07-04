# model-regression-detection

**CI/CD para prompts** — detecta regresiones de calidad antes de que lleguen a usuarios.

Evalúa una feature LLM (clasificador de emails de soporte) contra un golden dataset verificado
por humanos cada vez que cambia el prompt o el modelo, compara contra un baseline y bloquea el
merge si la calidad cae, con reporte en el PR y alerta a Slack.

## Arquitectura

```
prompts/*.yaml ──> prompt_loader ──┐
datasets/*.jsonl ─> dataset ───────┼──> evaluator ──> RunMetrics
providers (anthropic/gemini/fake) ─┘        │
regression.yaml ──> compare  <── baseline (SQLite)
                       │
                       ├─> reporte markdown (comentario de PR) / JSON
                       └─> Slack + exit code (bloquea merge)
```

- Metodología spec-kit + AI-DLC: ver `specs/001-regression-pipeline/` y
  `.specify/memory/constitution.md`.
- Proveedores: Anthropic (`claude-haiku-4-5`, `claude-sonnet-5`) y Gemini
  (`gemini-2.5-flash/pro`) detrás del contrato `LLMClient`; precios en `providers/registry.py`.

## Quickstart

```bash
uv sync --all-groups
cp .env.example .env        # completar ANTHROPIC_API_KEY / GOOGLE_API_KEY

# Demo sin API keys (cliente fake por keywords)
uv run regdetect run --prompt prompts/email_classifier/v1.yaml \
                     --dataset datasets/golden_v1.jsonl --fake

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
| Caída de accuracy por slice | > 10 pts | fail |
| Parse errors | > 5% | fail |
| Aumento de costo | > 50% | warn |
| Aumento de latencia p95 | > 100% | warn |
