"""Validación de la capa 15_tse_perfil.

1. Las fuentes no cambiaron (huellas y registros de capa.yaml).
2. Los totales de control del informe: 3 762 240 electores, 1 864 905 hombres, 1 897 335 mujeres.
3. Cada tabla de detalle suma esos totales y, distrito por distrito, el total del catálogo.
4. Naturalizados por lugar de nacimiento = DIGITO1 8, en cada distrito.
5. La edad promedio calculada coincide con la del informe (menos de 0,01 años).
6. Los 2130 distritos electorales con polígono de 00_geografia están todos; los otros 49 son consulados.
7. Ningún campo individual en las salidas.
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
TOTAL, HOMBRES, MUJERES = 3762240, 1864905, 1897335
PROHIBIDOS = {"CEDULA", "NOMBRE", "APELLIDO1", "APELLIDO2", "FECHA_NAC", "FECHA_NAT", "FECHA_CAD"}
errores: list[str] = []


def comprobar(cond, msg):
    if not cond:
        errores.append(msg)


def main() -> None:
    for a in FICHA["fuente"]["archivos"]:
        datos = gzip.open(CAPA / a["archivo"]).read()
        comprobar(hashlib.sha256(datos).hexdigest() == a["sha256"], f"cambió {a['archivo']}")
        comprobar(datos.count(b"\n") - 1 == a["registros"], f"{a['archivo']}: registros distintos")
    c = pd.read_csv(CAPA / "fuente" / "control_totales.csv.gz")
    comprobar((int(c.ELECTORADO[0]), int(c.HOMBRES[0]), int(c.MUJERES[0])) == (TOTAL, HOMBRES, MUJERES),
              "los totales de control no son los del informe")

    p = pd.read_csv(SALIDA / "perfil_distrito_electoral.csv", dtype={"CODELEC": str, "DIST_POL_COD": str})
    comprobar(len(p) == 2179 and p.CODELEC.is_unique, "perfil: no hay 2179 CODELEC únicos")
    comprobar((p.ELECTORES.sum(), p.HOMBRES.sum(), p.MUJERES.sum()) == (TOTAL, HOMBRES, MUJERES), "perfil: totales distintos")
    grupos = [x for x in p.columns if x.startswith("E_") and x != "E_65_MAS"]
    comprobar((p[grupos].sum(axis=1) == p.ELECTORES).all(), "perfil: los grupos de edad no suman el total")
    ins = [x for x in p.columns if x.startswith("INSCRITOS_")]
    comprobar((p[ins].sum(axis=1) == p.ELECTORES).all(), "perfil: la provincia de inscripción no suma el total")
    comprobar((p.NATURALIZADOS == p.INSCRITOS_NATURALIZADO).all(), "naturalizados distintos de DIGITO1 = 8")
    comprobar((p.N_40_64 == p.E_40_49 + p.E_50_59 + p.E_60_64).all(), "N_40_64 no coincide con los grupos de 40 a 64")
    comprobar((p.EDAD_PROMEDIO - p.EDAD_PROMEDIO_TSE).abs().max() < 0.01, "edad promedio distinta de la del informe")
    cat = pd.read_csv(CAPA / "fuente" / "distritos_electorales_tse_pbi.csv.gz")
    cat["CODELEC"] = cat.PCE.astype(int).astype(str).str.zfill(6)
    tot = p.set_index("CODELEC").ELECTORES
    comprobar((cat.set_index("CODELEC").ELECTORADO.reindex(tot.index) == tot).all(), "perfil distinto del catálogo del informe")

    for nombre, dim in (("electores_sexo_edad", "EDAD"), ("electores_sexo_lugar_nacimiento", "LUGAR_NACIMIENTO"),
                        ("electores_sexo_nuevo", "NUEVO_ELECTORADO"), ("electores_digito1", "DIGITO1")):
        x = pd.read_csv(SALIDA / f"{nombre}.csv", dtype={"CODELEC": str})
        comprobar(not (set(x.columns) & PROHIBIDOS), f"{nombre}: tiene campos individuales")
        comprobar(x.ELECTORES.sum() == TOTAL, f"{nombre}: no suma {TOTAL}")
        comprobar(x[dim].notna().all(), f"{nombre}: {dim} vacío")
        comprobar((x.groupby("CODELEC").ELECTORES.sum().reindex(tot.index) == tot).all(),
                  f"{nombre}: los totales por distrito no coinciden")
        if "SEXO" in x:
            comprobar(x.groupby("SEXO").ELECTORES.sum().to_dict() == {"HOMBRE": HOMBRES, "MUJER": MUJERES},
                      f"{nombre}: totales por sexo distintos")

    geo = pd.read_csv(CAPA.parent / "00_geografia" / "salida" / "distritos_electorales.csv", dtype={"CODELEC": str, "DIST_POL_COD": str})
    nac = p[~p.CODELEC.str.startswith("8")]
    comprobar(set(nac.CODELEC) == set(geo.CODELEC), "los distritos nacionales no coinciden con los 2130 polígonos de 00_geografia")
    comprobar((nac.set_index("CODELEC").DIST_POL_COD.reindex(geo.CODELEC).values == geo.DIST_POL_COD.values).all(),
              "DIST_POL_COD distinto del de 00_geografia")
    comprobar(p.CODELEC.str.startswith("8").sum() == 49, "se esperaban 49 consulados")
    comprobar(nac.ZONA_INEC.notna().all() and nac.REGION_MIDEPLAN.notna().all(), "distritos nacionales sin zona o región")

    a = pd.read_csv(SALIDA / "perfil_distrito_administrativo.csv")
    comprobar(len(a) == 492 and a.ELECTORES.sum() == nac.ELECTORES.sum(), "perfil administrativo: totales distintos")

    if errores:
        for e in errores:
            print("  -", e)
        raise SystemExit(f"15_tse_perfil: {len(errores)} errores")
    print(f"15_tse_perfil: OK ({len(p)} distritos electorales, {TOTAL} electores, edad y sexo cuadran con el informe)")


if __name__ == "__main__":
    main()
