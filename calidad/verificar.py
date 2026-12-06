"""Compuertas de calidad para código asistido por IA: la IA propone, las compuertas verifican.
Uso: python calidad/verificar.py <modulo> [archivo_pruebas]   (código de salida 1 si alguna falla)"""
import ast
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
APROBADAS = {
    linea.strip()
    for linea in (RAIZ / "calidad/dependencias_aprobadas.txt").read_text(encoding="utf-8").splitlines()
    if linea.strip() and not linea.startswith("#")
}
UMBRAL_COBERTURA = 85
RANGOS = "ABCDEF"


def correr(cmd, **kw):
    return subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, **kw)


def resolver_archivo_pruebas(modulo, archivo_pruebas=None):
    if archivo_pruebas:
        return archivo_pruebas
    hu12_test = RAIZ / "tests/test_hu12_llegada.py"
    if hu12_test.exists():
        return "tests/test_hu12_llegada.py"
    nombre_corto = modulo.split(".")[-1]
    candidato = RAIZ / f"tests/test_{nombre_corto}.py"
    if candidato.exists():
        return f"tests/test_{nombre_corto}.py"
    return "tests"


def g_dependencias(archivo):
    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    usados = {
        (n.module if isinstance(n, ast.ImportFrom) else a.name).split(".")[0]
        for n in ast.walk(arbol)
        if isinstance(n, (ast.Import, ast.ImportFrom))
        for a in (n.names if isinstance(n, ast.Import) else [n])
        if getattr(n, "module", 1)
    }
    malos = sorted(u for u in usados if u not in APROBADAS)
    detalle = f"no aprobadas: {', '.join(malos)}" if malos else f"{len(usados)} importaciones aprobadas"
    return not malos, detalle


def g_pruebas(modulo, archivo, archivo_pruebas=None):
    rel = archivo.relative_to(RAIZ)
    trazas_dir = RAIZ / "trazas"
    trazas_dir.mkdir(parents=True, exist_ok=True)
    objetivo_pruebas = resolver_archivo_pruebas(modulo, archivo_pruebas)
    r = correr(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--no-header",
            "-p",
            "no:cacheprovider",
            objetivo_pruebas,
            f"--cov={rel.parent}",
            "--cov-report=json:trazas/.cov.json",
        ],
        env={**os.environ, "MODULO": modulo},
    )
    resumen = (r.stdout.strip().splitlines() or ["?"])[-1]
    pasadas = int(m.group(1)) if (m := re.search(r"(\d+) passed", resumen)) else 0
    fallidas = int(m.group(1)) if (m := re.search(r"(\d+) (failed|error)", resumen)) else 0
    cov = 0.0
    try:
        datos = json.loads((trazas_dir / ".cov.json").read_text(encoding="utf-8"))["files"]
        cov = next(
            (v["summary"]["percent_covered"] for k, v in datos.items() if k.replace("\\", "/").endswith(rel.name)),
            0.0,
        )
    except (OSError, KeyError, StopIteration, json.JSONDecodeError):
        pass
    ok_p = fallidas == 0 and pasadas > 0
    detalle_p = f"{pasadas} pasan, {fallidas} fallan" + (
        "" if pasadas or fallidas else f" ({resumen[:60]})"
    )
    return (ok_p, detalle_p, pasadas, fallidas), (
        cov >= UMBRAL_COBERTURA,
        f"{cov:.0f} % (mínimo {UMBRAL_COBERTURA} %)",
        cov,
    )


def g_ruff(archivo):
    r = correr([sys.executable, "-m", "ruff", "check", "--output-format=json", str(archivo)])
    try:
        hallazgos = json.loads(r.stdout or "[]")
    except json.JSONDecodeError:
        return False, "error al ejecutar ruff", 1
    n = len(hallazgos)
    return n == 0, f"{n} hallazgo(s)", n


def g_bandit(archivo):
    r = correr([sys.executable, "-m", "bandit", "-q", "-f", "json", str(archivo)])
    try:
        res = json.loads(r.stdout or "{}").get("results", [])
    except json.JSONDecodeError:
        return False, "error al ejecutar bandit", 1
    detalle = ", ".join(sorted({f"{x['test_id']} ({x['issue_severity']})" for x in res}))
    return not res, (detalle or "sin hallazgos"), len(res)


def g_radon(archivo):
    r = correr([sys.executable, "-m", "radon", "cc", "-j", str(archivo)])
    try:
        bloques = next(iter(json.loads(r.stdout or "{}").values()), [])
    except json.JSONDecodeError:
        return False, "error al ejecutar radon", 0
    peor = max((b["rank"] for b in bloques), default="A", key=RANGOS.index)
    cc = max((b["complexity"] for b in bloques), default=0)
    return RANGOS.index(peor) <= 1, f"máximo {peor} (CC={cc})", cc


def g_secretos(archivo):
    t = archivo.read_text(encoding="utf-8")
    hallados = re.findall(
        r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|(?i:api[_-]?key|password)\s*=\s*['\"][^'\"]+)",
        t,
    )
    return not hallados, f"{len(hallados)} posible(s) secreto(s)"


def g_arquitectura():
    r = correr([sys.executable, "-c", "import importlinter.cli; importlinter.cli.lint_imports()"])
    ok = r.returncode == 0
    if ok:
        return True, "FF-01 y FF-02 en verde", 0
    salida = (r.stdout + "\n" + r.stderr).strip().splitlines()
    detalle = salida[-1][:70] if salida else "error al ejecutar import-linter"
    return False, f"falló ({detalle})", r.returncode


def verificar(modulo, archivo_pruebas=None):
    spec = importlib.util.find_spec(modulo)
    archivo = pathlib.Path(spec.origin) if spec and spec.origin else None
    if archivo is None:
        sys.exit(f"No existe el módulo {modulo}")
    pruebas, cobertura = g_pruebas(modulo, archivo, archivo_pruebas)
    compuertas = {
        "Dependencias aprobadas": g_dependencias(archivo),
        "Pruebas (pytest)": pruebas,
        "Cobertura": cobertura,
        "Ruff (estilo y errores)": g_ruff(archivo),
        "Bandit (seguridad)": g_bandit(archivo),
        "Radon (complejidad)": g_radon(archivo),
        "Secretos en el código": g_secretos(archivo),
        "Arquitectura (import-linter)": g_arquitectura(),
    }
    print(f"\nCompuertas de calidad · {modulo}")
    for nombre, (ok, detalle, *_) in compuertas.items():
        print(f"  [{'PASA' if ok else 'FALLA'}] {nombre:<24} {detalle}")
    aprobadas = sum(ok for ok, *_ in compuertas.values())
    print(f"  Resultado: {aprobadas}/{len(compuertas)} compuertas aprobadas")
    trazas_dir = RAIZ / "trazas"
    trazas_dir.mkdir(parents=True, exist_ok=True)
    salida = trazas_dir / f"calidad_{modulo.split('.')[-1]}.json"
    salida.write_text(
        json.dumps(
            {
                k: {"ok": v[0], "detalle": v[1], "valor": v[2] if len(v) > 2 else None}
                for k, v in compuertas.items()
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    return aprobadas == len(compuertas)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Uso: python calidad/verificar.py <modulo> [archivo_pruebas]")
    sys.path.insert(0, str(RAIZ))
    modulo_arg = sys.argv[1]
    pruebas_arg = sys.argv[2] if len(sys.argv) > 2 else None
    sys.exit(0 if verificar(modulo_arg, pruebas_arg) else 1)
