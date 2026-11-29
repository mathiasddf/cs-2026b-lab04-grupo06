"""Pruebas de contrato del servidor MCP de RutaSIT Arequipa (en proceso, sin red ni LLM)."""
import asyncio
import json
import pathlib
import sys

import pytest

RAIZ_REPO = pathlib.Path(__file__).resolve().parents[3]
_AGENTES_DIR = RAIZ_REPO / "agentes"
# Evita que agentes/mcp sombree al SDK oficial 'mcp' cuando pytest o test_agente agregan agentes/ a sys.path
sys.path = [p for p in sys.path if p and pathlib.Path(p).resolve() != _AGENTES_DIR]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from mcp import Client  # noqa: E402
import agentes.mcp.servidor_mcp.rutasit_mcp as srv  # noqa: E402


def correr(coro_fn):
    async def _run():
        async with Client(srv.mcp) as c:
            return await coro_fn(c)

    return asyncio.run(_run())


def _texto(resultado) -> str:
    return " ".join(getattr(item, "text", "") for item in resultado.content)


def test_catalogo_estable_y_documentado():
    tools = correr(lambda c: c.list_tools()).tools
    assert [t.name for t in tools] == [
        "buses_en_ruta",
        "tiempo_llegada",
        "ejecutar_pruebas",
        "reportar_desvio",
    ]
    for tool in tools:
        assert tool.description and len(tool.description.strip()) > 30, f"{tool.name} sin descripción útil"
        assert tool.input_schema["type"] == "object"


def test_minimo_privilegio_una_sola_herramienta_de_escritura():
    tools = correr(lambda c: c.list_tools()).tools
    escritura = [t for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    assert [t.name for t in escritura] == ["reportar_desvio"]
    assert escritura[0].annotations.destructive_hint is False


def test_tiempo_llegada_salida_estructurada():
    tools = {t.name: t for t in correr(lambda c: c.list_tools()).tools}
    schema = tools["tiempo_llegada"].output_schema
    assert schema is not None and schema["type"] == "object"

    r_normal = correr(
        lambda c: c.call_tool(
            "tiempo_llegada",
            {"bus_id": "BUS-101", "paradero_id": "PAR-CAYMA-01", "modo_calculo": "HORA_PUNTA"},
        )
    )
    assert not r_normal.is_error
    sc = r_normal.structured_content
    assert sc is not None
    campos_esperados = {
        "bus_id",
        "placa",
        "ruta_codigo",
        "paradero_id",
        "paradero_nombre",
        "estado_viaje",
        "es_anomalo",
        "modo_calculo",
        "distancia_restante_km",
        "velocidad_kmh",
        "penalidad_anomalia_min",
        "eta_minutos",
    }
    assert campos_esperados.issubset(sc.keys())
    assert sc["bus_id"] == "BUS-101"
    assert sc["es_anomalo"] is False
    assert sc["penalidad_anomalia_min"] == 0.0
    assert sc["eta_minutos"] == 10.25

    r_anomalo = correr(
        lambda c: c.call_tool(
            "tiempo_llegada",
            {"bus_id": "BUS-102", "paradero_id": "PAR-CAYMA-01", "modo_calculo": "CLIMA_LLUVIA"},
        )
    )
    assert not r_anomalo.is_error
    assert r_anomalo.structured_content["es_anomalo"] is True
    assert r_anomalo.structured_content["penalidad_anomalia_min"] == 8.0


def test_buses_en_ruta_filtra_y_limita():
    r_conecta = correr(lambda c: c.call_tool("buses_en_ruta", {"concesionaria": "CONECTA", "limite": 2}))
    assert not r_conecta.is_error
    filas = r_conecta.structured_content["result"]
    assert len(filas) == 2
    assert all(item["concesionaria"] == "CONECTA" for item in filas)

    r_detenido = correr(lambda c: c.call_tool("buses_en_ruta", {"ruta": "C4", "estado": "DETENIDO"}))
    assert not r_detenido.is_error
    detenidos = r_detenido.structured_content["result"]
    assert len(detenidos) == 1
    assert detenidos[0]["id_bus"] == "BUS-104"
    assert detenidos[0]["es_anomalo"] is True


def test_error_negocio_explica_como_corregir():
    r_estado = correr(lambda c: c.call_tool("buses_en_ruta", {"estado": "VOLANDO"}))
    msg_estado = _texto(r_estado)
    assert r_estado.is_error is True
    assert "EN_RUTA" in msg_estado and "DESVIADO" in msg_estado

    r_modo = correr(
        lambda c: c.call_tool(
            "tiempo_llegada",
            {"bus_id": "BUS-101", "paradero_id": "PAR-CAYMA-01", "modo_calculo": "TURBO"},
        )
    )
    msg_modo = _texto(r_modo)
    assert r_modo.is_error is True
    assert "FLUJO_LIBRE" in msg_modo and "HORA_PUNTA" in msg_modo


def test_reportar_desvio_solo_crea_archivos_nuevos(tmp_path, monkeypatch):
    monkeypatch.setattr(srv, "RAIZ", tmp_path)
    r1 = correr(
        lambda c: c.call_tool(
            "reportar_desvio",
            {
                "ruta": "C1",
                "paradero": "Plaza Cayma",
                "motivo": "Desvío temporal por obra vial en Av. Ejército",
            },
        )
    )
    r2 = correr(
        lambda c: c.call_tool(
            "reportar_desvio",
            {
                "ruta": "C4",
                "paradero": "Av. Jesús / Kennedy",
                "motivo": "Congestión severa por cierre de carril lateral",
                "severidad": "ALTA",
            },
        )
    )
    assert not r1.is_error and not r2.is_error
    carpeta = tmp_path / "desvios"
    assert sorted(f.name for f in carpeta.iterdir()) == ["DESVIO-01.md", "DESVIO-02.md"]
    assert "Plaza Cayma" in (carpeta / "DESVIO-01.md").read_text(encoding="utf-8")
    assert "ALTA" in (carpeta / "DESVIO-02.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "args",
    [
        {"ruta": "X", "paradero": "Plaza Cayma", "motivo": "Desvío por mantenimiento vial en la avenida"},
        {"ruta": "C1", "paradero": "Plaza Cayma", "motivo": "corto"},
        {"ruta": "C1", "paradero": "Plaza Cayma", "motivo": "Desvío por obra en vía principal", "severidad": "CRITICA"},
        {"ruta": "../etc", "paradero": "Plaza Cayma", "motivo": "Intento de path traversal en parámetro"},
    ],
)
def test_reportar_desvio_rechaza_entrada_invalida(tmp_path, monkeypatch, args):
    monkeypatch.setattr(srv, "RAIZ", tmp_path)
    r = correr(lambda c: c.call_tool("reportar_desvio", args))
    assert r.is_error is True
    assert not (tmp_path / "desvios").exists()


def test_recurso_plantilla_adr_valido():
    r_001 = correr(lambda c: c.read_resource("rutasit://adr/001"))
    txt_001 = r_001.contents[0].text
    assert "ADR-001" in txt_001 and "monolito modular" in txt_001

    r_010 = correr(lambda c: c.read_resource("rutasit://adr/010"))
    txt_010 = r_010.contents[0].text
    assert "ADR-010" in txt_010


@pytest.mark.parametrize(
    "uri",
    [
        "rutasit://adr/../../secretos",
        "rutasit://adr/..%2F..%2Fsecretos",
        "rutasit://adr/01a",
        "rutasit://adr/999",
    ],
)
def test_recurso_plantilla_rechaza_path_traversal(uri):
    with pytest.raises(Exception):
        correr(lambda c: c.read_resource(uri))


def test_recursos_estaticos_y_prompts_disponibles():
    r_mapa = correr(lambda c: c.read_resource("rutasit://rutas/mapa"))
    mapa = json.loads(r_mapa.contents[0].text)
    assert mapa["ciudad"] == "Arequipa"
    assert [r["codigo"] for r in mapa["rutas"]] == ["C1", "C4", "A15"]

    r_estados = correr(lambda c: c.read_resource("rutasit://viajes/estados"))
    txt_estados = r_estados.contents[0].text
    assert "EN_RUTA" in txt_estados and "DESVIADO" in txt_estados and "HORA_PUNTA" in txt_estados and "8.0" in txt_estados

    prompts = correr(lambda c: c.list_prompts()).prompts
    assert [p.name for p in prompts] == ["aviso_usuarios", "generar_criterios_invest"]

    p_aviso = correr(
        lambda c: c.get_prompt(
            "aviso_usuarios",
            {"ruta": "C1", "estado": "DESVIADO", "evento": "Obra en Av. Ejército"},
        )
    )
    txt_aviso = p_aviso.messages[0].content.text
    assert "180" in txt_aviso and "DATO" in txt_aviso

    p_invest = correr(
        lambda c: c.get_prompt(
            "generar_criterios_invest",
            {"historia_id": "H1", "historia": "Como pasajero quiero ver el ETA en Cayma."},
        )
    )
    txt_invest = p_invest.messages[0].content.text
    assert '<historia id="H1">' in txt_invest and "INVEST" in txt_invest
