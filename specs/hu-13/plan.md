# Plan técnico · HU-13 — Alertar desvío prolongado de unidad en ruta

## 1. Ubicación y arquitectura
- **Módulo nuevo:** `src/consultas/detector_desvio.py`
- **Cumplimiento arquitectónico (ADR-001 y `.importlinter`):**
  - **FF-01 (Capas):** se ubica al nivel de dominio puro en `src.consultas` sin importar desde `src.consultas.servicio` (cero ciclos).
  - **FF-02 (Puertos y dominio puro):** no importa SDKs externos, `src.consultas.externos`, `src.consultas.antes` ni `src.consultas.proveedores_gps`.

## 2. Reutilización de código existente
- De `src/consultas/estados.py`: alineación con los estados operativos del viaje (`EN_RUTA`, `DESVIADO`).
- Regla de obsolescencia GPS de `HU-03`: `antiguedad_gps_seg > 60` implica `SIN_DATOS_GPS`.
- Tolerancia de corredor de RutaSIT: `0.002` grados; umbral temporal de desvío prolongado: `> 120` segundos.

## 3. Diseño de interfaz pública y funciones puras
```python
def evaluar_desvio_prolongado(
    placa: str,
    ruta: str,
    distancia_corredor_grados: float | None,
    duracion_fuera_seg: int,
    antiguedad_gps_seg: int = 0,
    coordenadas: tuple[float, float] | None = None,
) -> dict[str, object]:
```
Retorna un diccionario con `estado` (`"EN_CORREDOR" | "DESVIO_LEVE" | "DESVIO_PROLONGADO" | "SIN_DATOS_GPS"`), `placa`, `ruta`, `requiere_alerta` (`bool`) y `mensaje` (`str`).

## 4. Restricciones de calidad (8/8 compuertas)
- Solo importaciones de `calidad/dependencias_aprobadas.txt` (biblioteca estándar / `src`).
- Cobertura `>= 85 %`, `ruff` `0` hallazgos, `bandit` `0` hallazgos, `radon` máximo rango **B**, `0` secretos y `import-linter` en verde.
