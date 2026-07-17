# 🛡️ model-regression-detection

> **CI/CD para prompts LLM** — detecta regresiones de calidad antes de que lleguen a tus usuarios.

[![CI](https://github.com/NicoBJ1906/model-regression-detection/actions/workflows/ci.yml/badge.svg)](https://github.com/NicoBJ1906/model-regression-detection/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Providers](https://img.shields.io/badge/LLM-Anthropic%20%7C%20Gemini-orange)

Cambiar un prompt en producción "a ciegas" es desplegar y rezar. Este framework trata los prompts
como código: cada cambio se evalúa automáticamente contra un **golden dataset** verificado por
humanos, se compara contra un **baseline** y, si la calidad cae, **el merge se bloquea** con un
reporte detallado en el PR y alerta a Slack.

---

## ✨ Qué hace

| Capacidad | Detalle |
|---|---|
| 🧪 **Evaluación automática** | Corre el dataset completo contra el LLM en cada cambio de prompt |
| 📊 **Métricas por segmento** | Accuracy global, por campo, por slice de dominio y por dificultad |
| 🚫 **Bloqueo de merges** | Exit code ≠ 0 + comentario en el PR si hay regresión (GitHub Actions) |
| 💰 **Telemetría de costo** | Tokens, USD y latencia p50/p95 de cada corrida |
| 🔌 **Multi-proveedor** | Anthropic y Gemini detrás de un contrato único (`LLMClient`) |
| 🧩 **Multi-tarea** | Agregar un caso de uso nuevo = 3 archivos, cero cambios al motor |

## 🎯 Tareas incluidas

El framework es genérico; incluye **dos casos de negocio reales** que prueban que es
plug-and-play y no un demo de un solo uso:

| Tarea | Qué clasifica | Caso de negocio |
|---|---|---|
| `email_classifier` | categoría + urgencia (60 casos ES/EN) | triage de soporte e-commerce |
| `whatsapp_intent` | intención: confirma / cancela / cambia dirección / duda (30 casos) | confirmación de pedidos contra-entrega (COD) por WhatsApp |

## 🏗️ Arquitectura

```
prompts/<task>/*.yaml ──> prompt_loader (PromptConfig.task) ──┐
datasets/*.jsonl ────────> dataset (GoldenCase genérico) ─────┼──> evaluator ──> RunMetrics
tasks/registry.py (output_model, slice_fields por tarea) ──────┤
providers (anthropic / gemini / fake) ─────────────────────────┘
                                                │
regression.yaml ──> compare (umbrales)  <── baseline (SQLite)
                       │
                       ├─> reporte markdown (comentario de PR) / JSON
                       └─> Slack + exit code (bloquea merge)
```

**Principios de diseño** (ver [constitución](.specify/memory/constitution.md)):
- Spec antes que código — metodología spec-kit + AI-DLC ([specs/](specs/))
- Pydantic v2 en todos los boundaries — las salidas del LLM nunca viajan como strings sueltos
- Tests sin red por defecto; integración real solo bajo demanda y con modelos baratos
- Toda llamada LLM registra modelo, tokens, costo y latencia

## 🚀 Quickstart

```bash
uv sync --all-groups
cp .env.example .env        # completar ANTHROPIC_API_KEY / GOOGLE_API_KEY

# Demo sin API keys (cliente fake por keywords)
uv run regdetect run --prompt prompts/email_classifier/v1.yaml \
                     --dataset datasets/golden_v1.jsonl --fake

uv run regdetect run --prompt prompts/whatsapp_intent/v1.yaml \
                     --dataset datasets/whatsapp_intent_v1.jsonl --fake

# Evaluación real (≈ $0.02 con Claude Haiku)
uv run regdetect run --prompt prompts/email_classifier/v1.yaml \
                     --dataset datasets/golden_v1.jsonl --model claude-haiku-4-5

# Ciclo de regresión
uv run regdetect runs                    # listar corridas
uv run regdetect set-baseline <run_id>   # fijar referencia
uv run regdetect compare                 # exit code 1 si hay regresión
```

### Ejemplo de reporte (comentario de PR)

```
| Métrica                     | Actual | Baseline |
|-----------------------------|--------|----------|
| Accuracy global             | 16.7%  | 66.7%    |
| Accuracy campo `intent`     | 16.7%  | 80.0%    |
| Errores de parseo           | 0.0%   | 0.0%     |

Veredicto
- [FAIL] accuracy_drop: Accuracy cayó 50.0% (66.7% → 16.7%); umbral 5.0%
- [FAIL] slice_accuracy_drop: intent=confirma cayó 83.3% → 0.0%; umbral 10.0%

Resultado: REGRESIÓN — bloquear merge.
```

## 🧩 Cómo agregar una tarea nueva

Sin tocar el motor de evaluación — solo 3 archivos:

1. **`prompts/<tarea>/v1.yaml`** — prompt versionado con `task: <tarea>`, system, few-shots.
2. **`datasets/<tarea>_v1.jsonl`** — casos con `text`, `expected: {...}` y `expected_difficulty`.
3. **`src/regression_detector/tasks/<tarea>.py`** — un `Task` con:
   - `output_model`: schema Pydantic que valida el JSON del LLM
   - `slice_fields`: campos de `expected` a reportar por segmento
   - `fake_responder`: heurística de juguete para `--fake` (demo/CI sin red)

   Y registrarlo en `tasks/registry.py`.

## 🧪 Tests y calidad

```bash
uv run pytest            # 30 unitarios, sin red (FakeClient)
uv run pytest -m llm     # integración real (Haiku, ~$0.005)
uv run ruff check .      # lint + reglas de seguridad
```

- **`ci.yml`** — lint + tests en cada PR.
- **`eval.yml`** — en PRs que tocan `prompts/**`, `datasets/**` o `regression.yaml`: corre la
  evaluación, comenta el reporte y falla si hay regresión.
- **Dockerfile** multi-stage para corridas reproducibles.

## ⚖️ Umbrales de regresión (`regression.yaml`)

| Regla | Umbral | Severidad |
|---|---|---|
| Caída de accuracy global | > 5 pts | 🔴 fail |
| Caída de accuracy por slice | > 10 pts | 🔴 fail |
| Parse errors | > 5% | 🔴 fail |
| Aumento de costo | > 50% | 🟡 warn |
| Aumento de latencia p95 | > 100% | 🟡 warn |

## 📁 Estructura

```
├── prompts/               # prompts versionados (YAML, inmutables por versión)
├── datasets/              # golden datasets JSONL escritos a mano
├── specs/                 # spec-kit: spec → plan → tasks por feature
├── src/regression_detector/
│   ├── tasks/             # contrato Task + una tarea por dominio + registry
│   ├── providers/         # LLMClient: Anthropic, Gemini, Fake + registry de precios
│   ├── evaluator.py       # motor: ThreadPool + métricas agregadas
│   ├── regression.py      # comparación contra baseline con umbrales
│   ├── baseline.py        # persistencia de runs en SQLite
│   └── cli.py             # regdetect run | compare | set-baseline | runs
└── tests/                 # 30 tests sin red + integración -m llm
```

## 📄 Licencia

[MIT](LICENSE) — © 2026 Nicolás Bejarano
