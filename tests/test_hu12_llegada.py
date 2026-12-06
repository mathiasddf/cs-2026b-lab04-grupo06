"""Pruebas de aceptación y seguridad para HU-12: Estimar la hora de llegada al paradero."""
import importlib
import os
from datetime import datetime

import pytest


def _cargar_modulo():
    return importlib.import_module(os.environ.get("MODULO", "src.consultas.estimador_llegada"))


def test_estimacion_normal_flujo_libre():
    mod = _cargar_modulo()
    res = mod.estimar_hora_llegada(
        placa="V1A-701",
        paradero="Plaza España",
        posicion_bus_km=2.0,
        posicion_paradero_km=5.0,
        velocidad_kmh=30.0,
        hora_actual=datetime(2026, 12, 6, 14, 20),
        antiguedad_gps_seg=10,
        modo_calculo="FLUJO_LIBRE",
    )
    assert res["estado"] == "EN_CAMINO"
    assert res["eta_minutos"] == 6.0
    assert res["hora_llegada"] == "14:26"
    assert res["placa"] == "V1A-701"
    assert res["paradero"] == "Plaza España"


def test_estimacion_normal_hora_punta_y_cruce_medianoche():
    mod = _cargar_modulo()
    res_punta = mod.estimar_hora_llegada(
        placa="V2B-802",
        paradero="Av. Ejército",
        posicion_bus_km=1.0,
        posicion_paradero_km=6.0,
        velocidad_kmh=29.0,
        hora_actual=datetime(2026, 12, 6, 18, 0),
        antiguedad_gps_seg=5,
        modo_calculo="HORA_PUNTA",
    )
    assert res_punta["estado"] == "EN_CAMINO"
    assert res_punta["eta_minutos"] == 15.0
    assert res_punta["hora_llegada"] == "18:15"

    res_noche = mod.estimar_hora_llegada(
        placa="V2B-802",
        paradero="Terminal",
        posicion_bus_km=2.0,
        posicion_paradero_km=5.0,
        velocidad_kmh=30.0,
        hora_actual=datetime(2026, 12, 6, 23, 55),
        antiguedad_gps_seg=5,
    )
    assert res_noche["estado"] == "EN_CAMINO"
    assert res_noche["hora_llegada"] == "00:01"


def test_bus_ya_paso_el_paradero():
    mod = _cargar_modulo()
    res = mod.estimar_hora_llegada(
        placa="V3C-903",
        paradero="Yanahuara",
        posicion_bus_km=6.5,
        posicion_paradero_km=5.0,
        velocidad_kmh=25.0,
        hora_actual=datetime(2026, 12, 6, 15, 10),
        antiguedad_gps_seg=5,
    )
    assert res["estado"] == "YA_PASO"
    assert res["eta_minutos"] == 0.0
    assert res["hora_llegada"] is None
    assert "pasó" in res["mensaje"].lower()


@pytest.mark.parametrize(
    "posicion_bus_km,velocidad_kmh,antiguedad_gps_seg",
    [
        (None, 30.0, 5),
        (2.0, None, 5),
        (2.0, 30.0, 61),
    ],
)
def test_gps_sin_datos_o_senal_obsoleta(posicion_bus_km, velocidad_kmh, antiguedad_gps_seg):
    mod = _cargar_modulo()
    res = mod.estimar_hora_llegada(
        placa="V4D-104",
        paradero="Cayma",
        posicion_bus_km=posicion_bus_km,
        posicion_paradero_km=5.0,
        velocidad_kmh=velocidad_kmh,
        hora_actual=datetime(2026, 12, 6, 16, 0),
        antiguedad_gps_seg=antiguedad_gps_seg,
    )
    assert res["estado"] == "SIN_DATOS_GPS"
    assert res["eta_minutos"] is None
    assert res["hora_llegada"] is None


def test_bus_detenido_sin_division_por_cero():
    mod = _cargar_modulo()
    res = mod.estimar_hora_llegada(
        placa="V5E-205",
        paradero="Goyeneche",
        posicion_bus_km=2.0,
        posicion_paradero_km=5.0,
        velocidad_kmh=0.0,
        hora_actual=datetime(2026, 12, 6, 12, 30),
        antiguedad_gps_seg=5,
    )
    assert res["estado"] == "DETENIDO"
    assert res["eta_minutos"] is None
    assert res["hora_llegada"] is None


@pytest.mark.parametrize(
    "kwargs_override",
    [
        {"velocidad_kmh": -5.0},
        {"velocidad_kmh": 125.0},
        {"coordenadas": (-12.0464, -77.0428)},  # Fuera de Arequipa (Lima)
        {"coordenadas": (-16.40, -70.00)},      # Longitud fuera de Arequipa
        {"placa": "   "},
        {"paradero": ""},
    ],
)
def test_validacion_seguridad_entradas_invalidas(kwargs_override):
    mod = _cargar_modulo()
    base = {
        "placa": "V1A-701",
        "paradero": "Plaza España",
        "posicion_bus_km": 2.0,
        "posicion_paradero_km": 5.0,
        "velocidad_kmh": 30.0,
        "hora_actual": datetime(2026, 12, 6, 14, 20),
        "antiguedad_gps_seg": 5,
        "coordenadas": (-16.3989, -71.5350),
    }
    base.update(kwargs_override)
    with pytest.raises(ValueError):
        mod.estimar_hora_llegada(**base)


def test_saneamiento_inyeccion_formulas():
    mod = _cargar_modulo()
    res1 = mod.estimar_hora_llegada(
        placa="=CMD|'/C calc'!A0",
        paradero="+Plaza Armas",
        posicion_bus_km=2.0,
        posicion_paradero_km=5.0,
        velocidad_kmh=30.0,
        hora_actual=datetime(2026, 12, 6, 14, 20),
        coordenadas=(-16.3989, -71.5350),
    )
    assert res1["placa"].startswith("'")
    assert res1["paradero"].startswith("'")

    res2 = mod.estimar_hora_llegada(
        placa="@V1A-701",
        paradero="-Yanahuara",
        posicion_bus_km=2.0,
        posicion_paradero_km=5.0,
        velocidad_kmh=30.0,
        hora_actual=datetime(2026, 12, 6, 14, 20),
    )
    assert res2["placa"].startswith("'")
    assert res2["paradero"].startswith("'")
