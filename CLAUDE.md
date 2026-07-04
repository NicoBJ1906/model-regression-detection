# model-regression-detection

CI/CD para prompts: evalúa el clasificador de emails contra un golden dataset y detecta
regresiones vs baseline. Proyecto 1 del portafolio (base: D:\Proyects\ai-project-template).

## Metodología
- spec → plan → tasks en `specs/001-regression-pipeline/`. Constitution en
  `.specify/memory/constitution.md` — leerla antes de proponer cambios de diseño.
- Cambios al prompt = nueva versión YAML en `prompts/email_classifier/` (nunca editar v1 in place).
- El golden dataset se edita SOLO a mano; jamás generarlo con un LLM.

## Comandos
- `uv run pytest` — unitarios sin red (FakeClient). Deben pasar siempre.
- `uv run pytest -m llm` — integración real (Haiku). Solo bajo demanda.
- `uv run ruff check . && uv run ruff format .`
- `uv run regdetect run|compare|set-baseline|runs` — CLI principal.

## Convenciones
- Salidas LLM siempre parseadas a Pydantic (`ClassificationResult`); parse errors son métrica,
  no excepción.
- Precios/modelos solo en `providers/registry.py`. Default dev: `claude-haiku-4-5`.
- `compare` con exit 1 = regresión (así bloquea CI). Findings `warn` no bloquean.
- Credenciales por `.env` (ver `.env.example`).
