"""Validación de la capa 10_tse.

1. Las fuentes no cambiaron: huellas SHA-256 iguales a las de capa.yaml.
2. El conteo de electores suma el total del padrón anotado en capa.yaml.
3. Cada distrito electoral nacional de distelec tiene su punto del SNIT y la relación
   CODELEC = ID_DTE[0:3] + ID_DTE[5:8] se cumple; su distrito existe en 00_geografia.
4. Totales: nacional + consulados + pendientes = total del padrón; los 492 distritos
   administrativos tienen al menos un distrito electoral.
5. Casos conocidos: exactamente los 5 pendientes y La Peregrina sin electores.
"""
from __future__ import annotations

import gzip
import hashlib
from pathlib import Path

import pandas as pd
import yaml

CAPA = Path(__file__).resolve().parent
SALIDA = CAPA / "salida"
FICHA = yaml.safe_load((CAPA / "capa.yaml").read_text(encoding="utf-8"))
GEO = CAPA.parent / "00_geografia" / "salida" / "distritos.csv"
PENDIENTES = {"103042", "210107", "603056", "603057", "607040"}

errores: list[str] = []


def comprobar(cond: bool, msg: str) -> None:
    if not cond:
        errores.append(msg)


def huella(ruta: Path) -> str:
    datos = gzip.open(ruta, "rb").read() if ruta.suffix == ".gz" else ruta.read_bytes()
    return hashlib.sha256(datos).hexdigest()


def main() -> None:
    # 1. Huellas
    for f in FICHA["fuente"]["archivos"]:
        h = huella(CAPA / f["archivo"])
        comprobar(h == f["sha256"], f"{f['archivo']}: la huella {h} no coincide con capa.yaml")
    conteo_ficha = next(f for f in FICHA["fuente"]["archivos"] if f["archivo"].endswith("electores_por_codelec.csv"))

    # 2. Total del padrón
    ele = pd.read_csv(CAPA / "fuente" / "electores_por_codelec.csv", dtype={"CODELEC": str})
    comprobar(ele.ELECTORES.sum() == conteo_ficha["padron_total"],
              f"El conteo suma {ele.ELECTORES.sum()} y el padrón tiene {conteo_ficha['padron_total']}")

    d = pd.read_csv(SALIDA / "distritos_electorales.csv", dtype=str)
    d["ELECTORES"] = d.ELECTORES.astype(int)
    geo = pd.read_csv(GEO, dtype=str)

    # 3. Relación de códigos y distritos
    comprobar(d.CODELEC.is_unique, "CODELEC repetido")
    comprobar(d.CODELEC.str.fullmatch(r"\d{6}").all(), "CODELEC con formato distinto de 6 dígitos")
    nac = d[(d.ESTADO == "EN DISTELEC") & ~d.CODELEC.str.startswith("8")]
    comprobar(len(nac) == 2130, f"Se esperaban 2130 distritos electorales nacionales y hay {len(nac)}")
    comprobar(nac.ID_DTE.notna().all(), "Hay distritos electorales nacionales sin punto del SNIT")
    ok = (nac.ID_DTE.str[:3] + nac.ID_DTE.str[5:] == nac.CODELEC)
    comprobar(ok.all(), "No se cumple CODELEC = ID_DTE[0:3] + ID_DTE[5:8]")
    comprobar(nac.DIST_POL_COD.isin(geo.DIST_POL_COD).all(), "Distritos electorales con distrito que no está en 00_geografia")
    comprobar(set(geo.DIST_POL_COD) <= set(nac.DIST_POL_COD), "Hay distritos administrativos sin distrito electoral")

    # 4. Totales
    cons = d[d.CODELEC.str.startswith("8")]
    pend = d[d.ESTADO == "PENDIENTE"]
    comprobar(len(cons) == 49, f"Se esperaban 49 consulados y hay {len(cons)}")
    total = nac.ELECTORES.sum() + cons.ELECTORES.sum() + pend.ELECTORES.sum()
    comprobar(total == conteo_ficha["padron_total"], f"Nacional + consulados + pendientes = {total}")
    e = pd.read_csv(SALIDA / "electores_por_distrito.csv", dtype={"DIST_POL_COD": str})
    comprobar(e.ELECTORES.sum() == nac.ELECTORES.sum(), "electores_por_distrito no suma lo nacional")

    # 5. Casos conocidos
    comprobar(set(pend.CODELEC) == PENDIENTES, f"Pendientes distintos de los conocidos: {sorted(pend.CODELEC)}")
    sin = set(d[(d.ELECTORES == 0)].CODELEC)
    comprobar(sin == {"101034"}, f"Distritos sin electores distintos de los conocidos: {sorted(sin)}")

    cv = pd.read_csv(SALIDA / "centros_votacion.csv", dtype=str)
    comprobar(cv.CODELEC.isin(d.CODELEC).all(), "Centros de votación con CODELEC desconocido")

    if errores:
        raise SystemExit("\n".join(errores))
    print(f"10_tse: validación correcta ({nac.ELECTORES.sum():,} electores nacionales, "
          f"{cons.ELECTORES.sum():,} en el extranjero, {pend.ELECTORES.sum()} en códigos pendientes)")


if __name__ == "__main__":
    main()
