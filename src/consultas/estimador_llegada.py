"""Estimador puro de hora de llegada al paradero (HU-12, RutaSIT Arequipa)."""
from datetime import datetime, timedelta

from src.consultas.estrategias_eta import FabricaEstrategiasETA, calcular_eta_a_paradero

_FABRICA_ETA = FabricaEstrategiasETA()
_MAX_ANTIGUEDAD_GPS_SEG = 60


def _formatear_hora_llegada(hora_actual: datetime, eta_minutos: float) -> str:
    """Suma los minutos estimados a la hora actual y devuelve formato HH:MM."""
    llegada = hora_actual + timedelta(minutes=eta_minutos)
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
    """Estima la hora de llegada del bus al paradero reutilizando las estrategias ETA."""
    borde = _evaluar_casos_borde(
        placa,
        paradero,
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
        placa,
        paradero,
        eta_minutos,
        hora_llegada,
        f"Bus {placa} en camino a {paradero} (llegada estimada {hora_llegada}).",
    )
