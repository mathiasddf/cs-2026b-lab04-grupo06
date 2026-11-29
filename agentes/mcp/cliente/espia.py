"""Espía de stdio: se ubica entre el host y el servidor MCP, reenvía los mensajes JSON-RPC
sin alterarlos y los registra en agentes/mcp/trazas/mcp_trafico.jsonl.

Uso: python agentes/mcp/cliente/espia.py agentes/mcp/servidor_mcp/rutasit_mcp.py
"""
import json
import pathlib
import subprocess
import sys
import threading
import time

RAIZ_MCP = pathlib.Path(__file__).resolve().parents[1]
LOG = RAIZ_MCP / "trazas" / "mcp_trafico.jsonl"
LOG.parent.mkdir(parents=True, exist_ok=True)
t0 = time.perf_counter()
candado = threading.Lock()
servidor = subprocess.Popen(
    [sys.executable, *sys.argv[1:]],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
)


def registrar(direccion: str, linea: bytes) -> None:
    """Decodifica una línea JSON-RPC y la registra en el log JSONL sin alterar el flujo."""
    try:
        msg = json.loads(linea)
    except ValueError:
        return
    with candado, open(LOG, "a", encoding="utf-8") as f:
        f.write(
            json.dumps(
                {"t": round(time.perf_counter() - t0, 4), "dir": direccion, "msg": msg},
                ensure_ascii=False,
            )
            + "\n"
        )


def servidor_a_host() -> None:
    """Reenvía mensajes desde stdout del servidor hacia stdout del espía (host)."""
    assert servidor.stdout is not None
    for linea in servidor.stdout:
        registrar("servidor->host", linea)
        sys.stdout.buffer.write(linea)
        sys.stdout.buffer.flush()


hilo_lectura = threading.Thread(target=servidor_a_host, daemon=True)
hilo_lectura.start()

assert servidor.stdin is not None
for linea in sys.stdin.buffer:
    registrar("host->servidor", linea)
    servidor.stdin.write(linea)
    servidor.stdin.flush()

servidor.stdin.close()
servidor.wait()
hilo_lectura.join(timeout=2)
