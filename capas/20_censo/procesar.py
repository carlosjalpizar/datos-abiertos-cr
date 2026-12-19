"""Capa 20_censo: Estimación de Población y Vivienda 2022 del INEC.

Fuentes (en fuente/):
- reResultadosEstimacionPoblacionVivienda2022.xlsx: archivo oficial del INEC, intacto
  (cuadros 11 y 12: población, viviendas, área, densidad y crecimiento por provincia,
  cantón y distrito; 487 distritos según la división vigente en diciembre de 2020).
- equivalencias_inec_dta.csv: correspondencia de cada distrito del INEC con su código
  actual (DIST_POL_COD). Elaboración de este proyecto, revisada a mano y validada.

El nivel de cada fila del cuadro se reconoce por su formato en el archivo del INEC:
país y provincias con relleno de color, cantones en negrita, distritos sin formato.

Salidas:
- inec_2022.csv: los cuadros 11 y 12 tal cual, una fila por localidad (país,
  provincias, cantones y distritos del INEC), con su nivel.
- distritos_censo.csv: los datos del INEC en los 492 distritos actuales. Los 4 distritos
  creados después del censo quedan sin datos: su población está contada en el distrito
  de origen (columna NOTA). Isla del Coco no tiene datos en el INEC.
- cantones_censo.csv y provincias_censo.csv: sumas de los distritos por código actual.

Uso: python capas/20_censo/procesar.py
"""
from __future__ import annotations

from pathlib import Path

import re
import unicodedata

import openpyxl
import pandas as pd

CAPA = Path(__file__).resolve().parent
FUENTE = CAPA / "fuente"
SALIDA = CAPA / "salida"
GEO = CAPA.parent / "00_geografia" / "salida" / "distritos.csv"
ARCHIVO = FUENTE / "reResultadosEstimacionPoblacionVivienda2022.xlsx"

COL11 = ["POBLACION", "HOMBRES", "MUJERES", "VIVIENDAS_TOTAL", "VIVIENDAS_OCUPADAS",
         "VIVIENDAS_DESOCUPADAS", "PROMEDIO_OCUPANTES"]
COL12 = ["AREA_KM2", "DENSIDAD_HAB_KM2", "TASA_CREC_POB_2011_2022", "TASA_CREC_VIV_2011_2022",
         "RELACION_HOMBRE_MUJER"]
SUMABLES = ["POBLACION", "HOMBRES", "MUJERES", "VIVIENDAS_TOTAL", "VIVIENDAS_OCUPADAS",
            "VIVIENDAS_DESOCUPADAS", "AREA_KM2"]


# Posición (columna de Excel, desde 0) de cada dato en los cuadros del INEC; el cuadro 11
# tiene una columna vacía entre la población y las viviendas.
POSICIONES = {"11": [1, 2, 3, 5, 6, 7, 8], "12": [1, 2, 3, 4, 5]}


def limpiar(texto: str) -> str:
    """Normaliza espacios y la forma Unicode de los nombres (el INEC tiene espacios de más)."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", texto)).strip()


def leer_cuadro(hoja: str, columnas: list[str]) -> pd.DataFrame:
    ws = openpyxl.load_workbook(ARCHIVO)[hoja]
    filas, prov, cant = [], None, None
    for row in ws.iter_rows():
        c = row[0]
        if not isinstance(c.value, str) or not isinstance(row[1].value, (int, float)):
            continue
        nombre = limpiar(c.value)
        relleno = c.fill is not None and c.fill.fill_type is not None
        if relleno and nombre == "Costa Rica" and prov is None:
            nivel, prov, cant = "PAIS", None, None
        elif relleno:
            nivel, prov, cant = "PROVINCIA", nombre, None
        elif c.font.b:
            nivel, cant = "CANTON", nombre
        else:
            nivel = "DISTRITO"
        valores = [row[i].value for i in POSICIONES[hoja]]
        filas.append([nivel, prov if nivel != "PAIS" else None,
                      cant if nivel in ("CANTON", "DISTRITO") else None,
                      nombre if nivel == "DISTRITO" else None, nombre] + valores)
        if nivel == "PAIS":
            prov = ""  # a partir de aquí, las filas con relleno son provincias
    return pd.DataFrame(filas, columns=["NIVEL", "INEC_PROVINCIA", "INEC_CANTON", "INEC_DISTRITO", "NOMBRE"] + columnas)


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    c11 = leer_cuadro("11", COL11)
    c12 = leer_cuadro("12", COL12)
    if len(c11) != len(c12) or not (c11.NOMBRE == c12.NOMBRE).all():
        raise SystemExit("Los cuadros 11 y 12 no tienen las mismas filas")
    inec = pd.concat([c11, c12[COL12]], axis=1)
    inec.insert(0, "ORDEN_INEC", range(1, len(inec) + 1))
    inec.to_csv(SALIDA / "inec_2022.csv", index=False, encoding="utf-8")

    # --- Datos del INEC en los distritos actuales
    eq = pd.read_csv(FUENTE / "equivalencias_inec_dta.csv", dtype=str).fillna("")
    for col in ["INEC_PROVINCIA", "INEC_CANTON", "INEC_DISTRITO"]:
        eq[col] = eq[col].map(limpiar)
    dist = inec[inec.NIVEL == "DISTRITO"].merge(
        eq[["INEC_PROVINCIA", "INEC_CANTON", "INEC_DISTRITO", "DIST_POL_COD", "NOTA"]],
        on=["INEC_PROVINCIA", "INEC_CANTON", "INEC_DISTRITO"], how="left")
    geo = pd.read_csv(GEO, dtype=str)[["DIST_POL_COD", "PROV_COD", "CANTON_COD", "PROVINCIA_NOMBRE",
                                        "CANTON_NOMBRE", "DISTRITO_NOMBRE"]]
    d = geo.merge(dist.drop(columns=["NIVEL", "NOMBRE"]), on="DIST_POL_COD", how="left")
    nuevos = {"30206": "30201", "30404": "30401", "40207": "40202", "61103": "61102"}
    for nuevo, origen in nuevos.items():
        d.loc[d.DIST_POL_COD == nuevo, "NOTA"] = f"Creado después del censo: su población está contada en {origen}"
    d.loc[d.DIST_POL_COD == "60110", "NOTA"] = "Isla del Coco: el INEC no publica datos"
    d["NOTA"] = d.NOTA.fillna("")
    cols = ["DIST_POL_COD", "PROV_COD", "CANTON_COD", "PROVINCIA_NOMBRE", "CANTON_NOMBRE", "DISTRITO_NOMBRE",
            "INEC_PROVINCIA", "INEC_CANTON", "INEC_DISTRITO"] + COL11 + COL12 + ["NOTA"]
    d[cols].to_csv(SALIDA / "distritos_censo.csv", index=False, encoding="utf-8")

    # --- Cantones y provincias actuales (suma de distritos)
    c = d.groupby(["CANTON_COD", "CANTON_NOMBRE"], as_index=False)[SUMABLES].sum(min_count=1)
    c["DENSIDAD_HAB_KM2"] = (c.POBLACION / c.AREA_KM2).round(4)
    c.to_csv(SALIDA / "cantones_censo.csv", index=False, encoding="utf-8")
    p = d.groupby(["PROV_COD", "PROVINCIA_NOMBRE"], as_index=False)[SUMABLES].sum(min_count=1)
    p["DENSIDAD_HAB_KM2"] = (p.POBLACION / p.AREA_KM2).round(4)
    p.to_csv(SALIDA / "provincias_censo.csv", index=False, encoding="utf-8")

    pais = inec[inec.NIVEL == "PAIS"].iloc[0]
    print(f"20_censo: {len(inec)} filas del INEC ({(inec.NIVEL == 'DISTRITO').sum()} distritos); "
          f"población {int(pais.POBLACION):,}; {d.POBLACION.notna().sum()} de {len(d)} distritos actuales con datos.")


if __name__ == "__main__":
    main()
