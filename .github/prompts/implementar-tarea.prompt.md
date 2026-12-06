---
description: Implementa UNA tarea de specs/<hu>/tasks.md con TDD y compuertas de calidad
---
Lee `AGENTS.md` y los archivos `specs/${input:hu}/spec.md`, `specs/${input:hu}/plan.md` y `specs/${input:hu}/tasks.md`.
Implementa SOLO la tarea `${input:tarea}`:
1. Respeta `.importlinter` (FF-01 capas en `src.consultas` sin ciclos hacia `servicio`, FF-02 dominio puro sin SDKs externos ni `externos`/`antes`).
2. Si la tarea es de pruebas, escríbelas primero y verifica que FALLAN (`python -m pytest`). Si es de código, escribe lo mínimo para que pasen reutilizando funciones existentes (`calcular_eta_a_paradero`, `FabricaEstrategiasETA`, etc.).
3. Ejecuta `python -m pytest -q tests` y `python calidad/verificar.py <modulo> [archivo_pruebas]`.
4. No agregues dependencias fuera de `calidad/dependencias_aprobadas.txt` ni modifiques pruebas existentes.
5. Resume archivos cambiados, por qué, salida de las compuertas y decisión del equipo en `docs/lab12/sesion-ia.md`.
