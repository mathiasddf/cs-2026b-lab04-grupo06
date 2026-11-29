# Análisis del Protocolo MCP, Métricas y Optimización de Catálogo — RutaSIT Arequipa (Lab 11 · Entregable E6)

- **Repositorio:** `cs-2026b-lab04-grupo06` (Caso 6: **RutaSIT Arequipa**, Grupo 06)
- **Servidor analizado:** `rutasit` ([servidor_mcp/rutasit_mcp.py](servidor_mcp/rutasit_mcp.py), SDK Python `mcp>=2`, transporte `stdio`)
- **Traza de referencia (E4):** [trazas/mcp_trafico.jsonl](trazas/mcp_trafico.jsonl) (capturada por el espía `cliente/espia.py` durante la ejecución del agente ReAct del Lab 10 vía MCP)
- **Script reproducible de métricas y artefactos:** [cliente/traza_mcp.py](cliente/traza_mcp.py) (`python agentes/mcp/cliente/traza_mcp.py`)

---

## 1. Tabla resumen de métricas (Estilo Tabla 11 — E4 inicial vs. E6 optimizado)

| Métrica | E4 inicial (antes) | E6 optimizado (después) | Variación / Observación |
| :--- | :---: | :---: | :--- |
| **Mensajes JSON-RPC totales** | 14 (7 solicitudes + 7 respuestas) | 14 (flujo equivalente) | Sin cambios de flujo ni de contrato de herramientas |
| **Volumen total de traza** | 13 131 chars JSON (13 176 bytes UTF-8) | ~12 672 chars JSON (proyectado con `tools/list` optimizado) | Ahorro directo en el catálogo enviado en `tools/list` |
| **Tiempo en `server/discover`** | **871.20 ms** (97.6 % del tiempo RPC total) | ~871 ms (constante por arranque Python) | Costo de arranque en frío del subproceso Python + SDK `mcp` + módulos de dominio |
| **Tiempo por RPC caliente (`tools/list`, `resources/read`, `tools/call`)** | **1.60 – 10.20 ms** (`tools/list`: 2.10 ms, `resources/read`: 2.10 ms, `tools/call` prom.: 4.22 ms) | 1.60 – 10.20 ms (sin degradación) | La comunicación local por `stdio` tarda milisegundos una vez levantado el servidor |
| **Errores de protocolo corregidos (`isError=true`)** | **1** (`id=5`: `tiempo_llegada` con `modo_calculo="TRAFICO_ALTO"`, 10.20 ms) | **1** (mismo comportamiento determinista y accionable) | El mensaje de error indica `FLUJO_LIBRE, HORA_PUNTA, CLIMA_LLUVIA` y el agente se autocorrige en `id=6` (`1.60 ms`) |
| **Tamaño del catálogo `tools/list` (JSON completo)** | **4 299 chars** | **3 840 chars** | **−459 chars (−10.7 %)** en cada carga de contexto |
| **Costo aproximado del catálogo (`caracteres / 4`)** | **1 074.8 tokens** (~1 075 tok) | **960.0 tokens** | **−114.8 tokens (−10.7 %)** por turno/sesión |
| **Solo descripciones de herramientas (suma de 4 docstrings)** | **875 chars** (218.8 tokens) | **447 chars** (111.8 tokens) | **−428 chars (−48.9 %)** conservando todos los valores válidos y reglas de seguridad |

### Desglose de optimización por herramienta (`rutasit_mcp.py`)

| Herramienta | Descripción Antes (chars) | Descripción Después (chars) | Reducción | Precisión preservada |
| :--- | :---: | :---: | :---: | :--- |
| `buses_en_ruta` | 283 | 130 | −153 (−54.1 %) | Conserva filtros `ruta`, `CONECTA\|TRANSCAYMA`, los 5 estados válidos y límite `1-20`. |
| `tiempo_llegada` | 281 | 123 | −158 (−56.2 %) | Elimina nombres internos de clases/rutas Python (`FabricaEstrategiasETA`, `src/...`) irrelevantes para el LLM; mantiene los 3 modos ETA y `+8.0 min` por `DESVIADO`/`DETENIDO`. |
| `ejecutar_pruebas` | 142 | 78 | −64 (−45.1 %) | Conserva `pytest`, alcance `tests/`, solo lectura y sin caché. |
| `reportar_desvio` | 169 | 116 | −53 (−31.4 %) | Conserva `desvios/DESVIO-NN.md`, no sobrescritura, agrega explícitamente `BAJA\|MEDIA\|ALTA` y exige aprobación humana. |
| **Subtotal descripciones** | **875** | **447** | **−428 (−48.9 %)** | Todas las descripciones siguen superando con holgura `len(description) > 30` en `test_servidor_mcp.py`. |

*(Nota de ingeniería: además de los 428 caracteres ahorrados en docstrings, se eliminaron 6 saltos de línea escapados `\n` en JSON y se acortó el docstring de `ResultadoETA` en `outputSchema.description` de 55 a 30 caracteres, sumando los **−459 caracteres / −10.7 %** totales en `tools/list`. El ~88 % restante del catálogo corresponde a estructura fija de JSON Schema: `inputSchema` + `outputSchema` con los 12 campos tipados de `ResultadoETA`.)*

---

## 2. Diagrama de secuencia y gráfico de métricas

### Flujo real capturado en `mcp_trafico.jsonl` (E4)
![Diagrama de secuencia MCP — RutaSIT Arequipa](trazas/secuencia_mcp.png)

*(Fuente editable Mermaid: [trazas/secuencia_mcp.mmd](trazas/secuencia_mcp.mmd))*

### Latencia por método JSON-RPC y reducción del catálogo (Antes vs. Después)
![Métricas MCP — Latencia y costo de contexto](trazas/metricas_mcp.png)

---

## 3. Análisis técnico del protocolo MCP `2026-07-28` sin sesión

Al inspeccionar los 14 mensajes reales de [trazas/mcp_trafico.jsonl](trazas/mcp_trafico.jsonl), se confirma que el SDK `mcp>=2` implementa la especificación **`2026-07-28` orientada a peticiones autocontenidas (sin estado de sesión obligatorio)**:

1. **Autocontención mediante `_meta` en cada petición y respuesta:**
   - En lugar de depender de un *handshake* `initialize` + `notifications/initialized` que mantenga estado de sesión en memoria para todo el canal, cada solicitud `host->servidor` (`id=1..7`) transporta explícitamente:
     - `"io.modelcontextprotocol/protocolVersion": "2026-07-28"`
     - `"io.modelcontextprotocol/clientInfo": {"name": "agente-lab10-rutasit", "version": "1.1"}`
     - `"io.modelcontextprotocol/clientCapabilities": {}`
   - Análogamente, cada respuesta `servidor->host` adjunta `"_meta": {"io.modelcontextprotocol/serverInfo": {"name": "rutasit", "version": ""}}`. Esto permite enrutar, auditar o balancear cada RPC de manera independiente sin afinidad de sesión.

2. **Descubrimiento declarativo con `server/discover` (`id=1`):**
   - Sustituye al intercambio de inicialización con estado devolviendo las capacidades y metadatos de caché del servidor:
     - `"supportedVersions": ["2026-07-28"]` (negociación explícita de versiones soportadas).
     - `"capabilities"` (`tools`, `resources`, `prompts` con `listChanged: true` y `subscribe: true`).
     - `"instructions"` (reglas operativas y defensa contra *prompt injection* enviadas al host).
     - `"cacheScope": "private"` y `"ttlMs": 0` (también presentes en `tools/list` y `resources/read`), indicando al cliente que el resultado es privado para el consumidor y no debe reutilizarse tras `ttlMs = 0` ms.
   - En la traza medida, `server/discover` consumió **871.20 ms** (97.6 % de los 892.30 ms acumulados de RPC) porque coincide con el arranque en frío del proceso Python; las 6 operaciones posteriores (`id=2..7`) tardaron entre **1.60 ms** y **10.20 ms** (total de 21.10 ms combinados).

3. **Semántica de completitud con `resultType: "complete"` y errores recuperables:**
   - Todas las respuestas (`server/discover`, `tools/list`, `resources/read`, `tools/call`) incluyen `"resultType": "complete"`, diferenciando respuestas completas de resultados parciales o *streaming* en `2026-07-28`.
   - Cuando ocurrió un error de dominio (`id=5`, `tiempo_llegada` con `modo_calculo="TRAFICO_ALTO"`), el servidor devolvió un resultado JSON-RPC válido con `"isError": true`, `"resultType": "complete"` y el listado exacto de valores válidos (`FLUJO_LIBRE, HORA_PUNTA, CLIMA_LLUVIA`), permitiendo la autocorrección inmediata en `id=6` (`1.60 ms`, `"isError": false`, `structuredContent.eta_minutos = 19.6`).

4. **Control humano y separación de responsabilidades:**
   - Las anotaciones `ToolAnnotations` (`readOnlyHint: false` únicamente en `reportar_desvio`) llegan en `tools/list` (`id=2`), permitiendo al adaptador (`HerramientasMCP.herramientas_de_escritura()`) y a la `Politica` del agente exigir confirmación humana **antes** de despachar el mensaje `id=7` (`tools/call reportar_desvio`), que creó `desvios/DESVIO-01.md` en `3.00 ms`.

---

## 4. Verificación tras la optimización

- `python agentes/mcp/cliente/traza_mcp.py` regenera de forma determinista `trazas/secuencia_mcp.mmd` y `trazas/metricas_mcp.png` comparando la captura base de E4 con el servidor optimizado actual.
- `python agentes/mcp/cliente/explorar.py` valida el descubrimiento completo (`4` herramientas, `3` recursos, `2` prompts) y el uso por `stdio`.
- `python -m pytest -v tests agentes/pruebas_agente agentes/mcp/pruebas` pasa al **100 % (82 passed)**, incluyendo `test_catalogo_estable_y_documentado` (`len(description) > 30`) y `test_adaptador_descubre_y_ejecuta_y_politica_exige_aprobacion`.
