"""Validación de la capa 00_geografia.

1. La fuente es idéntica a la publicada: su huella SHA-256 coincide con capa.yaml.
2. Conteos: 7 provincias, 84 cantones, 492 distritos; llaves únicas y con el formato correcto.
3. La versión precisa conserva el área de los polígonos electorales de la fuente.
4. Las versiones para el mapa no se alejan de la precisa más que la tolerancia declarada.
"""
from __future__ import annotations

import gzip
import hashlib
import io
from pathlib import Path

import geopandas as gpd
import pandas as pd
import yaml

CAPA = Path(__file__).resolve().parent
SALIDA = CAPA / "salida"
FICHA = yaml.safe_load((CAPA / "capa.yaml").read_text(encoding="utf-8"))
CRS_AREA = "EPSG:5367"

errores: list[str] = []


def comprobar(cond: bool, msg: str) -> None:
    if not cond:
        errores.append(msg)


def main() -> None:
    # 1. Huella de la fuente
    gz = CAPA / FICHA["fuente"]["archivo"]
    with gzip.open(gz, "rb") as fh:
        original = fh.read()
    huella = hashlib.sha256(original).hexdigest()
    comprobar(huella == FICHA["fuente"]["sha256"],
              f"La huella de la fuente ({huella}) no coincide con capa.yaml ({FICHA['fuente']['sha256']})")

    # 2. Conteos y llaves
    d = pd.read_csv(SALIDA / "distritos.csv", dtype=str)
    c = pd.read_csv(SALIDA / "cantones.csv", dtype=str)
    p = pd.read_csv(SALIDA / "provincias.csv", dtype=str)
    comprobar(len(p) == 7, f"Se esperaban 7 provincias y hay {len(p)}")
    comprobar(len(c) == 84, f"Se esperaban 84 cantones y hay {len(c)}")
    comprobar(len(d) == 492, f"Se esperaban 492 distritos y hay {len(d)}")
    comprobar(d.DIST_POL_COD.is_unique, "DIST_POL_COD repetido")
    comprobar(d.DIST_POL_COD.str.fullmatch(r"\d{5}").all(), "DIST_POL_COD con formato distinto de 5 dígitos")
    comprobar((d.DIST_POL_COD.str[:3] == d.CANTON_COD).all(), "CANTON_COD no coincide con DIST_POL_COD")
    comprobar(set(d.CANTON_COD) == set(c.CANTON_COD), "Cantones de distritos.csv y cantones.csv no coinciden")
    comprobar(d.N_DISTRITOS_ELECTORALES.astype(int).sum() == 2130,
              "La suma de distritos electorales no es 2130")

    # 3. Área de la versión precisa contra la fuente
    fuente = gpd.read_file(io.BytesIO(original))
    fuente["ID_DTA"] = fuente["ID_DTA"].astype(str).str.zfill(5)
    area_fuente = fuente.to_crs(CRS_AREA).assign(a=lambda x: x.area).groupby("ID_DTA").a.sum()
    with gzip.open(SALIDA / "distritos.geojson.gz", "rb") as fh:
        precisa = gpd.read_file(io.BytesIO(fh.read())).set_index("DIST_POL_COD")
    area_precisa = precisa.to_crs(CRS_AREA).area
    dif = ((area_precisa - area_fuente.reindex(area_precisa.index)).abs() / area_fuente.reindex(area_precisa.index))
    comprobar(dif.max() < 1e-6, f"La versión precisa cambia el área hasta {dif.max():.2e} (distrito {dif.idxmax()})")

    # 4. Distancia máxima entre la versión para el mapa y la precisa
    tolerancia = FICHA["parametros"]["tolerancia_mapa_m"]
    mapa = gpd.read_file(SALIDA / "distritos_mapa.geojson").set_index("DIST_POL_COD").to_crs(CRS_AREA)
    pr = precisa.to_crs(CRS_AREA)
    comprobar(set(mapa.index) == set(pr.index), "distritos_mapa.geojson no tiene los mismos distritos")
    peor = max(pr.geometry[k].hausdorff_distance(mapa.geometry[k]) for k in pr.index)
    comprobar(peor <= tolerancia,
              f"La versión para el mapa se aleja hasta {peor:.1f} m (máximo {tolerancia} m)")

    if errores:
        raise SystemExit("\n".join(errores))
    print(f"00_geografia: validación correcta (fuente sin cambios; mapa a ≤ {peor:.1f} m de la versión precisa)")


if __name__ == "__main__":
    main()
