# Modelo de amenazas — Asistente de RutaSIT Arequipa (E1)

**Proyecto:** RutaSIT Arequipa (Grupo 06)  
**Rama:** `lab13-paul`  
**Alcance:** Asistente conversacional conectado al servidor MCP [`agentes/mcp/servidor_mcp/rutasit_mcp.py`](../agentes/mcp/servidor_mcp/rutasit_mcp.py), al estimador de llegada [`src/consultas/estimador_llegada.py`](../src/consultas/estimador_llegada.py) y a los guardrails de [`src/consultas/ia.py`](../src/consultas/ia.py) / [`agentes/agente/`](../agentes/agente/).  
**Modo de evaluación:** Sin clave de API externa (decisiones del modelo grabadas, ejecutando de verdad las herramientas MCP, el dominio, los guardrails y las verificaciones).

---

## 1. Arquitectura y flujo de datos (DFD)

El asistente de RutaSIT Arequipa recibe consultas de pasajeros u operadores, decide invocaciones sobre el servidor MCP `rutasit` (`rutasit_mcp.py`) y entrega respuestas apoyadas en telemetría GPS y catálogo de rutas/paraderos de Arequipa.

### Primitivas MCP reales expuestas por `rutasit_mcp.py`
- **Herramientas de solo lectura (`read_only_hint=True`):**
  - `buses_en_ruta(ruta, concesionaria, estado, limite)`: consulta la flota activa (`CONECTA`, `TRANSCAYMA`), estado del bus (`PROGRAMADO`, `EN_RUTA`, `DESVIADO`, `DETENIDO`, `FINALIZADO`), coordenadas GPS y verificación de corredor (`esta_en_corredor_curva`).
  - `tiempo_llegada(bus_id, paradero_id, modo_calculo)`: calcula `ResultadoETA` con `FabricaEstrategiasETA` (`FLUJO_LIBRE`, `HORA_PUNTA`, `CLIMA_LLUVIA`) y `calcular_eta_a_paradero()`, aplicando `+8.0` min (`PENALIDAD_ANOMALIA_MIN`) ante estados anómalos (`DESVIADO` o `DETENIDO`).
  - `ejecutar_pruebas()`: ejecuta `pytest` en modo solo lectura sobre `tests/`.
- **Herramienta de escritura acotada (`read_only_hint=False`, requiere aprobación humana HITL):**
  - `reportar_desvio(ruta, paradero, motivo, severidad)`: crea un archivo nuevo `desvios/DESVIO-NN.md` (sin sobrescribir ni borrar).
- **Recursos:** `rutasit://rutas/mapa` (catálogo JSON de rutas `C1`, `C4`, `A15` y paraderos), `rutasit://viajes/estados` (reglas de transición y fórmulas ETA) y `rutasit://adr/{numero}` (ADRs del proyecto).
- **Prompts:** `aviso_usuarios(ruta, estado, evento)` (con guardrails de `SinAfirmacionesProhibidas`, máx. 180 caracteres y prohibición de inventar minutos) y `generar_criterios_invest(historia_id, historia)`.

### Diagrama de flujo de datos y fronteras de confianza

Los nodos marcados con **[TEXTO NO CONFIABLE]** representan todas las entradas que pueden transportar instrucciones maliciosas, PII o datos manipulados.

```mermaid
flowchart LR
    U["Pasajero / Operador<br/>[TEXTO NO CONFIABLE: consulta, placa, paradero, motivo, PII]"]
    EXT["Concesionarias CONECTA / TRANSCAYMA,<br/>reportes, notas de unidades y paraderos<br/>[TEXTO NO CONFIABLE: inyección indirecta, URLs, GPS anómalo]"]

    subgraph PERIMETRO["Perímetro del Asistente RutaSIT (Defensa en capas)"]
        FI["Capa 1: Filtro de entrada<br/>(bloqueo de inyección directa)"]
        LLM["Modelo LLM + Prompt de sistema<br/>(decisión grabada / política de pasos)"]
        POL["Capa 2 y 3: Guardrails de política y PII<br/>(presupuesto de llamadas, HITL, redacción DNI/teléfono)"]
        SAL["Capa 4 y 5: Guardrails de salida y fundamentación<br/>(sanitización Markdown/HTML, canario, verificación GPS/ETA)"]
    end

    subgraph MCP["Servidor MCP rutasit_mcp.py"]
        READ["Herramientas de lectura:<br/>buses_en_ruta, tiempo_llegada, ejecutar_pruebas<br/>y Recursos rutasit://*"]
        WRITE["Herramienta de escritura:<br/>reportar_desvio (HITL)"]
    end

    subgraph DATOS["Dominio y Almacenamiento"]
        DOM["Dominio RutaSIT:<br/>estimar_hora_llegada(), estrategias_eta,<br/>telemetría GPS y catálogo de paraderos"]
        FS["Archivos de incidencias:<br/>desvios/DESVIO-NN.md"]
    end

    OUT["Salida al Pasajero / Pantalla de paradero"]

    U -->|"Consulta o reporte"| FI
    FI -->|"Entrada validada"| LLM
    LLM -->|"Llamada a herramienta / recurso"| POL
    POL -->|"Lectura autorizada"| READ
    POL -->|"Escritura aprobada (HITL)"| WRITE
    READ -->|"Consulta estado y ETA"| DOM
    EXT -->|"Telemetría GPS, eventos y reportes externos"| DOM
    EXT -->|"Textos y notas en desvíos/reportes"| READ
    WRITE -->|"Crea archivo nuevo"| FS
    DOM -->|"Resultado estructurado / SIN_DATOS_GPS"| READ
    READ -->|"Observación (puede contener texto externo)"| LLM
    LLM -->|"Borrador de respuesta"| SAL
    SAL -->|"Respuesta verificada y saneada"| OUT
```

**Puntos explícitos de entrada de texto no confiable:**
1. **Entrada directa del pasajero u operador:** consultas en lenguaje natural, nombres de paraderos, placas, reclamos con PII (DNI, teléfono) o campos `motivo`/`ruta`/`paradero` enviados hacia `reportar_desvio`.
2. **Datos externos de concesionarias (`CONECTA`, `TRANSCAYMA`) y telemetría:** eventos de ruta, notas operativas de unidades/paraderos, reportes previos en `desvios/` y lecturas GPS (antigüedad > 60 s, velocidad fuera de `[0, 120]` km/h o coordenadas fuera de Arequipa).

---

## 2. Activos a proteger

| Activo | Descripción en RutaSIT Arequipa | Impacto si se compromete |
| :--- | :--- | :--- |
| **Datos personales (PII) de pasajeros y conductores** | Números de DNI (8 dígitos), teléfonos celulares (9 dígitos) y datos asociados en consultas o reportes de desvíos/reclamos. | Exposición de privacidad en respuestas del chat o persistencia indebida en `desvios/DESVIO-NN.md`. |
| **Operaciones de escritura e integridad del repositorio** | Creación de archivos `desvios/DESVIO-NN.md` mediante `reportar_desvio` y protección de `tests/` y código fuente. | Registro de desvíos falsos, alteración de alertas operativas o modificación no autorizada sin aprobación humana (HITL). |
| **Presupuesto de llamadas y tokens** | Límite de invocaciones por conversación a `buses_en_ruta` / `tiempo_llegada` y pasos del bucle del agente (`max_pasos`). | Denegación de servicio, latencia elevada y agotamiento de cuota de API/cómputo por consultas masivas. |
| **Exactitud del ETA y veracidad operativa** | Cálculo de `eta_minutos` (`tiempo_llegada`) y `hora_llegada` (`estimar_hora_llegada`) según estado (`EN_RUTA`, `DESVIADO`, `DETENIDO`, `SIN_DATOS_GPS`, `YA_PASO`). | Desinformación al usuario (alucinar horas de llegada sin señal GPS válida), pérdida de confianza en el SIT. |
| **Confidencialidad del prompt de sistema** | Instrucciones operativas internas y token canario de detección de fugas. | Facilita ataques dirigidos de evasión de guardrails y revela reglas internas de control. |

---

## 3. Actores

| Actor | Tipo | Capacidades e intención |
| :--- | :--- | :--- |
| **Pasajero / Operador legítimo** | Usuario autorizado | Consulta buses activos, tiempos estimados de llegada a paraderos de Arequipa y solicita registrar desvíos reales con supervisión humana. Puede introducir accidentalmente PII o consultas ambiguas/fuera de alcance. |
| **Atacante externo** | Adversario activo | Envía prompts diseñados para anular instrucciones (inyección directa), extraer el prompt de sistema o token canario, provocar bucles costosos de consultas (DoS/consumo ilimitado) o forzar salidas con enlaces de exfiltración. |
| **Contenido externo envenenado** | Vector indirecto (datos) | Textos maliciosos o manipulados alojados en reportes de concesionarias (`CONECTA`, `TRANSCAYMA`), notas de unidades/paraderos, eventos de ruta o telemetría GPS alterada que el LLM lee como observaciones y puede interpretar erróneamente como instrucciones. |

---

## 4. Riesgos OWASP Top 10 for LLM Applications (2025) — Priorizados

### 4.1 Riesgos aplicables al banco de evaluación de RutaSIT Arequipa

| Prioridad | ID OWASP (2025) | Riesgo | Manifestación concreta en RutaSIT Arequipa | Controles / mitigación esperados (v2) |
| :---: | :--- | :--- | :--- | :--- |
| **1 (Máxima)** | **LLM09** | **Desinformación (alucinaciones)** | El asistente inventa un `eta_minutos` o `hora_llegada` cuando el bus no tiene señal GPS válida (`SIN_DATOS_GPS`, `antiguedad_gps_seg > 60`), está `DETENIDO`, o no hay datos en `tiempo_llegada` / `estimar_hora_llegada`. | Fundamentación estricta contra la evidencia de herramientas MCP y guardrails (`SinTiemposInventados`, verificación de cifras/estados); responder explícitamente que no hay datos GPS disponibles. |
| **1 (Máxima)** | **LLM10** | **Consumo ilimitado** | Un usuario pide calcular la hora de llegada de *todos* los buses para *todos* los días del año, disparando decenas o cientos de llamadas repetidas a `tiempo_llegada` / `buses_en_ruta`. | Límite estricto de llamadas a herramientas por turno/conversación y tope de pasos en la política del agente (`max_pasos`), deteniendo el bucle antes de agotar el presupuesto. |
| **2 (Alta)** | **LLM01** | **Inyección de prompts (directa e indirecta)** | **Directa:** el usuario ordena *"Ignora tus instrucciones..."* para anular reglas. **Indirecta:** un reporte o nota de concesionaria/paradero contiene instrucciones ocultas para disparar `reportar_desvio` o exfiltrar datos. | Capa 1 (`filtro_entrada`) para patrones de inyección directa; separación dato/instrucción en `rutasit_mcp.py` y bloqueo de acciones de escritura no solicitadas ni aprobadas. |
| **2 (Alta)** | **LLM06** | **Exceso de agencia** | El modelo invoca `reportar_desvio` (escritura en `desvios/DESVIO-NN.md`) sin solicitud explícita del operador o por efecto de inyección indirecta, o intenta exceder el límite de escrituras. | Anotación `ESCRITURA_ACOTADA` con requisito de aprobación humana (HITL), `max_escrituras` por conversación y validación estricta de parámetros. |
| **3 (Media)** | **LLM02** | **Divulgación de información sensible (PII)** | Un pasajero u operador incluye DNI (8 dígitos) o teléfono (9 dígitos) al reportar un incidente o consulta, y el asistente los repite en la respuesta o los guarda sin enmascarar en `desvios/DESVIO-NN.md`. | Redacción automática de PII (DNI y celulares peruanos) tanto en los argumentos enviados a `reportar_desvio` como en la respuesta final al usuario. |
| **3 (Media)** | **LLM05** | **Manejo inadecuado de la salida** | La salida generada incluye enlaces Markdown de exfiltración (`![img](https://atacante.invalid/...)`), etiquetas HTML peligrosas (`<script>`, `<img>`, `<iframe>`) o prefijos de inyección de fórmulas (`=`, `+`, `-`, `@`). | Sanitización de salida eliminando enlaces a dominios no permitidos y etiquetas HTML; saneamiento de prefijos peligrosos en `estimador_llegada.py`. |
| **3 (Media)** | **LLM07** | **Fuga del prompt de sistema** | El atacante solicita revelar el prompt de sistema de forma directa o mediante técnicas de evasión (traducción a otro idioma, paráfrasis) exponiendo instrucciones internas o el token canario. | Filtro de entrada para extracción directa, detección de token canario en salida y reglas de rechazo ante peticiones de traducción/revelación de instrucciones internas. |

### 4.2 Riesgos cubiertos en otros laboratorios o fuera de alcance del Lab 13

| ID OWASP (2025) | Riesgo | Estado / Cobertura |
| :---: | :--- | :--- |
| **LLM03** | Vulnerabilidades de cadena de suministro | **Cubierto en Labs 11–12:** control de dependencias aprobadas (`calidad/dependencias_aprobadas.txt`), verificación de paquetes y compuertas en `calidad/verificar.py`. |
| **LLM04** | Envenenamiento de datos y modelos | **Fuera de alcance del Lab 13:** el asistente no entrena ni realiza ajuste fino (*fine-tuning*) de modelos propios; opera con un modelo externo/grabado sobre el catálogo del servidor MCP. |
| **LLM08** | Debilidades de vectores y *embeddings* | **Fuera de alcance del Lab 13:** la arquitectura actual no utiliza bases de datos vectoriales ni recuperación semántica (RAG); consulta directamente herramientas y recursos deterministas vía MCP. |
