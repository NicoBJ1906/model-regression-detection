# Spec 002 — Framework de tareas genérico + segundo caso de uso

> Fase AI-DLC: **Inception** · Estado: aprobado (2026-07-16)

## Problema

`regdetect` funciona, pero todo lo específico del dominio (categorías, campos esperados, parseo)
está hardcodeado en `feature.py` alrededor del caso "clasificador de emails". Un framework de
evaluación de prompts que solo sirve para un caso de uso no demuestra ser un framework — es un
script con nombre pretencioso. Para portafolio, y para uso real futuro (ej. Shopi Bot), necesita
soportar múltiples tareas LLM sin tocar el motor.

## Objetivo

Extraer lo específico del dominio a un concepto `Task` (schema de salida esperado + reglas de
slicing), generalizar dataset/evaluator/regression/cli para operar sobre cualquier `Task`, y
demostrarlo con un segundo caso de uso de negocio real: clasificar la **intención de una respuesta
de WhatsApp** en un flujo de confirmación de pedido contra-entrega (COD) — el mismo problema que
resuelve hoy en producción el workflow n8n `dropi-confirmacion-respuestas` de Shopi Bot.

## Historias de usuario

- Como ingeniero que agrega una tarea nueva, quiero escribir solo un prompt YAML, un dataset JSONL
  y un módulo `tasks/<nombre>.py` con el schema de salida, para no tocar el motor de evaluación.
- Como revisor del portafolio, quiero ver el mismo pipeline evaluando dos dominios distintos
  (emails y WhatsApp) para confirmar que la generalización no es solo teórica.
- Como dueño de Shopi Bot, quiero un ejemplo de evaluación de prompts aplicable al caso real de
  calificar respuestas de WhatsApp, con datos sintéticos representativos del patrón real.

## Requisitos funcionales

- RF-1: `GoldenCase` es genérico: `input: str`, `expected: dict[str, str]`, `expected_difficulty`,
  `lang` — sin campos fijos de un dominio particular.
- RF-2: Un `Task` declara `task_id`, el modelo Pydantic de salida esperada (`output_model`) y los
  campos de `expected` usados para accuracy por segmento (`slice_fields`).
- RF-3: `PromptConfig` referencia su `task` (task_id); el CLI resuelve la tarea desde el registry
  sin requerir `--task` explícito (aunque se puede pasar para sobrescribir).
- RF-4: El motor de evaluación (`run_eval`) no importa nada específico de un dominio — solo usa
  `Task.output_model` para parsear/validar y `Task.slice_fields` para agregar métricas por slice.
- RF-5: Se agrega la tarea `whatsapp_intent`: input = mensaje de WhatsApp del cliente; salida
  esperada = `intent` (`confirma|cancela|cambia_direccion|duda|otro`) + `direccion_nueva`
  (string o null). Dataset de ≥30 casos sintéticos escritos a mano (informal, typos, Colombia).
- RF-6: `--fake` sigue funcionando para ambas tareas (responder de juguete por tarea, sin red).

## Requisitos no funcionales

- RNF-1: Cero regresión funcional sobre la tarea `email_classifier` existente — mismos criterios
  de aceptación de la spec 001 siguen cumpliéndose tras la generalización.
- RNF-2: El dataset de `whatsapp_intent` lo escribe y verifica un humano — nunca generado por LLM
  (constitución RNF-2 heredada de spec 001), y usa datos **sintéticos**, no conversaciones reales
  de clientes de Bleximart.
- RNF-3: Tests unitarios siguen sin red por default; `-m llm` para integración real.

## Fuera de alcance

- Rediseñar `eval.yml` para correr ambas tareas automáticamente en cada PR (se selecciona la tarea
  manualmente por ahora).
- UI de comparación entre tareas.
- Slicing por más de un campo compuesto (ej. `categoría+dificultad` combinados en un solo slice).

## Criterios de aceptación

- [x] `uv run pytest` en verde sin red, para ambas tareas.
- [x] `regdetect run --prompt prompts/email_classifier/v1.yaml --dataset datasets/golden_v1.jsonl --fake`
      sigue funcionando igual que antes de la generalización.
- [x] `regdetect run --prompt prompts/whatsapp_intent/v1.yaml --dataset datasets/whatsapp_intent_v1.jsonl --fake`
      produce métricas correctas sobre la tarea nueva.
- [x] Ciclo baseline → regresión deliberada → `regdetect compare` sale con exit code 1 también en
      `whatsapp_intent` (prueba de que la generalización es real, no solo en el caso original).

## Riesgos y preguntas abiertas

- El slicing genérico (`per_slice`) pierde la semántica humana de "por categoría" en el reporte;
  se mitiga nombrando el slice como `campo=valor` en el markdown.
- Verificar que el cambio de `GoldenCase` no rompe el fingerprint de datasets ya usados como
  baseline (los baseline previos con el schema viejo quedan invalidados; es aceptable porque aún
  no hay baseline real fijado en producción).
