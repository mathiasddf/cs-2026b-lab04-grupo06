"""Ejecuta el agente ReAct del Lab 10 (sin modificar su núcleo) conectado al servidor MCP de RutaSIT.

Uso: python agentes/mcp/ejecutar_agente_mcp.py
"""
import pathlib
import sys

RAIZ_MCP = pathlib.Path(__file__).resolve().parent
RAIZ_AGENTES = RAIZ_MCP.parent
RAIZ_REPO = RAIZ_AGENTES.parent

# Asegura que 'mcp' resuelva al SDK oficial antes de habilitar imports internos de agentes/agente
sys.path = [
    p for p in sys.path if p and pathlib.Path(p).resolve() not in {RAIZ_MCP, RAIZ_AGENTES}
]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from mcp import StdioServerParameters  # noqa: E402
from agentes.mcp.agente.herramientas_mcp import HerramientasMCP  # noqa: E402

sys.path.insert(0, str(RAIZ_AGENTES))
from agente.modelos import ModeloInteractivo  # noqa: E402
from agente.nucleo import Agente  # noqa: E402
from agente.politica import Politica, pedir_aprobacion_accion  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")

    carpeta_trayectorias = RAIZ_MCP / "trayectorias"
    carpeta_trazas = RAIZ_MCP / "trazas"
    carpeta_trayectorias.mkdir(parents=True, exist_ok=True)
    carpeta_trazas.mkdir(parents=True, exist_ok=True)
    (carpeta_trazas / "mcp_trafico.jsonl").unlink(missing_ok=True)

    trayectoria = carpeta_trayectorias / "consulta_rutasit_mcp.json"
    traza_agente = carpeta_trazas / "agente_rutasit_mcp.jsonl"

    servidor = StdioServerParameters(
        command=sys.executable,
        args=[
            str(RAIZ_MCP / "cliente" / "espia.py"),
            str(RAIZ_MCP / "servidor_mcp" / "rutasit_mcp.py"),
        ],
    )
    h = HerramientasMCP(servidor)
    try:
        print("Herramientas descubiertas por MCP:", ", ".join(h.catalogo()))
        print("Requieren aprobación (según anotaciones):", sorted(h.herramientas_de_escritura()))

        politica = Politica(
            herramientas_permitidas=set(h.catalogo()),
            max_pasos=10,
            requieren_aprobacion=h.herramientas_de_escritura(),
        )
        politica.aprobar = pedir_aprobacion_accion

        objetivo = (
            "Consulta operativa RutaSIT Arequipa: revisa los estados válidos y reglas de viaje, "
            "identifica los buses de la ruta C1 (concesionaria CONECTA), calcula el tiempo estimado "
            "de llegada en hora punta del bus en estado anómalo hacia el paradero PAR-CAYMA-01 (Plaza Cayma) "
            "y, si se confirma desvío fuera del corredor, registra el reporte correspondiente.\n"
            f"Herramientas disponibles: {h.catalogo()}"
        )

        agente = Agente(
            "ejecutor",
            ModeloInteractivo(str(trayectoria)),
            h,
            politica,
            objetivo,
            str(traza_agente),
        )
        respuesta = agente.ejecutar()
        print("\nRESPUESTA FINAL:\n" + respuesta)
        for evento in agente.eventos:
            if evento["tipo"] == "accion":
                print(
                    f"  paso {evento['paso']}: {evento['accion']:<18} "
                    f"{evento['estado']:<18} {evento['observacion'][:80]!r}"
                )
    finally:
        h.cerrar()


if __name__ == "__main__":
    main()
