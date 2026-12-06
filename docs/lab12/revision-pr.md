# Revisión del Pull Request #3 (E4 — IA vs. Revisión Humana)

- **Pull Request:** #3 (`lab12-paul` → `main`) — *HU-12: Estimar la hora de llegada al paradero*
- **Autor:** Deivick Paul Eddi Chavez Cuno
- **Revisor humano:** Mathias Dario Davila Flores
- **Asistente de revisión automática:** Google Antigravity (modo agente)
- **Diff revisado:** `git diff main...HEAD` (6 archivos: `src/consultas/estimador_llegada.py`, `tests/test_hu12_llegada.py`, `.github/workflows/calidad.yml`, `.github/prompts/implementar-tarea.prompt.md`, `.claude/commands/implementar-tarea.md`, `docs/lab12/sesion-ia.md`)

---

## 1. Lista de verificación (`calidad/revision_pr.md`) con evidencia

- [x] **El cambio implementa SOLO la tarea pedida y coincide con `specs/hu-12/spec.md`:** cubre los 5 escenarios Gherkin (normal `EN_CAMINO`, bus pasado `YA_PASO`, GPS sin datos/obsoleto > 60s `SIN_DATOS_GPS`, bus detenido `DETENIDO` y validaciones/saneamiento) sin agregar APIs externas, persistencia ni LLM.
- [x] **Las pruebas se escribieron antes (TDD) y fallaban; ninguna prueba existente fue modificada:** commit `af8e039` (`E3-T1`) creó `tests/test_hu12_llegada.py` con 14 fallos en rojo (`ModuleNotFoundError`) antes de existir `src/consultas/estimador_llegada.py`; no se modificaron `tests/test_hu12_llegada.py` ni pruebas previas.
- [x] **Reutiliza funciones del proyecto en lugar de duplicar reglas de negocio:** importa y delega en `FabricaEstrategiasETA` y `calcular_eta_a_paradero()` de `src/consultas/estrategias_eta.py`, y respeta el umbral `> 60 s` de HU-03 (`docs/design/historia.md`).
- [x] **Respeta `.importlinter` (`FF-01` capas y `FF-02` puertos/dominio puro sin SDKs externos):** `import-linter` reporta `2 kept, 0 broken` sobre 21 archivos; no importa `servicio`, `externos`, `antes` ni `proveedores_gps`.
- [x] **Ninguna dependencia nueva fuera de `calidad/dependencias_aprobadas.txt`:** `estimador_llegada.py` solo importa `datetime` y `src.consultas.estrategias_eta`.
- [x] **Sin `shell=True`, `eval`, `exec`, `pickle` con datos externos, rutas o SQL armados con datos externos, ni secretos o datos personales reales:** Bandit reporta `0` hallazgos y la compuerta de secretos `0` coincidencias; usa placas y paraderos ficticios.
- [x] **El equipo entiende y puede explicar cada línea:** funciones cortas, tipadas y puras (`_sanear_texto`, `_validar_coordenadas`, `_validar_entradas`, `_formatear_hora_llegada`, `_respuesta`, `_evaluar_casos_borde`, `estimar_hora_llegada`).
- [x] **Compuertas de calidad (`python calidad/verificar.py`, `lint-imports`, `pytest`) en verde:** 7/7 compuertas aprobadas (98 % cobertura), `FF-01`/`FF-02` en verde y 38/38 pruebas pasando.
- [x] **El commit incluye la trazabilidad de asistencia de IA:** todos los commits de `E3-T1` a `E3-T5` y `E4` incluyen `Asistencia-IA: Google Antigravity (modo agente)`.

---

## 2. Hallazgos de la revisión automática (IA)

| # | Ubicación | Severidad | Hallazgo | Estado |
|---|-----------|-----------|----------|--------|
| IA-1 | `src/consultas/estimador_llegada.py:31-42` | Menor | `_validar_entradas` no rechazaba `posicion_paradero_km < 0` ni `antiguedad_gps_seg < 0`, permitiendo valores físicamente inválidos sin `ValueError`. | **Corregido** |
| IA-2 | `src/consultas/estimador_llegada.py:45-48` | Menor | `_formatear_hora_llegada` usaba `timedelta(minutes=eta_minutos)` directo, truncando fracciones de minuto (ej. `8.7` min → `:08` en vez de `:09`) al formatear `"%H:%M"`. | **Corregido** (`round(eta_minutos)`) |
| IA-3 | `src/consultas/estimador_llegada.py:109-120` | Falso positivo / Fuera de alcance | La IA sugirió integrar `estimar_hora_llegada` dentro de `ServicioConsultas` (`servicio.py`) con `ConectaGpsAdapter` y `PublicadorEventos` para emitir alertas `viaje_anomalo`. | **Descartado**: viola `## Fuera de alcance` de `specs/hu-12/spec.md` y rompería el diseño de módulo puro de `specs/hu-12/plan.md`. |

---

## 3. Hallazgos de la revisión humana (Mathias Davila)

| # | Ubicación | Enfoque | Observación | Estado |
|---|-----------|---------|-------------|--------|
| H-1 | `src/consultas/estimador_llegada.py:9-10` | Dominio RutaSIT Arequipa | Los límites geográficos (`lat` `[-16.60, -16.20]`, `lon` `[-71.75, -71.35]`) cubren correctamente el área metropolitana de Arequipa (Cercado, Cayma, Yanahuara, Socabaya) y el umbral `60 s` es consistente con HU-03. | **Validado** |
| H-2 | `src/consultas/estimador_llegada.py:109-120` | Claridad y mantenibilidad | El docstring de `estimar_hora_llegada` era demasiado breve; convenía documentar explícitamente los 4 estados posibles (`EN_CAMINO`, `YA_PASO`, `SIN_DATOS_GPS`, `DETENIDO`) y cuándo lanza `ValueError`. | **Corregido** |
| H-3 | `src/consultas/estimador_llegada.py:4` | ADR-001 / `.importlinter` | Se confirmó manualmente que no hay ciclos hacia `src.consultas.servicio` ni imports prohibidos (`externos`, `antes`), y que `tests/test_hu12_llegada.py` no fue modificado tras `E3-T1`. | **Validado** |

---

## 4. Comparativa: Revisión Automática (IA) vs. Revisión Humana

| Aspecto | Revisión Automática (IA) | Revisión Humana (Mathias) |
|---|---|---|
| **Coincidencias** | Ambos verificaron cumplimiento de `specs/hu-12/spec.md`, saneamiento `= + - @`, ausencia de secretos y respeto a `.importlinter`. | Coincidió en los mismos criterios de seguridad, arquitectura y no modificación de pruebas. |
| **Detectado solo por la IA** | Valores negativos no validados en `posicion_paradero_km` / `antiguedad_gps_seg` y truncamiento de minutos en `strftime("%H:%M")`. | — |
| **Detectado solo por la persona** | — | Pertinencia geográfica de las coordenadas de Arequipa, coherencia semántica con HU-03 y necesidad de documentar los 4 estados en el docstring público. |
| **Falsos positivos** | Sugerencia de acoplar `estimador_llegada` a `ServicioConsultas` y `PublicadorEventos` (fuera de alcance en `spec.md`). | Descartó la sugerencia fuera de alcance usando el contexto de `specs/hu-12/spec.md` y `plan.md`. |

---

## 5. Correcciones aplicadas y verificación final

1. Se validaron `posicion_paradero_km < 0` y `antiguedad_gps_seg < 0` en `_validar_entradas()` (`ValueError`).
2. Se aplicó `round(eta_minutos)` en `_formatear_hora_llegada()`.
3. Se amplió el docstring de `estimar_hora_llegada()` documentando los 4 estados y `ValueError`.
4. **No** se modificó `tests/test_hu12_llegada.py`.

**Estado final tras las correcciones:**
- `python calidad/verificar.py src.consultas.estimador_llegada`: **7/7 compuertas aprobadas** (14/14 pasan, 98 % cobertura, Ruff 0, Bandit 0, Radon B CC=7, Secretos 0).
- `import-linter`: **2 contratos cumplidos, 0 rotos** (`FF-01` y `FF-02` KEPT).
- `python -m pytest -v tests/test_hu12_llegada.py tests/test_fitness.py tests/test_comportamiento.py tests/test_patrones.py tests/test_generador_prompts.py`: **38 passed in 0.20s**.
