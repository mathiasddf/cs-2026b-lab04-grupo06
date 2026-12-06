# Registro de sesión TDD asistida por IA — HU-12 (RutaSIT Arequipa)

Historia: **HU-12 · Estimar la hora de llegada al paradero**  
Rama: `lab12-paul`  
Asistente: **Google Antigravity (modo agente)**

---

## T1 — Pruebas de aceptación y seguridad en ROJO (`tests/test_hu12_llegada.py`)
- **Prompt / instrucción usada:** Crear `.github/prompts/implementar-tarea.prompt.md`, `.claude/commands/implementar-tarea.md` y escribir en `tests/test_hu12_llegada.py` las pruebas de los 5 escenarios de `specs/hu-12/spec.md` con soporte para `MODULO` por variable de entorno, verificando que fallen antes de crear código de producción.
- **Resumen de respuesta de la IA:** Se crearon los prompts reutilizables del equipo y 14 casos de prueba (`test_estimacion_normal_flujo_libre`, `test_estimacion_normal_hora_punta_y_cruce_medianoche`, `test_bus_ya_paso_el_paradero`, `test_gps_sin_datos_o_senal_obsoleta` x3, `test_bus_detenido_sin_division_por_cero`, `test_validacion_seguridad_entradas_invalidas` x6 y `test_saneamiento_inyeccion_formulas`).
- **Salida de pruebas (ROJO):**
  - `python -m pytest -q tests/test_hu12_llegada.py`: **14 failed in 0.21s** (`ModuleNotFoundError: No module named 'src.consultas.estimador_llegada'`, código de salida `1`).
- **Decisión del equipo:** **Aceptada** — las pruebas cubren todos los escenarios Gherkin y fallan en rojo antes de existir `src/consultas/estimador_llegada.py`.

---

## T2 — Núcleo del estimador reutilizando estrategias ETA (`src/consultas/estimador_llegada.py`)
- **Prompt / instrucción usada:** Implementar SOLO la tarea T2: crear `src/consultas/estimador_llegada.py` con `estimar_hora_llegada` y `_formatear_hora_llegada`, reutilizando `FabricaEstrategiasETA` y `calcular_eta_a_paradero()` de `src/consultas/estrategias_eta.py`.
- **Resumen de respuesta de la IA:** Se implementó el cálculo normal (`EN_CAMINO`) delegando el algoritmo de ETA a `FabricaEstrategiasETA` y `calcular_eta_a_paradero()`.
- **Salida de pruebas y compuertas (progreso parcial):**
  - `python -m pytest -q tests/test_hu12_llegada.py`: **2 passed, 12 failed** (pasan los 2 escenarios normales de T2; fallan los de T3/T4).
  - `python calidad/verificar.py src.consultas.estimador_llegada`: **6/7 compuertas aprobadas** (solo falla `Pruebas (pytest)` por los 12 casos pendientes de T3/T4; Cobertura 100 %, Ruff 0, Bandit 0, Radon A CC=1, Secretos 0).
- **Decisión del equipo:** **Aceptada** — reutiliza correctamente `src/consultas/estrategias_eta.py` sin duplicar lógica ni violar `.importlinter`.

---

## T3 — Casos borde obligatorios (`src/consultas/estimador_llegada.py`)
- **Prompt / instrucción usada:** Implementar SOLO la tarea T3: agregar `_evaluar_casos_borde` para manejar bus que ya pasó el paradero (`YA_PASO`), GPS sin datos o señal obsoleta > 60 s (`SIN_DATOS_GPS`) y bus detenido con velocidad `0.0` (`DETENIDO`) sin `ZeroDivisionError`.
- **Resumen de respuesta de la IA:** Se extrajo `_evaluar_casos_borde` y `_respuesta` para mantener baja complejidad y responder tempranamente ante los 3 casos borde.
- **Salida de pruebas y compuertas:**
  - `python -m pytest -q tests/test_hu12_llegada.py`: **7 passed, 7 failed** (pasan todos los escenarios de flujo normal y casos borde; solo fallan los 7 casos de seguridad/saneamiento de T4).
  - `python calidad/verificar.py src.consultas.estimador_llegada`: **6/7 compuertas aprobadas** (Cobertura 100 %, Ruff 0, Bandit 0, Radon B CC=6, Secretos 0).
- **Decisión del equipo:** **Corregida/aceptada** — se verificó que la regla `> 60 s` coincida con HU-03 y que la comprobación de `SIN_DATOS_GPS` preceda a `YA_PASO` y `DETENIDO` para evitar comparaciones con `None`.

---

## T4 — Validaciones de seguridad y 7/7 compuertas (`src/consultas/estimador_llegada.py`)
- **Prompt / instrucción usada:** Implementar SOLO la tarea T4: agregar `_validar_entradas`, `_validar_coordenadas` y `_sanear_texto` para validar rangos físicos (`[0, 120]` km/h), coordenadas de Arequipa, campos obligatorios y saneamiento de prefijos `= + - @`, logrando 7/7 compuertas en `calidad/verificar.py`.
- **Resumen de respuesta de la IA:** Se implementaron las validaciones de entrada y saneamiento antes de evaluar casos borde, sin modificar `tests/test_hu12_llegada.py`.
- **Salida de pruebas y compuertas (7/7 EN VERDE):**
  - `python -m pytest -q tests/test_hu12_llegada.py`: **14 passed in 0.03s**.
  - `python calidad/verificar.py src.consultas.estimador_llegada`: **7/7 compuertas aprobadas**:
    * `[PASA]` Dependencias aprobadas: 2 importaciones aprobadas
    * `[PASA]` Pruebas (pytest): 14 pasan, 0 fallan
    * `[PASA]` Cobertura: 100 % (mínimo 85 %)
    * `[PASA]` Ruff (estilo y errores): 0 hallazgo(s)
    * `[PASA]` Bandit (seguridad): sin hallazgos
    * `[PASA]` Radon (complejidad): máximo B (CC=6)
    * `[PASA]` Secretos en el código: 0 posible(s) secreto(s)
- **Decisión del equipo:** **Aceptada** — todas las compuertas pasaron al primer intento con 100 % de cobertura y 0 hallazgos.

---

## T5 — Integración en CI y verificación de no-regresión (`.github/workflows/calidad.yml`)
- **Prompt / instrucción usada:** Actualizar `.github/workflows/calidad.yml` para ejecutar `python calidad/verificar.py src.consultas.estimador_llegada` y verificar la suite completa sin regresiones (`pytest`, `lint-imports`, `verificar.py`).
- **Resumen de respuesta de la IA:** Se actualizó el paso final de `.github/workflows/calidad.yml` para validar `src.consultas.estimador_llegada`.
- **Salida de verificación integral:**
  - `python calidad/verificar.py src.consultas.estimador_llegada`: **7/7 compuertas aprobadas** (14 pasan, 0 fallan, 100 % cobertura).
  - `lint-imports`: **2 contratos cumplidos, 0 rotos** (`FF-01` y `FF-02` KEPT, 21 archivos analizados).
  - `python -m pytest -q tests`: **47 passed in 0.18s** (33 pruebas existentes + 14 nuevas de HU-12).
- **Decisión del equipo:** **Aceptada** — listo para abrir PR #3 (sin mergear hasta completar E4).
