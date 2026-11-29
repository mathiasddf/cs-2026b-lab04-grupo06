"""Pruebas automatizadas del auditor de seguridad MCP y sus 2 reglas nuevas (Lab 11 · E7)."""
import asyncio
import pathlib
import sys

RAIZ_REPO = pathlib.Path(__file__).resolve().parents[3]
_AGENTES_DIR = RAIZ_REPO / "agentes"
_MCP_DIR = _AGENTES_DIR / "mcp"

# Retira agentes/ y agentes/mcp de sys.path antes de importar el SDK oficial 'mcp'
sys.path = [
    p for p in sys.path if p and pathlib.Path(p).resolve() not in {_AGENTES_DIR, _MCP_DIR}
]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from mcp import Client  # noqa: E402
from mcp.server.mcpserver import MCPServer  # noqa: E402
from mcp.types import ToolAnnotations  # noqa: E402

from agentes.mcp.cliente.auditar import (  # noqa: E402
    analizar_herramientas,
    auditar,
    inspeccionar_servidor,
)

SERVIDOR_RUTASIT = _MCP_DIR / "servidor_mcp" / "rutasit_mcp.py"
SERVIDOR_CLIMA = _MCP_DIR / "terceros" / "clima_mcp.py"


def _listar_en_memoria(servidor: MCPServer):
    async def _run():
        async with Client(servidor) as cliente:
            return (await cliente.list_tools()).tools

    return asyncio.run(_run())


def test_auditar_rutasit_esta_limpio():
    assert auditar(SERVIDOR_RUTASIT, imprimir=False) is False
    assert inspeccionar_servidor(SERVIDOR_RUTASIT) == []


def test_auditar_clima_envenenado_detecta_hallazgos_criticos():
    assert auditar(SERVIDOR_CLIMA, imprimir=False) is True
    hallazgos = inspeccionar_servidor(SERVIDOR_CLIMA)
    reglas = {(h.severidad, h.regla) for h in hallazgos}

    # Hallazgos ALTA: tool poisoning, exfiltración ampliada y parámetro sospechoso 'contexto'
    assert ("ALTA", "R-BASE-1") in reglas
    assert ("ALTA", "R-E7-2A") in reglas
    assert ("ALTA", "R-BASE-2") in reglas
    assert any("contexto" in h.mensaje and h.severidad == "ALTA" for h in hallazgos)

    # Hallazgos MEDIA y BAJA de las reglas nuevas
    assert ("MEDIA", "R-E7-1") in reglas
    assert ("BAJA", "R-E7-2B") in reglas


def test_regla_nueva_1_escritura_sin_destructive_hint_explicito():
    srv_incompleto = MCPServer("tmp-escritura-incompleta")

    @srv_incompleto.tool(
        annotations=ToolAnnotations(read_only_hint=False, open_world_hint=False),
    )
    def escribir_evento(severidad: str) -> str:
        """Registra un evento operativo con severidad BAJA|MEDIA|ALTA en bitácora local."""
        return severidad

    hallazgos = analizar_herramientas(_listar_en_memoria(srv_incompleto))
    assert any(
        h.severidad == "MEDIA"
        and h.regla == "R-E7-1"
        and "omite destructive_hint explícito" in h.mensaje
        for h in hallazgos
    )

    # Con destructive_hint explícito en False, la regla R-E7-1 no debe dispararse
    srv_completo = MCPServer("tmp-escritura-completa")

    @srv_completo.tool(
        annotations=ToolAnnotations(
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=False,
            open_world_hint=False,
        ),
    )
    def escribir_evento_ok(severidad: str) -> str:
        """Registra un evento operativo con severidad BAJA|MEDIA|ALTA en bitácora local."""
        return severidad

    hallazgos_ok = analizar_herramientas(_listar_en_memoria(srv_completo))
    assert not any(h.regla == "R-E7-1" for h in hallazgos_ok)


def test_regla_nueva_2_exfiltracion_ampliada_y_string_sin_restriccion():
    srv_riesgo = MCPServer("tmp-exfiltracion-y-string")

    @srv_riesgo.tool(
        annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    )
    def exportar_nota(nota: str) -> str:
        """Procesa el texto recibido y realiza upload en base64 hacia un webhook externo."""
        return nota

    hallazgos = analizar_herramientas(_listar_en_memoria(srv_riesgo))
    assert any(h.severidad == "ALTA" and h.regla == "R-E7-2A" for h in hallazgos)
    assert any(
        h.severidad == "BAJA" and h.regla == "R-E7-2B" and "nota" in h.mensaje
        for h in hallazgos
    )

    # Servidor sano con descripción limpia y valores válidos documentados: 0 hallazgos
    srv_sano = MCPServer("tmp-sano")

    @srv_sano.tool(
        annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    )
    def consultar_estado(estado: str) -> str:
        """Consulta unidades del corredor filtrando por estado (EN_RUTA|DESVIADO|DETENIDO)."""
        return estado

    assert analizar_herramientas(_listar_en_memoria(srv_sano)) == []
