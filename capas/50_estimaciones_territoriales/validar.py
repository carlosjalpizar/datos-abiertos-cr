"""Validación de la capa 50_estimaciones_territoriales (estimación propia).

1. Hay una fila por cada uno de los 2130 distritos electorales con polígono.
2. Cada grupo (distrito del INEC) suma exactamente las cifras del INEC (población, sexo y viviendas).
3. Total nacional = 5 044 197 habitantes, como el INEC.
4. Los distritos especiales no reciben viviendas individuales.
5. La tabla por distrito administrativo suma lo mismo y tiene los 492 distritos.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CAPA = Path(__file__).resolve().parent
SALIDA = CAPA / "salida"
CAPAS = CAPA.parent
errores: list[str] = []


def comprobar(cond, msg):
    if not cond:
        errores.append(msg)


def main() -> None:
    r = pd.read_csv(SALIDA / "censo_estimado_distrito_electoral.csv", dtype={"CODELEC": str, "DIST_POL_COD": str, "GRUPO_INEC": str})
    geo = pd.read_csv(CAPAS / "00_geografia" / "salida" / "distritos_electorales.csv", dtype={"CODELEC": str})
    censo = pd.read_csv(CAPAS / "20_censo" / "salida" / "distritos_censo.csv", dtype={"DIST_POL_COD": str}).set_index("DIST_POL_COD")
    comprobar(len(r) == 2130 and set(r.CODELEC) == set(geo.CODELEC), "no están los 2130 distritos electorales")
    cols = ["POBLACION", "HOMBRES", "MUJERES", "VIVIENDAS_TOTAL", "VIVIENDAS_OCUPADAS", "VIVIENDAS_DESOCUPADAS"]
    suma = r.groupby("GRUPO_INEC")[[f"{c}_EST" for c in cols]].sum(min_count=1)
    for c in cols:
        inec = censo[c].reindex(suma.index)
        malos = suma.index[(suma[f"{c}_EST"].fillna(-1) != inec.round().fillna(-1))]
        comprobar(len(malos) == 0, f"{c}: {len(malos)} grupos no suman la cifra del INEC (p. ej. {list(malos[:3])})")
    comprobar(int(r.POBLACION_EST.sum()) == 5044197, f"población nacional {int(r.POBLACION_EST.sum())} distinta de 5 044 197")
    esp = r.TIPO_DISTRITO_TSE.isin({"HOGARES DE LARGA ESTANCIA", "CENTROS DE ATENCIÓN INSTITUCIONAL", "CENTROS DE SALUD MENTAL"})
    solo_especiales = r[esp].GRUPO_INEC.isin(r[~esp].GRUPO_INEC)
    comprobar((r[esp][solo_especiales].VIVIENDAS_TOTAL_EST.fillna(0) == 0).all(), "un distrito especial recibió viviendas")
    comprobar(r.POBLACION_EST.isna().sum() == 1, "solo la Isla del Coco debería quedar sin datos")

    a = pd.read_csv(SALIDA / "censo_estimado_distrito.csv", dtype={"DIST_POL_COD": str})
    comprobar(len(a) == 492 and a.DIST_POL_COD.is_unique, "censo_estimado_distrito no tiene los 492 distritos")
    comprobar(int(a.POBLACION_EST.sum()) == 5044197, "la tabla por distrito no suma 5 044 197")
    nuevos = a[a.DIST_POL_COD.isin(["30206", "30404", "40207", "61103"])]
    comprobar((nuevos.POBLACION_EST > 0).all(), "algún distrito posterior al censo quedó sin población")

    if errores:
        for e in errores:
            print("  -", e)
        raise SystemExit(f"50_estimaciones_territoriales: {len(errores)} errores")
    print(f"50_estimaciones_territoriales: OK ({len(r)} distritos electorales; cada grupo suma la cifra del INEC)")


if __name__ == "__main__":
    main()
