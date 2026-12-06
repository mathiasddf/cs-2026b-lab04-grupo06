# Tareas · HU-13 — Alertar desvío prolongado de unidad en ruta

Flujo estricto SDD + TDD: una tarea a la vez, verificando rojo antes de verde.

- [ ] **T1. Escribir la suite de pruebas en `tests/test_hu13_desvio.py` (ROJO)**  
  Cubrir los 5 escenarios Gherkin (`EN_CORREDOR`, `DESVIO_LEVE`, `DESVIO_PROLONGADO`, `SIN_DATOS_GPS`, validación de rangos/coordenadas de Arequipa y saneamiento `= + - @`) y confirmar que fallan antes de implementar.

- [ ] **T2. Implementar `evaluar_desvio_prolongado()` para casos normales y `SIN_DATOS_GPS`**  
  Crear `src/consultas/detector_desvio.py` respetando `.importlinter` (`FF-01`, `FF-02`) con detección de `SIN_DATOS_GPS` (`> 60 s` o `None`), `EN_CORREDOR` (`<= 0.002` grados), `DESVIO_LEVE` (`<= 120 s`) y `DESVIO_PROLONGADO` (`> 120 s`).

- [ ] **T3. Implementar validaciones de seguridad y verificar 8/8 compuertas**  
  Agregar `_validar_entradas()` y `_sanear_texto()`, ejecutar `python calidad/verificar.py src.consultas.detector_desvio tests/test_hu13_desvio.py` y comprobar **8/8 compuertas aprobadas**.

- [ ] **T4. Verificar no-regresión y revisión cruzada (`calidad/revision_pr.md`)**  
  Ejecutar `python -m pytest -q tests`, `lint-imports` y documentar la revisión humana en PR antes del merge.
