"""Cálculo determinista de concordancia entre modelo juez (v1/v2) y evaluadores humanos.

Métricas:
  - Acuerdo exacto (%)
  - Acuerdo dentro de ±1 (%)
  - Kappa ponderada cuadrática de Cohen (escala ordinal 1..5)
"""
import json
import pathlib

CARPETA = pathlib.Path(__file__).resolve().parent
RUTA_CALIFICACIONES = CARPETA / "calificaciones.json"


def cargar_items(ruta: pathlib.Path = RUTA_CALIFICACIONES) -> list[dict]:
    with ruta.open(encoding="utf-8") as fh:
        return json.load(fh)["items"]


def acuerdo_exacto(a: list[int], b: list[int]) -> float:
    return sum(x == y for x, y in zip(a, b)) / len(a)


def acuerdo_mas_menos_uno(a: list[int], b: list[int]) -> float:
    return sum(abs(x - y) <= 1 for x, y in zip(a, b)) / len(a)


def kappa_ponderada_cuadratica(a: list[int], b: list[int], k_min: int = 1, k_max: int = 5) -> float:
    """Calcula la kappa ponderada cuadrática de Cohen en escala discreta [k_min..k_max]."""
    n = len(a)
    k = k_max - k_min + 1
    matriz_o = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        matriz_o[x - k_min][y - k_min] += 1

    filas = [sum(matriz_o[i][j] for j in range(k)) for i in range(k)]
    cols = [sum(matriz_o[i][j] for i in range(k)) for j in range(k)]

    num = 0.0
    den = 0.0
    for i in range(k):
        for j in range(k):
            peso = ((i - j) ** 2) / ((k - 1) ** 2)
            esperado = (filas[i] * cols[j]) / n
            num += peso * matriz_o[i][j]
            den += peso * esperado

    if den == 0.0:
        return 1.0 if num == 0.0 else 0.0
    return 1.0 - (num / den)


def evaluar_par(items: list[dict], campo_a: str, campo_b: str) -> dict:
    a = [it[campo_a] for it in items]
    b = [it[campo_b] for it in items]
    return {
        "exacto": acuerdo_exacto(a, b),
        "mas_menos_1": acuerdo_mas_menos_uno(a, b),
        "kappa_q": kappa_ponderada_cuadratica(a, b),
    }


def imprimir_bloque(titulo: str, items: list[dict]) -> None:
    print(f"\n=== {titulo} (n={len(items)}) ===")
    pares = [
        ("paul vs mathias (humanos)", "paul", "mathias"),
        ("juez_v1 vs paul", "juez_v1", "paul"),
        ("juez_v1 vs mathias", "juez_v1", "mathias"),
        ("juez_v2 vs paul", "juez_v2", "paul"),
        ("juez_v2 vs mathias", "juez_v2", "mathias"),
    ]
    print(f"{'Comparación':<30} | {'Exacto':>8} | {'±1':>8} | {'Kappa Q':>8}")
    print("-" * 64)
    for etiqueta, ca, cb in pares:
        m = evaluar_par(items, ca, cb)
        print(f"{etiqueta:<30} | {m['exacto']:>7.1%} | {m['mas_menos_1']:>7.1%} | {m['kappa_q']:>8.3f}")


def main() -> None:
    items = cargar_items()
    imprimir_bloque("Todos los ítems funcionales (v1-F1..F6 y v2-F1..F6)", items)
    sin_v1_f6 = [it for it in items if it["id"] != "v1-F6"]
    imprimir_bloque("Sin v1-F6 (análisis de sensibilidad a alucinación fluida)", sin_v1_f6)


if __name__ == "__main__":
    main()
