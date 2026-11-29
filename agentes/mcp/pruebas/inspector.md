# Validación con MCP Inspector — RutaSIT Arequipa (Lab 11 · Entregable E3)

- **Servidor inspeccionado:** `rutasit` (`agentes/mcp/servidor_mcp/rutasit_mcp.py`, SDK Python `mcp>=2`, transporte `stdio`)
- **Comando de ejecución:**
  ```bash
  npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/rutasit_mcp.py
  ```
- **Pruebas automatizadas de contrato:** `agentes/mcp/pruebas/test_servidor_mcp.py` (10 funciones / 16 casos parametrizados en proceso, sin red ni LLM), ejecutadas junto a `tests/` y `agentes/pruebas_agente/` con **80 passed** en `pytest`.

---

## Captura 1: Catálogo completo de herramientas, recursos y prompts

![Catálogo completo de herramientas, recursos y prompts](img/inspector_01_catalogo.png)

**Observaciones:**
- En la barra superior aparecen activas las secciones del servidor `rutasit`: **Tools**, **Prompts** y **Resources**, confirmando la exposición de las tres primitivas MCP definidas en `catalogo-mcp.md`.
- El panel izquierdo **Tools (4)** lista todas las herramientas con nombres y títulos comprensibles sin necesidad de leer el código fuente: `tiempo_llegada`, `buses_en_ruta`, `ejecutar_pruebas` y `reportar_desvio`.
- La descripción de `reportar_desvio` explica con precisión su efecto secundario acotado (*"Crea un archivo nuevo autoincremental desvios/DESVIO-NN.md... Nunca edita, sobrescribe ni elimina archivos existentes. Requiere aprobación humana"*), y el mensaje JSON-RPC `tools/list` del panel **Messages** muestra explícitamente sus anotaciones de única escritura no destructiva: `"readOnlyHint": false`, `"destructiveHint": false`, `"idempotentHint": false`, `"openWorldHint": false` (mientras las otras tres herramientas declaran `"readOnlyHint": true`).

---

## Captura 2: Llamada exitosa a `tiempo_llegada` con `structuredContent`

![Llamada correcta a tiempo_llegada con structuredContent](img/inspector_02_llamada_ok.png)

**Observaciones:**
- Se seleccionó `tiempo_llegada` (etiquetada como `READ-ONLY`), con argumentos reales del dominio Arequipa: `bus_id = "BUS-101"`, `paradero_id = "PAR-CAYMA-01"` y `modo_calculo = "HORA_PUNTA"`.
- El historial registra `Run #1 · OK (97 ms)` y el panel de resultados muestra tanto la vista **Structured Output** como la respuesta JSON-RPC completa con `"isError": false`.
- Dentro de `"structuredContent"` se devuelven todos los campos tipados del `ResultadoETA(TypedDict)` calculados por `src/consultas/estrategias_eta.py`: `distancia_restante_km: 3.3`, `velocidad_kmh: 28`, `penalidad_anomalia_min: 0`, `es_anomalo: false` y `eta_minutos: 10.25`.

---

## Captura 3: Error controlado (`isError: true`) y rechazo de *path traversal*

![Error controlado con isError true y rechazo de path traversal](img/inspector_03_error_y_traversal.png)

**Observaciones:**
- Al invocar `buses_en_ruta` con un estado inválido (`estado = "VOLANDO"`), el servidor no lanza una excepción opaca: responde en el protocolo con `"isError": true` y muestra un mensaje accionable (*"Estado desconocido 'VOLANDO'. Valores válidos: PROGRAMADO, EN_RUTA, DESVIADO, DETENIDO, FINALIZADO"*) para que el modelo pueda autocorregirse.
- En el panel **Messages** (debajo de `tools/call`), queda registrado también el intento previo de leer el recurso plantilla `rutasit://adr/{numero}` con `../../secretos` (`resources/read` sobre `rutasit://adr/..%2F..%2Fsecretos`), rechazado con estado **ERROR** (`18ms`), comprobando la protección contra *path traversal*.
