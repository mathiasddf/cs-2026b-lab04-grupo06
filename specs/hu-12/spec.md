# HU-12 · Estimar la hora de llegada al paradero

**Contexto:** RutaSIT Arequipa (Tabla 7, Caso 6). El sistema ya calcula minutos estimados de llegada mediante estrategias intercambiables (`src/consultas/estrategias_eta.py`) y define el umbral de señal GPS obsoleta en 60 segundos (`HU-03` en `docs/design/historia.md`). Esta historia agrega la estimación pura de la hora exacta de llegada (`HH:MM`) al paradero seleccionado para el pasajero, contemplando los casos borde operativos y validaciones de seguridad.

**Como** pasajero del Sistema Integrado de Transporte (SIT) de Arequipa  
**Quiero** conocer la hora estimada de llegada (`HH:MM`) del próximo bus a mi paradero  
**Para** planificar mi salida y evitar esperas innecesarias o incertidumbre cuando el bus ya pasó o no tiene señal GPS.

## Criterios de aceptación (Gherkin)

```gherkin
Escenario 1: Estimación normal de hora de llegada al paradero
  Dado un bus con placa "V1A-701" ubicado en el kilómetro 2.0 de la ruta
  Y el paradero "Plaza España" ubicado en el kilómetro 5.0
  Y una velocidad válida de 30.0 km/h con señal GPS reciente (antigüedad 10 s)
  Y la hora actual es "14:20" en modo "FLUJO_LIBRE"
  Cuando solicito estimar la hora de llegada al paradero
  Entonces el sistema reutiliza el cálculo de ETA del proyecto (6.0 minutos)
  Y devuelve estado "EN_CAMINO"
  Y devuelve eta_minutos igual a 6.0
  Y devuelve hora_llegada igual a "14:26"
  Y sanea el nombre del paradero y la placa en la respuesta

Escenario 2: Caso borde obligatorio 1 — Bus que ya pasó el paradero
  Dado un bus ubicado en el kilómetro 6.5 de la ruta
  Y el paradero "Yanahuara" ubicado en el kilómetro 5.0 (posición del bus posterior al paradero)
  Y una velocidad válida de 25.0 km/h con señal GPS reciente (antigüedad 5 s)
  Cuando solicito estimar la hora de llegada al paradero
  Entonces el sistema devuelve estado "YA_PASO"
  Y devuelve eta_minutos igual a 0.0
  Y devuelve hora_llegada igual a None
  Y no genera horas negativas ni ETA inválido
  Y devuelve un mensaje claro indicando que el bus ya pasó el paradero

Escenario 3: Caso borde obligatorio 2 — GPS sin datos o señal obsoleta
  Dado un bus cuya posición, velocidad es None o cuya antigüedad de señal GPS supera los 60 segundos (regla HU-03)
  Cuando solicito estimar la hora de llegada al paradero
  Entonces el sistema devuelve estado "SIN_DATOS_GPS"
  Y devuelve eta_minutos igual a None
  Y devuelve hora_llegada igual a None
  Y no inventa ni extrapola una hora de llegada
  Y devuelve un aviso claro de señal GPS no disponible u obsoleta

Escenario 4: Caso borde adicional — Bus detenido en tráfico (velocidad == 0)
  Dado un bus ubicado antes del paradero con velocidad igual a 0.0 km/h y señal GPS reciente
  Cuando solicito estimar la hora de llegada al paradero
  Entonces el sistema evita cualquier ZeroDivisionError
  Y devuelve estado "DETENIDO"
  Y devuelve eta_minutos igual a None
  Y devuelve hora_llegada igual a None
  Y devuelve un aviso indicando que el bus se encuentra detenido y el tiempo no es estimable

Escenario 5: Seguridad y validación de entradas
  Dado una entrada con velocidad negativa o físicamente imposible (> 120.0 km/h),
       o coordenadas fuera del área metropolitana de Arequipa (latitud fuera de [-16.60, -16.20] o longitud fuera de [-71.75, -71.35]),
       o placa o nombre de paradero vacío
  Cuando solicito estimar la hora de llegada al paradero
  Entonces el sistema lanza ValueError con un mensaje descriptivo claro
  Y si el nombre del paradero o la placa inicia con "=", "+", "-" o "@"
  Entonces el sistema lo sanea anteponiendo un apóstrofo (') para prevenir inyección de fórmulas
```

## Fuera de alcance
- Consultas a APIs externas o proveedores GPS reales/simulados (`src/consultas/externos.py`).
- Escritura o lectura de archivos en disco o base de datos.
- Compresión de archivos o exportación a CSV/PDF.
- Envío de notificaciones push o publicación de eventos a observadores.
- Llamadas a modelos de lenguaje (LLM) o explicaciones generadas por IA.
