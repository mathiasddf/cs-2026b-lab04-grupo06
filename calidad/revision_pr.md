# Lista de verificación para revisar código asistido por IA (RutaSIT Arequipa)
- [ ] El cambio implementa SOLO la tarea pedida y coincide con `specs/<hu>/spec.md` (criterios de aceptación).
- [ ] Las pruebas se escribieron antes (TDD) y fallaban; ninguna prueba existente fue modificada.
- [ ] Reutiliza funciones y patrones del proyecto en lugar de duplicar reglas de negocio.
- [ ] Respeta `.importlinter` (FF-01 capas y FF-02 puertos/dominio puro sin SDKs externos).
- [ ] Ninguna dependencia nueva fuera de `calidad/dependencias_aprobadas.txt` (¿existe realmente el paquete?).
- [ ] Sin `shell=True`, `eval`, `exec`, `pickle` con datos externos, rutas o SQL armados con datos externos, ni secretos o datos personales reales.
- [ ] El equipo entiende y puede explicar cada línea (si no, no se fusiona).
- [ ] Compuertas de calidad (`python calidad/verificar.py`, `lint-imports`, `pytest`) en verde en la integración continua.
- [ ] El commit incluye la trazabilidad de asistencia de IA (`Asistencia-IA: ...`).
