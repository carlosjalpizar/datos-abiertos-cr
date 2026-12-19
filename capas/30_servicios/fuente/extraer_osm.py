"""Extrae de un archivo de OpenStreetMap (.osm.pbf de Geofabrik) los lugares de culto.

Copia sin cambios todos los objetos con amenity=place_of_worship (nodos, vías y
relaciones) y los nodos y vías que necesitan para tener geometría. No modifica
ninguna etiqueta. Conserva en el encabezado la fecha de réplica del archivo original.

Uso (desde la raíz del repositorio):
    python capas/30_servicios/fuente/extraer_osm.py costa-rica-latest.osm.pbf \
        capas/30_servicios/fuente/osm_lugares_culto.osm.pbf

Imprime la huella SHA-256 del archivo original para anotarla en capa.yaml.
Requiere: pip install osmium
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import osmium

FILTRO = ("amenity", "place_of_worship")


def tiene(o) -> bool:
    return o.tags.get(FILTRO[0]) == FILTRO[1]


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def main(origen: Path, destino: Path) -> None:
    # 1. relaciones con la etiqueta y sus miembros
    rel_ids, vias_rel, nodos_rel = set(), set(), set()
    for r in osmium.FileProcessor(str(origen), osmium.osm.RELATION):
        if tiene(r):
            rel_ids.add(r.id)
            for m in r.members:
                if m.type == "w":
                    vias_rel.add(m.ref)
                elif m.type == "n":
                    nodos_rel.add(m.ref)
    # 2. vías con la etiqueta o miembros de esas relaciones, y sus nodos
    via_ids, nodos_via = set(), set()
    for w in osmium.FileProcessor(str(origen), osmium.osm.WAY):
        if tiene(w) or w.id in vias_rel:
            via_ids.add(w.id)
            nodos_via.update(n.ref for n in w.nodes)
    nodos = nodos_via | nodos_rel

    # 3. escribir en el orden del original (nodos, vías, relaciones)
    lector = osmium.io.Reader(str(origen), osmium.osm.osm_entity_bits.NOTHING)
    encabezado_original = lector.header()
    lector.close()
    encabezado = osmium.io.Header()
    for clave in ("osmosis_replication_timestamp", "osmosis_replication_sequence_number",
                  "osmosis_replication_base_url", "timestamp"):
        valor = encabezado_original.get(clave)
        if valor:
            encabezado.set(clave, valor)
    encabezado.set("generator", "extraer_osm.py (amenity=place_of_worship)")
    if destino.exists():
        destino.unlink()
    conteo = {"n": 0, "w": 0, "r": 0}
    with osmium.SimpleWriter(str(destino), header=encabezado) as escritor:
        for o in osmium.FileProcessor(str(origen)):
            t = o.type_str()
            if (t == "n" and (tiene(o) or o.id in nodos)) or \
               (t == "w" and o.id in via_ids) or \
               (t == "r" and o.id in rel_ids):
                escritor.add(o)
                conteo[t] += 1
    print(f"original: {origen.name}  {origen.stat().st_size} bytes  sha256 {sha256(origen)}")
    print(f"fecha de réplica: {encabezado_original.get('osmosis_replication_timestamp')}"
          f"  secuencia {encabezado_original.get('osmosis_replication_sequence_number')}")
    print(f"extracto: {destino}  {destino.stat().st_size} bytes  sha256 {sha256(destino)}")
    print(f"objetos copiados: {conteo}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
