"""Adaptador (patrón Adapter, Lab 07): presenta las herramientas de un servidor MCP con la misma
interfaz que agente/herramientas.py. El núcleo del agente del Lab 10 no cambia ni una línea.
"""
import asyncio
import json
import threading

from mcp import Client, StdioServerParameters
from mcp.types import Implementation


class HerramientasMCP:
    """Envuelve una sesión Client MCP sobre stdio con interfaz síncrona compatible con Agente."""

    def __init__(self, servidor: StdioServerParameters, exponer_recursos: bool = True):
        self._loop = asyncio.new_event_loop()
        self._listo = threading.Event()
        self._cerrar: asyncio.Event | None = None
        self._error: BaseException | None = None
        self._exponer_recursos = exponer_recursos
        self._tools: dict = {}
        self._hilo = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._hilo.start()
        asyncio.run_coroutine_threadsafe(self._conectar(servidor), self._loop)
        if not self._listo.wait(timeout=30):
            raise TimeoutError("Tiempo de espera agotado al conectar con el servidor MCP")
        if self._error is not None:
            raise self._error

    async def _conectar(self, servidor: StdioServerParameters) -> None:
        self._cerrar = asyncio.Event()
        try:
            async with Client(
                servidor,
                client_info=Implementation(name="agente-lab10-rutasit", version="1.1"),
            ) as c:
                self._cliente = c
                self._tools = {t.name: t for t in (await c.list_tools()).tools}
                self._listo.set()
                await self._cerrar.wait()
        except BaseException as exc:  # pragma: no cover - propagado al constructor
            self._error = exc
            self._listo.set()

    def _llamar(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result(timeout=60)

    def catalogo(self) -> dict[str, str]:
        """Devuelve el catálogo textual de herramientas MCP (y leer_recurso si el host lo expone)."""
        cat = {
            n: (
                f"{(t.description or '').strip()} Parámetros: "
                f"{json.dumps(t.input_schema.get('properties', {}), ensure_ascii=False)}"
            )
            for n, t in self._tools.items()
        }
        if self._exponer_recursos:
            cat["leer_recurso"] = (
                "Lee un recurso MCP por URI (por ejemplo rutasit://viajes/estados, "
                "rutasit://rutas/mapa o rutasit://adr/001). Parámetros: uri"
            )
        return cat

    def herramientas_de_escritura(self) -> set[str]:
        """Las anotaciones son PISTAS del servidor, no garantías: úselas solo con servidores de confianza."""
        return {
            n
            for n, t in self._tools.items()
            if not (t.annotations and t.annotations.read_only_hint)
        }

    def leer_recurso(self, uri: str) -> str:
        """Lee un recurso MCP por su URI y devuelve su contenido textual concatenado."""
        r = self._llamar(self._cliente.read_resource(uri))
        return "\n".join(getattr(c, "text", "") for c in r.contents)

    def __getattr__(self, nombre: str):
        if nombre.startswith("_") or nombre not in self.__dict__.get("_tools", {}):
            raise AttributeError(nombre)

        def invocar(**args) -> str:
            r = self._llamar(self._cliente.call_tool(nombre, args))
            if r.structured_content is not None:
                cuerpo = json.dumps(r.structured_content, ensure_ascii=False)
            else:
                cuerpo = " ".join(getattr(c, "text", "") for c in r.content)
            return ("ERROR: " if r.is_error else "") + cuerpo

        return invocar

    def cerrar(self) -> None:
        """Cierra ordenadamente la sesión MCP y detiene el bucle de eventos."""
        if self._cerrar is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._cerrar.set)
        self._hilo.join(timeout=5)
        if self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
