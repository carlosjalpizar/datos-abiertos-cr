"""Extrae conteos AGREGADOS del informe "Padrón Nacional Electoral" del TSE (Power BI público).

Fuente: https://www.tse.go.cr/padron-elec2026.html (Unidad de Estadística del TSE).
Licencia del contenido del sitio del TSE: CC BY-SA 4.0.

Solo pide totales agrupados por distrito electoral (CODELEC) y otras categorías. Nunca
pide cédulas, nombres, apellidos ni fechas exactas (nacimiento, naturalización, vencimiento):
esos campos existen en el modelo del informe pero este script no los consulta.

Uso: python extraer_tse_powerbi.py carpeta_salida
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import requests

BASE = "https://wabi-south-central-us-api.analysis.windows.net/public/reports"
CLAVE = "85ed2deb-b986-4df8-822f-d4a54318c9c9"
VENTANA = 30000
H = {"X-PowerBI-ResourceKey": CLAVE, "Content-Type": "application/json"}
PROHIBIDOS = {"CEDULA", "NOMBRE", "APELLIDO1", "APELLIDO2", "FECHA_NAC", "FECHA_NAT", "FECHA_CAD"}


def modelo():
    r = requests.get(f"{BASE}/{CLAVE}/modelsAndExploration?preferReadOnlySession=true", headers=H, timeout=60)
    r.raise_for_status()
    m = r.json()["models"][0]
    return m["id"], m["dbName"]


MODEL_ID, DB = modelo()


def col(src, prop):
    if src == "p" and prop in PROHIBIDOS:
        raise ValueError(f"campo individual no permitido: {prop}")
    return {"Column": {"Expression": {"SourceRef": {"Source": src}}, "Property": prop}, "Name": f"{src}.{prop}"}


def mea(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}, "Name": f"t.{prop}"}


DESDE = [{"Name": "d", "Entity": "DISTRITO ELECTORAL", "Type": 0}, {"Name": "s", "Entity": "SEXO", "Type": 0},
         {"Name": "g", "Entity": "GRUPOS_EDAD", "Type": 0}, {"Name": "t", "Entity": "Tabla (2)", "Type": 0},
         {"Name": "p", "Entity": "PADRON POWERBI", "Type": 0}, {"Name": "o", "Entity": "CODIGOS_ORIGEN", "Type": 0},
         {"Name": "c", "Entity": "COD_TERRITORIAL", "Type": 0}]


def rango_pce(desde, hasta):
    ref = {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "PCE"}}
    return [{"Condition": {"And": {
        "Left": {"Comparison": {"ComparisonKind": 2, "Left": ref, "Right": {"Literal": {"Value": f"{desde}L"}}}},
        "Right": {"Comparison": {"ComparisonKind": 4, "Left": ref, "Right": {"Literal": {"Value": f"{hasta}L"}}}}}}}]


def consultar(select, where=None):
    q = {"Version": 2, "From": DESDE, "Select": select}
    if where:
        q["Where"] = where
    cmd = {"SemanticQueryDataShapeCommand": {"Query": q, "Binding": {
        "Primary": {"Groupings": [{"Projections": list(range(len(select)))}]},
        "DataReduction": {"DataVolume": 4, "Primary": {"Window": {"Count": VENTANA}}}, "Version": 1}}}
    cuerpo = {"version": "1.0.0", "queries": [{"Query": {"Commands": [cmd]}, "ApplicationContext": {"DatasetId": DB}}],
              "cancelQueries": [], "modelId": MODEL_ID}
    for intento in range(4):
        r = requests.post(f"{BASE}/querydata?synchronous=true", headers=H, data=json.dumps(cuerpo), timeout=180)
        if r.status_code == 200:
            break
        time.sleep(3 * (intento + 1))
    r.raise_for_status()
    ds = r.json()["results"][0]["result"]["data"]["dsr"]["DS"][0]
    filas = decodificar(ds, len(select))
    if len(filas) >= VENTANA or ds.get("RT"):
        raise RuntimeError("respuesta truncada: partir la consulta en rangos más chicos")
    return filas


def decodificar(ds, n):
    dic = ds.get("ValueDicts", {})
    filas = ds["PH"][0].get("DM0", [])
    out, prev, S = [], [None] * n, None
    for r in filas:
        if "S" in r:
            S = r["S"]
        cur, k, R, N = [None] * n, 0, r.get("R", 0), r.get("Ø", 0)
        for i in range(n):
            if R & (1 << i):
                cur[i] = prev[i]
            elif N & (1 << i):
                cur[i] = None
            else:
                C = r.get("C", [])
                v = C[k] if k < len(C) else None
                k += 1
                dn = S[i].get("DN")
                if dn and isinstance(v, int):
                    v = dic[dn][v]
                cur[i] = v
        out.append(cur)
        prev = cur
    return out


def guardar(ruta, encabezado, filas):
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(encabezado)
        w.writerows(filas)
    print(f"{ruta.name}: {len(filas)} filas")


def main(salida: Path):
    salida.mkdir(parents=True, exist_ok=True)
    # 0. Totales de control
    tot = consultar([mea("Electorado"), mea("Total_hombres"), mea("Total_Mujeres"), mea("Edad Promedio")])
    guardar(salida / "control_totales.csv", ["ELECTORADO", "HOMBRES", "MUJERES", "EDAD_PROMEDIO"], tot)

    # 1. Atributos de cada distrito electoral (tabla de catálogo, sin personas)
    attrs = ["PCE", "PCDE", "PCD", "NOMBRE", "TIPO_DE", "ESPECIAL", "OBSERVACIONES", "LUGAR"]
    dist = consultar([col("d", a) for a in attrs] + [mea("Electorado"), mea("Edad Promedio")])
    guardar(salida / "distritos_electorales_tse_pbi.csv", attrs + ["ELECTORADO", "EDAD_PROMEDIO"], dist)
    # 1b. Catálogo territorial (zona INEC, región MIDEPLAN) por distrito administrativo
    terr = ["PCD", "provincia", "canton", "distrito", "ZONA_INEC", "REGION_MIDEPLAN", "TERRITORIO"]
    t = consultar([col("c", a) for a in terr])
    guardar(salida / "territorial_tse_pbi.csv", [a.upper() for a in terr], t)

    # Rangos de CODELEC por cantón para no pasar el límite de filas
    cantones = sorted({int(r[0]) // 1000 for r in dist if r[0] is not None})

    def por_canton(select, nombre, encabezado):
        filas = []
        for c in cantones:
            filas += consultar(select, rango_pce(c * 1000, c * 1000 + 999))
        guardar(salida / nombre, encabezado, filas)
        return filas

    # 2. Sexo × edad simple
    por_canton([col("d", "PCE"), col("s", "SEXO"), col("g", "EDAD"), mea("Electorado")],
               "electores_sexo_edad.csv", ["CODELEC", "SEXO", "EDAD", "ELECTORES"])
    # 3. Sexo × lugar de nacimiento
    por_canton([col("d", "PCE"), col("s", "SEXO"), col("o", "LUGAR"), mea("Electorado")],
               "electores_sexo_lugar_nacimiento.csv", ["CODELEC", "SEXO", "LUGAR_NACIMIENTO", "ELECTORES"])
    # 4. Sexo × nuevo electorado
    por_canton([col("d", "PCE"), col("s", "SEXO"), col("p", "NUEVO_ELECTORADO"), mea("Electorado")],
               "electores_sexo_nuevo.csv", ["CODELEC", "SEXO", "NUEVO_ELECTORADO", "ELECTORES"])
    # 5. Primer dígito de la cédula (provincia de inscripción; 8 = naturalizado)
    por_canton([col("d", "PCE"), col("p", "DIGITO1"), mea("Electorado")],
               "electores_digito1.csv", ["CODELEC", "DIGITO1", "ELECTORES"])




def diccionarios(salida: Path):
    """Tablas de códigos del modelo (catálogos, sin personas)."""
    global DESDE
    tablas = {"ZONA_INEC": ["Cod_Zona", "ZONA"], "CODIGOS MIDEPLAN": ["codigo_region", "Region"],
              "DISTRITOS ESPECIALES": ["CODIGO", "TIPO", "ESPECIAL"], "MES_PADRON": ["MES_ACTIVO"]}
    filas = []
    for ent, cols in tablas.items():
        DESDE = [{"Name": "x", "Entity": ent, "Type": 0}]
        for r in consultar([{"Column": {"Expression": {"SourceRef": {"Source": "x"}}, "Property": c}, "Name": c} for c in cols]):
            filas.append([ent] + [str(v) for v in r])
    guardar(salida / "diccionarios_tse_pbi.csv", ["TABLA", "CODIGO", "VALOR", "EXTRA"], [f + [""] * (4 - len(f)) for f in filas])


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "salida_tse_pbi")
    main(carpeta)
    diccionarios(carpeta)
