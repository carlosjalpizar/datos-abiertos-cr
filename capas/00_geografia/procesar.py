"""Capa 00_geografia: provincias, cantones y distritos administrativos vigentes.

Fuente: capa Division_Territorial_Electoral del TSE en el SNIT (2130 polígonos de
distritos electorales, cada uno con su código de distrito administrativo ID_DTA).
La fuente se guarda intacta (comprimida, sin pérdida) en fuente/.

Salidas:
- distritos.csv, cantones.csv, provincias.csv: tablas con códigos, nombres y área.
- distritos.geojson.gz: los 492 distritos, uniendo los polígonos electorales de
  cada ID_DTA SIN simplificar ni redondear coordenadas (8 decimales, como la fuente).
- distritos_electorales.csv: los 2130 distritos electorales con polígono (CODELEC, ID_DTE,
  distrito administrativo, área y punto interior).
- distritos_electorales_mapa.geojson: sus polígonos simplificados para el mapa. La geometría
  precisa es la de la fuente (fuente/TSE_Division_Territorial_Electoral.geojson.gz).
- distritos_mapa.geojson, cantones_mapa.geojson, provincias_mapa.geojson:
  versiones simplificadas SOLO PARA VISUALIZACIÓN (tolerancia en TOLERANCIA_GRADOS),
  con topología compartida para que los límites vecinos coincidan.

Uso: python capas/00_geografia/procesar.py
"""
from __future__ import annotations

import gzip
import io
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import topojson as tp
from shapely.validation import make_valid

CAPA = Path(__file__).resolve().parent
FUENTE = CAPA / "fuente" / "TSE_Division_Territorial_Electoral.geojson.gz"
SALIDA = CAPA / "salida"

CRS_AREA = "EPSG:5367"        # CR05 / CRTM05, para medir áreas en metros
TOLERANCIA_GRADOS = 0.0002     # ~22 m; solo para las versiones *_mapa
DECIMALES_PRECISA = 8          # igual que la fuente
DECIMALES_MAPA = 5             # ~1 m; suficiente para dibujar


def leer_fuente() -> gpd.GeoDataFrame:
    with gzip.open(FUENTE, "rb") as fh:
        return gpd.read_file(io.BytesIO(fh.read()))


def escribir_geojson(gdf: gpd.GeoDataFrame, ruta: Path, decimales: int, comprimir: bool = False) -> None:
    texto = gdf.to_json(drop_id=True, to_wgs84=False)
    datos = json.loads(texto)

    def redondear(c):
        if isinstance(c[0], (int, float)):
            return [round(c[0], decimales), round(c[1], decimales)]
        return [redondear(x) for x in c]

    for f in datos["features"]:
        f["geometry"]["coordinates"] = redondear(f["geometry"]["coordinates"])
    salida = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if comprimir:
        with gzip.GzipFile(ruta, "wb", compresslevel=9, mtime=0) as fh:
            fh.write(salida)
    else:
        ruta.write_bytes(salida)


def etiqueta(cod: str, nombre: str) -> str:
    return f"{cod} - {nombre}"


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    e = leer_fuente()
    e["ID_DTA"] = e["ID_DTA"].astype(str).str.zfill(5)

    # --- Distritos: unir los polígonos electorales de cada distrito administrativo
    nombres = e.groupby("ID_DTA")[["PROV", "CANT", "DIST"]].first()
    n_elec = e.groupby("ID_DTA").size().rename("N_DISTRITOS_ELECTORALES")
    d = e[["ID_DTA", "geometry"]].dissolve("ID_DTA").join(nombres).join(n_elec).reset_index()
    d = d.rename(columns={"ID_DTA": "DIST_POL_COD", "PROV": "PROVINCIA", "CANT": "CANTON", "DIST": "DISTRITO"})
    d["geometry"] = d.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
    d["PROV_COD"] = d.DIST_POL_COD.str[:1]
    d["CANTON_COD"] = d.DIST_POL_COD.str[:3]
    d["PROVINCIA_NOMBRE"] = [etiqueta(c, n) for c, n in zip(d.PROV_COD, d.PROVINCIA)]
    d["CANTON_NOMBRE"] = [etiqueta(c, n) for c, n in zip(d.CANTON_COD, d.CANTON)]
    d["DISTRITO_NOMBRE"] = [etiqueta(c, n) for c, n in zip(d.DIST_POL_COD, d.DISTRITO)]
    d["AREA_GEOMETRICA_KM2"] = (d.to_crs(CRS_AREA).area / 1e6).round(4)
    punto = d.geometry.representative_point()
    d["LAT"] = punto.y.round(6)
    d["LON"] = punto.x.round(6)
    d = d.sort_values("DIST_POL_COD").reset_index(drop=True)

    columnas = ["DIST_POL_COD", "PROV_COD", "CANTON_COD", "PROVINCIA", "CANTON", "DISTRITO",
                "PROVINCIA_NOMBRE", "CANTON_NOMBRE", "DISTRITO_NOMBRE",
                "N_DISTRITOS_ELECTORALES", "AREA_GEOMETRICA_KM2", "LAT", "LON"]
    d[columnas].to_csv(SALIDA / "distritos.csv", index=False, encoding="utf-8")

    # --- Cantones y provincias (tablas)
    c = (d.groupby(["CANTON_COD", "PROV_COD", "CANTON", "CANTON_NOMBRE", "PROVINCIA_NOMBRE"], as_index=False)
         .agg(N_DISTRITOS=("DIST_POL_COD", "count"), AREA_GEOMETRICA_KM2=("AREA_GEOMETRICA_KM2", "sum")))
    c["AREA_GEOMETRICA_KM2"] = c.AREA_GEOMETRICA_KM2.round(4)
    c.to_csv(SALIDA / "cantones.csv", index=False, encoding="utf-8")
    p = (d.groupby(["PROV_COD", "PROVINCIA", "PROVINCIA_NOMBRE"], as_index=False)
         .agg(N_CANTONES=("CANTON_COD", "nunique"), N_DISTRITOS=("DIST_POL_COD", "count"),
              AREA_GEOMETRICA_KM2=("AREA_GEOMETRICA_KM2", "sum")))
    p["AREA_GEOMETRICA_KM2"] = p.AREA_GEOMETRICA_KM2.round(4)
    p.to_csv(SALIDA / "provincias.csv", index=False, encoding="utf-8")

    # --- Geometría precisa (sin simplificar)
    props = ["DIST_POL_COD", "PROVINCIA_NOMBRE", "CANTON_NOMBRE", "DISTRITO_NOMBRE"]
    escribir_geojson(d[props + ["geometry"]], SALIDA / "distritos.geojson.gz", DECIMALES_PRECISA, comprimir=True)

    # --- Versiones para el mapa (simplificación con topología compartida)
    m = tp.Topology(d[props + ["geometry"]], prequantize=False,
                    toposimplify=TOLERANCIA_GRADOS).to_gdf()
    m = m.set_crs(4326, allow_override=True)
    m["geometry"] = m.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
    m = m.sort_values("DIST_POL_COD").reset_index(drop=True)
    escribir_geojson(m[props + ["geometry"]], SALIDA / "distritos_mapa.geojson", DECIMALES_MAPA)
    m["CANTON_COD"] = m.DIST_POL_COD.str[:3]
    m["PROV_COD"] = m.DIST_POL_COD.str[:1]
    mc = m.dissolve("CANTON_COD", aggfunc="first").reset_index()[["CANTON_COD", "CANTON_NOMBRE", "PROVINCIA_NOMBRE", "geometry"]]
    escribir_geojson(mc, SALIDA / "cantones_mapa.geojson", DECIMALES_MAPA)
    mp = m.dissolve("PROV_COD", aggfunc="first").reset_index()[["PROV_COD", "PROVINCIA_NOMBRE", "geometry"]]
    escribir_geojson(mp, SALIDA / "provincias_mapa.geojson", DECIMALES_MAPA)

    # --- Distritos electorales (2130 polígonos de la fuente)
    e["ID_DTE"] = e["ID_DTE"].astype(str).str.zfill(8)
    e["CODELEC"] = e.ID_DTE.str[:3] + e.ID_DTE.str[5:8]
    e["geometry"] = e.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
    de = e.merge(d[["DIST_POL_COD", "PROVINCIA_NOMBRE", "CANTON_NOMBRE", "DISTRITO_NOMBRE"]],
                 left_on="ID_DTA", right_on="DIST_POL_COD", how="left")
    de["NOMBRE_DTE"] = de["NOM_DTE"].astype(str).str.strip()
    de["CODELEC_NOMBRE"] = [etiqueta(c, n) for c, n in zip(de.CODELEC, de.NOMBRE_DTE)]
    de["AREA_GEOMETRICA_KM2"] = (de.to_crs(CRS_AREA).area / 1e6).round(4)
    pe = de.geometry.representative_point()
    de["LAT"] = pe.y.round(6)
    de["LON"] = pe.x.round(6)
    de = de.sort_values("CODELEC").reset_index(drop=True)
    cols_e = ["CODELEC", "ID_DTE", "NOMBRE_DTE", "CODELEC_NOMBRE", "DIST_POL_COD", "DISTRITO_NOMBRE",
              "CANTON_NOMBRE", "PROVINCIA_NOMBRE", "AREA_GEOMETRICA_KM2", "LAT", "LON"]
    de[cols_e].to_csv(SALIDA / "distritos_electorales.csv", index=False, encoding="utf-8")
    props_e = ["CODELEC", "CODELEC_NOMBRE", "DIST_POL_COD", "DISTRITO_NOMBRE", "CANTON_NOMBRE", "PROVINCIA_NOMBRE"]
    me = tp.Topology(de[props_e + ["geometry"]], prequantize=False,
                     toposimplify=TOLERANCIA_GRADOS).to_gdf()
    me = me.set_crs(4326, allow_override=True)
    me["geometry"] = me.geometry.apply(lambda g: g if g.is_valid else make_valid(g))
    me = me.sort_values("CODELEC").reset_index(drop=True)
    escribir_geojson(me[props_e + ["geometry"]], SALIDA / "distritos_electorales_mapa.geojson", DECIMALES_MAPA)

    print(f"00_geografia: {len(p)} provincias, {len(c)} cantones, {len(d)} distritos "
          f"(de {len(e)} distritos electorales).")


if __name__ == "__main__":
    main()
