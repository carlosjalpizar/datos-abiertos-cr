"""Validación de la capa 20_censo.

1. La fuente es el archivo oficial del INEC (huella SHA-256 de capa.yaml).
2. Estructura: 1 país, 7 provincias, 82 cantones y 487 distritos (división de 2020).
3. Coherencia del INEC: hombres + mujeres = población; los distritos suman su cantón,
   y las provincias suman el país.
4. Equivalencias: los 487 distritos del INEC tienen un código actual único que existe en
   00_geografia; los únicos distritos actuales sin datos son los 5 conocidos.
5. Cifras publicadas por el INEC en su comunicado del 9/11/2023.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import yaml

CAPA = Path(__file__).resolve().parent
SALIDA = CAPA / "salida"
FICHA = yaml.safe_load((CAPA / "capa.yaml").read_text(encoding="utf-8"))
GEO = CAPA.parent / "00_geografia" / "salida" / "distritos.csv"
SIN_DATOS = {"30206", "30404", "40207", "61103", "60110"}
# Comunicado del INEC "INEC publica distribución a nivel de distrito de las Estimaciones
# de Población y Vivienda 2022" (9/11/2023)
CONTROL = {("San José", "Pavas"): 83573, ("Limón", "Limón"): 71514, ("Liberia", "Liberia"): 65922,
           ("Sarchí", "Toro Amarillo"): 348, ("Turrubares", "San Luis"): 397, ("El Guarco", "Patio de Agua"): 488}
CONTROL_AREA = {("Talamanca", "Telire"): 2208.3, ("Goicoechea", "San Francisco"): 0.58}

errores: list[str] = []


def comprobar(cond: bool, msg: str) -> None:
    if not cond:
        errores.append(msg)


def main() -> None:
    f = FICHA["fuente"]
    h = hashlib.sha256((CAPA / f["archivo"]).read_bytes()).hexdigest()
    comprobar(h == f["sha256"], f"La huella de la fuente ({h}) no coincide con capa.yaml")

    i = pd.read_csv(SALIDA / "inec_2022.csv")
    n = i.NIVEL.value_counts().to_dict()
    comprobar(n == {"PAIS": 1, "PROVINCIA": 7, "CANTON": 82, "DISTRITO": 487}, f"Niveles inesperados: {n}")
    comprobar(((i.HOMBRES + i.MUJERES) == i.POBLACION).all(), "Hombres + mujeres no da la población en alguna fila")

    dist = i[i.NIVEL == "DISTRITO"]
    cant = i[i.NIVEL == "CANTON"].set_index(["INEC_PROVINCIA", "INEC_CANTON"])
    suma = dist.groupby(["INEC_PROVINCIA", "INEC_CANTON"])[["POBLACION", "VIVIENDAS_OCUPADAS", "VIVIENDAS_DESOCUPADAS", "VIVIENDAS_TOTAL"]].sum()
    for col in ["POBLACION", "VIVIENDAS_OCUPADAS", "VIVIENDAS_DESOCUPADAS"]:
        comprobar((suma[col] == cant[col].reindex(suma.index)).all(), f"Los distritos no suman su cantón en {col}")
    comprobar(((suma.VIVIENDAS_TOTAL - cant.VIVIENDAS_TOTAL.reindex(suma.index)).abs() < 1).all(),
              "Los distritos no suman su cantón en VIVIENDAS_TOTAL")
    pais = i[i.NIVEL == "PAIS"].iloc[0]
    prov = i[i.NIVEL == "PROVINCIA"]
    comprobar(prov.POBLACION.sum() == pais.POBLACION == 5044197, "Las provincias no suman el país (5 044 197)")

    d = pd.read_csv(SALIDA / "distritos_censo.csv", dtype={"DIST_POL_COD": str})
    geo = pd.read_csv(GEO, dtype=str)
    comprobar(len(d) == 492 and set(d.DIST_POL_COD) == set(geo.DIST_POL_COD), "distritos_censo no tiene los 492 distritos")
    sin = set(d[d.POBLACION.isna()].DIST_POL_COD)
    comprobar(sin == SIN_DATOS, f"Distritos sin datos distintos de los conocidos: {sorted(sin)}")
    comprobar(d.POBLACION.sum() == 5044197, f"La población en los distritos actuales suma {d.POBLACION.sum():,.0f}")
    comprobar(d.INEC_DISTRITO.dropna().shape[0] == 487, "No todos los distritos del INEC tienen código actual")

    for (canton, distrito), valor in CONTROL.items():
        x = dist[(dist.INEC_CANTON == canton) & (dist.INEC_DISTRITO == distrito)]
        comprobar(len(x) == 1 and x.POBLACION.iloc[0] == valor, f"Control: {distrito} ({canton}) debería tener {valor}")
    for (canton, distrito), valor in CONTROL_AREA.items():
        x = dist[(dist.INEC_CANTON == canton) & (dist.INEC_DISTRITO == distrito)]
        comprobar(len(x) == 1 and abs(x.AREA_KM2.iloc[0] - valor) < 0.005, f"Control: área de {distrito} debería ser {valor}")

    if errores:
        raise SystemExit("\n".join(errores))
    print("20_censo: validación correcta (archivo oficial del INEC; 5 044 197 habitantes; 487 distritos con código actual)")


if __name__ == "__main__":
    main()
