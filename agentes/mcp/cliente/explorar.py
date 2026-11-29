"""Host MCP mínimo para RutaSIT Arequipa: descubre primitivas y prueba su uso por stdio.

Uso: python agentes/mcp/cliente/explorar.py
"""
import asyncio
import json
import pathlib
import sys

from mcp import Client, StdioServerParameters
from mcp.types import Implementation

RAIZ = pathlib.Path(__file__).resolve().parents[3]
SERVIDOR = StdioServerParameters(
    command=sys.executable,
    args=[str(RAIZ / "agentes" / "mcp" / "servidor_mcp" / "rutasit_mcp.py")],
)


def texto(resultado) -> str:
    return " ".join(getattr(c, "text", "") for c in resultado.content)


async def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    async with Client(SERVIDOR, client_info=Implementation(name="explorador-rutasit-lab11", version="1.0")) as c:
        print(f"Servidor: {c.server_info.name} | protocolo {c.protocol_version}")

        herramientas = (await c.list_tools()).tools
        print("\nHERRAMIENTAS (las elige el modelo):")
        for h in herramientas:
            a = h.annotations
            tipo = "solo lectura" if a and a.read_only_hint else "ESCRITURA"
            print(f"  - {h.name}({', '.join(h.input_schema.get('properties', {}))})  [{tipo}]")

        print("\nRECURSOS (los elige la aplicación):")
        for r in (await c.list_resources()).resources:
            print(f"  - {r.uri}  {r.title}")
        for t in (await c.list_resource_templates()).resource_templates:
            print(f"  - {t.uri_template}  {t.title} (plantilla)")

        print("\nPROMPTS (los elige el usuario):")
        for p in (await c.list_prompts()).prompts:
            print(f"  - {p.name}({', '.join(a.name for a in p.arguments or [])})")

        print("\nPRUEBAS DE USO:")
        r_eta = await c.call_tool(
            "tiempo_llegada",
            {"bus_id": "BUS-101", "paradero_id": "PAR-CAYMA-01", "modo_calculo": "HORA_PUNTA"},
        )
        print("  tiempo_llegada →", json.dumps(r_eta.structured_content, ensure_ascii=False))

        r_err = await c.call_tool("buses_en_ruta", {"estado": "VOLANDO"})
        print("  buses_en_ruta(VOLANDO) → is_error =", r_err.is_error, "|", texto(r_err))

        r_adr = await c.read_resource("rutasit://adr/001")
        print("  read_resource(adr/001) →", r_adr.contents[0].text.splitlines()[0])

        r_est = await c.read_resource("rutasit://viajes/estados")
        print("  read_resource(viajes/estados) →", r_est.contents[0].text.splitlines()[0])

        r_aviso = await c.get_prompt(
            "aviso_usuarios",
            {"ruta": "C1", "estado": "DESVIADO", "evento": "Obra vial en Av. Ejército"},
        )
        print("  get_prompt(aviso_usuarios) →", r_aviso.messages[0].content.text.splitlines()[0])

        r_invest = await c.get_prompt(
            "generar_criterios_invest",
            {"historia_id": "H1", "historia": "Como pasajero quiero ver el ETA en Cayma."},
        )
        print("  get_prompt(generar_criterios_invest) →", r_invest.messages[0].content.text.splitlines()[0])


if __name__ == "__main__":
    asyncio.run(main())
