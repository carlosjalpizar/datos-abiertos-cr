"""Capa 10_tse: distritos electorales, centros de votación y electores.

Fuentes (en fuente/, intactas; huellas en capa.yaml):
- distelec.txt: lista oficial de distritos electorales del TSE (padrón).
- electores_por_codelec.csv: total de electores por CODELEC, contado del padrón
  completo con contar_padron.py (el padrón no se publica).
- TSE_Distritos_Electorales.geojson.gz: punto de cada distrito electoral (SNIT),
  con su distrito administrativo (ID_DTA) y su código ID_DTE.
- TSE_Centros_Votacion.geojson.gz: centros de votación (SNIT).

Relación entre códigos (verificada en validar.py):
    CODELEC = ID_DTE[0:3] + ID_DTE[5:8]   y   DIST_POL_COD = ID_DTA = ID_DTE[0:5]

Uso: python capas/10_tse/procesar.py
"""
from __future__ import annotations

import gzip
import io
import json
import re
from pathlib import Path

import geopandas as gpd
import pandas as pd

CAPA = Path(__file__).resolve().parent
FUENTE = CAPA / "fuente"
SALIDA = CAPA / "salida"
GEO = CAPA.parent / "00_geografia" / "salida" / "distritos.csv"

# Tipo de distrito electoral, deducido del nombre en distelec
REGLAS_TIPO = [
    (re.compile(r"^(CAI|UAI|CAE)\.|^CENTRO NAC\. DE ATENCION|^CENTRO DE FORMACION JUVENIL"), "CENTRO PENAL"),
    (re.compile(r"^HLE\."), "HOGAR DE LARGA ESTANCIA"),
    (re.compile(r"^C\.S\.M"), "SALUD MENTAL"),
]


def leer_distelec() -> pd.DataFrame:
    filas = []
    for linea in (FUENTE / "distelec.txt").read_text(encoding="latin-1").splitlines():
        if linea.strip():
            filas.append([x.strip() for x in linea.split(",", 3)])  # el nombre puede tener comas
    return pd.DataFrame(filas, columns=["CODELEC", "PROVINCIA_ELECTORAL", "CANTON_ELECTORAL", "NOMBRE_DISTELEC"])


def leer_geojson(nombre: str) -> gpd.GeoDataFrame:
    with gzip.open(FUENTE / nombre, "rb") as fh:
        return gpd.read_file(io.BytesIO(fh.read()))


def tipo(codelec: str, nombre: str) -> str:
    if codelec.startswith("8"):
        return "CONSULADO"
    for patron, t in REGLAS_TIPO:
        if patron.search(nombre):
            return t
    return "TERRITORIAL"


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    dis = leer_distelec()
    ele = pd.read_csv(FUENTE / "electores_por_codelec.csv", dtype={"CODELEC": str})
    geo = pd.read_csv(GEO, dtype=str)[["DIST_POL_COD", "PROV_COD", "CANTON_COD",
                                        "PROVINCIA_NOMBRE", "CANTON_NOMBRE", "DISTRITO_NOMBRE"]]

    pts = leer_geojson("TSE_Distritos_Electorales.geojson.gz")
    pts["ID_DTE"] = pts.ID_DTE.astype(str).str.zfill(8)
    pts["CODELEC"] = pts.ID_DTE.str[:3] + pts.ID_DTE.str[5:]
    pts["DIST_POL_COD"] = pts.ID_DTA.astype(str).str.zfill(5)
    pts = pts.rename(columns={"AÑO": "AÑO_CREACION", "CV": "CENTRO_VOTACION_CABECERA"})
    pts["LAT"] = pts.geometry.y.round(6)
    pts["LON"] = pts.geometry.x.round(6)
    pts = pts[["CODELEC", "ID_DTE", "DIST_POL_COD", "AÑO_CREACION", "CENTRO_VOTACION_CABECERA",
               "JRV_TOTAL", "LAT", "LON"]]

    # --- Distritos electorales: los de distelec más los que aparecen en el padrón sin estar en distelec
    d = dis.merge(ele, on="CODELEC", how="outer")
    d["ESTADO"] = "EN DISTELEC"
    d.loc[d.NOMBRE_DISTELEC.isna(), "ESTADO"] = "PENDIENTE"
    d["NOMBRE_DISTELEC"] = d.NOMBRE_DISTELEC.fillna("PENDIENTE")
    d["ELECTORES"] = d.ELECTORES.fillna(0).astype(int)
    d["TIPO_DISTRITO"] = [tipo(c, n) for c, n in zip(d.CODELEC, d.NOMBRE_DISTELEC)]
    d.loc[d.ESTADO == "PENDIENTE", "TIPO_DISTRITO"] = "SIN DATO"
    d["CODELEC_NOMBRE"] = d.CODELEC + " - " + d.NOMBRE_DISTELEC
    d = d.merge(pts, on="CODELEC", how="left").merge(geo, on="DIST_POL_COD", how="left")
    d = d.sort_values("CODELEC").reset_index(drop=True)
    columnas = ["CODELEC", "CODELEC_NOMBRE", "NOMBRE_DISTELEC", "ESTADO", "TIPO_DISTRITO",
                "PROVINCIA_ELECTORAL", "CANTON_ELECTORAL", "ID_DTE", "DIST_POL_COD", "PROV_COD", "CANTON_COD",
                "PROVINCIA_NOMBRE", "CANTON_NOMBRE", "DISTRITO_NOMBRE", "AÑO_CREACION",
                "CENTRO_VOTACION_CABECERA", "JRV_TOTAL", "ELECTORES", "LAT", "LON"]
    d[columnas].to_csv(SALIDA / "distritos_electorales.csv", index=False, encoding="utf-8")

    # --- Electores por distrito administrativo (solo distritos electorales nacionales con distrito)
    nac = d[d.DIST_POL_COD.notna()]
    e = (nac.groupby("DIST_POL_COD", as_index=False)
         .agg(N_DISTRITOS_ELECTORALES=("CODELEC", "count"), ELECTORES=("ELECTORES", "sum")))
    e = geo[["DIST_POL_COD", "DISTRITO_NOMBRE"]].merge(e, on="DIST_POL_COD", how="left")
    e.to_csv(SALIDA / "electores_por_distrito.csv", index=False, encoding="utf-8")

    # --- Centros de votación
    cv = leer_geojson("TSE_Centros_Votacion.geojson.gz")
    cv["ID_DTE"] = cv.ID_DTE.astype(str).str.zfill(8)
    cv["CODELEC"] = cv.ID_DTE.str[:3] + cv.ID_DTE.str[5:]
    cv["DIST_POL_COD"] = cv.ID_DTA.astype(str).str.zfill(5)
    cv = cv.rename(columns={"NOM_CV": "CENTRO_VOTACION", "TIPO": "TIPO_CENTRO", "NOM_DTE": "NOMBRE_DTE"})
    cv["LAT"] = cv.geometry.y.round(6)
    cv["LON"] = cv.geometry.x.round(6)
    cv = cv.merge(d[["CODELEC", "CODELEC_NOMBRE"]], on="CODELEC", how="left")
    cv = cv.sort_values(["CODELEC", "CENTRO_VOTACION"]).reset_index(drop=True)
    cols_cv = ["CODELEC", "CODELEC_NOMBRE", "DIST_POL_COD", "CENTRO_VOTACION", "TIPO_CENTRO",
               "JRV_TOTAL", "JRV_INICIO", "JRV_FINAL", "DIRECCION", "LAT", "LON"]
    cv[cols_cv].to_csv(SALIDA / "centros_votacion.csv", index=False, encoding="utf-8")
    feats = [{"type": "Feature",
              "geometry": {"type": "Point", "coordinates": [round(r.LON, 6), round(r.LAT, 6)]},
              "properties": {"NOMBRE": r.CENTRO_VOTACION, "CODELEC_NOMBRE": r.CODELEC_NOMBRE,
                             "TIPO_CENTRO": r.TIPO_CENTRO}}
             for r in cv.itertuples()]
    (SALIDA / "centros_votacion_mapa.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    print(f"10_tse: {len(d)} distritos electorales ({(d.ESTADO == 'PENDIENTE').sum()} pendientes), "
          f"{len(cv)} centros de votación, {d.ELECTORES.sum():,} electores.")


if __name__ == "__main__":
    main()
