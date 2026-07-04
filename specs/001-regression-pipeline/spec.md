# Spec 001 — Pipeline de detección de regresiones para prompts

> Fase AI-DLC: **Inception** · Estado: aprobado (2026-07-03)

## Problema
Los equipos de IA cambian prompts y modelos en producción "a ciegas": editan un string, despliegan
y esperan que nada se rompa. No existe el equivalente a un test suite para prompts, así que las
regresiones de calidad se descubren cuando el usuario final las sufre.

## Objetivo
Un pipeline que, ante cualquier cambio de prompt o modelo, evalúe la feature LLM contra un golden
dataset verificado por humanos, compare contra un baseline y bloquee el merge (con alerta) si hay
regresión de calidad, costo o latencia.

## Historias de usuario
- Como ingeniero de IA, quiero que cada PR que toque un prompt corra una evaluación automática,
  para no desplegar regresiones a producción.
- Como líder técnico, quiero un reporte comparativo (accuracy global, por slice, costo, latencia)
  como comentario del PR, para aprobar cambios con evidencia.
- Como equipo, quiero una alerta en Slack cuando se detecta una regresión, para reaccionar rápido.

## Requisitos funcionales
- RF-1: Los prompts se versionan como archivos YAML (id, versión, system, few-shots, params).
- RF-2: El golden dataset es JSONL escrito a mano (≥60 casos), con categoría, urgencia y
  dificultad esperadas; incluye casos ambiguos, con typos y en ES/EN.
- RF-3: El motor de evaluación corre el dataset con concurrencia limitada y agrega métricas:
  accuracy global, accuracy por categoría y por dificultad, tasa de parse errors, costo total,
  latencia p50/p95.
- RF-4: Los runs se persisten (SQLite) y uno puede fijarse como baseline.
- RF-5: La comparación aplica umbrales configurables (regression.yaml): caídas de accuracy
  global/slice y parse errors bloquean (fail); costo y latencia advierten (warn).
- RF-6: Reporte en markdown (comentario de PR) y JSON; alerta a Slack vía webhook.
- RF-7: GitHub Actions corre la evaluación en PRs que tocan prompts/, datasets/ o regression.yaml
  y falla el job si hay regresión.

## Requisitos no funcionales
- RNF-1: Tests unitarios sin red (cliente fake); evaluación real solo con claude-haiku-4-5 o
  gemini-2.5-flash (costo < $0.05 por corrida completa).
- RNF-2: El golden dataset lo escribe y verifica un humano — nunca se genera con LLM.
- RNF-3: Multi-proveedor detrás de un contrato único (Anthropic + Gemini).

## Fuera de alcance
- UI web de resultados (se cubre en el proyecto prompt-ab-platform).
- Evaluación con LLM-as-judge (se cubre en llm-arbitration).
- Métricas de eval estándar tipo RAGAS/DeepEval (proyectos 2 y 3 del roadmap).

## Criterios de aceptación
- [x] `uv run pytest` en verde sin red.
- [x] `regdetect run --fake` produce métricas sobre los 60+ casos sin API keys.
- [x] Introducir una regresión deliberada en el prompt hace que `regdetect compare` salga con
      código ≠ 0 y el reporte la explique.
- [x] Workflow eval.yml comenta el reporte en el PR y bloquea merge en regresión.

## Riesgos y preguntas abiertas
- Variabilidad no determinista del LLM entre corridas → mitigar con umbrales tolerantes y
  dataset suficientemente grande.
- Precios de Gemini en registry deben verificarse periódicamente.
