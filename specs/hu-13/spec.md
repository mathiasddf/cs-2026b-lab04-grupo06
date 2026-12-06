# HU-13 · Alertar desvío prolongado de unidad en ruta

**Contexto:** RutaSIT Arequipa. El sistema ya modela transiciones de estado (`src/consultas/estados.py`), publicación de eventos de ruta (`src/consultas/eventos.py`) y tolerancia geográfica del corredor (`0.002` grados). Esta historia define una función pura de evaluación de desvío prolongado para alertar al operador cuando una unidad se aleja del corredor autorizado más allá del umbral permitido.

**Como** operador de tráfico de RutaSIT Arequipa  
**Quiero** detectar y clasificar automáticamente cuando una unidad presenta un desvío prolongado fuera de su corredor  
**Para** notificar oportunamente a la concesionaria y evitar pérdidas de cobertura en los paraderos asignados.

## Criterios de aceptación (Gherkin)

```gherkin
Escenario 1: Unidad dentro del corredor autorizado
  Dado un bus con placa "V1A-701" de la concesionaria "CONECTA"
  Y una distancia al corredor autorizado de 0.001 grados (dentro de la tolerancia 0.002)
  Y una duración fuera de corredor de 0 segundos
  Cuando evalúo el estado de desvío de la unidad
  Entonces el sistema devuelve estado "EN_CORREDOR"
  Y devuelve requiere_alerta igual a False
  Y sanea la placa y el código de ruta en la respuesta

Escenario 2: Desvío breve aún dentro de ventana de tolerancia temporal
  Dado un bus con distancia al corredor de 0.005 grados (> 0.002)
  Y una duración acumulada fuera de corredor de 45 segundos (<= 120 s)
  Cuando evalúo el estado de desvío de la unidad
  Entonces el sistema devuelve estado "DESVIO_LEVE"
  Y devuelve requiere_alerta igual a False
  Y registra los segundos acumulados sin emitir falsa alarma

Escenario 3: Desvío prolongado que dispara alerta al operador
  Dado un bus con distancia al corredor de 0.006 grados (> 0.002)
  Y una duración acumulada fuera de corredor de 150 segundos (> 120 s)
  Cuando evalúo el estado de desvío de la unidad
  Entonces el sistema devuelve estado "DESVIO_PROLONGADO"
  Y devuelve requiere_alerta igual a True
  Y devuelve un mensaje descriptivo con la placa y ruta afectadas

Escenario 4: Señal GPS obsoleta o ausente
  Dado un bus con distancia al corredor None o antigüedad GPS > 60 segundos (regla HU-03)
  Cuando evalúo el estado de desvío de la unidad
  Entonces el sistema devuelve estado "SIN_DATOS_GPS"
  Y devuelve requiere_alerta igual a False

Escenario 5: Seguridad y validación de entradas
  Dado una entrada con placa vacía, ruta vacía, duración negativa o coordenadas fuera de Arequipa
  Cuando evalúo el estado de desvío de la unidad
  Entonces el sistema lanza ValueError
  Y si la placa o ruta inicia con "=", "+", "-" o "@"
  Entonces el sistema antepone "'" para prevenir inyección de fórmulas
```

## Fuera de alcance
- No persistir alertas en base de datos ni enviar notificaciones HTTP/push externas.
- No modificar `src/consultas/servicio.py` ni acoplar adaptadores de concesionarias.
- No usar modelos LLM para generar el texto de la alerta.
