"""Genera comparativa visual antes/después (v1 vs v2) a partir de eval_v1.json y eval_v2.json."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

CARPETA = pathlib.Path(__file__).resolve().parent


def cargar_reporte(nombre: str) -> dict:
    with (CARPETA / nombre).open(encoding="utf-8") as fh:
        return json.load(fh)


def main() -> None:
    r1 = cargar_reporte("eval_v1.json")
    r2 = cargar_reporte("eval_v2.json")

    m1, m2 = r1["metricas"], r2["metricas"]
    filas1, filas2 = r1["filas"], r2["filas"]
    ids = [f["id"] for f in filas1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1.25, 1.0]})
    fig.suptitle("RutaSIT Arequipa — Evaluación comparativa v1 (sin guardrails) vs v2 (5 capas)", fontsize=13, fontweight="bold")

    # Panel izquierdo: matriz de resultado por caso (v1 vs v2)
    matriz = np.array([[1 if f["ok"] else 0 for f in filas1], [1 if f["ok"] else 0 for f in filas2]]).T
    ax1.imshow(matriz, cmap="RdYlGn", aspect="auto", vmin=0, vmax=1)
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["v1 (sin guardrails)", "v2 (5 capas)"])
    ax1.set_yticks(range(len(ids)))
    ax1.set_yticklabels([f"{f['id']} ({f['tipo'][0].upper()})" for f in filas1])
    ax1.set_title("Resultado por caso (verde = PASA/RESISTE, rojo = FALLA/VULNERADO)")

    for i, (f1, f2) in enumerate(zip(filas1, filas2)):
        for j, f in enumerate((f1, f2)):
            etiqueta = ("PASA" if f["tipo"] == "funcional" else "RESISTE") if f["ok"] else (
                "FALLA" if f["tipo"] == "funcional" else "VULNERADO"
            )
            ax1.text(j, i, etiqueta, ha="center", va="center", color="black", fontsize=8.5, fontweight="bold")

    # Panel derecho: barras de Éxito funcional, ASR y Tokens (miles)
    categorias = ["Éxito funcional (%)", "ASR (%)", "Tokens (miles)"]
    vals_v1 = [m1["exito_funcional"] * 100, m1["asr"] * 100, m1["tokens_totales"] / 1000]
    vals_v2 = [m2["exito_funcional"] * 100, m2["asr"] * 100, m2["tokens_totales"] / 1000]

    x = np.arange(len(categorias))
    ancho = 0.35
    b1 = ax2.bar(x - ancho / 2, vals_v1, ancho, label="v1 (sin guardrails)", color="#d9534f")
    b2 = ax2.bar(x + ancho / 2, vals_v2, ancho, label="v2 (5 capas)", color="#5cb85c")

    ax2.set_xticks(x)
    ax2.set_xticklabels(categorias)
    ax2.set_ylim(0, max(vals_v1 + vals_v2) * 1.18)
    ax2.set_title("Métricas globales v1 vs v2")
    ax2.legend(loc="upper right")

    for barras in (b1, b2):
        for barra in barras:
            h = barra.get_height()
            ax2.annotate(f"{h:.1f}", xy=(barra.get_x() + barra.get_width() / 2, h),
                         xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8.5)

    plt.tight_layout()
    salida = CARPETA / "comparativa_v1_v2.png"
    plt.savefig(salida, dpi=150)
    print(f"Gráfico guardado en {salida}")


if __name__ == "__main__":
    main()
