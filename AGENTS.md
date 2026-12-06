# AGENTS.md — RutaSIT Arequipa (reglas para asistentes y agentes de código)

## Contexto
Monolito modular en Python (ADR-001 y Lab 08) para el sistema de seguimiento en tiempo real de buses **RutaSIT Arequipa**.
Módulos principales del repositorio:
- `src/consultas`: orquestador de consultas (`servicio.py`), dominio puro (`estados.py`, `estrategias_eta.py`, `eventos.py`, `resiliencia.py`), adaptadores GPS/IA (`proveedores_gps.py`, `ia.py`) y clientes externos (`externos.py`).
- `src/ubicaciones`: dominio de ubicaciones geográficas y paraderos.
- `fitness`: métricas y verificaciones de arquitectura.
- `prompts`: plantillas y generador de criterios/prompts.
- `agentes`: herramientas y pruebas de agentes/MCP de laboratorio.

### Reglas de arquitectura obligatorias (`.importlinter`)
- **FF-01 (Capas en `src.consultas`)**: respetar estrictamente la jerarquía de capas sin ciclos hacia `src.consultas.servicio`:
  `servicio` → `resiliencia` → `estados | estrategias_eta | eventos | ia` → `proveedores_gps` → `externos`.
- **FF-02 (Puertos y dominio puro)**: `estados`, `estrategias_eta`, `eventos` y `resiliencia` no deben importar SDKs externos, `src.consultas.externos` ni `src.consultas.antes`.

### Flujo de trabajo SDD + TDD
1. Antes de escribir código para una historia de usuario, lee `specs/<hu>/spec.md`, `specs/<hu>/plan.md` y `specs/<hu>/tasks.md`.
2. **Una tarea de `tasks.md` a la vez** aplicando TDD: primero escribe la prueba (debe fallar), luego implementa el código mínimo para que pase.
3. Reutiliza funciones y patrones existentes del proyecto antes de crear nuevos (por ejemplo, `calcular_eta_a_paradero()`, `FabricaEstrategiasETA`, `EstadoViaje`, `PublicadorEventos`).
4. Explica en el resumen qué cambiaste, por qué y cómo lo verificaste.

## Compuertas de calidad (todas deben pasar)
- `python calidad/verificar.py <modulo> [archivo_pruebas]`: verifica (1) dependencias aprobadas, (2) pruebas con `pytest`, (3) cobertura >= 85 %, (4) `ruff` (estilo y errores), (5) `bandit` (seguridad), (6) `radon` (complejidad ciclomática máx. B) y (7) ausencia de secretos en el código.
- `lint-imports` (FF-01 y FF-02) y `python -m pytest tests/test_fitness.py tests/test_comportamiento.py tests/test_patrones.py` deben mantenerse en verde.

## Prohibido
- Agregar dependencias fuera de `calidad/dependencias_aprobadas.txt`.
- Modificar pruebas existentes para hacerlas pasar.
- Usar `shell=True`, `eval`, `exec` o `pickle` con datos externos.
- Incluir claves, API keys, tokens o datos personales reales en código, pruebas o prompts (usar solo datos ficticios).

## Trazabilidad de commits asistidos
Todo commit generado o asistido por IA debe incluir en el cuerpo del mensaje:
`Asistencia-IA: Google Antigravity (modo agente)`
