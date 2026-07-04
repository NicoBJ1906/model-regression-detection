# Constitution — AI Portfolio Projects

Principios innegociables para todos los proyectos del portafolio (basado en spec-kit + AI-DLC).
Toda decisión de diseño o implementación debe respetarlos; si un cambio los viola, se detiene y se replantea.

## 1. Spec antes que código
Nada se implementa sin `specs/NNN-nombre/spec.md` (qué y por qué), `plan.md` (cómo) y `tasks.md`
(desglose accionable) aprobados. Cada fase (Inception → Construction → Operations, estilo AI-DLC)
requiere aprobación humana explícita antes de avanzar.

## 2. Tipado estricto en boundaries
Pydantic v2 en todos los límites del sistema: entrada de usuario, respuestas de LLM, archivos de
configuración, APIs externas. Las salidas de LLM se parsean SIEMPRE a modelos tipados — nunca se
propagan strings sueltos. El código interno confía en sus invariantes; no se valida dos veces.

## 3. Tests en dos niveles
- **Unitarios** (default): sin red, LLM mockeado con `FakeClient`. `uv run pytest` debe pasar siempre.
- **Integración** (`@pytest.mark.llm`): consumen API real, se corren solo bajo demanda
  (`uv run pytest -m llm`) y usan los modelos más baratos (Haiku / Gemini Flash).

## 4. Toda llamada LLM es observable
Cada request registra: modelo, tokens in/out, costo USD, latencia ms. Persistencia en SQLite
(tabla `llm_calls` o equivalente del proyecto). Sin telemetría no hay optimización.

## 5. Credenciales solo por entorno
API keys en variables de entorno (`.env` local, ignorado por git; `.env.example` documenta las
requeridas). Prohibido hardcodear secretos o comitearlos.

## 6. Calidad automatizada
`ruff check` + `ruff format --check` + `pytest` en CI (GitHub Actions) en cada PR. CI en rojo
bloquea merge. Docker para reproducibilidad cuando el proyecto se sirve.

## 7. Costos bajo control
Desarrollo con modelos baratos (claude-haiku-4-5, gemini-2.5-flash). Modelos grandes solo en
evaluaciones finales deliberadas. El registry de modelos (`providers/registry.py`) es la única
fuente de verdad de precios.
