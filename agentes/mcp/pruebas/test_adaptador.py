"""Pruebas del adaptador HerramientasMCP y de la política de aprobación humana."""
import pathlib
import sys

RAIZ_REPO = pathlib.Path(__file__).resolve().parents[3]
_AGENTES_DIR = RAIZ_REPO / "agentes"
_MCP_DIR = _AGENTES_DIR / "mcp"
sys.path = [
    p for p in sys.path if p and pathlib.Path(p).resolve() not in {_AGENTES_DIR, _MCP_DIR}
]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from mcp import StdioServerParameters  # noqa: E402
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP  # noqa: E402

sys.path.insert(0, str(_AGENTES_DIR))
from agente.politica import Politica, pedir_aprobacion_accion  # noqa: E402


def test_adaptador_descubre_y_ejecuta_y_politica_exige_aprobacion():
    servidor = StdioServerParameters(
        command=sys.executable,
        args=[str(_MCP_DIR / "servidor_mcp" / "rutasit_mcp.py")],
    )
    h = HerramientasMCP(servidor)
    try:
        catalogo = set(h.catalogo())
        assert {
            "buses_en_ruta",
            "tiempo_llegada",
            "ejecutar_pruebas",
            "reportar_desvio",
            "leer_recurso",
        } <= catalogo
        assert h.herramientas_de_escritura() == {"reportar_desvio"}

        eta_json = h.tiempo_llegada(
            bus_id="BUS-101",
            paradero_id="PAR-CAYMA-01",
            modo_calculo="HORA_PUNTA",
        )
        assert '"eta_minutos": 10.25' in eta_json

        assert h.buses_en_ruta(estado="VOLANDO").startswith("ERROR: ")
        assert "ADR-001" in h.leer_recurso("rutasit://adr/001")

        politica = Politica(
            herramientas_permitidas=catalogo,
            requieren_aprobacion=h.herramientas_de_escritura(),
        )
        assert not politica.evaluar("reportar_desvio", {"ruta": "C1"}, 1).permitido
        politica.aprobar = lambda accion, args: accion == "reportar_desvio"
        assert politica.evaluar("reportar_desvio", {"ruta": "C1"}, 1).permitido
    finally:
        h.cerrar()


def test_pedir_aprobacion_accion_reintenta_y_valida():
    respuestas = iter(["tal vez", "s"])
    mensajes: list[str] = []
    aprobado = pedir_aprobacion_accion(
        "reportar_desvio",
        {"ruta": "C1", "paradero": "PAR-CAYMA-01"},
        input_fn=lambda _prompt: next(respuestas),
        print_fn=mensajes.append,
    )
    assert aprobado is True
    assert any("Entrada inválida" in m for m in mensajes)
    assert pedir_aprobacion_accion(
        "reportar_desvio",
        {"ruta": "C1"},
        input_fn=lambda _prompt: "n",
        print_fn=lambda _msg: None,
    ) is False
