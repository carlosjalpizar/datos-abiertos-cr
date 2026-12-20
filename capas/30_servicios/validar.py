"""Validación de la capa 30_servicios.

1. Las fuentes no cambiaron: huellas SHA-256 iguales a las de capa.yaml y cantidad de
   registros de cada archivo.
2. Las páginas del MEP no se traslapan ni dejan huecos: OBJECTID 1 a 4638 (públicos) y
   1 a 605 (privados), cada uno una sola vez.
3. El extracto de OSM conserva la fecha de réplica del original.
4. Cada EBAIS tiene su sede en la capa de sedes; códigos sin repetir.
5. Todas las sedes CCSS y los EBAIS caen dentro de un distrito; del MEP solo los 3
   centros conocidos y de OSM solo los 7 puntos conocidos quedan afuera.
6. El conteo por distrito y por distrito electoral suma lo mismo que las tablas de detalle;
   cada punto lleva el distrito electoral que corresponde a su distrito.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import osmium
import pandas as pd
import yaml

CAPA = Path(__file__).resolve().parent
SALIDA = CAPA / "salida"
FICHA = yaml.safe_load((CAPA / "capa.yaml").read_text(encoding="utf-8"))
OSM_FUERA = {"node/8391808868", "node/8691146510", "way/234821648", "way/675487644",
             "way/1265328825", "way/1411652223", "way/1411671971"}
MEP_FUERA = {"102860-00", "103325-00", "104740-00"}   # Isla de Cedros, Río Sereno, La Islita

errores: list[str] = []


def comprobar(cond: bool, msg: str) -> None:
    if not cond:
        errores.append(msg)


def leer_bytes(ruta: Path) -> bytes:
    return gzip.open(ruta, "rb").read() if ruta.suffix == ".gz" else ruta.read_bytes()


def leer(nombre: str) -> pd.DataFrame:
    return pd.read_csv(SALIDA / nombre, dtype={"DIST_POL_COD": str, "CODSABER": str, "CODPRES": str})


def main() -> None:
    # 1. Huellas y registros
    objectids: dict[str, list[int]] = {"MEP_centros_publicos": [], "MEP_centros_privados": []}
    for a in FICHA["fuente"]["archivos"]:
        ruta = CAPA / a["archivo"]
        datos = leer_bytes(ruta)
        comprobar(hashlib.sha256(datos).hexdigest() == a["sha256"], f"cambió {a['archivo']}")
        if ruta.name.endswith(".geojson.gz"):
            feats = json.loads(datos)["features"]
            comprobar(len(feats) == a["registros"],
                      f"{a['archivo']}: {len(feats)} registros, se esperaban {a['registros']}")
            for k in objectids:
                if ruta.name.startswith(k):
                    objectids[k] += [f["properties"]["OBJECTID"] for f in feats]

    # 2. Páginas del MEP
    for k, n in (("MEP_centros_publicos", 4638), ("MEP_centros_privados", 605)):
        comprobar(sorted(objectids[k]) == list(range(1, n + 1)),
                  f"{k}: los OBJECTID no son exactamente 1 a {n}")

    # 3. Extracto OSM
    osm = next(a for a in FICHA["fuente"]["archivos"] if a["archivo"].endswith(".osm.pbf"))
    lector = osmium.io.Reader(str(CAPA / osm["archivo"]), osmium.osm.osm_entity_bits.NOTHING)
    comprobar(lector.header().get("osmosis_replication_timestamp") == osm["fecha_replica"],
              "el extracto de OSM no tiene la fecha de réplica anotada")
    lector.close()

    s = leer("sedes_salud_ccss.csv")
    e = leer("ebais_ccss.csv")
    m = leer("centros_educativos_mep.csv")
    c = leer("lugares_culto_osm.csv")
    r = leer("servicios_por_distrito.csv")

    # 4. Códigos
    comprobar(s.ID_SEDE_CCSS.is_unique, "ID_SEDE_CCSS repetido")
    comprobar(e.COD_EBAIS.is_unique, "COD_EBAIS repetido")
    comprobar(e.COD_SEDE.isin(s.COD_SEDE).all(), "hay EBAIS cuya sede no está en sedes_salud_ccss")
    comprobar(c.OSM_ID.is_unique, "OSM_ID repetido")
    comprobar(set(m.DEPENDENCIA) == {"PÚBLICO", "PRIVADO"}, f"DEPENDENCIA inesperada: {set(m.DEPENDENCIA)}")
    comprobar((m.DEPENDENCIA == "PÚBLICO").sum() == 4638 and (m.DEPENDENCIA == "PRIVADO").sum() == 605,
              "conteo de centros públicos o privados distinto del MEP")

    # 5. Ubicación
    validos = set(pd.read_csv(CAPA.parent / "00_geografia" / "salida" / "distritos.csv",
                              dtype=str).DIST_POL_COD)
    for nombre, df in (("sedes CCSS", s), ("EBAIS", e)):
        comprobar((df.UBICACION == "DENTRO").all(), f"{nombre}: hay puntos fuera de los distritos")
    fuera_mep = set(m.loc[m.UBICACION == "FUERA", "CODSABER"])
    comprobar(fuera_mep == MEP_FUERA, f"centros MEP fuera de los distritos distintos de los conocidos: {sorted(fuera_mep ^ MEP_FUERA)}")
    fuera = set(c.loc[c.UBICACION == "FUERA", "OSM_ID"])
    comprobar(fuera == OSM_FUERA, f"lugares de culto fuera de los distritos distintos de los conocidos: {sorted(fuera ^ OSM_FUERA)}")
    for nombre, df in (("sedes CCSS", s), ("EBAIS", e), ("centros MEP", m), ("OSM", c)):
        dentro = df[df.UBICACION == "DENTRO"]
        comprobar(dentro.DIST_POL_COD.isin(validos).all(), f"{nombre}: DIST_POL_COD inexistente")
        comprobar(df[df.UBICACION == "FUERA"].DIST_POL_COD.isna().all(), f"{nombre}: punto FUERA con distrito")
        comprobar(df.LAT.between(5.0, 11.5).all() and df.LON.between(-87.5, -82.4).all(),
                  f"{nombre}: coordenadas fuera de Costa Rica")

    # 5b. Distrito electoral: todo punto DENTRO tiene CODELEC y su CODELEC es de su distrito
    de = pd.read_csv(CAPA.parent / "00_geografia" / "salida" / "distritos_electorales.csv", dtype=str).set_index("CODELEC").DIST_POL_COD
    for nombre, df in (("sedes CCSS", s), ("EBAIS", e), ("centros MEP", m), ("OSM", c)):
        dentro = df[df.UBICACION == "DENTRO"]
        cod = dentro.CODELEC.astype("Int64").astype(str).str.zfill(6)
        comprobar(dentro.CODELEC.notna().all(), f"{nombre}: punto dentro sin distrito electoral")
        comprobar((cod.map(de).values == dentro.DIST_POL_COD.values).all(), f"{nombre}: distrito electoral de otro distrito")
    re_ = pd.read_csv(SALIDA / "servicios_por_distrito_electoral.csv", dtype={"CODELEC": str})
    comprobar(len(re_) == 2130, "servicios_por_distrito_electoral no tiene 2130 filas")
    for col in ["SEDES_CCSS", "EBAIS", "LUGARES_CULTO"]:
        comprobar(re_[col].sum() == r[col].sum(), f"{col}: suma por distrito electoral distinta de la suma por distrito")

    # 6. Totales por distrito
    comprobar(len(r) == 492 and r.DIST_POL_COD.is_unique, "servicios_por_distrito no tiene los 492 distritos")
    pares = [("SEDES_CCSS", len(s)), ("EBAIS", len(e)),
             ("CENTROS_EDUCATIVOS_PUBLICOS", ((m.UBICACION == "DENTRO") & (m.DEPENDENCIA == "PÚBLICO")).sum()),
             ("CENTROS_EDUCATIVOS_PRIVADOS", ((m.UBICACION == "DENTRO") & (m.DEPENDENCIA == "PRIVADO")).sum()),
             ("LUGARES_CULTO", (c.UBICACION == "DENTRO").sum()),
             ("TEMPLOS_CATOLICOS", ((c.UBICACION == "DENTRO") & (c.CATOLICO == "S")).sum()),
             ("HOSPITALES_CCSS", (s.CATEGORIA == "Hospitales").sum())]
    for col, total in pares:
        comprobar(r[col].sum() == total, f"{col}: suma {r[col].sum()} y se esperaba {total}")

    if errores:
        for x in errores:
            print("  -", x)
        raise SystemExit(f"30_servicios: {len(errores)} errores")
    print(f"30_servicios: OK ({len(s)} sedes, {len(e)} EBAIS, {len(m)} centros educativos, "
          f"{len(c)} lugares de culto, {len(fuera)} fuera de los distritos)")


if __name__ == "__main__":
    main()
