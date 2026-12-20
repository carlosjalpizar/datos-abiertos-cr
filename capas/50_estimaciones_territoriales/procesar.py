"""Capa 50_estimaciones_territoriales: el censo 2022 del INEC llevado a distrito electoral.

ESTIMACIÓN PROPIA. El INEC publica su Estimación de Población y Vivienda 2022 por distrito
administrativo (487 distritos de la división de 2020). Esta capa reparte cada cifra entre
los distritos electorales que forman ese distrito, según el peso de sus electores en el
padrón (capa 15_tse_perfil, setiembre 2026).

Reglas:
- Grupo de reparto = distrito del INEC. Los 4 distritos creados después del censo
  (30206, 30404, 40207, 61103) están contados por el INEC dentro de su distrito de origen;
  su grupo es el del distrito de origen, así que reciben su parte por electores.
- Población (total, hombres y mujeres): peso = electores de cada distrito electoral, incluidos
  los distritos especiales (centros penales, hogares de larga estancia, salud mental), porque
  el censo cuenta a sus residentes.
- Viviendas: peso = electores solo de los distritos ordinarios y zonas indígenas; los
  distritos especiales son viviendas colectivas y no reciben viviendas individuales.
- Los repartos se redondean a enteros por el método del resto mayor, de modo que la suma de
  cada grupo es exactamente la cifra del INEC.
- La Isla del Coco no tiene datos del INEC: queda vacía.
Supuesto principal: dentro de un distrito del INEC, la población total (incluidos los
menores de edad, que no votan) se reparte en la misma proporción que los electores.

Uso: python capas/50_estimaciones_territoriales/procesar.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CAPA = Path(__file__).resolve().parent
SALIDA = CAPA / "salida"
CAPAS = CAPA.parent
NUEVOS = {"30206": "30201", "30404": "30401", "40207": "40202", "61103": "61102"}
ESPECIALES = {"HOGARES DE LARGA ESTANCIA", "CENTROS DE ATENCIÓN INSTITUCIONAL", "CENTROS DE SALUD MENTAL"}
POBLACION = ["POBLACION", "HOMBRES", "MUJERES"]
VIVIENDAS = ["VIVIENDAS_TOTAL", "VIVIENDAS_OCUPADAS", "VIVIENDAS_DESOCUPADAS"]


def repartir(total: float, pesos: np.ndarray) -> np.ndarray:
    """Reparte un entero según pesos, con el método del resto mayor."""
    if pd.isna(total):
        return np.full(len(pesos), np.nan)
    total = int(round(total))
    if pesos.sum() <= 0:
        out = np.zeros(len(pesos))
        if len(pesos):
            out[0] = total
        return out
    ideal = total * pesos / pesos.sum()
    base = np.floor(ideal)
    faltan = int(total - base.sum())
    orden = np.argsort(-(ideal - base), kind="stable")
    base[orden[:faltan]] += 1
    return base


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    geo = pd.read_csv(CAPAS / "00_geografia" / "salida" / "distritos_electorales.csv",
                      dtype={"CODELEC": str, "ID_DTE": str, "DIST_POL_COD": str})
    perfil = pd.read_csv(CAPAS / "15_tse_perfil" / "salida" / "perfil_distrito_electoral.csv",
                         dtype={"CODELEC": str, "DIST_POL_COD": str})
    censo = pd.read_csv(CAPAS / "20_censo" / "salida" / "distritos_censo.csv", dtype={"DIST_POL_COD": str})

    e = geo.merge(perfil[["CODELEC", "ELECTORES", "TIPO_DISTRITO_TSE"]], on="CODELEC", how="left")
    e["GRUPO_INEC"] = e.DIST_POL_COD.map(lambda c: NUEVOS.get(c, c))
    e["ESPECIAL"] = e.TIPO_DISTRITO_TSE.isin(ESPECIALES)
    e["PESO_POBLACION"] = e.ELECTORES.fillna(0)
    e["PESO_VIVIENDAS"] = np.where(e.ESPECIAL, 0, e.PESO_POBLACION)

    c = censo.set_index("DIST_POL_COD")
    filas = []
    for grupo, g in e.groupby("GRUPO_INEC", sort=True):
        g = g.copy()
        for col in POBLACION:
            g[f"{col}_EST"] = repartir(c.at[grupo, col], g.PESO_POBLACION.to_numpy(float))
        pv = g.PESO_VIVIENDAS.to_numpy(float)
        if pv.sum() == 0:              # grupo formado solo por distritos especiales
            pv = g.PESO_POBLACION.to_numpy(float)
        for col in VIVIENDAS:
            g[f"{col}_EST"] = repartir(c.at[grupo, col], pv)
        g["PCT_DEL_DISTRITO_INEC"] = np.where(g.PESO_POBLACION.sum() > 0,
                                              (100 * g.PESO_POBLACION / g.PESO_POBLACION.sum()).round(3), np.nan)
        filas.append(g)
    r = pd.concat(filas).sort_values("CODELEC")
    r["DENSIDAD_EST_HAB_KM2"] = np.where((r.AREA_GEOMETRICA_KM2 > 0) & ~r.ESPECIAL,
                                         (r.POBLACION_EST / r.AREA_GEOMETRICA_KM2).round(1), np.nan)
    r["METODO"] = np.where(r.POBLACION_EST.isna(), "SIN DATOS DEL INEC",
                           np.where(r.ESPECIAL, "POBLACION POR ELECTORES; SIN VIVIENDAS INDIVIDUALES",
                                    "POBLACION Y VIVIENDAS POR ELECTORES"))
    est = [f"{x}_EST" for x in POBLACION + VIVIENDAS]
    cols = ["CODELEC", "CODELEC_NOMBRE", "DIST_POL_COD", "DISTRITO_NOMBRE", "CANTON_NOMBRE", "PROVINCIA_NOMBRE",
            "GRUPO_INEC", "TIPO_DISTRITO_TSE", "ELECTORES", "PCT_DEL_DISTRITO_INEC"] + est + \
           ["AREA_GEOMETRICA_KM2", "DENSIDAD_EST_HAB_KM2", "METODO"]
    r["ELECTORES"] = r.ELECTORES.astype("Int64")
    for x in est:
        r[x] = r[x].astype("Int64")
    r[cols].to_csv(SALIDA / "censo_estimado_distrito_electoral.csv", index=False, encoding="utf-8")

    # Distrito administrativo: los 492, con los 4 nuevos separados de su distrito de origen
    a = r.groupby("DIST_POL_COD")[est].sum(min_count=1).reset_index()
    base = pd.read_csv(CAPAS / "00_geografia" / "salida" / "distritos.csv", dtype=str)[
        ["DIST_POL_COD", "DISTRITO_NOMBRE", "CANTON_NOMBRE", "PROVINCIA_NOMBRE", "AREA_GEOMETRICA_KM2"]]
    a = base.merge(a, on="DIST_POL_COD", how="left")
    a["ORIGEN"] = np.where(a.DIST_POL_COD.isin(NUEVOS.keys()) | a.DIST_POL_COD.isin(NUEVOS.values()),
                           "ESTIMACION PROPIA (REPARTO POR ELECTORES)", "INEC")
    a.loc[a.POBLACION_EST.isna(), "ORIGEN"] = "SIN DATOS DEL INEC"
    for x in est:
        a[x] = a[x].astype("Int64")
    a.to_csv(SALIDA / "censo_estimado_distrito.csv", index=False, encoding="utf-8")
    print(f"50_estimaciones_territoriales: {len(r)} distritos electorales, población estimada "
          f"{int(r.POBLACION_EST.sum())}; {len(a)} distritos administrativos.")


if __name__ == "__main__":
    main()
