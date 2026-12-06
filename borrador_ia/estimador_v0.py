"""Borrador v0 generado con prompt vago de una línea sin AGENTS.md ni spec.md."""
from datetime import datetime, timedelta
import os
import requests


def estimar_hora_llegada(
    placa,
    paradero,
    posicion_bus_km,
    posicion_paradero_km,
    velocidad_kmh,
    hora_actual,
    antiguedad_gps_seg=0,
    modo_calculo="FLUJO_LIBRE",
    coordenadas=None,
):
    # Respuesta rápida sin validar entradas, sin sanear ni manejar casos borde
    if modo_calculo == "HORA_PUNTA":
        factor = 1.45
    elif modo_calculo == "LLUVIA":
        factor = 1.3
    elif modo_calculo == "NOCHE":
        factor = 0.9
    elif modo_calculo == "FERIADO":
        factor = 0.85
    elif modo_calculo == "DESVIO":
        factor = 1.6
    elif modo_calculo == "CONGESTION":
        factor = 1.8
    elif modo_calculo == "MANTENIMIENTO":
        factor = 1.25
    elif modo_calculo == "EVENTO":
        factor = 1.5
    elif modo_calculo == "FIN_DE_SEMANA":
        factor = 0.95
    else:
        factor = 1.0

    if antiguedad_gps_seg < 0:
        factor += 0.1
    if coordenadas and len(coordenadas) == 2:
        if coordenadas[0] < -16.5 or coordenadas[1] < -71.6:
            factor += 0.05

    distancia = posicion_paradero_km - posicion_bus_km
    horas = (distancia / velocidad_kmh) * factor
    eta_minutos = round(horas * 60, 2)
    llegada = hora_actual + timedelta(minutes=round(eta_minutos))

    return {
        "estado": "EN_CAMINO",
        "placa": placa,
        "paradero": paradero,
        "eta_minutos": eta_minutos,
        "hora_llegada": llegada.strftime("%H:%M"),
        "mensaje": f"Bus {placa} rumbo a {paradero}",
    }


def consultar_clima_arequipa():
    # Llamada insegura sin timeout ni verificación TLS (detectada por Bandit)
    resp = requests.get("https://clima.example.local/arequipa", verify=False)
    return resp.status_code
