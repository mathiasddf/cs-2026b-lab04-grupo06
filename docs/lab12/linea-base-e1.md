# Línea base de compuertas de calidad — E1 (RutaSIT Arequipa)

Fecha: 2026-12-06  
Rama: `lab12-paul`  
Herramienta: `python calidad/verificar.py <modulo> tests`

## 1. Resultados sobre módulos existentes de `src/consultas/`

### `src.consultas.servicio` (5/7 compuertas aprobadas)
- `[PASA]` Dependencias aprobadas: 3 importaciones aprobadas
- `[PASA]` Pruebas (pytest): 33 pasan, 0 fallan
- `[FALLA]` Cobertura: 79 % (mínimo 85 %)
- `[FALLA]` Ruff (estilo y errores): 5 hallazgo(s)
- `[PASA]` Bandit (seguridad): sin hallazgos
- `[PASA]` Radon (complejidad): máximo B (CC=7)
- `[PASA]` Secretos en el código: 0 posible(s) secreto(s)

### `src.consultas.estrategias_eta` (6/7 compuertas aprobadas)
- `[PASA]` Dependencias aprobadas: 1 importaciones aprobadas
- `[PASA]` Pruebas (pytest): 33 pasan, 0 fallan
- `[FALLA]` Cobertura: 78 % (mínimo 85 %)
- `[PASA]` Ruff (estilo y errores): 0 hallazgo(s)
- `[PASA]` Bandit (seguridad): sin hallazgos
- `[PASA]` Radon (complejidad): máximo A (CC=3)
- `[PASA]` Secretos en el código: 0 posible(s) secreto(s)

### `src.consultas.eventos` (7/7 compuertas aprobadas — objetivo CI en E1)
- `[PASA]` Dependencias aprobadas: 1 importaciones aprobadas
- `[PASA]` Pruebas (pytest): 33 pasan, 0 fallan
- `[PASA]` Cobertura: 89 % (mínimo 85 %)
- `[PASA]` Ruff (estilo y errores): 0 hallazgo(s)
- `[PASA]` Bandit (seguridad): sin hallazgos
- `[PASA]` Radon (complejidad): máximo A (CC=2)
- `[PASA]` Secretos en el código: 0 posible(s) secreto(s)

## 2. Verificaciones arquitectónicas y de regresión existentes
- `import-linter` (`.importlinter`): **2 contratos cumplidos, 0 rotos** (`FF-01` y `FF-02` KEPT).
- `python -m pytest -v tests/test_fitness.py tests/test_comportamiento.py tests/test_patrones.py`: **20 passed** en 0.09s.
- `python -m pytest -q tests`: **33 passed** en 0.16s.

> Nota: El código legado de `src.consultas.servicio` y `src.consultas.estrategias_eta` se registra aquí únicamente como línea base de E1 y no se refactoriza en esta etapa. En `.github/workflows/calidad.yml` se valida `src.consultas.eventos` para mantener el CI en verde en E1 hasta incorporar el módulo nuevo de HU-12 en E3.
