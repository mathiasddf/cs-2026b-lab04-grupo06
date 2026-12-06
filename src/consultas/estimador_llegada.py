"""Estimador puro de hora de llegada al paradero (HU-12, RutaSIT Arequipa)."""
from datetime import datetime, timedelta

from src.consultas.estrategias_eta import FabricaEstrategiasETA, calcular_eta_a_paradero

_FABRICA_ETA = FabricaEstrategiasETA()


def _formatear_hora_llegada(hora_actual: datetime, eta_minutos: float) -> str:
    """Suma los minutos estimados a la hora actual y devuelve formato HH:MM."""
    llegada = hora_actual + timedelta(minutes=eta_minutos)
    return llegada.strftime("%H:%M")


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
    estrategia = _FABRICA_ETA.crear(modo_calculo)
    eta_minutos = calcular_eta_a_paradero(
        posicion_bus_km=posicion_bus_km,
        posicion_paradero_km=posicion_paradero_km,
        velocidad_kmh=velocidad_kmh,
        estrategia=estrategia,
    )
    hora_llegada = _formatear_hora_llegada(hora_actual, eta_minutos)
    return {
        "estado": "EN_CAMINO",
        "placa": placa,
        "paradero": paradero,
        "eta_minutos": eta_minutos,
        "hora_llegada": hora_llegada,
        "mensaje": f"Bus {placa} en camino a {paradero} (llegada estimada {hora_llegada}).",
    }
