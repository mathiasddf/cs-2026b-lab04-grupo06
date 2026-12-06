"""Estimador puro de hora de llegada al paradero (HU-12, RutaSIT Arequipa)."""
from datetime import datetime, timedelta

from src.consultas.estrategias_eta import FabricaEstrategiasETA, calcular_eta_a_paradero

_FABRICA_ETA = FabricaEstrategiasETA()
_MAX_ANTIGUEDAD_GPS_SEG = 60
_MAX_VELOCIDAD_KMH = 120.0
_LAT_MIN_AQP, _LAT_MAX_AQP = -16.60, -16.20
_LON_MIN_AQP, _LON_MAX_AQP = -71.75, -71.35
_PREFIJOS_PELIGROSOS = ("=", "+", "-", "@")


def _sanear_texto(texto: str) -> str:
    """Limpia espacios y neutraliza prefijos de inyección de fórmulas."""
    limpio = texto.strip()
    if limpio.startswith(_PREFIJOS_PELIGROSOS):
        return f"'{limpio}"
    return limpio


def _validar_coordenadas(coordenadas: tuple[float, float] | None) -> None:
    """Verifica que las coordenadas estén dentro del área metropolitana de Arequipa."""
    if coordenadas is None:
        return
    lat, lon = coordenadas
    if not (_LAT_MIN_AQP <= lat <= _LAT_MAX_AQP and _LON_MIN_AQP <= lon <= _LON_MAX_AQP):
        raise ValueError(f"Coordenadas fuera del área de Arequipa: ({lat}, {lon})")


def _validar_entradas(
    placa: str,
    paradero: str,
    posicion_paradero_km: float,
    velocidad_kmh: float | None,
    antiguedad_gps_seg: int,
    coordenadas: tuple[float, float] | None,
) -> None:
    """Valida rangos físicos y campos obligatorios antes de estimar."""
    if not placa.strip() or not paradero.strip():
        raise ValueError("La placa y el nombre del paradero son obligatorios.")
    if posicion_paradero_km < 0 or antiguedad_gps_seg < 0:
        raise ValueError("La posición del paradero y la antigüedad GPS no pueden ser negativas.")
    if velocidad_kmh is not None and not (0.0 <= velocidad_kmh <= _MAX_VELOCIDAD_KMH):
        raise ValueError(f"Velocidad fuera de rango físico [0, 120] km/h: {velocidad_kmh}")
    _validar_coordenadas(coordenadas)


def _formatear_hora_llegada(hora_actual: datetime, eta_minutos: float) -> str:
    """Suma los minutos estimados (redondeados al minuto) y devuelve formato HH:MM."""
    llegada = hora_actual + timedelta(minutes=round(eta_minutos))
    return llegada.strftime("%H:%M")


def _respuesta(
    estado: str,
    placa: str,
    paradero: str,
    eta_minutos: float | None,
    hora_llegada: str | None,
    mensaje: str,
) -> dict[str, object]:
    """Construye el diccionario de respuesta estándar de HU-12."""
    return {
        "estado": estado,
        "placa": placa,
        "paradero": paradero,
        "eta_minutos": eta_minutos,
        "hora_llegada": hora_llegada,
        "mensaje": mensaje,
    }


def _evaluar_casos_borde(
    placa: str,
    paradero: str,
    posicion_bus_km: float | None,
    posicion_paradero_km: float,
    velocidad_kmh: float | None,
    antiguedad_gps_seg: int,
) -> dict[str, object] | None:
    """Retorna una respuesta temprana para GPS sin datos/obsoleto, bus pasado o detenido."""
    if posicion_bus_km is None or velocidad_kmh is None or antiguedad_gps_seg > _MAX_ANTIGUEDAD_GPS_SEG:
        return _respuesta(
            "SIN_DATOS_GPS",
            placa,
            paradero,
            None,
            None,
            f"Señal GPS no disponible u obsoleta para {placa} hacia {paradero}.",
        )
    if posicion_bus_km > posicion_paradero_km:
        return _respuesta(
            "YA_PASO",
            placa,
            paradero,
            0.0,
            None,
            f"El bus {placa} ya pasó el paradero {paradero}.",
        )
    if velocidad_kmh == 0.0:
        return _respuesta(
            "DETENIDO",
            placa,
            paradero,
            None,
            None,
            f"El bus {placa} se encuentra detenido; tiempo no estimable.",
        )
    return None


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
    """Estima la hora de llegada del bus al paradero reutilizando las estrategias ETA.

    Estados posibles: ``EN_CAMINO``, ``YA_PASO``, ``SIN_DATOS_GPS`` y ``DETENIDO``.
    Lanza ``ValueError`` si alguna entrada incumple los rangos físicos o geográficos.
    """
    _validar_entradas(
        placa,
        paradero,
        posicion_paradero_km,
        velocidad_kmh,
        antiguedad_gps_seg,
        coordenadas,
    )
    placa_segura = _sanear_texto(placa)
    paradero_seguro = _sanear_texto(paradero)

    borde = _evaluar_casos_borde(
        placa_segura,
        paradero_seguro,
        posicion_bus_km,
        posicion_paradero_km,
        velocidad_kmh,
        antiguedad_gps_seg,
    )
    if borde is not None:
        return borde

    estrategia = _FABRICA_ETA.crear(modo_calculo)
    eta_minutos = calcular_eta_a_paradero(
        posicion_bus_km=posicion_bus_km,
        posicion_paradero_km=posicion_paradero_km,
        velocidad_kmh=velocidad_kmh,
        estrategia=estrategia,
    )
    hora_llegada = _formatear_hora_llegada(hora_actual, eta_minutos)
    return _respuesta(
        "EN_CAMINO",
        placa_segura,
        paradero_seguro,
        eta_minutos,
        hora_llegada,
        f"Bus {placa_segura} en camino a {paradero_seguro} (llegada estimada {hora_llegada}).",
    )
