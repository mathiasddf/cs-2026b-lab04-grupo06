# ADR-011: Servidor MCP para exposición interoperable de RutaSIT Arequipa

- **Estado:** Aceptado
- **Fecha:** 28/11/2026
- **Decisores:** Davila Flores Mathias Dario, Chavez Cuno Deivick Paul Eddi
- **Contexto del proyecto:** Laboratorio 11 — Protocolos y conectividad de contexto (MCP) (`cs-2026b-lab04-grupo06`)

---

## Contexto

Tras consolidar la arquitectura modular y resiliente de **RutaSIT Arequipa** (`src/ubicaciones/`, `src/consultas/`, contratos `.importlinter` `FF-01`/`FF-02`), la ingeniería de prompts versionada (`prompts/criterios/v3.1.txt`) y el sistema agéntico ReAct con política y HITL (`agentes/agente/`), surgió la necesidad de exponer las capacidades operativas reales del proyecto —consulta de flota, cálculo determinista de ETA, verificación de pruebas, documentación arquitectónica y reporte controlado de desvíos— de forma **estándar e interoperable** para múltiples clientes y hosts de IA (VS Code, Claude Code, Gemini CLI, Google Antigravity y el propio agente del Lab 10) sin duplicar adaptadores ni comprometer el principio de mínimo privilegio.

---

## Decisión

Adoptamos un **servidor local basado en Model Context Protocol (MCP)** implementado en [`agentes/mcp/servidor_mcp/rutasit_mcp.py`](../../../agentes/mcp/servidor_mcp/rutasit_mcp.py) con el SDK oficial de Python `mcp>=2` (`MCPServer`, `ToolAnnotations`, `TypedDict`, `ToolError`, `ResourceError`), regido por cuatro decisiones arquitectónicas concretas:

1. **Superficie expuesta (qué se expone y qué no):**
   - **4 herramientas (`@mcp.tool`, controladas por el modelo):**
     - `buses_en_ruta` (solo lectura): consulta acotada de flota (`limite` 1–20) por ruta, concesionaria (`CONECTA`/`TRANSCAYMA`) y estado (`EstadoBus`).
     - `tiempo_llegada` (solo lectura, salida estructurada `ResultadoETA(TypedDict)`): delega el cálculo determinista de ETA a `src/consultas/estrategias_eta.py` (`FLUJO_LIBRE`, `HORA_PUNTA`, `CLIMA_LLUVIA`) más `+8.0 min` de penalidad cuando `es_anomalo=True` (`DESVIADO` o `DETENIDO`).
     - `ejecutar_pruebas` (solo lectura, sin argumentos): ejecuta el subproceso fijo `pytest -q --no-header -p no:cacheprovider tests` sin modificar archivos ni aceptar opciones arbitrarias.
     - `reportar_desvio` (**única herramienta de escritura**, aditiva y no destructiva): crea exclusivamente archivos nuevos autoincrementales `desvios/DESVIO-NN.md` con apertura exclusiva (`"x"`).
   - **3 recursos (`@mcp.resource`, controlados por la aplicación/host):** `rutasit://rutas/mapa` (JSON de rutas y paraderos de Arequipa), `rutasit://viajes/estados` (máquina de estados y reglas de ETA en Markdown) y el recurso plantilla `rutasit://adr/{numero}` (`docs/architecture/adr/{numero}-*.md`).
   - **2 prompts (`@mcp.prompt`, controlados por el usuario):** `aviso_usuarios` (plantilla operativa sujeta a los guardrails de `src/consultas/ia.py`: ≤ 180 caracteres, sin minutos inventados ni frases prohibidas) y `generar_criterios_invest` (reutiliza `prompts/criterios/v3.1.txt`).
   - **Exclusiones explícitas:** no se exponen herramientas de escritura sobre `src/` ni `tests/`, no se expone ejecución libre de shell (`ejecutar_comando`), no se manejan datos personales (PII) ni se incluyen claves de API o secretos en el servidor ni en las configuraciones (`.vscode/mcp.json`, `.mcp.json`).

2. **Transporte elegido (`stdio` local por defecto):**
   - El servidor se ejecuta como subproceso local mediante transporte `stdio` (`mcp.run()`), heredando el aislamiento de procesos del equipo del desarrollador sin abrir puertos TCP/HTTP, sin gestionar CORS ni almacenar tokens de autenticación en el repositorio.
   - *Streamable HTTP* queda diferido como opción futura exclusivamente para despliegues remotos compartidos con autenticación OAuth/Bearer y TLS.

3. **Versión del protocolo (`2026-07-28` sin sesión):**
   - Se adopta la especificación MCP `2026-07-28` orientada a peticiones autocontenidas: descubrimiento declarativo mediante `server/discover` (`supportedVersions`, `capabilities`, `cacheScope`, `ttlMs`), metadatos de protocolo y cliente/servidor transportados en `_meta` (`io.modelcontextprotocol/protocolVersion`, `clientInfo`, `serverInfo`) en cada RPC, y semántica de completitud con `resultType: "complete"`.
   - El SDK `mcp>=2` negocia automáticamente la versión con hosts que aún envían `initialize` (`2025-06-18`/`2025-11-25`), garantizando interoperabilidad real sin cambios en el dominio.

4. **Controles de seguridad, integración con Lab 10 y optimización de contexto:**
   - **Mínimo privilegio y anotaciones:** `reportar_desvio` es la única herramienta con `read_only_hint=False` y declara explícitamente `destructive_hint=False, idempotent_hint=False, open_world_hint=False`.
   - **Validación estricta y rutas seguras:** todas las entradas inválidas retornan `ToolError` (`isError=True`) con valores válidos accionables; `rutasit://adr/{numero}` valida `^\d{3}$` y rechaza `000` y recorridos de directorio (`..`, `%2F`) con `ResourceError`.
   - **Aprobación humana (HITL) determinista:** dado que `ToolAnnotations` son pistas declarativas, el cumplimiento efectivo recae en la política del host y en el adaptador [`agentes/mcp/agente/herramientas_mcp.py`](../../../agentes/mcp/agente/herramientas_mcp.py) (patrón *Adapter*), que pobla `Politica.requieren_aprobacion` desde `herramientas_de_escritura()` y reutiliza `Agente` (`nucleo.py`) + `pedir_aprobacion_accion` del Lab 10 sin modificar su núcleo.
   - **Auditoría previa y costo de contexto:** [`agentes/mcp/cliente/auditar.py`](../../../agentes/mcp/cliente/auditar.py) verifica *tool poisoning*, exfiltración ampliada (`R-E7-2A`), parámetros `string` sin restricción (`R-E7-2B`) y `destructive_hint` explícito en herramientas de escritura (`R-E7-1`). Las descripciones del catálogo se optimizaron en E6 reduciendo el texto descriptivo en **−48.9 %** (875 → 447 chars) y `tools/list` total en **−10.7 %** (1 074.8 → 960.0 tokens).

---

## Alternativas descartadas

1. **Exponer una API REST directa para cada cliente o LLM:** Descartada porque obliga a mantener un cliente/adaptador específico, documentación OpenAPI ad-hoc y capa de autenticación HTTP por cada herramienta de IA (VS Code, Claude Code, Antigravity, agente propio), además de abrir puertos locales innecesarios para uso de desarrollo.
2. **Acoplar *function calling* directamente dentro de cada agente:** Descartada porque duplica lógica de validación, esquemas y acceso al dominio en cada cliente, impide compartir recursos/prompts estandarizados y rompe la interoperabilidad entre hosts externos y el agente ReAct del Lab 10.
3. **Exponer `ejecutar_comando` libre o múltiples herramientas destructivas por MCP:** Descartada porque viola el principio de mínimo privilegio; ante una inyección de prompt o un servidor malicioso de terceros (*tool poisoning*), una shell libre amplía críticamente el radio de impacto.

---

## Consecuencias y Trade-offs aceptados

- **Positivas (+):**
  - **Interoperabilidad real:** un único servidor `rutasit_mcp.py` sirve simultáneamente a hosts MCP comerciales (VS Code / Antigravity), al MCP Inspector y al agente ReAct del Lab 10 sin duplicar código de dominio.
  - **Reutilización limpia de arquitectura previa:** invoca directamente `src/ubicaciones/` y `src/consultas/` manteniendo intactos los contratos `.importlinter` (`FF-01`, `FF-02`) y los guardrails de `src/consultas/ia.py`.
  - **Seguridad verificable y trazable:** errores recuperables (`isError=True`), aislamiento `stdio`, auditoría automatizada (`auditar.py`) y trazas JSONL reproducibles (`espia.py`, `traza_mcp.py`).
- **Negativas / Trade-offs aceptados (-):**
  - **Latencia de arranque en frío por `stdio`:** `server/discover` toma **871.2 ms** (97.6 % del tiempo acumulado en la traza E4) al iniciar Python y cargar el SDK `mcp`; una vez activo, cada RPC tarda solo **1.6–10.2 ms**, trade-off aceptable para sesiones interactivas locales.
  - **Piso estructural del esquema JSON en contexto:** aunque las descripciones se redujeron un 48.9 %, ~88 % de `tools/list` (~848 tokens) corresponde a metadatos tipados de `inputSchema` y `outputSchema` (`ResultadoETA`), trade-off aceptado a cambio de contratos fuertemente tipados (`structuredContent`).
  - **Alcance local de `stdio`:** compartir el servidor con usuarios remotos requerirá migrar el transporte a *Streamable HTTP* con autenticación en una iteración futura.

---

## Validación

- **Pruebas automatizadas integrales (86/86 PASSED):** `tests/` (33), `agentes/pruebas_agente/` (31) y `agentes/mcp/pruebas/` (22: `test_servidor_mcp.py`, `test_adaptador.py`, `test_auditor.py`).
- **Contratos arquitectónicos (`lint-imports`):** 2/2 `KEPT` (`FF-01`, `FF-02`).
- **Validación en MCP Inspector y host real:** [`agentes/mcp/pruebas/inspector.md`](../../../agentes/mcp/pruebas/inspector.md) y [`agentes/mcp/uso-en-host.md`](../../../agentes/mcp/uso-en-host.md) (5 consultas reales + creación de `desvios/DESVIO-02.md` tras confirmación humana).
- **Auditoría de seguridad y protocolo:** [`agentes/mcp/seguridad.md`](../../../agentes/mcp/seguridad.md) (`rutasit_mcp.py` `[OK]` con 0 hallazgos vs. `terceros/clima_mcp.py` 8 hallazgos) y [`agentes/mcp/protocolo.md`](../../../agentes/mcp/protocolo.md).
