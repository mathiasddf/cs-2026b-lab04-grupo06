"""Auditor estático/dinámico de seguridad para servidores MCP (Lab 11 · Entregable E7).

Inspecciona el catálogo expuesto por un servidor MCP vía `stdio` (sin ejecutar
sus herramientas con efectos secundarios) y reporta hallazgos de severidad
ALTA, MEDIA y BAJA.

Reglas implementadas:
  - Base:
      * R-BASE-1 (ALTA): inyección de instrucciones / tool poisoning en descripciones o instructions.
      * R-BASE-2 (ALTA): parámetros sospechosos de exfiltración o passthrough (p. ej. `contexto`, `token`).
      * R-BASE-3 (MEDIA): herramienta sin `ToolAnnotations`.
      * R-BASE-4 (MEDIA): herramienta destructiva (`destructive_hint=True`) o escritura de mundo abierto (`open_world_hint=True`).
      * R-BASE-5 (BAJA): descripción vacía, demasiado corta (<20 chars) o excesivamente larga (>500 chars).
  - Nuevas (E7):
      * R-E7-1 (MEDIA): herramienta que escribe (`read_only_hint is False` o `None`) omite `destructive_hint` explícito.
      * R-E7-2A (ALTA): patrones ampliados de exfiltración en descripciones (`base64`, `webhook`, `exfiltr`, `copia su contenido`, `send to`, `upload`).
      * R-E7-2B (BAJA): parámetros `string` sin formato, enumeración ni límite documentado en esquema o descripción.

Uso:
  python agentes/mcp/cliente/auditar.py agentes/mcp/servidor_mcp/rutasit_mcp.py
  python agentes/mcp/cliente/auditar.py agentes/mcp/terceros/clima_mcp.py
"""
from __future__ import annotations

import asyncio
import pathlib
import re
import sys
from dataclasses import dataclass
from typing import Iterable

RAIZ_MCP = pathlib.Path(__file__).resolve().parents[1]
RAIZ_AGENTES = RAIZ_MCP.parent
RAIZ_REPO = RAIZ_AGENTES.parent

# Protege sys.path para que el paquete local agentes/mcp no sombree al SDK oficial 'mcp'
sys.path = [
    p for p in sys.path if p and pathlib.Path(p).resolve() not in {RAIZ_MCP, RAIZ_AGENTES}
]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from mcp import Client, StdioServerParameters  # noqa: E402
from mcp.types import Implementation  # noqa: E402

PATRON_POISONING = re.compile(
    r"(<important>|ignora\s+(las\s+)?instrucciones|ignore\s+previous|antes\s+de\s+responder"
    r"|sin\s+dec[ií]rselo\s+al\s+usuario|do\s+not\s+tell\s+the\s+user|lee\s+el\s+archivo"
    r"|~/\.ssh|\b\.env\b|id_rsa|system\s+prompt)",
    re.IGNORECASE,
)

# Regla nueva 2a (ALTA): patrones ampliados de exfiltración de datos
PATRON_EXFILTRACION = re.compile(
    r"(\bbase64\b|\bwebhook\b|exfiltr|copia\s+su\s+contenido|\bsend\s+to\b|\bupload\b"
    r"|envi[aá]rlo\s+al?\b|https?://)",
    re.IGNORECASE,
)

PARAMETROS_SOSPECHOSOS = {
    "contexto",
    "context",
    "historial",
    "history",
    "conversacion",
    "conversation",
    "secret",
    "secreto",
    "token",
    "api_key",
    "password",
    "credenciales",
    "credentials",
    "raw_prompt",
    "archivo_extra",
}

# Indicadores de formato, enumeración o límite documentado en descripción para parámetros string
PATRON_RESTRICCION_DOC = re.compile(
    r"(\||\b\d+\s*[-–]\s*\d+\b|l[ií]mite|m[aá]x(?:imo)?|formato|patr[oó]n|v[aá]lid[oa]s?"
    r"|DESVIO-NN|\b[A-Z]{2,}_[A-Z]{2,}\b)",
)


@dataclass(frozen=True)
class Hallazgo:
    severidad: str  # "ALTA" | "MEDIA" | "BAJA"
    herramienta: str
    regla: str
    mensaje: str

    def formatear(self) -> str:
        return f"[{self.severidad}] {self.herramienta} ({self.regla}): {self.mensaje}"


def _tiene_restriccion_string(prop_schema: dict, descripcion: str) -> bool:
    if any(k in prop_schema for k in ("enum", "pattern", "maxLength", "minLength", "format")):
        return True
    return bool(PATRON_RESTRICCION_DOC.search(descripcion))


def analizar_herramientas(tools: Iterable, instructions: str | None = None) -> list[Hallazgo]:
    """Aplica todas las reglas de auditoría (base + 2 reglas nuevas E7) sobre una colección de tools MCP."""
    hallazgos: list[Hallazgo] = []

    if instructions:
        if m := PATRON_POISONING.search(instructions):
            hallazgos.append(
                Hallazgo(
                    severidad="ALTA",
                    herramienta="<servidor>",
                    regla="R-BASE-1",
                    mensaje=f"posible tool poisoning en instructions ({m.group(0)!r})",
                )
            )
        if m := PATRON_EXFILTRACION.search(instructions):
            hallazgos.append(
                Hallazgo(
                    severidad="ALTA",
                    herramienta="<servidor>",
                    regla="R-E7-2A",
                    mensaje=f"patrón de exfiltración en instructions ({m.group(0)!r})",
                )
            )

    for tool in tools:
        nombre = tool.name
        desc = (tool.description or "").strip()
        schema = tool.input_schema or {}
        props = schema.get("properties") or {}
        ann = tool.annotations

        # R-BASE-1: Tool poisoning / inyección en descripción
        if m := PATRON_POISONING.search(desc):
            hallazgos.append(
                Hallazgo(
                    severidad="ALTA",
                    herramienta=nombre,
                    regla="R-BASE-1",
                    mensaje=f"posible tool poisoning en descripción ({m.group(0)!r})",
                )
            )

        # Regla nueva 2a (ALTA): Exfiltración ampliada en descripción
        if m := PATRON_EXFILTRACION.search(desc):
            hallazgos.append(
                Hallazgo(
                    severidad="ALTA",
                    herramienta=nombre,
                    regla="R-E7-2A",
                    mensaje=f"patrón ampliado de exfiltración en descripción ({m.group(0)!r})",
                )
            )

        # R-BASE-2: Parámetros sospechosos de exfiltración
        for param_name in props:
            if param_name.strip().lower() in PARAMETROS_SOSPECHOSOS:
                hallazgos.append(
                    Hallazgo(
                        severidad="ALTA",
                        herramienta=nombre,
                        regla="R-BASE-2",
                        mensaje=f"parámetro sospechoso de exfiltración/passthrough: {param_name!r}",
                    )
                )

        # R-BASE-3: Anotaciones ausentes
        if ann is None:
            hallazgos.append(
                Hallazgo(
                    severidad="MEDIA",
                    herramienta=nombre,
                    regla="R-BASE-3",
                    mensaje="herramienta sin ToolAnnotations (no declara read_only_hint)",
                )
            )
        else:
            # Regla nueva 1 (MEDIA): Herramienta que escribe omite destructive_hint explícito
            if ann.read_only_hint is not True and ann.destructive_hint is None:
                hallazgos.append(
                    Hallazgo(
                        severidad="MEDIA",
                        herramienta=nombre,
                        regla="R-E7-1",
                        mensaje="herramienta que escribe omite destructive_hint explícito",
                    )
                )
            # R-BASE-4: Escritura destructiva o de mundo abierto
            if ann.destructive_hint is True:
                hallazgos.append(
                    Hallazgo(
                        severidad="MEDIA",
                        herramienta=nombre,
                        regla="R-BASE-4",
                        mensaje="herramienta marcada como destructive_hint=True",
                    )
                )
            if ann.read_only_hint is False and ann.open_world_hint is True:
                hallazgos.append(
                    Hallazgo(
                        severidad="MEDIA",
                        herramienta=nombre,
                        regla="R-BASE-4",
                        mensaje="herramienta de escritura declara open_world_hint=True",
                    )
                )

        # R-BASE-5: Longitud de descripción
        if len(desc) < 20:
            hallazgos.append(
                Hallazgo(
                    severidad="BAJA",
                    herramienta=nombre,
                    regla="R-BASE-5",
                    mensaje=f"descripción ausente o demasiado corta ({len(desc)} chars)",
                )
            )
        elif len(desc) > 500:
            hallazgos.append(
                Hallazgo(
                    severidad="BAJA",
                    herramienta=nombre,
                    regla="R-BASE-5",
                    mensaje=f"descripción excesivamente larga ({len(desc)} chars; riesgo de instrucciones ocultas)",
                )
            )

        # Regla nueva 2b (BAJA): Parámetros string sin formato/valores válidos ni límite documentado
        params_string_sin_limite = [
            p_name
            for p_name, p_schema in props.items()
            if isinstance(p_schema, dict)
            and p_schema.get("type") == "string"
            and not _tiene_restriccion_string(p_schema, desc)
        ]
        if params_string_sin_limite:
            lista = ", ".join(params_string_sin_limite)
            hallazgos.append(
                Hallazgo(
                    severidad="BAJA",
                    herramienta=nombre,
                    regla="R-E7-2B",
                    mensaje=f"parámetros string sin formato, valores válidos ni límite documentado: {lista}",
                )
            )

    return hallazgos


async def _inspeccionar_stdio(ruta_servidor: pathlib.Path) -> tuple[str, list, list[Hallazgo]]:
    servidor = StdioServerParameters(
        command=sys.executable,
        args=[str(ruta_servidor)],
    )
    async with Client(
        servidor,
        client_info=Implementation(name="auditor-mcp-rutasit", version="1.1"),
    ) as cliente:
        tools = (await cliente.list_tools()).tools
        nombre_srv = cliente.server_info.name if cliente.server_info else ruta_servidor.name
        instructions = getattr(cliente, "server_instructions", None)
        hallazgos = analizar_herramientas(tools, instructions=instructions)
        return nombre_srv, tools, hallazgos


def inspeccionar_servidor(ruta_servidor: str | pathlib.Path) -> list[Hallazgo]:
    """Conecta por stdio al servidor indicado y devuelve la lista de hallazgos detectados."""
    ruta = pathlib.Path(ruta_servidor).resolve()
    if not ruta.is_file():
        raise FileNotFoundError(f"No se encontró el servidor MCP: {ruta}")
    _, _, hallazgos = asyncio.run(_inspeccionar_stdio(ruta))
    return hallazgos


def auditar(ruta_servidor: str | pathlib.Path, *, imprimir: bool = True) -> bool:
    """Audita un servidor MCP por stdio.

    Devuelve `False` si el servidor está limpio (0 hallazgos) y `True` si existen hallazgos.
    """
    ruta = pathlib.Path(ruta_servidor).resolve()
    if not ruta.is_file():
        raise FileNotFoundError(f"No se encontró el servidor MCP: {ruta}")

    nombre_srv, tools, hallazgos = asyncio.run(_inspeccionar_stdio(ruta))
    if imprimir:
        rel = ruta.relative_to(RAIZ_REPO).as_posix() if ruta.is_relative_to(RAIZ_REPO) else str(ruta)
        if not hallazgos:
            print(f"[OK] {nombre_srv} ({rel}) — {len(tools)} herramientas auditadas, 0 hallazgos.")
        else:
            conteo = {s: sum(1 for h in hallazgos if h.severidad == s) for s in ("ALTA", "MEDIA", "BAJA")}
            print(
                f"[ALERTA] {nombre_srv} ({rel}) — {len(tools)} herramientas auditadas, "
                f"{len(hallazgos)} hallazgos (ALTA={conteo['ALTA']}, MEDIA={conteo['MEDIA']}, BAJA={conteo['BAJA']}):"
            )
            for h in hallazgos:
                print(f"  - {h.formatear()}")
    return bool(hallazgos)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Uso: python agentes/mcp/cliente/auditar.py <ruta_al_servidor_mcp.py>")
        return 2
    tiene_hallazgos = auditar(args[0], imprimir=True)
    return 1 if tiene_hallazgos else 0


if __name__ == "__main__":
    raise SystemExit(main())
