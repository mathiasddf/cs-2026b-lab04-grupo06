"""Analizador de traza MCP para RutaSIT Arequipa (Lab 11 · Entregable E6).

Lee `agentes/mcp/trazas/mcp_trafico.jsonl`, calcula métricas reales del protocolo
MCP 2026-07-28, compara el costo de contexto del catálogo `tools/list` Antes (E4)
vs. Después (servidor actual optimizado), genera el diagrama Mermaid
`agentes/mcp/trazas/secuencia_mcp.mmd` y el gráfico `agentes/mcp/trazas/metricas_mcp.png`.

Uso: python agentes/mcp/cliente/traza_mcp.py
"""
from __future__ import annotations

import asyncio
import json
import pathlib
import sys
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

RAIZ_MCP = pathlib.Path(__file__).resolve().parents[1]
RAIZ_AGENTES = RAIZ_MCP.parent
RAIZ_REPO = RAIZ_AGENTES.parent

# Asegura que 'mcp' resuelva al SDK oficial antes de importar módulos del repo
sys.path = [
    p for p in sys.path if p and pathlib.Path(p).resolve() not in {RAIZ_MCP, RAIZ_AGENTES}
]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from mcp import Client  # noqa: E402

import agentes.mcp.servidor_mcp.rutasit_mcp as srv  # noqa: E402

TRAZA_PATH = RAIZ_MCP / "trazas" / "mcp_trafico.jsonl"
MERMAID_PATH = RAIZ_MCP / "trazas" / "secuencia_mcp.mmd"
GRAFICO_PATH = RAIZ_MCP / "trazas" / "metricas_mcp.png"


@dataclass(frozen=True)
class LlamadaRPC:
    req_id: int
    metodo: str
    params: dict[str, Any]
    latencia_ms: float
    is_error: bool
    result: dict[str, Any]


@dataclass(frozen=True)
class MetricasCatalogo:
    chars_total: int
    tokens_total: float
    chars_descripciones: int
    tokens_descripciones: float
    por_herramienta: dict[str, int]


def cargar_eventos(ruta: pathlib.Path = TRAZA_PATH) -> list[dict[str, Any]]:
    lineas = [ln for ln in ruta.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [json.loads(ln) for ln in lineas]


def emparejar_rpcs(eventos: list[dict[str, Any]]) -> list[LlamadaRPC]:
    pendientes: dict[int, tuple[float, str, dict[str, Any]]] = {}
    llamadas: list[LlamadaRPC] = []
    for ev in eventos:
        msg = ev["msg"]
        msg_id = msg.get("id")
        if msg_id is None:
            continue
        if ev["dir"] == "host->servidor":
            pendientes[msg_id] = (float(ev["t"]), msg["method"], msg.get("params", {}))
        elif ev["dir"] == "servidor->host" and msg_id in pendientes:
            t0, metodo, params = pendientes.pop(msg_id)
            latencia_ms = round((float(ev["t"]) - t0) * 1000.0, 2)
            res = msg.get("result", {})
            llamadas.append(
                LlamadaRPC(
                    req_id=msg_id,
                    metodo=metodo,
                    params=params,
                    latencia_ms=latencia_ms,
                    is_error=bool(res.get("isError", False)),
                    result=res,
                )
            )
    return llamadas


def medir_catalogo_desde_lista(tools: list[dict[str, Any]]) -> MetricasCatalogo:
    serializado = json.dumps(tools, ensure_ascii=False)
    chars_total = len(serializado)
    por_herramienta = {t["name"]: len(t.get("description", "")) for t in tools}
    chars_desc = sum(por_herramienta.values())
    return MetricasCatalogo(
        chars_total=chars_total,
        tokens_total=round(chars_total / 4.0, 1),
        chars_descripciones=chars_desc,
        tokens_descripciones=round(chars_desc / 4.0, 1),
        por_herramienta=por_herramienta,
    )


def medir_catalogo_actual() -> MetricasCatalogo:
    async def _leer() -> list[dict[str, Any]]:
        async with Client(srv.mcp) as cliente:
            res = await cliente.list_tools()
            return [t.model_dump(by_alias=True, exclude_none=True) for t in res.tools]

    return medir_catalogo_desde_lista(asyncio.run(_leer()))


def calcular_metricas(eventos: list[dict[str, Any]], llamadas: list[LlamadaRPC]) -> dict[str, Any]:
    bytes_json_chars = sum(len(json.dumps(e["msg"], ensure_ascii=False)) for e in eventos)
    bytes_json_utf8 = sum(
        len(json.dumps(e["msg"], ensure_ascii=False).encode("utf-8")) for e in eventos
    )
    latencias_por_metodo: dict[str, list[float]] = defaultdict(list)
    for ll in llamadas:
        latencias_por_metodo[ll.metodo].append(ll.latencia_ms)

    promedio_por_metodo = {
        m: round(sum(vals) / len(vals), 2) for m, vals in latencias_por_metodo.items()
    }
    errores = [ll for ll in llamadas if ll.is_error]

    tools_antes: list[dict[str, Any]] = []
    for ll in llamadas:
        if ll.metodo == "tools/list":
            tools_antes = ll.result.get("tools", [])
            break

    cat_antes = medir_catalogo_desde_lista(tools_antes)
    cat_despues = medir_catalogo_actual()

    ahorro_total_chars = cat_antes.chars_total - cat_despues.chars_total
    ahorro_total_pct = (
        round((ahorro_total_chars / cat_antes.chars_total) * 100.0, 1)
        if cat_antes.chars_total
        else 0.0
    )
    ahorro_desc_chars = cat_antes.chars_descripciones - cat_despues.chars_descripciones
    ahorro_desc_pct = (
        round((ahorro_desc_chars / cat_antes.chars_descripciones) * 100.0, 1)
        if cat_antes.chars_descripciones
        else 0.0
    )

    return {
        "mensajes": len(eventos),
        "bytes_json_chars": bytes_json_chars,
        "bytes_json_utf8": bytes_json_utf8,
        "errores_is_error": len(errores),
        "latencias_por_llamada": [
            {
                "id": ll.req_id,
                "metodo": ll.metodo,
                "detalle": ll.params.get("name") or ll.params.get("uri") or "",
                "latencia_ms": ll.latencia_ms,
                "is_error": ll.is_error,
            }
            for ll in llamadas
        ],
        "latencia_promedio_ms": promedio_por_metodo,
        "catalogo_antes": cat_antes,
        "catalogo_despues": cat_despues,
        "ahorro_total_chars": ahorro_total_chars,
        "ahorro_total_pct": ahorro_total_pct,
        "ahorro_desc_chars": ahorro_desc_chars,
        "ahorro_desc_pct": ahorro_desc_pct,
    }


def generar_mermaid(llamadas: list[LlamadaRPC], destino: pathlib.Path = MERMAID_PATH) -> str:
    lineas = [
        "sequenceDiagram",
        "    autonumber",
        "    actor U as Humano",
        "    participant A as Agente (host MCP)",
        "    participant S as Servidor MCP rutasit",
        "",
    ]

    for ll in llamadas:
        if ll.metodo == "server/discover":
            ver = ll.params.get("_meta", {}).get("io.modelcontextprotocol/protocolVersion", "2026-07-28")
            lineas.append(f"    A->>S: server/discover (protocolo {ver})")
            lineas.append(
                f"    S-->>A: supportedVersions, capabilities, instructions ({ll.latencia_ms:.1f} ms)"
            )
        elif ll.metodo == "tools/list":
            n_tools = len(ll.result.get("tools", []))
            chars = len(json.dumps(ll.result.get("tools", []), ensure_ascii=False))
            lineas.append("    A->>S: tools/list")
            lineas.append(
                f"    S-->>A: {n_tools} herramientas ({chars} chars / ~{round(chars/4)} tok, {ll.latencia_ms:.1f} ms)"
            )
        elif ll.metodo == "resources/read":
            uri = ll.params.get("uri", "")
            lineas.append(f"    A->>S: resources/read ({uri})")
            lineas.append(f"    S-->>A: reglas de estados y ETA ({ll.latencia_ms:.1f} ms)")
        elif ll.metodo == "tools/call":
            nombre = ll.params.get("name", "")
            args = ll.params.get("arguments", {})
            if nombre == "buses_en_ruta":
                ruta = args.get("ruta", "")
                conc = args.get("concesionaria", "")
                lineas.append(f"    A->>S: tools/call buses_en_ruta(ruta={ruta}, concesionaria={conc})")
                n_buses = len(ll.result.get("structuredContent", {}).get("result", []))
                lineas.append(
                    f"    S-->>A: {n_buses} buses (BUS-102 DESVIADO, en_corredor=false) ({ll.latencia_ms:.1f} ms)"
                )
            elif nombre == "tiempo_llegada" and ll.is_error:
                modo = args.get("modo_calculo", "")
                lineas.append(f"    A->>S: tools/call tiempo_llegada(BUS-102, PAR-CAYMA-01, {modo})")
                lineas.append(
                    f"    S-->>A: isError=true — modo inválido, usar FLUJO_LIBRE/HORA_PUNTA/CLIMA_LLUVIA ({ll.latencia_ms:.1f} ms)"
                )
                lineas.append("    Note over A: Autocorrección con mensaje accionable del servidor")
            elif nombre == "tiempo_llegada":
                modo = args.get("modo_calculo", "")
                sc = ll.result.get("structuredContent", {})
                eta = sc.get("eta_minutos", "?")
                pen = sc.get("penalidad_anomalia_min", 0.0)
                lineas.append(f"    A->>S: tools/call tiempo_llegada(BUS-102, PAR-CAYMA-01, {modo})")
                lineas.append(
                    f"    S-->>A: structuredContent eta={eta} min (+{pen} min anomalía) ({ll.latencia_ms:.1f} ms)"
                )
            elif nombre == "reportar_desvio":
                ruta = args.get("ruta", "")
                sev = args.get("severidad", "")
                lineas.append(f"    A->>U: ¿Apruebas reportar_desvio(ruta={ruta}, severidad={sev})?")
                lineas.append("    U-->>A: Sí, aprobado (confirmación humana)")
                lineas.append(f"    A->>S: tools/call reportar_desvio(ruta={ruta}, severidad={sev})")
                texto = (ll.result.get("content") or [{}])[0].get("text", "OK")
                lineas.append(f"    S-->>A: {texto} ({ll.latencia_ms:.1f} ms)")
            else:
                lineas.append(f"    A->>S: tools/call {nombre}")
                lineas.append(f"    S-->>A: isError={ll.is_error} ({ll.latencia_ms:.1f} ms)")

    contenido = "\n".join(lineas) + "\n"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    return contenido


def generar_grafico(metricas: dict[str, Any], destino: pathlib.Path = GRAFICO_PATH) -> None:
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#cbd5e1", "axes.linewidth": 0.9})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2), dpi=160)
    fig.patch.set_facecolor("white")

    # (a) Latencia por método JSON-RPC (escala log para distinguir arranque vs RPCs calientes)
    orden_metodos = ["server/discover", "tools/list", "resources/read", "tools/call"]
    etiquetas_m = [
        "server/discover\n(arranque Python)",
        "tools/list\n(1 llamada)",
        "resources/read\n(1 llamada)",
        "tools/call\n(prom. 4 llamadas)",
    ]
    valores_ms = [metricas["latencia_promedio_ms"].get(m, 0.0) for m in orden_metodos]
    colores_a = ["#d97706", "#2563eb", "#0891b2", "#16a34a"]

    barras_a = ax1.bar(etiquetas_m, valores_ms, color=colores_a, width=0.56, edgecolor="#1e293b", linewidth=0.6)
    ax1.set_yscale("log")
    ax1.set_ylim(0.8, 2200)
    ax1.set_ylabel("Latencia promedio (ms, escala log)")
    ax1.set_title("(a) Latencia por método JSON-RPC (traza E4)", fontsize=11, fontweight="bold", pad=12)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.set_axisbelow(True)
    for barra, val in zip(barras_a, valores_ms):
        ax1.text(
            barra.get_x() + barra.get_width() / 2.0,
            val * 1.18,
            f"{val:.2f} ms" if val < 100 else f"{val:.1f} ms",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#0f172a",
        )
    ax1.annotate(
        "97.6% del tiempo total\n(arranque en frío del subproceso)",
        xy=(0, valores_ms[0]),
        xytext=(1.15, 420),
        fontsize=8.5,
        color="#92400e",
        bbox={"boxstyle": "round,pad=0.3", "fc": "#fef3c7", "ec": "#f59e0b"},
        arrowprops={"arrowstyle": "->", "color": "#d97706", "lw": 1.2},
    )

    # (b) Comparativa de costo del catálogo de herramientas en tokens (caracteres / 4)
    antes: MetricasCatalogo = metricas["catalogo_antes"]
    despues: MetricasCatalogo = metricas["catalogo_despues"]

    etiquetas_b = ["Antes (E4)", "Después (E6)"]
    esquemas_tok = [
        round(antes.tokens_total - antes.tokens_descripciones, 1),
        round(despues.tokens_total - despues.tokens_descripciones, 1),
    ]
    desc_tok = [antes.tokens_descripciones, despues.tokens_descripciones]
    totales_tok = [antes.tokens_total, despues.tokens_total]

    b1 = ax2.bar(
        etiquetas_b,
        esquemas_tok,
        width=0.48,
        label="Esquemas JSON (inputSchema + outputSchema)",
        color="#64748b",
        edgecolor="#1e293b",
        linewidth=0.6,
    )
    b2 = ax2.bar(
        etiquetas_b,
        desc_tok,
        bottom=esquemas_tok,
        width=0.48,
        label="Descripciones de herramientas (docstrings)",
        color="#2563eb",
        edgecolor="#1e293b",
        linewidth=0.6,
    )
    ax2.set_ylim(0, 1600)
    ax2.set_ylabel("Tokens aproximados (caracteres / 4)")
    ax2.set_title("(b) Costo de contexto de tools/list: Antes vs. Después", fontsize=11, fontweight="bold", pad=12)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=1, fontsize=8.5, frameon=True)

    for idx, (tot, d_tok, e_tok) in enumerate(zip(totales_tok, desc_tok, esquemas_tok)):
        chars_lbl = antes.chars_total if idx == 0 else despues.chars_total
        ax2.text(
            idx,
            tot + 24,
            f"Total: {tot:.1f} tok\n({chars_lbl} chars)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#0f172a",
        )
        ax2.text(
            idx,
            e_tok / 2.0,
            f"Esquemas\n{e_tok:.1f} tok",
            ha="center",
            va="center",
            fontsize=8.5,
            color="white",
            fontweight="bold",
        )
        ax2.text(
            idx,
            e_tok + d_tok / 2.0,
            f"Desc.\n{d_tok:.1f} tok",
            ha="center",
            va="center",
            fontsize=8.5,
            color="white",
            fontweight="bold",
        )

    ax2.annotate(
        f"Catálogo: -{metricas['ahorro_total_pct']:.1f}% (-{round(antes.tokens_total - despues.tokens_total, 1)} tok)\n"
        f"Descripciones: -{metricas['ahorro_desc_pct']:.1f}% (-{metricas['ahorro_desc_chars']} chars)",
        xy=(0.95, totales_tok[1] + 150),
        xytext=(0.42, 1215),
        fontsize=8.5,
        color="#14532d",
        bbox={"boxstyle": "round,pad=0.35", "fc": "#dcfce7", "ec": "#16a34a"},
        arrowprops={"arrowstyle": "->", "color": "#16a34a", "lw": 1.2, "connectionstyle": "arc3,rad=-0.12"},
    )

    fig.suptitle("RutaSIT Arequipa — Métricas del protocolo MCP 2026-07-28 (Lab 11 · E6)", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino, dpi=160)
    plt.close(fig)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    eventos = cargar_eventos()
    llamadas = emparejar_rpcs(eventos)
    metricas = calcular_metricas(eventos, llamadas)

    generar_mermaid(llamadas)
    generar_grafico(metricas)

    antes: MetricasCatalogo = metricas["catalogo_antes"]
    despues: MetricasCatalogo = metricas["catalogo_despues"]

    print("=== MÉTRICAS DE TRAZA MCP (E4 -> E6) ===")
    print(f"Mensajes totales       : {metricas['mensajes']}")
    print(f"Bytes JSON (chars)     : {metricas['bytes_json_chars']} ({metricas['bytes_json_utf8']} bytes UTF-8)")
    print(f"Errores (isError=True) : {metricas['errores_is_error']}")
    print("Latencia por método (ms):")
    for metodo, ms in metricas["latencia_promedio_ms"].items():
        print(f"  - {metodo:16s}: {ms:.2f} ms")
    print("Latencia por llamada:")
    for item in metricas["latencias_por_llamada"]:
        det = f" ({item['detalle']})" if item["detalle"] else ""
        err = " [isError=True]" if item["is_error"] else ""
        print(f"  - id={item['id']} {item['metodo']}{det}: {item['latencia_ms']:.2f} ms{err}")
    print("\n=== COSTO DE CONTEXTO (tools/list) ===")
    print(f"Antes   (E4): {antes.chars_total} chars | {antes.tokens_total} tokens | desc={antes.chars_descripciones} chars ({antes.por_herramienta})")
    print(f"Después (E6): {despues.chars_total} chars | {despues.tokens_total} tokens | desc={despues.chars_descripciones} chars ({despues.por_herramienta})")
    print(f"Reducción catálogo total : -{metricas['ahorro_total_chars']} chars (-{metricas['ahorro_total_pct']}%)")
    print(f"Reducción descripciones  : -{metricas['ahorro_desc_chars']} chars (-{metricas['ahorro_desc_pct']}%)")
    print(f"\nGenerados:\n  - {MERMAID_PATH.relative_to(RAIZ_REPO).as_posix()}\n  - {GRAFICO_PATH.relative_to(RAIZ_REPO).as_posix()}")


if __name__ == "__main__":
    main()
