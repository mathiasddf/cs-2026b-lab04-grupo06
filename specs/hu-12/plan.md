# Plan técnico · HU-12 — Estimar la hora de llegada al paradero

## 1. Ubicación y arquitectura
- **Módulo nuevo:** `src/consultas/estimador_llegada.py`
- **Cumplimiento arquitectónico (ADR-001 y `.importlinter`):**
  - Respeta **FF-01 (Capas):** se ubica al nivel de dominio puro dentro de `src.consultas` y **no** importa desde `src.consultas.servicio` (cero ciclos).
  - Respeta **FF-02 (Puertos y dominio puro):** **no** importa SDKs externos, `src.consultas.externos`, `src.consultas.antes` ni `src.consultas.proveedores_gps`.

## 2. Reutilización de código existente
- De `src/consultas/estrategias_eta.py`:
  - `FabricaEstrategiasETA` para instanciar la estrategia según `modo_calculo` (`"FLUJO_LIBRE"`, `"HORA_PUNTA"`, `"CLIMA_LLUVIA"`).
  - `calcular_eta_a_paradero(posicion_bus_km, posicion_paradero_km, velocidad_kmh, estrategia)` para calcular los minutos estimados sin duplicar fórmulas de velocidad mínima ni redondeo.
- De `docs/design/historia.md` (HU-03):
  - Regla de obsolescencia GPS: `antiguedad_gps_seg > 60` implica señal obsoleta (`SIN_DATOS_GPS`).

## 3. Diseño de interfaz pública y funciones puras
### Función principal pura
```python
def estimar_hora_llegada(
    placa: str,
    paradero: str,
    posicion_bus_km: float | None,
    posicion_paradero_km: float,
    velocidad_kmh: float | None,
    hora_actual: datetime,
    antiguedad_gps_seg: int = 0,
    modo_calculo: str = "FLUJO_LIBRE",
    coordenadas: tuple[float, float] | None = None,
) -> dict[str, object]:
```
Retorna un diccionario inmutable en intención con las claves:
- `estado`: `"EN_CAMINO" | "YA_PASO" | "SIN_DATOS_GPS" | "DETENIDO"`
- `placa`: `str` (saneada)
- `paradero`: `str` (saneado)
- `eta_minutos`: `float | None`
- `hora_llegada`: `str | None` (formato `"HH:MM"`)
- `mensaje`: `str`

### Funciones auxiliares puras
- `_sanear_texto(texto: str) -> str`: elimina espacios extremos y antepone `'` si inicia con `=`, `+`, `-` o `@` (protección contra CSV/formula injection).
- `_validar_entradas(...) -> None`: valida placa/paradero no vacíos, `antiguedad_gps_seg >= 0`, `0.0 <= velocidad_kmh <= 120.0` (si no es `None`), `posicion_paradero_km >= 0` y coordenadas dentro de Arequipa (`lat` en `[-16.60, -16.20]`, `lon` en `[-71.75, -71.35]`) si se proporcionan.
- `_formatear_hora_llegada(hora_actual: datetime, eta_minutos: float) -> str`: suma `timedelta(minutes=eta_minutos)` a `hora_actual` y retorna `"%H:%M"`.

## 4. Restricciones de calidad y seguridad
- Solo importaciones listadas en `calidad/dependencias_aprobadas.txt` (`datetime`, `src.consultas.estrategias_eta`).
- Complejidad ciclomática máxima **B** por función (objetivo **A**, `CC <= 5`).
- Cobertura de pruebas **>= 85 %**.
- **0 hallazgos** en `ruff` y `bandit`, y **0 secretos**.

## 5. Qué NO hacer explícitamente
- No usar `subprocess`, `eval`, `exec`, `pickle`, `shell=True` ni acceso a red o disco.
- No duplicar la lógica de `calcular_eta_a_paradero()` ni de `FabricaEstrategiasETA`.
- No importar `src.consultas.servicio` ni clientes externos.
- No modificar pruebas existentes para hacerlas pasar.
