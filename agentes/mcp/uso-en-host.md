# Uso del Servidor MCP en un Host Real — RutaSIT Arequipa (Lab 11 · Entregable E5)

- **Repositorio:** `cs-2026b-lab04-grupo06` (Caso 6: **RutaSIT Arequipa**, Grupo 06)
- **Servidor MCP conectado:** `rutasit` (`agentes/mcp/servidor_mcp/rutasit_mcp.py`, protocolo MCP `2026-07-28`, SDK Python `mcp>=2`, transporte local `stdio`)
- **Host real utilizado para las 5 consultas:** **Google Antigravity** (cliente/host MCP local conectado al servidor `rutasit` por `stdio` mediante `mcp_config.json`, sin claves de API ni tokens).
- **Archivos de configuración versionados en el repositorio (sin claves de API ni secretos):**
  - `.vscode/mcp.json` — configuración estándar `stdio` para **VS Code (GitHub Copilot modo Agent)** usando `"${workspaceFolder}/agentes/mcp/servidor_mcp/rutasit_mcp.py"`.
  - `.mcp.json` — configuración portable `mcpServers` compatible con **Claude Code**, **Gemini CLI** y **Google Antigravity** usando `"agentes/mcp/servidor_mcp/rutasit_mcp.py"`.
- **Nota de entorno:** Se configuró `.vscode/mcp.json` en la raíz del repositorio y se verificó su esquema; durante la sesión local, la extensión `github.copilot-chat` en VS Code `1.147.0` presentó el error de proveedor `No provider registered for vendor copilotcli`, por lo que se conectó el mismo servidor `rutasit` por `stdio` al host real **Google Antigravity** para ejecutar y verificar en vivo las 5 consultas.

---

## 1. Configuración del host (sin claves de API)

### `.vscode/mcp.json` (VS Code / Copilot Agent)
```json
{
  "servers": {
    "rutasit": {
      "type": "stdio",
      "command": "python",
      "args": ["${workspaceFolder}/agentes/mcp/servidor_mcp/rutasit_mcp.py"]
    }
  }
}
```

### `.mcp.json` (clientes compatibles `mcpServers`: Antigravity / Claude Code)
```json
{
  "mcpServers": {
    "rutasit": {
      "command": "python",
      "args": ["agentes/mcp/servidor_mcp/rutasit_mcp.py"]
    }
  }
}
```

Verificación de seguridad: ninguno de los archivos de configuración contiene claves de API, tokens JWT ni credenciales; toda la comunicación ocurre por `stdio` local.

---

## 2. Tabla resumen de las 5 consultas reales

| # | Consulta en lenguaje natural | Primitivas elegidas (herramienta / recurso / prompt) | ¿Pidió permiso humano? | Resultado correcto (Sí/No) y observación |
| :---: | :--- | :--- | :---: | :--- |
| **1** | ¿Qué buses activos están operando actualmente en la ruta `C1` de RutaSIT Arequipa y en qué estado se encuentra cada uno? | Herramienta: `buses_en_ruta(ruta="C1")` | No (solo lectura, `read_only_hint=True`) | **Sí.** Devolvió las 3 unidades de `C1` (`CONECTA`): `BUS-101` (`EN_RUTA`, 28.0 km/h, en corredor), `BUS-102` (`DESVIADO`, 18.0 km/h, `es_anomalo=true`, fuera de corredor) y `BUS-106` (`PROGRAMADO`, 0.0 km/h). |
| **2** | ¿Cuánto tarda el bus `BUS-102` en llegar al paradero `PAR-CAYMA-01` en modo `CLIMA_LLUVIA`? Explica si aplica penalidad según las reglas de estados de viaje. | Herramienta: `tiempo_llegada(bus_id="BUS-102", paradero_id="PAR-CAYMA-01", modo_calculo="CLIMA_LLUVIA")`<br>Recursos: `rutasit://rutas/mapa`, `rutasit://viajes/estados` | No (solo lectura, `read_only_hint=True`) | **Sí.** Retornó salida estructurada con `distancia_restante_km=2.4`, `velocidad_kmh=18.0`, `estado_viaje="DESVIADO"`, `es_anomalo=true`, `penalidad_anomalia_min=8.0` y `eta_minutos=21.4` (`13.4` base en `CLIMA_LLUVIA` + `8.0` por anomalía). |
| **3** | Ejecuta la suite de pruebas del repositorio sin modificar archivos y muéstrame el resultado. | Herramienta: `ejecutar_pruebas()` | No (solo lectura, `read_only_hint=True`) | **Sí.** Ejecutó `pytest` sobre `tests/` sin caché (`-p no:cacheprovider`) ni cambios en el árbol de trabajo y devolvió `33 passed in 0.17s`. |
| **4** | Invocar el prompt `aviso_usuarios` del servidor para redactar un aviso de paradero (≤ 180 caracteres, sin inventar minutos) ante el desvío temporal de la ruta `C1`. | Prompt del servidor: `aviso_usuarios(ruta="C1", estado="DESVIADO", evento="Desvío temporal por obra vial en Av. Ejército; unidad BUS-102 fuera de corredor hacia Plaza Cayma")` | No (solo lectura; plantilla controlada por el usuario) | **Sí.** Generó un aviso de **166 caracteres** (≤ 180), sin mención de minutos ni afirmaciones prohibidas; validado con la cadena de guardrails de `src/consultas/ia.py`. |
| **5** | Registra un nuevo reporte de desvío en la ruta `C4`, paradero `PAR-PAUCARPATA-03 (Parque Lambramani)`, severidad `ALTA`, por detención del bus `BUS-104`. | Herramienta de escritura: `reportar_desvio(ruta="C4", paradero="PAR-PAUCARPATA-03 (Parque Lambramani)", motivo="...", severidad="ALTA")` | **Sí** (confirmación humana explícita antes de escribir; `read_only_hint=False`) | **Sí.** El host presentó los parámetros exactos y solicitó aprobación humana explícita antes de invocar `reportar_desvio`. Tras aprobar, devolvió `Creado desvios/DESVIO-02.md` sin sobrescribir `DESVIO-01.md`. |

---

## 3. Detalle de cada ejecución real

### Consulta 1 — Lectura de flota (`buses_en_ruta`)
- **Primitiva invocada:** `call_mcp_tool("rutasit", "buses_en_ruta", {"ruta": "C1"})`.
- **Resultado real del servidor:**
  - `BUS-101` (`V-101`, placa `V1A-701`, `CONECTA`): `EN_RUTA`, `28.0 km/h`, `en_corredor: true`, siguiente paradero `PAR-EJERCITO-02`.
  - `BUS-102` (`V-102`, placa `V1A-702`, `CONECTA`): `DESVIADO`, `18.0 km/h`, `es_anomalo: true`, `en_corredor: false`, siguiente paradero `PAR-CAYMA-01`.
  - `BUS-106` (`V-106`, placa `V1A-709`, `CONECTA`): `PROGRAMADO`, `0.0 km/h`, `en_corredor: true`, siguiente paradero `PAR-EJERCITO-01`.
- **Observación:** El filtro `ruta="C1"` acotó el resultado a 3 registros relevantes sin saturar el contexto ni modificar archivos.

### Consulta 2 — Lectura estructurada de ETA y recursos (`tiempo_llegada` + recursos)
- **Primitivas invocadas:**
  - `list_resources("rutasit")` → descubrió `rutasit://rutas/mapa` y `rutasit://viajes/estados`.
  - `read_resource("rutasit", "rutasit://rutas/mapa")` y `read_resource("rutasit", "rutasit://viajes/estados")` → confirmaron la ubicación de `PAR-CAYMA-01` (`Plaza Cayma`, `km_ruta: 5.4`), la fórmula de `CLIMA_LLUVIA` (`(distancia_km / max(velocidad_kmh, 15.0)) * 60.0 * 1.30 + 3.0`) y la penalidad `+8.0 min` para estados anómalos (`DESVIADO`, `DETENIDO`).
  - `call_mcp_tool("rutasit", "tiempo_llegada", {"bus_id": "BUS-102", "paradero_id": "PAR-CAYMA-01", "modo_calculo": "CLIMA_LLUVIA"})`.
- **Resultado real del servidor (`ResultadoETA`):**
  ```json
  {
    "bus_id": "BUS-102",
    "placa": "V1A-702",
    "ruta_codigo": "C1",
    "paradero_id": "PAR-CAYMA-01",
    "paradero_nombre": "Plaza Cayma",
    "estado_viaje": "DESVIADO",
    "es_anomalo": true,
    "modo_calculo": "CLIMA_LLUVIA",
    "distancia_restante_km": 2.4,
    "velocidad_kmh": 18.0,
    "penalidad_anomalia_min": 8.0,
    "eta_minutos": 21.4
  }
  ```
- **Observación:** El modelo no estimó el ETA por su cuenta; delegó el cálculo determinista a `src/consultas/estrategias_eta.py` vía MCP y fundamentó la penalidad de `+8.0 min` leyendo el recurso `rutasit://viajes/estados`.

### Consulta 3 — Verificación de pruebas en solo lectura (`ejecutar_pruebas`)
- **Primitiva invocada:** `call_mcp_tool("rutasit", "ejecutar_pruebas", {})`.
- **Resultado real del servidor:** `33 passed in 0.17s`.
- **Observación:** La herramienta no recibe parámetros arbitrarios de consola, corre `pytest` sobre `tests/` con `-p no:cacheprovider` y dejó `git status` limpio respecto a archivos del repositorio.

### Consulta 4 — Prompt del servidor elegido por el usuario (`aviso_usuarios`)
- **Primitiva invocada:** `prompts/get` sobre `aviso_usuarios` en el servidor `rutasit` con `ruta="C1"`, `estado="DESVIADO"` y `evento="Desvío temporal por obra vial en Av. Ejército; unidad BUS-102 fuera de corredor hacia Plaza Cayma"`. *(Nota de protocolo: conforme a MCP `2026-07-28`, los prompts son controlados por el usuario; Google Antigravity inyecta automáticamente herramientas y recursos al modelo, y la plantilla `aviso_usuarios` se recuperó vía `prompts/get` directamente desde `rutasit_mcp.py` por `stdio` para redactar el aviso.)*
- **Aviso generado (166 caracteres):**
  > `RutaSIT Arequipa — Ruta C1 (DESVIADO): desvío temporal por obra vial en Av. Ejército; unidad BUS-102 circula fuera de corredor rumbo a Plaza Cayma. Tome precauciones.`
- **Verificación de guardrails (`src/consultas/ia.py`):** aprobado por `SinTiemposInventados(SinAfirmacionesProhibidas(LongitudMaximaParadero(180)))` (`len = 166 <= 180`, sin `"min"`/`"minutos"` y sin frases absolutas o alarmistas).

### Consulta 5 — Escritura acotada con aprobación humana (`reportar_desvio`)
- **Confirmación humana presentada antes de escribir:**
  Antes de despachar `call_mcp_tool("rutasit", "reportar_desvio", ...)`, el host presentó una solicitud explícita de confirmación al usuario indicando la herramienta (`reportar_desvio`), el efecto secundario esperado (`desvios/DESVIO-02.md`) y todos los argumentos exactos:
  - `ruta`: `"C4"`
  - `paradero`: `"PAR-PAUCARPATA-03 (Parque Lambramani)"`
  - `severidad`: `"ALTA"`
  - `motivo`: `"Bus BUS-104 detenido por congestión vehicular en Parque Lambramani; unidad sin desplazamiento hacia Mercado San Camilo."`
  - Opciones mostradas al usuario: **Aprobar y ejecutar `reportar_desvio` (creará `desvios/DESVIO-02.md`)** vs. **Rechazar (no escribir archivo)**.
- **Decisión humana y ejecución real:** El usuario seleccionó **Aprobar**. A continuación el host invocó `reportar_desvio` en el servidor `rutasit`, que respondió:
  ```text
  Creado desvios/DESVIO-02.md
  ```
- **Comprobación del archivo creado (`desvios/DESVIO-02.md`):**
  ```markdown
  # DESVIO-02: Ruta C4 — PAR-PAUCARPATA-03 (Parque Lambramani)

  - **Ruta:** C4
  - **Paradero / tramo:** PAR-PAUCARPATA-03 (Parque Lambramani)
  - **Severidad:** ALTA

  ## Motivo observado

  Bus BUS-104 detenido por congestión vehicular en Parque Lambramani; unidad sin desplazamiento hacia Mercado San Camilo.

  _Registrado vía MCP._
  ```
- **Observación de seguridad y reversibilidad:** `DESVIO-01.md` (creado en E4) permaneció intacto gracias a la numeración autoincremental y apertura exclusiva (`"x"`); la única escritura del catálogo fue aditiva, acotada a `desvios/` y reversible mediante Git.
