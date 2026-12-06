# Tareas · HU-12 — Estimar la hora de llegada al paradero

Flujo estricto SDD + TDD: una tarea a la vez, verificando rojo antes de verde.

- [ ] **T1. Escribir la suite de pruebas en `tests/test_hu12_llegada.py` (ROJO)**  
  Cubrir los 5 escenarios Gherkin (estimación normal, bus que ya pasó, GPS sin datos/obsoleto > 60s, bus detenido con velocidad 0, validaciones de seguridad y saneamiento), soportando la variable de entorno `MODULO` (por defecto `src.consultas.estimador_llegada`) para permitir la comparación borrador vs final en E5. Verificar que las pruebas fallan antes de implementar.

- [ ] **T2. Implementar el núcleo normal de `src/consultas/estimador_llegada.py` (VERDE parcial)**  
  Crear el módulo respetando `.importlinter` (FF-01/FF-02), reutilizando `calcular_eta_a_paradero()` y `FabricaEstrategiasETA` de `src/consultas/estrategias_eta.py`, e implementar `_formatear_hora_llegada()` para retornar `estado="EN_CAMINO"`, `eta_minutos` y `hora_llegada` en formato `"HH:MM"`.

- [ ] **T3. Implementar manejo de casos borde obligatorios**  
  Agregar soporte explícito para:
  - Bus que ya pasó el paradero (`posicion_bus_km > posicion_paradero_km` → `YA_PASO`, `eta_minutos=0.0`, `hora_llegada=None`).
  - GPS sin datos o señal obsoleta (`posicion_bus_km is None` o `velocidad_kmh is None` o `antiguedad_gps_seg > 60` → `SIN_DATOS_GPS`, `eta_minutos=None`, `hora_llegada=None`).
  - Bus detenido (`velocidad_kmh == 0` → `DETENIDO`, sin `ZeroDivisionError`).

- [ ] **T4. Implementar validaciones de seguridad y verificar 7/7 compuertas**  
  Implementar `_validar_entradas()` (velocidad negativa o `> 120 km/h`, coordenadas fuera de Arequipa, placa/paradero vacíos) y `_sanear_texto()` (prefijo `'` ante `=`, `+`, `-`, `@`). Ejecutar `python calidad/verificar.py src.consultas.estimador_llegada tests/test_hu12_llegada.py` y asegurar **7/7 compuertas aprobadas**.

- [ ] **T5. Actualizar CI y ejecutar verificación integral sin regresiones**  
  Actualizar `.github/workflows/calidad.yml` para apuntar a `src.consultas.estimador_llegada` con `tests/test_hu12_llegada.py`, y verificar en verde `python -m pytest -q tests`, `lint-imports` y `python calidad/verificar.py src.consultas.estimador_llegada tests/test_hu12_llegada.py`.
