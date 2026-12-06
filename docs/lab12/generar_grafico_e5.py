"""Genera el gráfico comparativo E5 (v0 vs v1 vs final) a partir de las trazas JSON."""
import json
import pathlib

import matplotlib.pyplot as plt
import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parents[2]
TRAZAS = RAIZ / "docs/lab12/trazas"
SALIDA = RAIZ / "docs/lab12/img/compuertas_hu12.png"

VERSIONES = [
    ("v0 (prompt vago)", TRAZAS / "calidad_estimador_v0.json"),
    ("v1 (sin dep. prohibida)", TRAZAS / "calidad_estimador_v1.json"),
    ("Final (SDD + TDD)", TRAZAS / "calidad_estimador_llegada.json"),
]

COMPUERTAS = [
    "Dependencias aprobadas",
    "Pruebas (pytest)",
    "Cobertura",
    "Ruff (estilo y errores)",
    "Bandit (seguridad)",
    "Radon (complejidad)",
    "Secretos en el código",
]


def cargar_datos():
    datos = []
    for etiqueta, ruta in VERSIONES:
        contenido = json.loads(ruta.read_text(encoding="utf-8"))
        datos.append((etiqueta, contenido))
    return datos


def generar_grafico():
    datos = cargar_datos()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)

    fig, (ax_mat, ax_bar) = plt.subplots(
        1, 2, figsize=(13, 5.5), gridspec_kw={"width_ratios": [1.35, 1]}
    )
    fig.patch.set_facecolor("#ffffff")

    # Panel izquierdo: matriz de aprobación por compuerta
    matriz = np.array(
        [[1 if d[c]["ok"] else 0 for _, d in datos] for c in COMPUERTAS]
    )
    ax_mat.imshow(matriz, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax_mat.set_xticks(range(len(datos)))
    ax_mat.set_xticklabels([etq for etq, _ in datos], fontsize=9, fontweight="bold")
    ax_mat.set_yticks(range(len(COMPUERTAS)))
    ax_mat.set_yticklabels(COMPUERTAS, fontsize=9)
    ax_mat.set_title("Estado por compuerta (PASA / FALLA)", fontsize=11, fontweight="bold", pad=10)

    for i, c in enumerate(COMPUERTAS):
        for j, (_, d) in enumerate(datos):
            ok = d[c]["ok"]
            texto = "PASA" if ok else "FALLA"
            color = "#0f5132" if ok else "#842029"
            ax_mat.text(j, i, texto, ha="center", va="center", color=color, fontweight="bold", fontsize=9)

    ax_mat.set_xticks(np.arange(-0.5, len(datos), 1), minor=True)
    ax_mat.set_yticks(np.arange(-0.5, len(COMPUERTAS), 1), minor=True)
    ax_mat.grid(which="minor", color="#ffffff", linestyle="-", linewidth=2)
    ax_mat.tick_params(which="minor", bottom=False, left=False)

    # Panel derecho: compuertas aprobadas y cobertura
    etiquetas = [etq for etq, _ in datos]
    aprobadas = [sum(1 for c in COMPUERTAS if d[c]["ok"]) for _, d in datos]
    coberturas = [float(d["Cobertura"]["valor"] or 0.0) for _, d in datos]

    x = np.arange(len(datos))
    colores = ["#dc3545", "#fd7e14", "#198754"]
    barras = ax_bar.bar(x, aprobadas, width=0.5, color=colores, edgecolor="#212529", linewidth=0.8)
    ax_bar.set_ylim(0, len(COMPUERTAS) + 1.2)
    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels(etiquetas, fontsize=9, fontweight="bold")
    ax_bar.set_ylabel("Compuertas aprobadas (de 7)", fontsize=9)
    ax_bar.set_title("Resumen de cumplimiento y cobertura", fontsize=11, fontweight="bold", pad=10)
    ax_bar.grid(axis="y", linestyle="--", alpha=0.4)

    for barra, total, cov in zip(barras, aprobadas, coberturas, strict=True):
        ax_bar.text(
            barra.get_x() + barra.get_width() / 2,
            total + 0.2,
            f"{total}/{len(COMPUERTAS)}\n(Cob: {cov:.0f}%)",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    fig.suptitle(
        "RutaSIT Arequipa · HU-12: Compuertas frente a código IA sin revisar vs SDD+TDD",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(SALIDA, dpi=150)
    plt.close(fig)
    print(f"Gráfico generado en {SALIDA}")


if __name__ == "__main__":
    generar_grafico()
