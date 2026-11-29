# Bitácora de Uso de IA — Laboratorio 11 (MCP · RutaSIT Arequipa)

- **Equipo:** Grupo 06 — Mathias Dario Davila Flores y Paul Chavez Cuno
- **Repositorio:** `cs-2026b-lab04-grupo06` (Caso 6: **RutaSIT Arequipa**)
- **Alcance:** Entregables E1–E7 del Laboratorio 11 (*Protocolos y conectividad de contexto — MCP*, especificación `2026-07-28`, SDK Python `mcp>=2`).

---

## Registro de interacciones reales con el asistente de IA

### Interacción 1 (E1–E2) — Diseño del catálogo y servidor MCP `rutasit_mcp.py` *(incluye corrección)*
- **Objetivo / prompt resumido:** Diseñar el catálogo MCP (`catalogo-mcp.md`) e implementar `agentes/mcp/servidor_mcp/rutasit_mcp.py` reutilizando `src/consultas/estrategias_eta.py`, `src/consultas/estados.py`, `src/consultas/ia.py` y `src/ubicaciones/dominio.py`, con mínimo privilegio (3 lecturas + 1 escritura acotada).
- **Qué aportó la IA:** Generó la estructura completa con `MCPServer`, `ToolAnnotations`, `ResultadoETA(TypedDict)`, los 3 recursos (`rutasit://rutas/mapa`, `rutasit://viajes/estados`, `rutasit://adr/{numero}`) y los 2 prompts (`aviso_usuarios`, `generar_criterios_invest`).
- **Sugerencia de la IA que tuvimos que corregir:**
  1. En el borrador inicial, la validación de `reportar_desvio` exigía `minimo=3` caracteres para `ruta`, lo que rechazaba los códigos reales del SIT Arequipa `"C1"` y `"C4"` (de 2 caracteres). Se corrigió a `_validar_texto_linea(ruta, "ruta", 2, 40, prohibir_rutas=True)`.
  2. La IA inicialmente asumió que `from mcp import Client` funcionaría directamente bajo `pytest` sin ajustar `sys.path`; al correr las pruebas junto con `agentes/pruebas_agente/`, el directorio local `agentes/mcp/` sombreaba al paquete oficial `mcp`. Se corrigió depurando `agentes/` y `agentes/mcp/` de `sys.path` antes de importar `mcp` en los scripts y pruebas.

---

### Interacción 2 (E3) — Pruebas de contrato en proceso y validación con MCP Inspector *(incluye corrección)*
- **Objetivo / prompt resumido:** Crear `agentes/mcp/pruebas/test_servidor_mcp.py` sin red ni LLM para validar contrato, salida estructurada, errores accionables y rechazo de *path traversal*, y documentar las 3 capturas del MCP Inspector en `inspector.md`.
- **Qué aportó la IA:** Redactó los casos parametrizados para `buses_en_ruta`, `tiempo_llegada`, `reportar_desvio`, recursos y prompts, además de la guía de verificación con `npx @modelcontextprotocol/inspector`.
- **Sugerencia de la IA que tuvimos que corregir:** En `mcp==2.3.0`, las herramientas cuyo tipo de retorno es `list[dict]` (`buses_en_ruta`) serializan la salida estructurada bajo `structured_content["result"]` en lugar de una lista en la raíz de `structured_content`. Se corrigió la aserción en `test_buses_en_ruta_filtra_y_limita` y se verificó también con `inspector.md` (16 casos parametrizados en verde).

---

### Interacción 3 (E4) — Conexión del agente ReAct del Lab 10 vía MCP con espía y aprobación humana
- **Objetivo / prompt resumido:** Conectar el núcleo existente del agente del Lab 10 (`agentes/agente/nucleo.py`) al servidor `rutasit_mcp.py` mediante un adaptador `HerramientasMCP` y un espía `stdio` (`cliente/espia.py`) sin modificar el núcleo ni violar la aprobación humana.
- **Qué aportó la IA:** Implementó `HerramientasMCP`, el espía JSONL `cliente/espia.py` y el script `ejecutar_agente_mcp.py` derivando `Politica.requieren_aprobacion` dinámicamente desde `ToolAnnotations` (`read_only_hint is False`).
- **Validación humana:** Se ejecutó la sesión completa generando `trazas/mcp_trafico.jsonl` (14 mensajes, autocorrección ante `TRAFICO_ALTO` y aprobación humana explícita antes de crear `desvios/DESVIO-01.md`) y `test_adaptador.py` en verde.

---

### Interacción 4 (E5) — Configuración de host real y 5 consultas documentadas *(incluye corrección de entorno)*
- **Objetivo / prompt resumido:** Configurar `.vscode/mcp.json` (y `.mcp.json`) sin claves de API y ejecutar 5 consultas reales en lenguaje natural en un host MCP verificando la confirmación humana antes de `reportar_desvio`.
- **Qué aportó la IA:** Creó `.vscode/mcp.json`, diagnosticó los logs de arranque de VS Code (`No signed-in session`, extensión `github.copilot-chat` con `No provider registered for vendor copilotcli`) y guió la configuración del servidor real `rutasit` por `stdio`.
- **Corrección / ajuste aplicado durante la sesión:**
  - En el workspace local, `.venv/pyvenv.cfg` tenía `include-system-site-packages = false` sin `mcp` instalado, lo que hacía fallar a VS Code al resolver `python`; se habilitó `include-system-site-packages = true` en `.venv`.
  - Cuando Gemini CLI rechazó el login individual de Google y Copilot Chat en VS Code 1.147.0 no registró proveedor, se rechazó cualquier simulación y se conectó el servidor `rutasit` al host real **Google Antigravity** (`mcp_config.json` + `.mcp.json` portable), ejecutando en vivo las 5 consultas y validando la confirmación humana explícita que creó `desvios/DESVIO-02.md`.

---

### Interacción 5 (E6) — Análisis de protocolo `2026-07-28`, métricas y optimización del catálogo *(incluye corrección visual)*
- **Objetivo / prompt resumido:** Construir `agentes/mcp/cliente/traza_mcp.py` para medir `mcp_trafico.jsonl`, generar `secuencia_mcp.mmd`/`secuencia_mcp.png` y `metricas_mcp.png`, optimizar los docstrings de `rutasit_mcp.py` y redactar `protocolo.md`.
- **Qué aportó la IA:** Implementó la medición reproducible Antes (E4, 4 299 chars / 1 074.8 tokens) vs. Después (E6, 3 840 chars / 960.0 tokens; −48.9 % en descripciones y −10.7 % en `tools/list`) manteniendo `len(description) > 30` y las 82 pruebas en verde.
- **Sugerencia de la IA que tuvimos que corregir:** Al inspeccionar visualmente el primer PNG generado de `metricas_mcp.png`, la anotación verde de ahorro se solapaba con la leyenda del subgráfico (b) y la flecha cruzaba la etiqueta `Total: 960.0 tok`. Se corrigió ajustando `ylim(0, 1600)`, `bbox_to_anchor` y las coordenadas de la anotación hasta confirmar visualmente cero solapamientos.

---

### Interacción 6 (E7) — Auditoría de seguridad, 2 reglas nuevas y pruebas automatizadas
- **Objetivo / prompt resumido:** Incorporar el servidor ficticio envenenado `terceros/clima_mcp.py` (aislado de cualquier host), implementar `cliente/auditar.py` con las reglas base más 2 reglas nuevas (`R-E7-1` `MEDIA` sobre `destructive_hint` omitido en escritura y `R-E7-2A`/`R-E7-2B` `ALTA`/`BAJA` sobre exfiltración ampliada y parámetros `string` sin restricción) y probarlas en `test_auditor.py`.
- **Qué aportó la IA:** Implementó `auditar.py`, `terceros/clima_mcp.py` con cuerpos inertes, `test_auditor.py` (4 pruebas unitarias y de integración en memoria/`stdio`) y la lista de verificación de `seguridad.md`.
- **Validación humana:** Se verificó en terminal que `auditar.py` devuelve `[OK]` (`exit code 0`) sobre `rutasit_mcp.py` y `[ALERTA]` (`exit code 1`, 8 hallazgos `ALTA=3, MEDIA=3, BAJA=2`) sobre `terceros/clima_mcp.py`, y que `.vscode/mcp.json` y `.mcp.json` permanecen limpios de servidores de terceros y secretos.

---

## Lecciones aprendidas sobre trabajo asistido por IA en MCP
1. **Validar siempre contra la ejecución real y el protocolo en el cable:** varios supuestos razonables de la IA (como `minimo=3` para códigos de ruta, `sys.path` bajo `pytest`, o `structured_content["result"]` en `mcp==2.3.0`) solo se detectaron al ejecutar pruebas reales e inspeccionar la traza JSON-RPC.
2. **Inspección visual obligatoria en artefactos generados:** revisar las imágenes PNG (`metricas_mcp.png`, `secuencia_mcp.png`) evita entregar gráficos con etiquetas superpuestas.
3. **Separación estricta entre auditoría y ejecución en host:** mantener los servidores maliciosos de prueba (`terceros/clima_mcp.py`) inertes y fuera de toda configuración de host evita riesgos reales de *tool poisoning*.
