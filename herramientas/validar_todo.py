"""Validación general del repositorio. La corre GitHub en cada cambio.

Revisa:
1. que cada capa tenga capa.yaml con los campos obligatorios;
2. que una capa solo dependa de capas de número menor que existan;
3. que existan las salidas declaradas y, si se indica, con la cantidad de filas esperada;
4. que corra el validar.py de cada capa;
5. que ningún archivo supere el tamaño máximo;
6. que las publicaciones solo nombren capas existentes.

Uso: python herramientas/validar_todo.py
"""
from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CAPAS = RAIZ / "capas"
PUBLICACIONES = RAIZ / "publicaciones"
MAX_MB = 50
CAMPOS = ["id", "titulo", "descripcion", "version", "tipo", "frecuencia",
          "depende_de", "llaves", "fuente", "licencia", "salidas", "responsable"]
IGNORAR = {".git", "sitio", "__pycache__", ".venv"}

errores: list[str] = []


def error(msg: str) -> None:
    errores.append(msg)
    print(f"  ERROR  {msg}")


def numero(nombre: str) -> int | None:
    pref = nombre.split("_", 1)[0]
    return int(pref) if pref.isdigit() else None


def capas_existentes() -> list[Path]:
    if not CAPAS.exists():
        return []
    return sorted(p for p in CAPAS.iterdir() if p.is_dir() and not p.name.startswith("_"))


def revisar_capa(carpeta: Path, nombres: set[str]) -> None:
    print(f"- {carpeta.name}")
    ficha_path = carpeta / "capa.yaml"
    if not ficha_path.exists():
        error(f"{carpeta.name}: falta capa.yaml")
        return
    ficha = yaml.safe_load(ficha_path.read_text(encoding="utf-8")) or {}
    for campo in CAMPOS:
        if campo not in ficha:
            error(f"{carpeta.name}: capa.yaml sin el campo '{campo}'")
    if ficha.get("id") != carpeta.name:
        error(f"{carpeta.name}: el id de capa.yaml ({ficha.get('id')}) no coincide con la carpeta")
    n = numero(carpeta.name)
    if n is None:
        error(f"{carpeta.name}: el nombre debe empezar con un número (NN_nombre)")
    for dep in ficha.get("depende_de") or []:
        if dep not in nombres:
            error(f"{carpeta.name}: depende de '{dep}', que no existe")
        elif n is not None and (numero(dep) or 0) >= n:
            error(f"{carpeta.name}: depende de '{dep}', que no es una capa anterior")
    for s in ficha.get("salidas") or []:
        archivo = carpeta / s.get("archivo", "")
        if not archivo.is_file():
            error(f"{carpeta.name}: falta la salida {s.get('archivo')}")
            continue
        esperadas = s.get("filas_esperadas")
        if esperadas and archivo.suffix.lower() == ".csv":
            with archivo.open(encoding="utf-8") as fh:
                filas = sum(1 for _ in csv.reader(fh)) - 1
            if filas != esperadas:
                error(f"{carpeta.name}: {s['archivo']} tiene {filas} filas y se esperaban {esperadas}")
    validador = carpeta / "validar.py"
    if validador.exists():
        r = subprocess.run([sys.executable, str(validador)], capture_output=True, text=True)
        if r.returncode != 0:
            error(f"{carpeta.name}: validar.py falló\n{(r.stdout + r.stderr).strip()}")
        else:
            print(f"  {r.stdout.strip()}")
    else:
        error(f"{carpeta.name}: falta validar.py")


def revisar_tamanos() -> None:
    for p in RAIZ.rglob("*"):
        if p.is_file() and not (set(p.relative_to(RAIZ).parts) & IGNORAR):
            mb = p.stat().st_size / 1_048_576
            if mb > MAX_MB:
                error(f"{p.relative_to(RAIZ)} pesa {mb:.1f} MB (máximo {MAX_MB} MB)")


def revisar_publicaciones(nombres: set[str]) -> None:
    for pub in sorted(PUBLICACIONES.glob("*.yaml")):
        datos = yaml.safe_load(pub.read_text(encoding="utf-8")) or {}
        print(f"- publicación {pub.name}: {len(datos.get('capas') or [])} capas")
        for c in datos.get("capas") or []:
            if c not in nombres:
                error(f"{pub.name}: nombra la capa '{c}', que no existe")


def main() -> None:
    capas = capas_existentes()
    nombres = {c.name for c in capas}
    print(f"Capas encontradas: {len(capas)}")
    for c in capas:
        revisar_capa(c, nombres)
    print("Publicaciones:")
    revisar_publicaciones(nombres)
    revisar_tamanos()
    if errores:
        print(f"\nValidación con {len(errores)} error(es).")
        sys.exit(1)
    print("\nValidación correcta.")


if __name__ == "__main__":
    main()
