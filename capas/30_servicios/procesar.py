"""Capa 30_servicios: servicios de referencia (salud, educación y lugares de culto).

Fuentes (en fuente/, intactas; huellas en capa.yaml):
- CCSS_sedes_fisicas_salud.geojson.gz y CCSS_ebais_conformados.geojson.gz: servicio WFS
  de la CCSS en el SNIT (mapas.ccss.sa.cr/geoserver/CCSS/wfs).
- MEP_centros_publicos_1..3.geojson.gz y MEP_centros_privados.geojson.gz: servicio del
  SIG del MEP (sig.mep.go.cr), en páginas de 2000 registros.
- osm_lugares_culto.osm.pbf: lugares de culto de OpenStreetMap (amenity=place_of_worship),
  extraídos sin cambios del archivo de Geofabrik con fuente/extraer_osm.py.

A cada punto se le asigna su distrito (DIST_POL_COD) por ubicación, con la geometría
precisa de 00_geografia. Un punto que no cae en ningún distrito queda sin distrito
(UBICACION = FUERA), con el distrito más cercano y la distancia como referencia.

Uso: python capas/30_servicios/procesar.py
"""
from __future__ import annotations

import gzip
import io
import json
from pathlib import Path

import geopandas as gpd
import osmium
import pandas as pd
from shapely import wkb

CAPA = Path(__file__).resolve().parent
FUENTE = CAPA / "fuente"
SALIDA = CAPA / "salida"
GEO = CAPA.parent / "00_geografia" / "salida"
CRS_METROS = "EPSG:5367"   # CR05 / CRTM05
CAMPOS_DIST = ["DIST_POL_COD", "PROVINCIA_NOMBRE", "CANTON_NOMBRE", "DISTRITO_NOMBRE"]
MEP_PUBLICOS = ["MEP_centros_publicos_1.geojson.gz", "MEP_centros_publicos_2.geojson.gz",
                "MEP_centros_publicos_3.geojson.gz"]
MEP_PRIVADOS = ["MEP_centros_privados.geojson.gz"]


def leer_geojson(nombre: str) -> gpd.GeoDataFrame:
    # Se lee con json y no con GDAL: GDAL intenta seguir la paginación de ArcGIS
    # (exceededTransferLimit) de los archivos del MEP.
    with gzip.open(FUENTE / nombre, "rb") as fh:
        datos = json.load(fh)
    return gpd.GeoDataFrame.from_features(datos["features"], crs="EPSG:4326")


def distritos() -> gpd.GeoDataFrame:
    with gzip.open(GEO / "distritos.geojson.gz", "rb") as fh:
        g = gpd.read_file(io.BytesIO(fh.read()))
    tabla = pd.read_csv(GEO / "distritos.csv", dtype=str)
    g["DIST_POL_COD"] = g["DIST_POL_COD"].astype(str).str.zfill(5)
    return g[["DIST_POL_COD", "geometry"]].merge(tabla[CAMPOS_DIST], on="DIST_POL_COD")


_ELECTORALES = None


def electorales() -> gpd.GeoDataFrame:
    """Polígonos precisos de los 2130 distritos electorales (geometría de la fuente de 00_geografia)."""
    global _ELECTORALES
    if _ELECTORALES is None:
        with gzip.open(GEO.parent / "fuente" / "TSE_Division_Territorial_Electoral.geojson.gz", "rb") as fh:
            g = gpd.read_file(io.BytesIO(fh.read()))[["ID_DTE", "geometry"]]
        g["ID_DTE"] = g.ID_DTE.astype(str).str.zfill(8)
        g["CODELEC"] = g.ID_DTE.str[:3] + g.ID_DTE.str[5:8]
        nombres = pd.read_csv(GEO / "distritos_electorales.csv", dtype=str)[["CODELEC", "CODELEC_NOMBRE"]]
        _ELECTORALES = g[["CODELEC", "geometry"]].merge(nombres, on="CODELEC")
    return _ELECTORALES


def ubicar(pts: gpd.GeoDataFrame, dist: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Agrega DIST_POL_COD y nombres del distrito donde cae cada punto.

    UBICACION = DENTRO si cae en un distrito; FUERA si no cae en ninguno. A los de afuera
    no se les asigna distrito (pueden estar del otro lado de la frontera); se anota el
    distrito más cercano y la distancia, solo como referencia.
    """
    pts = pts.reset_index(drop=True).copy()
    pts["_i"] = range(len(pts))
    dentro = gpd.sjoin(pts[["_i", "geometry"]], dist, how="left", predicate="within")
    dentro = dentro.drop_duplicates("_i").set_index("_i")
    for c in CAMPOS_DIST:
        pts[c] = dentro[c].reindex(pts["_i"]).values
    pts["UBICACION"] = pts["DIST_POL_COD"].notna().map({True: "DENTRO", False: ""})
    pts["DISTANCIA_M"] = 0.0
    pts["DISTRITO_CERCANO"] = pd.NA
    faltan = pts["DIST_POL_COD"].isna()
    if faltan.any():
        p = pts.loc[faltan, ["_i", "geometry"]].to_crs(CRS_METROS)
        cerca = gpd.sjoin_nearest(p, dist.to_crs(CRS_METROS), how="left", distance_col="DIST_M")
        cerca = cerca.drop_duplicates("_i").set_index("_i")
        for i, r in cerca.iterrows():
            fila = pts.index[pts["_i"] == i][0]
            pts.at[fila, "DISTANCIA_M"] = round(float(r["DIST_M"]), 1)
            pts.at[fila, "DISTRITO_CERCANO"] = r["DISTRITO_NOMBRE"]
        pts.loc[faltan, "UBICACION"] = "FUERA"
    # Distrito electoral (solo para los puntos que caen en un distrito)
    el = gpd.sjoin(pts.loc[pts.UBICACION == "DENTRO", ["_i", "geometry"]], electorales(), how="left",
                   predicate="intersects").drop_duplicates("_i").set_index("_i")
    pts["CODELEC"] = el["CODELEC"].reindex(pts["_i"]).values
    pts["CODELEC_NOMBRE"] = el["CODELEC_NOMBRE"].reindex(pts["_i"]).values
    pts["LAT"] = pts.geometry.y.round(6)
    pts["LON"] = pts.geometry.x.round(6)
    return pts.drop(columns="_i")


def limpiar(serie: pd.Series) -> pd.Series:
    return serie.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()


def mapa(df: pd.DataFrame, nombre: str, campos: dict[str, str]) -> None:
    feats = [{"type": "Feature",
              "geometry": {"type": "Point", "coordinates": [r["LON"], r["LAT"]]},
              "properties": {k: (None if pd.isna(r[v]) else r[v]) for k, v in campos.items()}}
             for _, r in df.iterrows()]
    (SALIDA / nombre).write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False,
                   separators=(",", ":")), encoding="utf-8")


# ---------------------------------------------------------------- CCSS
def ccss(dist):
    s = leer_geojson("CCSS_sedes_fisicas_salud.geojson.gz")
    s = ubicar(s, dist)
    s = s.rename(columns={"ID_Sistema": "ID_SEDE_CCSS", "Nombre": "NOMBRE", "Categoria": "CATEGORIA",
                          "Clasificacion": "CLASIFICACION", "Enlace": "DEPENDENCIA",
                          "REGION_S": "REGION_CCSS", "AREA_SA": "AREA_SALUD", "Cod_Sede": "COD_SEDE",
                          "Direccion": "DIRECCION", "Telefono": "TELEFONO", "Estado": "ESTADO",
                          "Provincia": "PROVINCIA_CCSS", "Canton": "CANTON_CCSS",
                          "Distrito": "DISTRITO_CCSS", "Version": "VERSION_CCSS"})
    for c in ["NOMBRE", "DIRECCION", "TELEFONO", "AREA_SALUD"]:
        s[c] = limpiar(s[c])
    s["TELEFONO"] = s["TELEFONO"].str.replace("Tel: ", "", regex=False)
    cols = ["ID_SEDE_CCSS", "COD_SEDE", "NOMBRE", "CATEGORIA", "CLASIFICACION", "DEPENDENCIA",
            "REGION_CCSS", "AREA_SALUD", "DIRECCION", "TELEFONO", "ESTADO",
            "PROVINCIA_CCSS", "CANTON_CCSS", "DISTRITO_CCSS", *CAMPOS_DIST, "CODELEC", "CODELEC_NOMBRE",
            "UBICACION", "DISTRITO_CERCANO", "DISTANCIA_M", "LAT", "LON", "VERSION_CCSS"]
    s = s.sort_values("ID_SEDE_CCSS")[cols]
    s.to_csv(SALIDA / "sedes_salud_ccss.csv", index=False, encoding="utf-8")
    e = leer_geojson("CCSS_ebais_conformados.geojson.gz")
    e = ubicar(e, dist)
    e = e.rename(columns={"Cod_EBAIS": "COD_EBAIS", "EBAIS_Conf": "EBAIS", "Cod_Sede": "COD_SEDE",
                          "Nombre_Sed": "SEDE", "Tipo_Sede": "TIPO_SEDE", "Area_Sa": "AREA_SALUD",
                          "DRIPSS": "RED_CCSS", "Cod_RIPSS": "COD_RED", "Version": "VERSION_CCSS"})
    for c in ["EBAIS", "SEDE", "AREA_SALUD"]:
        e[c] = limpiar(e[c])
    cols = ["COD_EBAIS", "EBAIS", "COD_SEDE", "SEDE", "TIPO_SEDE", "AREA_SALUD", "COD_RED",
            "RED_CCSS", *CAMPOS_DIST, "CODELEC", "CODELEC_NOMBRE", "UBICACION", "DISTRITO_CERCANO", "DISTANCIA_M", "LAT", "LON", "VERSION_CCSS"]
    e = e.sort_values("COD_EBAIS")[cols]
    e.to_csv(SALIDA / "ebais_ccss.csv", index=False, encoding="utf-8")

    # Puntos de las sedes para el mapa, con sus datos y los EBAIS que funcionan en cada sede.
    eb = e.groupby("COD_SEDE").agg(N_EBAIS=("COD_EBAIS", "count"),
                                   EBAIS_SEDE=("EBAIS", lambda x: "; ".join(sorted(x.dropna()))))
    s2 = s.merge(eb, on="COD_SEDE", how="left")
    s2["N_EBAIS"] = s2.N_EBAIS.fillna(0).astype(int)
    mapa(s2, "sedes_salud_ccss_mapa.geojson",
         {"NOMBRE": "NOMBRE", "TIPO_CENTRO": "CATEGORIA", "PROVINCIA_NOMBRE": "PROVINCIA_NOMBRE", "CANTON_NOMBRE": "CANTON_NOMBRE", "DISTRITO_NOMBRE": "DISTRITO_NOMBRE", "CODELEC_NOMBRE": "CODELEC_NOMBRE",
          "CLASIFICACION": "CLASIFICACION", "DEPENDENCIA": "DEPENDENCIA", "REGION_CCSS": "REGION_CCSS",
          "AREA_SALUD": "AREA_SALUD", "DIRECCION": "DIRECCION", "TELEFONO": "TELEFONO", "ESTADO": "ESTADO",
          "N_EBAIS": "N_EBAIS", "EBAIS_SEDE": "EBAIS_SEDE", "ID_SEDE_CCSS": "ID_SEDE_CCSS"})
    return s, e


# ---------------------------------------------------------------- MEP
def mep(dist):
    partes = []
    for archivos in (MEP_PUBLICOS, MEP_PRIVADOS):
        for a in archivos:
            g = leer_geojson(a)
            g = g.rename(columns={"LATITUD_N": "LATITUD", "LONGITUD_N": "LONGITUD"})
            g["ARCHIVO_FUENTE"] = a.replace(".gz", "")
            partes.append(g)
    m = gpd.GeoDataFrame(pd.concat(partes, ignore_index=True), crs=partes[0].crs)
    m = ubicar(m, dist)
    m = m.rename(columns={"CENTRO_EDU": "NOMBRE", "TIPO_INSTI": "DEPENDENCIA",
                          "REGIONAL": "DIRECCION_REGIONAL", "PROVINCIA": "PROVINCIA_MEP",
                          "CANTON": "CANTON_MEP", "DISTRITO": "DISTRITO_MEP"})
    for c in ["NOMBRE", "POBLADO", "CODSABER", "CODPRES"]:
        m[c] = limpiar(m[c])
    cols = ["CODSABER", "CODPRES", "NOMBRE", "DEPENDENCIA", "DIRECCION_REGIONAL", "CIRCUITO",
            "PROVINCIA_MEP", "CANTON_MEP", "DISTRITO_MEP", "POBLADO", *CAMPOS_DIST, "CODELEC", "CODELEC_NOMBRE",
            "UBICACION", "DISTRITO_CERCANO", "DISTANCIA_M", "LAT", "LON", "ARCHIVO_FUENTE"]
    m = m.sort_values(["DEPENDENCIA", "CODSABER", "NOMBRE"])[cols]
    m.to_csv(SALIDA / "centros_educativos_mep.csv", index=False, encoding="utf-8")
    mapa(m, "centros_educativos_mep_mapa.geojson",
         {"NOMBRE": "NOMBRE", "TIPO_CENTRO": "DEPENDENCIA", "PROVINCIA_NOMBRE": "PROVINCIA_NOMBRE", "CANTON_NOMBRE": "CANTON_NOMBRE", "DISTRITO_NOMBRE": "DISTRITO_NOMBRE", "CODELEC_NOMBRE": "CODELEC_NOMBRE",
          "CODSABER": "CODSABER", "CODPRES": "CODPRES", "DIRECCION_REGIONAL": "DIRECCION_REGIONAL",
          "CIRCUITO": "CIRCUITO", "POBLADO": "POBLADO"})
    return m


# ---------------------------------------------------------------- OSM
def osm(dist):
    fabrica = osmium.geom.WKBFactory()
    filas = []
    for o in osmium.FileProcessor(str(FUENTE / "osm_lugares_culto.osm.pbf")).with_locations().with_areas():
        if o.tags.get("amenity") != "place_of_worship":
            continue
        if isinstance(o, osmium.osm.Area):
            ident = ("way/" if o.from_way() else "relation/") + str(o.orig_id())
            punto = wkb.loads(fabrica.create_multipolygon(o), hex=True).representative_point()
        elif o.type_str() == "n":
            ident = f"node/{o.id}"
            punto = wkb.loads(fabrica.create_point(o), hex=True)
        else:
            continue  # las vías se toman como áreas
        t = o.tags
        filas.append({"OSM_ID": ident, "NOMBRE": t.get("name"), "RELIGION": t.get("religion"),
                      "DENOMINACION": t.get("denomination"), "geometry": punto})
    g = gpd.GeoDataFrame(filas, crs="EPSG:4326")
    g = ubicar(g, dist)
    g["CATOLICO"] = g["DENOMINACION"].isin(["catholic", "roman_catholic"]).map({True: "S", False: "N"})
    g["NOMBRE"] = limpiar(g["NOMBRE"])
    cols = ["OSM_ID", "NOMBRE", "RELIGION", "DENOMINACION", "CATOLICO", *CAMPOS_DIST, "CODELEC", "CODELEC_NOMBRE",
            "UBICACION", "DISTRITO_CERCANO", "DISTANCIA_M", "LAT", "LON"]
    orden = g["OSM_ID"].str.split("/", expand=True)
    g = g.assign(_t=orden[0], _n=orden[1].astype("int64")).sort_values(["_t", "_n"])[cols]
    g.to_csv(SALIDA / "lugares_culto_osm.csv", index=False, encoding="utf-8")
    g2 = g.assign(TIPO=g["CATOLICO"].map({"S": "Católico", "N": "Otro"}),
                  NOMBRE2=g["NOMBRE"].fillna("(sin nombre en OSM)"))
    g2["ENLACE_OSM"] = "https://www.openstreetmap.org/" + g2["OSM_ID"]
    mapa(g2, "lugares_culto_osm_mapa.geojson",
         {"NOMBRE": "NOMBRE2", "TIPO_CENTRO": "TIPO", "PROVINCIA_NOMBRE": "PROVINCIA_NOMBRE", "CANTON_NOMBRE": "CANTON_NOMBRE", "DISTRITO_NOMBRE": "DISTRITO_NOMBRE", "CODELEC_NOMBRE": "CODELEC_NOMBRE",
          "RELIGION": "RELIGION", "DENOMINACION": "DENOMINACION", "OSM_ID": "OSM_ID", "ENLACE_OSM": "ENLACE_OSM"})
    return g


# ---------------------------------------------------------------- resumen
def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    dist = distritos()
    s, e = ccss(dist)
    m = mep(dist)
    c = osm(dist)

    base = pd.read_csv(GEO / "distritos.csv", dtype=str)[["DIST_POL_COD", "DISTRITO_NOMBRE"]]

    def contar(df, nombre, filtro=None, llave="DIST_POL_COD"):
        d = df if filtro is None else df[filtro]
        return d.groupby(llave).size().rename(nombre)

    def partes_por(llave):
        return [
            contar(s, "SEDES_CCSS", llave=llave),
            contar(s, "HOSPITALES_CCSS", s.CATEGORIA == "Hospitales", llave),
            contar(s, "SEDES_AREA_SALUD", s.CATEGORIA == "Área de Salud", llave),
            contar(s, "SEDES_EBAIS", s.CATEGORIA == "EBAIS", llave),
            contar(e, "EBAIS", llave=llave),
            contar(m, "CENTROS_EDUCATIVOS_PUBLICOS", m.DEPENDENCIA == "PÚBLICO", llave),
            contar(m, "CENTROS_EDUCATIVOS_PRIVADOS", m.DEPENDENCIA == "PRIVADO", llave),
            contar(c, "LUGARES_CULTO", llave=llave),
            contar(c, "TEMPLOS_CATOLICOS", c.CATOLICO == "S", llave),
        ]

    be = pd.read_csv(GEO / "distritos_electorales.csv", dtype=str)[["CODELEC", "CODELEC_NOMBRE", "DIST_POL_COD"]]
    re_ = be.set_index("CODELEC").join(pd.concat(partes_por("CODELEC"), axis=1)).fillna(0)
    for col in re_.columns[2:]:
        re_[col] = re_[col].astype(int)
    re_.reset_index().to_csv(SALIDA / "servicios_por_distrito_electoral.csv", index=False, encoding="utf-8")

    partes = [
        contar(s, "SEDES_CCSS"),
        contar(s, "HOSPITALES_CCSS", s.CATEGORIA == "Hospitales"),
        contar(s, "SEDES_AREA_SALUD", s.CATEGORIA == "Área de Salud"),
        contar(s, "SEDES_EBAIS", s.CATEGORIA == "EBAIS"),
        contar(e, "EBAIS"),
        contar(m, "CENTROS_EDUCATIVOS_PUBLICOS", m.DEPENDENCIA == "PÚBLICO"),
        contar(m, "CENTROS_EDUCATIVOS_PRIVADOS", m.DEPENDENCIA == "PRIVADO"),
        contar(c, "LUGARES_CULTO"),
        contar(c, "TEMPLOS_CATOLICOS", c.CATOLICO == "S"),
    ]
    r = base.set_index("DIST_POL_COD").join(pd.concat(partes, axis=1)).fillna(0)
    for col in r.columns[1:]:
        r[col] = r[col].astype(int)
    r.reset_index().to_csv(SALIDA / "servicios_por_distrito.csv", index=False, encoding="utf-8")

    def ub(df):
        return dict(df.UBICACION.value_counts())
    print(f"30_servicios: {len(s)} sedes CCSS {ub(s)}, {len(e)} EBAIS {ub(e)}, "
          f"{len(m)} centros educativos {ub(m)}, {len(c)} lugares de culto {ub(c)}.")


if __name__ == "__main__":
    main()
