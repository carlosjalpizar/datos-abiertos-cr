"""Capa 15_tse_perfil: perfil del electorado por distrito electoral (sexo, edad y origen).

Fuente: informe "Padrón Nacional Electoral Setiembre 2026" de la Unidad de Estadística del
TSE (Power BI público en https://www.tse.go.cr/padron-elec2026.html). Los conteos agregados
se extrajeron con fuente/extraer_tse_powerbi.py y se guardan intactos en fuente/ (.csv.gz).
No hay datos de personas: solo conteos por distrito electoral y categoría.

Salidas:
- perfil_distrito_electoral.csv: una fila por distrito electoral (2179), con sexo, edad,
  naturalizados, nuevo electorado, provincia de inscripción, zona INEC y región MIDEPLAN.
- perfil_distrito_administrativo.csv: lo mismo sumado por distrito administrativo.
- electores_sexo_edad.csv, electores_sexo_lugar_nacimiento.csv, electores_sexo_nuevo.csv,
  electores_digito1.csv: las tablas de detalle, con CODELEC de 6 dígitos.

Uso: python capas/15_tse_perfil/procesar.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CAPA = Path(__file__).resolve().parent
FUENTE = CAPA / "fuente"
SALIDA = CAPA / "salida"
GEO = CAPA.parent / "00_geografia" / "salida"

GRUPOS = [(16, 29, "E_16_29"), (30, 39, "E_30_39"), (40, 49, "E_40_49"), (50, 59, "E_50_59"),
          (60, 64, "E_60_64"), (65, 69, "E_65_69"), (70, 79, "E_70_79"), (80, 89, "E_80_89"),
          (90, 200, "E_90_MAS")]
PROVINCIAS_INSCRIPCION = {1: "SAN_JOSE", 2: "ALAJUELA", 3: "CARTAGO", 4: "HEREDIA", 5: "GUANACASTE",
                          6: "PUNTARENAS", 7: "LIMON", 8: "NATURALIZADO", 9: "OTRO"}


def leer(nombre: str) -> pd.DataFrame:
    return pd.read_csv(FUENTE / f"{nombre}.csv.gz")


def codelec(serie: pd.Series) -> pd.Series:
    return serie.astype("int64").astype(str).str.zfill(6)


def pct(a, b):
    return np.where(b > 0, (100 * a / b).round(2), np.nan)


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    dic = pd.read_csv(FUENTE / "diccionarios_tse_pbi.csv.gz", dtype=str)
    nombre_de = lambda tabla: dict(zip(dic[dic.TABLA == tabla].CODIGO.astype(str), dic[dic.TABLA == tabla].VALOR))
    tipos, zonas, regiones = nombre_de("DISTRITOS ESPECIALES"), nombre_de("ZONA_INEC"), nombre_de("CODIGOS MIDEPLAN")

    # --- Catálogo de distritos electorales del informe
    d = leer("distritos_electorales_tse_pbi")
    d["CODELEC"] = codelec(d.PCE)
    d["ID_DTE"] = d.PCDE.astype("int64").astype(str).str.zfill(8)
    d["CONSULADO"] = d.CODELEC.str.startswith("8")
    # La columna PCD del informe está armada sin ceros (10203 aparece como 12003): no se usa.
    d["DIST_POL_COD"] = np.where(d.CONSULADO, None, d.ID_DTE.str[:5])
    d["TIPO_DISTRITO_TSE"] = d.TIPO_DE.astype(str).map(tipos)
    d = d.rename(columns={"NOMBRE": "NOMBRE_TSE", "EDAD_PROMEDIO": "EDAD_PROMEDIO_TSE"})

    terr = leer("territorial_tse_pbi")
    terr["DIST_POL_COD"] = terr.PCD.astype("int64").astype(str).str.zfill(5)
    terr = terr.drop_duplicates("DIST_POL_COD")
    terr["ZONA_INEC"] = terr.ZONA_INEC.astype(str).map(zonas)
    terr["REGION_MIDEPLAN"] = terr.REGION_MIDEPLAN.astype(str).map(regiones)
    d = d.merge(terr[["DIST_POL_COD", "ZONA_INEC", "REGION_MIDEPLAN"]], on="DIST_POL_COD", how="left")

    geo = pd.read_csv(GEO / "distritos.csv", dtype=str)[["DIST_POL_COD", "DISTRITO_NOMBRE", "CANTON_NOMBRE", "PROVINCIA_NOMBRE"]]
    d = d.merge(geo, on="DIST_POL_COD", how="left")
    d["CODELEC_NOMBRE"] = d.CODELEC + " - " + d.NOMBRE_TSE.str.strip()

    # --- Detalle
    se = leer("electores_sexo_edad")
    se["CODELEC"] = codelec(se.CODELEC)
    sl = leer("electores_sexo_lugar_nacimiento")
    sl["CODELEC"] = codelec(sl.CODELEC)
    sl["LUGAR_NACIMIENTO"] = sl.LUGAR_NACIMIENTO.fillna("COSTA RICA")  # vacío = nacido en Costa Rica
    sn = leer("electores_sexo_nuevo")
    sn["CODELEC"] = codelec(sn.CODELEC)
    dg = leer("electores_digito1")
    dg["CODELEC"] = codelec(dg.CODELEC)

    for df, nombre in ((se, "electores_sexo_edad"), (sl, "electores_sexo_lugar_nacimiento"),
                       (sn, "electores_sexo_nuevo"), (dg, "electores_digito1")):
        df.sort_values(list(df.columns[:-1])).to_csv(SALIDA / f"{nombre}.csv", index=False, encoding="utf-8")

    # --- Perfil por distrito electoral
    p = se.pivot_table(index="CODELEC", columns="SEXO", values="ELECTORES", aggfunc="sum", fill_value=0)
    p = p.rename(columns={"HOMBRE": "HOMBRES", "MUJER": "MUJERES"})
    p["ELECTORES"] = p.HOMBRES + p.MUJERES
    p["SUMA_EDADES"] = (se.EDAD * se.ELECTORES).groupby(se.CODELEC).sum()
    for a, b, col in GRUPOS:
        p[col] = se[se.EDAD.between(a, b)].groupby("CODELEC").ELECTORES.sum().reindex(p.index).fillna(0).astype(int)
    p["N_40_64"] = se[se.EDAD.between(40, 64)].groupby("CODELEC").ELECTORES.sum().reindex(p.index).fillna(0).astype(int)
    p["E_65_MAS"] = se[se.EDAD >= 65].groupby("CODELEC").ELECTORES.sum().reindex(p.index).fillna(0).astype(int)
    p["NATURALIZADOS"] = sl[sl.LUGAR_NACIMIENTO != "COSTA RICA"].groupby("CODELEC").ELECTORES.sum().reindex(p.index).fillna(0).astype(int)
    p["NUEVO_ELECTORADO"] = sn[sn.NUEVO_ELECTORADO == 1].groupby("CODELEC").ELECTORES.sum().reindex(p.index).fillna(0).astype(int)
    ins = dg.pivot_table(index="CODELEC", columns="DIGITO1", values="ELECTORES", aggfunc="sum", fill_value=0)
    ins.columns = [f"INSCRITOS_{PROVINCIAS_INSCRIPCION[int(c)]}" for c in ins.columns]
    p = p.join(ins).fillna(0)
    p = p.reset_index()

    perfil = d.merge(p, on="CODELEC", how="left")

    def indicadores(x: pd.DataFrame) -> pd.DataFrame:
        x["PCT_MUJERES"] = pct(x.MUJERES, x.ELECTORES)
        x["PCT_HOMBRES"] = pct(x.HOMBRES, x.ELECTORES)
        x["EDAD_PROMEDIO"] = np.where(x.ELECTORES > 0, (x.SUMA_EDADES / x.ELECTORES).round(2), np.nan)
        x["PCT_40_64"] = pct(x.N_40_64, x.ELECTORES)
        x["PCT_65_MAS"] = pct(x.E_65_MAS, x.ELECTORES)
        x["PCT_NATURALIZADOS"] = pct(x.NATURALIZADOS, x.ELECTORES)
        x["PCT_NUEVO_ELECTORADO"] = pct(x.NUEVO_ELECTORADO, x.ELECTORES)
        return x

    perfil = indicadores(perfil)
    conteos = ["ELECTORES", "HOMBRES", "MUJERES"] + [g[2] for g in GRUPOS] + ["N_40_64", "E_65_MAS", "NATURALIZADOS",
               "NUEVO_ELECTORADO"] + list(ins.columns)
    for c in conteos:
        perfil[c] = perfil[c].astype(int)
    indic = ["PCT_MUJERES", "PCT_HOMBRES", "EDAD_PROMEDIO", "PCT_40_64", "PCT_65_MAS", "PCT_NATURALIZADOS", "PCT_NUEVO_ELECTORADO"]
    cols = ["CODELEC", "CODELEC_NOMBRE", "NOMBRE_TSE", "ID_DTE", "DIST_POL_COD", "DISTRITO_NOMBRE", "CANTON_NOMBRE",
            "PROVINCIA_NOMBRE", "TIPO_DISTRITO_TSE", "OBSERVACIONES", "ZONA_INEC", "REGION_MIDEPLAN"] + conteos + indic + ["EDAD_PROMEDIO_TSE"]
    perfil = perfil.sort_values("CODELEC")[cols]
    perfil.to_csv(SALIDA / "perfil_distrito_electoral.csv", index=False, encoding="utf-8")

    # --- Perfil por distrito administrativo
    aux = d[["CODELEC", "DIST_POL_COD"]].merge(p, on="CODELEC").dropna(subset=["DIST_POL_COD"])
    a = aux.groupby("DIST_POL_COD")[conteos + ["SUMA_EDADES"]].sum().reset_index()
    a["N_DISTRITOS_ELECTORALES"] = aux.groupby("DIST_POL_COD").size().values
    a = indicadores(a)
    a = geo.merge(a, on="DIST_POL_COD", how="left").merge(terr[["DIST_POL_COD", "ZONA_INEC", "REGION_MIDEPLAN"]],
                                                         on="DIST_POL_COD", how="left")
    for c in conteos + ["N_DISTRITOS_ELECTORALES"]:
        a[c] = a[c].fillna(0).astype(int)
    a = a[["DIST_POL_COD", "DISTRITO_NOMBRE", "CANTON_NOMBRE", "PROVINCIA_NOMBRE", "ZONA_INEC", "REGION_MIDEPLAN",
           "N_DISTRITOS_ELECTORALES"] + conteos + indic]
    a.sort_values("DIST_POL_COD").to_csv(SALIDA / "perfil_distrito_administrativo.csv", index=False, encoding="utf-8")
    print(f"15_tse_perfil: {len(perfil)} distritos electorales, {int(perfil.ELECTORES.sum())} electores "
          f"({int(perfil.MUJERES.sum())} mujeres, {int(perfil.HOMBRES.sum())} hombres); {len(a)} distritos administrativos.")


if __name__ == "__main__":
    main()
