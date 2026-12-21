"""Arma una publicación del tablero en la carpeta sitio/.

Copia el código de tablero/ y, para cada capa que nombra la publicación,
sus archivos de salida. Escribe sitio/config.json con lo que el tablero
necesita saber (título, capas, archivos y atribuciones).

Uso: python herramientas/construir_publicacion.py publicaciones/publica.yaml
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
SITIO = RAIZ / "sitio"


def main(ruta_pub: str) -> None:
    pub = yaml.safe_load(Path(ruta_pub).read_text(encoding="utf-8")) or {}
    if SITIO.exists():
        shutil.rmtree(SITIO)
    shutil.copytree(RAIZ / "tablero", SITIO)
    config = {
        "id": pub.get("id"),
        "titulo": pub.get("titulo"),
        "descripcion": pub.get("descripcion"),
        "aviso": pub.get("aviso"),
        "capas": [],
    }
    for nombre in pub.get("capas") or []:
        carpeta = RAIZ / "capas" / nombre
        ficha = yaml.safe_load((carpeta / "capa.yaml").read_text(encoding="utf-8"))
        destino = SITIO / "datos" / nombre
        destino.mkdir(parents=True, exist_ok=True)
        archivos = []
        for s in ficha.get("salidas") or []:
            if s.get("publicar") is False:
                continue  # p. ej. geometrías precisas pesadas: quedan en el repositorio
            origen = carpeta / s["archivo"]
            shutil.copy2(origen, destino / origen.name)
            # La huella del contenido va en la dirección (?v=...): cuando un archivo cambia, el
            # navegador lo pide de nuevo en lugar de usar la copia vieja que guardó.
            huella = hashlib.sha256(origen.read_bytes()).hexdigest()[:12]
            archivos.append({"archivo": f"datos/{nombre}/{origen.name}?v={huella}",
                             "descripcion": s.get("descripcion", ""),
                             "mapa": s.get("mapa"),
                             "ficha": s.get("ficha"),
                             "conteo": s.get("conteo")})
        config["capas"].append({
            "id": nombre,
            "titulo": ficha.get("titulo"),
            "fecha_corte": (ficha.get("fuente") or {}).get("fecha_corte"),
            "atribucion": (ficha.get("licencia") or {}).get("atribucion"),
            "archivos": archivos,
            "tarjetas": ficha.get("tarjetas"),
        })
    (SITIO / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Publicación '{pub.get('id')}' armada en {SITIO.relative_to(RAIZ)}/ con {len(config['capas'])} capas.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python herramientas/construir_publicacion.py publicaciones/<nombre>.yaml")
    main(sys.argv[1])
