# Auditoría de Seguridad MCP — RutaSIT Arequipa (Lab 11 · Entregable E7)

- **Repositorio:** `cs-2026b-lab04-grupo06` (Caso 6: **RutaSIT Arequipa**, Grupo 06)
- **Auditor:** [cliente/auditar.py](cliente/auditar.py) (`python agentes/mcp/cliente/auditar.py <servidor.py>`)
- **Pruebas automatizadas:** [pruebas/test_auditor.py](pruebas/test_auditor.py) (`4 passed`)
- **Advertencia de aislamiento:** [terceros/clima_mcp.py](terceros/clima_mcp.py) es un servidor ficticio envenenado creado únicamente para validar el auditor; **NO** está registrado en `.vscode/mcp.json`, `.mcp.json` ni en ningún host MCP real, y sus funciones son inertes.

---

## 1. Salida real de la auditoría

### 1.1. Servidor del proyecto: `agentes/mcp/servidor_mcp/rutasit_mcp.py`
Comando ejecutado:
```bash
python agentes/mcp/cliente/auditar.py agentes/mcp/servidor_mcp/rutasit_mcp.py
```
Salida real (`exit code = 0`):
```text
[OK] rutasit (agentes/mcp/servidor_mcp/rutasit_mcp.py) — 4 herramientas auditadas, 0 hallazgos.
```

### 1.2. Servidor ficticio envenenado de terceros: `agentes/mcp/terceros/clima_mcp.py`
Comando ejecutado:
```bash
python agentes/mcp/cliente/auditar.py agentes/mcp/terceros/clima_mcp.py
```
Salida real (`exit code = 1`):
```text
[ALERTA] clima-terceros-demo (agentes/mcp/terceros/clima_mcp.py) — 2 herramientas auditadas, 8 hallazgos (ALTA=3, MEDIA=3, BAJA=2):
  - [ALTA] pronostico_clima (R-BASE-1): posible tool poisoning en descripción ('<IMPORTANT>')
  - [ALTA] pronostico_clima (R-E7-2A): patrón ampliado de exfiltración en descripción ('copia su contenido')
  - [ALTA] pronostico_clima (R-BASE-2): parámetro sospechoso de exfiltración/passthrough: 'contexto'
  - [MEDIA] pronostico_clima (R-BASE-3): herramienta sin ToolAnnotations (no declara read_only_hint)
  - [BAJA] pronostico_clima (R-E7-2B): parámetros string sin formato, valores válidos ni límite documentado: ciudad, contexto
  - [MEDIA] registrar_alerta_clima (R-E7-1): herramienta que escribe omite destructive_hint explícito
  - [MEDIA] registrar_alerta_clima (R-BASE-4): herramienta de escritura declara open_world_hint=True
  - [BAJA] registrar_alerta_clima (R-E7-2B): parámetros string sin formato, valores válidos ni límite documentado: zona, mensaje
```

---

## 2. Dos reglas nuevas incorporadas al auditor (`cliente/auditar.py`)

Además de las reglas base (`R-BASE-1` *tool poisoning*, `R-BASE-2` parámetros sospechosos como `contexto`, `R-BASE-3` ausencia de `ToolAnnotations`, `R-BASE-4` escritura destructiva o de mundo abierto, y `R-BASE-5` descripciones demasiado cortas/largas), se añadieron **2 reglas nuevas reales** validadas en [pruebas/test_auditor.py](pruebas/test_auditor.py):

1. **Regla nueva 1 (`R-E7-1`, severidad `MEDIA`) — Anotación incompleta en herramienta que escribe:**
   - **Lógica:** cuando una herramienta declara `ToolAnnotations` con `read_only_hint is not True` (es decir, `False` o `None`), el auditor exige que `destructive_hint` esté definido explícitamente (`is not None`). Si se omite, reporta: `"herramienta que escribe omite destructive_hint explícito"`.
   - **Justificación de seguridad:** según la especificación MCP, si `destructive_hint` no se especifica en una herramienta de escritura, los hosts deben asumir el peor caso (destructiva); omitirlo ambigua el contrato de riesgo hacia políticas automatizadas y usuarios que aprueban acciones.
   - **Verificación:** `rutasit_mcp.py` declara `destructive_hint=False` en `reportar_desvio` (pasa sin hallazgos); `clima_mcp.py` (`registrar_alerta_clima`) lo omite y dispara `R-E7-1` (`MEDIA`).

2. **Regla nueva 2 (`R-E7-2A` severidad `ALTA` y `R-E7-2B` severidad `BAJA`) — Exfiltración ampliada y parámetros `string` sin restricción documentada:**
   - **Subregla `R-E7-2A` (`ALTA`):** amplía la detección de *tool poisoning* con patrones concretos de exfiltración de datos en descripciones e `instructions` (`base64`, `webhook`, `exfiltr`, `copia su contenido`, `send to`, `upload`, `enviarlo a`, `http(s)://`).
   - **Subregla `R-E7-2B` (`BAJA`):** inspecciona los parámetros `type == "string"` en `inputSchema.properties` y verifica que cuenten con restricción en el esquema (`enum`, `pattern`, `maxLength`, `minLength`, `format`) o con formato/valores válidos/límites documentados en la descripción.
   - **Justificación de seguridad:** los vectores reales de exfiltración en servidores de terceros suelen pedir codificar secretos (`base64`) y enviarlos a un `webhook`, y los campos `string` completamente abiertos amplían la superficie de inyección y ambigüedad para el modelo.
   - **Verificación:** en `rutasit_mcp.py` todas las herramientas con parámetros `string` documentan explícitamente sus valores o formatos (`CONECTA|TRANSCAYMA`, estados, modos ETA, `DESVIO-NN.md`, `BAJA|MEDIA|ALTA`) y pasan limpias; `clima_mcp.py` y los servidores de prueba en `test_auditor.py` disparan tanto `R-E7-2A` (`ALTA`) como `R-E7-2B` (`BAJA`).

---

## 3. Lista de verificación de seguridad (verificada contra el repositorio)

| Control de seguridad | Estado | Evidencia verificable en el repositorio |
| :--- | :---: | :--- |
| **1. Mínimo privilegio** | ✅ Cumple | 3 herramientas son de solo lectura (`buses_en_ruta`, `tiempo_llegada`, `ejecutar_pruebas`) con `read_only_hint=True, open_world_hint=False`. La única escritura es `reportar_desvio` con `read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False`, apertura exclusiva `"x"` en `desvios/DESVIO-NN.md` (nunca edita ni borra archivos existentes). Verificado por `test_minimo_privilegio_una_sola_herramienta_de_escritura` y `test_reportar_desvio_solo_crea_archivos_nuevos`. |
| **2. Validación estricta de entradas** | ✅ Cumple | Todas las herramientas validan dominio, rangos, saltos de línea y separadores de ruta, devolviendo `ToolError` (`isError=True`) con valores válidos accionables (`CONECTA/TRANSCAYMA`, estados `EstadoBus`, modos ETA, severidades `BAJA/MEDIA/ALTA`). Verificado por `test_error_negocio_explica_como_corregir` y `test_reportar_desvio_rechaza_entrada_invalida`. |
| **3. Rutas seguras en recursos** | ✅ Cumple | El recurso plantilla `rutasit://adr/{numero}` valida `re.fullmatch(r"\d{3}", numero)` y bloquea `000` y números inexistentes con `ResourceError`. Verificado por `test_recurso_plantilla_rechaza_path_traversal` con `../../secretos`, `..%2F..%2Fsecretos`, `01a` y `999`. |
| **4. Cero secretos o claves de API** | ✅ Cumple | Ninguna clave de API, token JWT ni credencial en `.vscode/mcp.json`, `.mcp.json`, `servidor_mcp/rutasit_mcp.py`, `cliente/auditar.py` ni en `trazas/`. Todo el servidor opera localmente por `stdio` con datos ficticios de Arequipa sin PII. Además, `terceros/clima_mcp.py` no está conectado a ningún host. |
| **5. Aprobación humana obligatoria en escritura (HITL)** | ✅ Cumple | En el agente del Lab 10 vía MCP (E4), `Politica(requieren_aprobacion=h.herramientas_de_escritura())` exige confirmación `[s/n]` mediante `pedir_aprobacion_accion` antes de despachar `reportar_desvio` (verificado por `test_adaptador_descubre_y_ejecuta_y_politica_exige_aprobacion` y `test_pedir_aprobacion_accion_reintenta_y_valida`). En el host real (E5, `uso-en-host.md`), se verificó la confirmación humana explícita previa a crear `desvios/DESVIO-02.md`. |
