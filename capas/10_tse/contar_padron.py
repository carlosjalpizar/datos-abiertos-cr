"""Cuenta los electores por distrito electoral (CODELEC) a partir del padrón del TSE.

El padrón completo contiene datos de personas y NO se sube al repositorio.
Este script se corre en la computadora de quien tiene el padrón y produce solo
el total de electores por CODELEC, que es lo que se publica.

Uso:
    python capas/10_tse/contar_padron.py RUTA/PADRON_COMPLETO.txt capas/10_tse/fuente/electores_por_codelec.csv

Además imprime la huella SHA-256 y el total, para anotarlos en capa.yaml.
Formato del padrón (Leame.txt del TSE): CEDULA(9),CODELEC(6),RELLENO,FECHACADUC,JUNTA,NOMBRE,...
separados por comas. Solo se lee el segundo campo.
"""
from __future__ import annotations

import csv
import hashlib
import sys
from collections import Counter
from pathlib import Path


def main(padron: str, salida: str) -> None:
    conteo: Counter[str] = Counter()
    sha = hashlib.sha256()
    with open(padron, "rb") as fh:
        for linea in fh:
            sha.update(linea)
            partes = linea.split(b",", 2)
            if len(partes) >= 2 and partes[1].strip():
                conteo[partes[1].strip().decode("ascii")] += 1
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    with open(salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["CODELEC", "ELECTORES"])
        for codelec in sorted(conteo):
            w.writerow([codelec, conteo[codelec]])
    print(f"sha256 del padrón: {sha.hexdigest()}")
    print(f"electores: {sum(conteo.values())}  códigos: {len(conteo)}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Uso: python contar_padron.py PADRON_COMPLETO.txt salida.csv")
    main(sys.argv[1], sys.argv[2])
