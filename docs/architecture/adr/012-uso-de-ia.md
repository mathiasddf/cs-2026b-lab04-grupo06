# ADR-012: Política de uso de inteligencia artificial en ingeniería de software (SDD + TDD + Compuertas)

- **Estado:** Aceptado
- **Fecha:** 06/12/2026
- **Decisores:** Davila Flores Mathias Dario, Chavez Cuno Deivick Paul Eddi
- **Contexto del proyecto:** Laboratorio 12 — Flujo de trabajo asistido por IA, compuertas de calidad y gobierno (`cs-2026b-lab04-grupo06`)

---

## Contexto

Tras incorporar un servidor MCP (`ADR-011`), un sistema agéntico ReAct (`ADR-010`) y plantillas de prompts versionadas (Lab 09), el equipo de **RutaSIT Arequipa** comprobó empíricamente en el Laboratorio 12 que generar código con IA mediante prompts vagos sin contexto ni verificación produce fallos graves (dependencias no aprobadas, omisión de casos borde, vulnerabilidades detectadas por `bandit` y alta complejidad ciclomática, como se evidenció en `borrador_ia/estimador_v0.py` con apenas 1/7 compuertas aprobadas). Para escalar el desarrollo asistido por IA sin degradar la arquitectura modular (`.importlinter`), la seguridad ni la comprensión humana del código, se formaliza esta política oficial.

---

## Decisión

Adoptamos un **flujo gobernado SDD + TDD + 8 compuertas automáticas + revisión humana cruzada** para toda contribución asistida por IA en RutaSIT Arequipa:

1. **Herramientas permitidas:**
   - Asistentes de código en modo agente (Google Antigravity, Claude Code, GitHub Copilot) **únicamente** cuando operan leyendo las reglas persistentes del repositorio (`AGENTS.md`, `CLAUDE.md`) y los contratos arquitectónicos (`.importlinter`), además de los prompts reutilizables versionados en `.github/prompts/` y `.claude/commands/`.
   - Queda prohibido integrar código generado con prompts sueltos sin especificación previa ni trazabilidad.

2. **Matriz de delegación (qué es delegable vs. qué no es delegable):**
   - **Tareas delegables a la IA (bajo supervisión):**
     - Redacción de borradores de especificaciones (`specs/<hu>/spec.md`, `plan.md`, `tasks.md`) a partir de `nueva-historia`.
     - Escritura de pruebas `pytest` en rojo siguiendo escenarios Gherkin aprobados (TDD).
     - Implementación acotada de **una tarea a la vez** reutilizando módulos existentes (`FabricaEstrategiasETA`, `calcular_eta_a_paradero`, `EstadoViaje`, `PublicadorEventos`).
     - Revisión preliminar automatizada contra `calidad/revision_pr.md`, generación de scripts de visualización (`matplotlib`) y borradores de documentación.
   - **Tareas NO delegables (exclusivas del equipo humano):**
     - Aprobación final de decisiones de arquitectura y ADRs (`docs/architecture/adr/`).
     - Aprobación y *merge* de Pull Requests (`calidad/revision_pr.md` requiere revisor humano distinto del autor).
     - Gestión de credenciales, tokens, secretos, datos personales reales (PII) o configuraciones de producción.
     - Modificación o relajación de pruebas existentes o de umbrales de compuertas para forzar un verde artificial.

3. **Las 8 compuertas obligatorias (`calidad/verificar.py`):**
   Todo módulo nuevo o modificado con asistencia de IA debe aprobar **8/8 compuertas** antes del merge:
   1. **Dependencias aprobadas:** solo biblioteca estándar y paquetes listados en `calidad/dependencias_aprobadas.txt`.
   2. **Pruebas (`pytest`):** 100 % de casos en verde sin modificar pruebas existentes.
   3. **Cobertura (`pytest-cov`):** mínimo **85 %** sobre el módulo evaluado.
   4. **Ruff:** **0** hallazgos de estilo o errores estáticos.
   5. **Bandit:** **0** hallazgos de seguridad.
   6. **Radon:** complejidad ciclomática máxima rango **B** (`CC <= 10`).
   7. **Secretos en el código:** **0** patrones de claves, tokens o contraseñas.
   8. **Arquitectura (`import-linter`):** código de salida `0` cumpliendo **FF-01** (capas en `src.consultas` sin ciclos hacia `servicio`) y **FF-02** (dominio puro sin SDKs externos, `externos` ni `antes`).

4. **Trazabilidad obligatoria en commits y Pull Requests:**
   - Todo commit generado o asistido por IA debe incluir en el cuerpo el tráiler:  
     `Asistencia-IA: <herramienta y modo>` (p. ej. `Asistencia-IA: Google Antigravity (modo agente)`).
   - Todo PR debe adjuntar la verificación completa de [`calidad/revision_pr.md`](../../../calidad/revision_pr.md) ejecutada por un revisor humano (quien contrasta falsos positivos de la IA contra `specs/<hu>/spec.md`), y registrar las interacciones relevantes en `docs/lab12/sesion-ia.md` o `bitacora-ia.md`.

5. **Datos personales, secretos, licencias y responsabilidad humana:**
   - **Cero PII y cero secretos:** está prohibido enviar o incluir datos personales reales (placas reales de terceros, DNI, teléfonos, ubicaciones reales de usuarios) o API keys/tokens en prompts, código o pruebas; se usan exclusivamente datos ficticios.
   - **Dependencias y licencias:** cualquier librería externa requiere aprobación previa en `calidad/dependencias_aprobadas.txt` verificando licencia compatible.
   - **Responsabilidad final humana:** el autor del commit y el revisor humano que aprueba el PR son plenamente responsables de cada línea fusionada, incluyendo defectos funcionales, violaciones de arquitectura o vulnerabilidades introducidas por la IA.

---

## Alternativas descartadas

1. **Permitir generación libre ("vibe coding") y confiar solo en revisión visual:** Descartada empíricamente en E5, donde `borrador_ia/estimador_v0.py` obtuvo apenas **1/7** compuertas aprobadas con vulnerabilidades `B113`/`B501` y omisión de 3 casos borde críticos.
2. **Prohibir el uso de asistentes de IA:** Descartada porque el flujo estructurado SDD + TDD + compuertas demostró reducir tiempo de borrador manteniendo 98 % de cobertura y 0 hallazgos en CI cuando se combina con revisión humana.

---

## Consecuencias y Trade-offs aceptados

- **Positivas (+):**
  - Detección determinista y automática en CI (`.github/workflows/calidad.yml`) de regresiones, dependencias prohibidas, complejidad alta y violaciones de `.importlinter`.
  - Trazabilidad auditable desde la especificación (`specs/<hu>/`) hasta el commit (`Asistencia-IA:`) y la revisión de PR (`calidad/revision_pr.md`).
- **Negativas / Trade-offs aceptados (-):**
  - Mayor sobrecarga inicial al redactar `spec.md`, `plan.md` y `tasks.md` antes de escribir código, compensada por la reducción de retrabajo y defectos en integración.
  - En entornos Windows con *Smart App Control*, el binario nativo `_rustgrimp` de `import-linter` puede requerir validación definitiva en el runner Linux de GitHub Actions.

---

## Validación

- **Compuertas automáticas:** `.github/workflows/calidad.yml` ejecuta `pytest` y `python calidad/verificar.py src.consultas.estimador_llegada` (8/8 en verde en CI).
- **Evidencia empírica del grupo:** [`docs/lab12/linea-base-e1.md`](../../lab12/linea-base-e1.md), [`docs/lab12/revision-pr.md`](../../lab12/revision-pr.md), [`docs/lab12/experimento.md`](../../lab12/experimento.md) y [`docs/lab12/bitacora-ia.md`](../../lab12/bitacora-ia.md).
