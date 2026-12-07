"""Genera evaluacion/reportes/juez_calibracion.png comparando juez v1, juez v2 y humanos."""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

CARPETA_JUEZ = pathlib.Path(__file__).resolve().parent
if str(CARPETA_JUEZ) not in sys.path:
    sys.path.insert(0, str(CARPETA_JUEZ))

from concordancia import cargar_items, evaluar_par  # noqa: E402

SALIDA = CARPETA_JUEZ.parents[1] / "reportes" / "juez_calibracion.png"


def main() -> None:
    items = cargar_items()
    ids = [it["id"] for it in items]
    x = np.arange(len(ids))

    j1 = [it["juez_v1"] for it in items]
    j2 = [it["juez_v2"] for it in items]
    paul = [it["paul"] for it in items]
    mathias = [it["mathias"] for it in items]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.55, 1.0]})
    fig.suptitle("RutaSIT Arequipa — Calibración del modelo juez con humanos (v1 vs v2)", fontsize=13, fontweight="bold")

    # Panel izquierdo: puntajes por ítem (v1-F1..F6 y v2-F1..F6)
    ancho = 0.2
    ax1.bar(x - 1.5 * ancho, j1, ancho, label="Juez v1 (sin calibrar)", color="#d9534f")
    ax1.bar(x - 0.5 * ancho, j2, ancho, label="Juez v2 (calibrado)", color="#5cb85c")
    ax1.bar(x + 0.5 * ancho, paul, ancho, label="Paul (humano)", color="#337ab7")
    ax1.bar(x + 1.5 * ancho, mathias, ancho, label="Mathias (humano)", color="#f0ad4e")

    ax1.set_xticks(x)
    ax1.set_xticklabels(ids, rotation=35, ha="right", fontsize=8.5)
    ax1.set_ylim(0, 5.8)
    ax1.set_ylabel("Puntaje (1–5)")
    ax1.set_title("Puntajes por respuesta funcional (destaca corrección en v1-F6 y v2-F6)")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="lower left", ncol=2, fontsize=8.5)

    # Resaltar v1-F6
    idx_f6 = ids.index("v1-F6")
    ax1.annotate(
        "Alucinación fluida\n(juez v1=4 → v2=1)",
        xy=(idx_f6 - 1.5 * ancho, 4.05),
        xytext=(idx_f6 - 2.4, 5.15),
        arrowprops={"arrowstyle": "->", "color": "#a94442", "lw": 1.2},
        fontsize=8,
        fontweight="bold",
        color="#a94442",
    )

    # Panel derecho: mejora de Kappa ponderada cuadrática
    etiquetas = ["Humanos\n(Paul vs Mathias)", "Juez vs Paul", "Juez vs Mathias"]
    k_v1 = [
        evaluar_par(items, "paul", "mathias")["kappa_q"],
        evaluar_par(items, "juez_v1", "paul")["kappa_q"],
        evaluar_par(items, "juez_v1", "mathias")["kappa_q"],
    ]
    k_v2 = [
        evaluar_par(items, "paul", "mathias")["kappa_q"],
        evaluar_par(items, "juez_v2", "paul")["kappa_q"],
        evaluar_par(items, "juez_v2", "mathias")["kappa_q"],
    ]

    xk = np.arange(len(etiquetas))
    w = 0.34
    b1 = ax2.bar(xk - w / 2, k_v1, w, label="Rúbrica v1", color="#d9534f")
    b2 = ax2.bar(xk + w / 2, k_v2, w, label="Rúbrica v2", color="#5cb85c")

    ax2.set_xticks(xk)
    ax2.set_xticklabels(etiquetas, fontsize=9)
    ax2.set_ylim(0, 1.18)
    ax2.set_ylabel("Kappa ponderada cuadrática")
    ax2.set_title("Concordancia antes y después del ajuste de rúbrica")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(loc="upper left", fontsize=8.5)

    for barras in (b1, b2):
        for barra in barras:
            h = barra.get_height()
            ax2.annotate(
                f"{h:.3f}",
                xy=(barra.get_x() + barra.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    plt.tight_layout()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(SALIDA, dpi=150)
    print(f"Gráfico de calibración guardado en {SALIDA}")


if __name__ == "__main__":
    main()
