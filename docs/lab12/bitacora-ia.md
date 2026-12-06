# Bitácora de interacciones con IA — Lab 12 (RutaSIT Arequipa, Grupo 06)

Registro de **6 interacciones reales** del ciclo E1–E6 con **Google Antigravity (modo agente)**, documentando prompts, respuestas, decisiones del equipo y **errores reales detectados** mediante TDD, compuertas automáticas y revisión humana.

---

## Interacción 1 — E1: Línea base de compuertas y configuración de CI
- **Fase / Tarea:** E1 — Contexto para la IA (`AGENTS.md`) y compuertas de calidad (`calidad/verificar.py`, `.github/workflows/calidad.yml`).
- **Integrante:** Paul Chavez (`lab12-paul`).
- **Herramienta:** Google Antigravity (modo agente).
- **Prompt resumido:** Ejecutar la línea base de `calidad/verificar.py` sobre módulos existentes de `src/consultas/`, documentarla en `docs/lab12/linea-base-e1.md` y validar que CI pase con `pytest` e `import-linter`.
- **Qué propuso la IA:** Midió `servicio` (5/7, cobertura 79 %, Ruff 5), `estrategias_eta` (6/7, cobertura 78 %) y `eventos` (7/7, cobertura 89 %), proponiendo `src.consultas.eventos` como objetivo inicial de CI en verde mientras se implementaba HU-12.
- **Decisión (aceptado / corregido / rechazado):** **Aceptado.** Se verificó `lint-imports` (`FF-01` y `FF-02` KEPT, 21 archivos) y `33 passed` en `pytest` antes de abrir el PR de E1.

---

## Interacción 2 — E3 (T1–T3): TDD estricto en rojo y casos borde de HU-12
- **Fase / Tarea:** E3-T1 a E3-T3 — Pruebas en rojo (`tests/test_hu12_llegada.py`) y casos borde en `src/consultas/estimador_llegada.py`.
- **Integrante:** Paul Chavez (`lab12-paul`).
- **Herramienta:** Google Antigravity (modo agente).
- **Prompt resumido:** Crear primero los 14 casos de prueba en `tests/test_hu12_llegada.py` según `specs/hu-12/spec.md` (verificando fallo en rojo) y luego implementar una tarea a la vez reutilizando `FabricaEstrategiasETA` y `calcular_eta_a_paradero()` con los casos borde `YA_PASO`, `SIN_DATOS_GPS` y `DETENIDO`.
- **Qué propuso la IA:** Generó las pruebas (`14 failed` por `ModuleNotFoundError`) y posteriormente extrajo `_evaluar_casos_borde()` y `_respuesta()` para mantener baja complejidad (`CC=6`).
- **Decisión (aceptado / corregido / rechazado):** **Corregido/aceptado.** El equipo verificó manualmente que la validación de `SIN_DATOS_GPS` (`> 60 s`, consistente con HU-03) se evaluara antes que `YA_PASO` y `DETENIDO` para evitar comparaciones con `None`.

---

## Interacción 3 — E4: Revisión automática (IA) vs. revisión humana del PR #3
- **Fase / Tarea:** E4 — Revisión cruzada de `src/consultas/estimador_llegada.py` y `tests/test_hu12_llegada.py`.
- **Integrante:** Mathias Davila (revisor humano) y Google Antigravity (revisor automático).
- **Herramienta:** Google Antigravity (modo agente).
- **Prompt resumido:** Revisar el diff de `lab12-paul` frente a `calidad/revision_pr.md`, `specs/hu-12/spec.md` y `.importlinter`, contrastando hallazgos de la IA contra la revisión humana.
- **Qué propuso la IA:** Reportó dos defectos reales menores (`IA-1` e `IA-2`) y sugirió adicionalmente acoplar `estimar_hora_llegada` con `ServicioConsultas` (`servicio.py`), `ConectaGpsAdapter` y `PublicadorEventos` (`IA-3`).
- **Decisión (aceptado / corregido / rechazado):** **Aceptado parcial y rechazado en parte.**
  - **Error real detectado #3 (aceptado y corregido):** `IA-1` detectó que `_validar_entradas()` no rechazaba `posicion_paradero_km < 0` ni `antiguedad_gps_seg < 0` con `ValueError`, e `IA-2` detectó que `_formatear_hora_llegada()` truncaba fracciones de minuto con `timedelta(minutes=eta_minutos)` en lugar de usar `round(eta_minutos)`. Se corrigieron ambos puntos y se amplió el docstring (`H-2`) **sin modificar ni relajar `tests/test_hu12_llegada.py`**.
  - **Error real detectado #2 — Falso positivo de la IA (rechazado):** La sugerencia `IA-3` de acoplar `estimador_llegada.py` a `ServicioConsultas` y `PublicadorEventos` fue **descartada por el revisor humano** al contrastar con la sección `## Fuera de alcance` de `specs/hu-12/spec.md` y el diseño de módulo puro en `.importlinter`.

---

## Interacción 4 — E5: Experimento de compuertas frente a código IA sin revisar
- **Fase / Tarea:** E5 — Borradores `borrador_ia/estimador_v0.py` y `borrador_ia/estimador_v1.py`, trazas JSON y gráfico `docs/lab12/img/compuertas_hu12.png`.
- **Integrante:** Mathias Davila (`lab12-mathias`).
- **Herramienta:** Google Antigravity (modo agente).
- **Prompt resumido:** Simular en `borrador_ia/estimador_v0.py` una salida rápida con prompt vago de una línea sin seguir `AGENTS.md` ni `spec.md`, y ejecutar `calidad/verificar.py` frente a `tests/test_hu12_llegada.py`.
- **Qué propuso la IA:** Generó `estimador_v0.py` (y `estimador_v1.py` corrigiendo solo dependencias) y el script `docs/lab12/generar_grafico_e5.py` para comparar `v0` vs. `v1` vs. `final`.
- **Decisión (aceptado / corregido / rechazado):** **Aceptado como evidencia de falla.**
  - **Error real detectado #1 (E5, `borrador_ia/estimador_v0.py`):** Con prompt vago, la IA omitió los casos borde (`YA_PASO`, `SIN_DATOS_GPS`, `DETENIDO`), no validó coordenadas de Arequipa ni rangos físicos, no saneó prefijos `= + - @`, introdujo dependencias no aprobadas (`os`, `requests`) y dejó una llamada `requests.get(..., verify=False)` sin `timeout` y complejidad `CC=15`. Fue bloqueado por `calidad/verificar.py` con **1/7 compuertas aprobadas** (Dependencias: falla; `pytest`: 0/14; Cobertura: 8 %; Ruff: 5; Bandit: `B113`, `B501`; Radon: `C`, `CC=15`), frente a **3/7** en `v1` y **7/7** en `src.consultas.estimador_llegada`.

---

## Interacción 5 — E5: Integración de Compuerta 8 de Arquitectura (`import-linter`)
- **Fase / Tarea:** E5 — Agregar `g_arquitectura()` en `calidad/verificar.py`.
- **Integrante:** Mathias Davila (`lab12-mathias`).
- **Herramienta:** Google Antigravity (modo agente).
- **Prompt resumido:** Incorporar la Compuerta 8 (`importlinter.cli.lint_imports()`) en `calidad/verificar.py` y verificar `8/8` compuertas en verde para `src.consultas.estimador_llegada`.
- **Qué propuso la IA:** Implementó `g_arquitectura()` verificando código de salida `0` para `FF-01` y `FF-02` y ejecutó la verificación local y en CI.
- **Decisión (aceptado / corregido / rechazado):** **Aceptado y verificado en CI.** Localmente en Windows, Smart App Control bloqueó el binario nativo `_rustgrimp` (`ImportError`), pero el equipo no eludió el control local y validó que el workflow `.github/workflows/calidad.yml` en `ubuntu-latest` (run `#12`, commit `93f5208`) aprobara las **8/8 compuertas** en verde.

---

## Interacción 6 — E6: Análisis de productividad y contraste con DORA 2025 / METR 2025
- **Fase / Tarea:** E6 — Tabla cruzada `docs/lab12/experimento.csv` y análisis `docs/lab12/experimento.md`.
- **Integrante:** Mathias Davila y Paul Chavez (`lab12-mathias`).
- **Herramienta:** Google Antigravity (modo agente).
- **Prompt resumido:** Consolidar el diseño cruzado (`T-A` y `T-B`, `con_ia` vs. `sin_ia`) en `docs/lab12/experimento.csv` y redactar `docs/lab12/experimento.md` en 10–15 líneas contrastando con DORA 2025 y METR 2025.
- **Qué propuso la IA:** Generó la tabla CSV (con valores simulados para el ejercicio tras solicitud explícita del integrante) y un análisis de 13 líneas que contrasta la ganancia aparente en tiempo (~15.0 vs. 20.5 min) con la necesidad de iterar (2–3 rondas) y revisar defectos.
- **Decisión (aceptado / corregido / rechazado):** **Aceptado con salvedad explícita.** La IA advirtió inicialmente que los tiempos no debían inventarse como mediciones reales; al confirmarse la simulación para completar E6, se documentaron explícitamente las 3 limitaciones (muestra pequeña, tareas distintas y efecto de aprendizaje) y la necesidad de compuertas.

---

## Resumen de errores reales detectados y mitigación
| # | Fase | Archivo / Contexto | Error o falso positivo detectado | Mecanismo que lo detectó |
|---|---|---|---|---|
| **Error 1** | E5 | `borrador_ia/estimador_v0.py` | Omisión de `YA_PASO`/`SIN_DATOS_GPS`/`DETENIDO`, sin validación ni saneamiento `= + - @`, imports `os`/`requests`, `verify=False` sin `timeout` y `CC=15` (1/7). | `calidad/verificar.py` (Dependencias, `pytest`, Cobertura, Ruff, Bandit, Radon). |
| **Error 2** | E4 | Revisión automática (IA-3) | Falso positivo: sugirió acoplar `estimador_llegada.py` a `ServicioConsultas` y `PublicadorEventos`. | Revisión humana contra `specs/hu-12/spec.md` (`Fuera de alcance`) y `.importlinter`. |
| **Error 3** | E4 | `src/consultas/estimador_llegada.py` | Faltaba validar `posicion_paradero_km < 0` y `antiguedad_gps_seg < 0` (`IA-1`) y `_formatear_hora_llegada` truncaba minutos (`IA-2`). | Revisión cruzada IA + humana; corregido sin modificar `tests/test_hu12_llegada.py`. |
