# Fuentes de la capa 30_servicios

Todos los archivos se guardan como los publica cada institución. Las huellas SHA-256 están en `../capa.yaml` (para los `.gz`, la huella es la del archivo sin comprimir) y `validar.py` las comprueba.

## CCSS

Servicio WFS de la Caja Costarricense de Seguro Social, publicado en el SNIT (nodo "Caja Costarricense de Seguro Social"): `https://mapas.ccss.sa.cr/geoserver/CCSS/wfs`.

| Archivo | Capa del servicio | Registros |
|---|---|---|
| `CCSS_sedes_fisicas_salud.geojson.gz` | `sedes_fisicas_salud` | 689 |
| `CCSS_ebais_conformados.geojson.gz` | `ebais_conformados` | 1225 |

Para actualizar: descargar cada capa en GeoJSON (por ejemplo, `?service=WFS&version=2.0.0&request=GetFeature&typeNames=CCSS:sedes_fisicas_salud&outputFormat=application/json&srsName=EPSG:4326`), comprimir con `gzip -9 -n` y anotar la huella nueva en `capa.yaml`.

## MEP

Servicio del Sistema de Información Geográfica del Ministerio de Educación Pública (SIGMEP), publicado en el SNIT (nodo "Ministerio de Educación Pública"). Entrega como máximo 2000 registros por consulta, por eso los públicos vienen en tres archivos:

```
https://sig.mep.go.cr/server/rest/services/<SERVICIO>/MapServer/0/query?where=1%3D1&outFields=*&outSR=4326&orderByFields=OBJECTID&resultOffset=<N>&resultRecordCount=2000&f=geojson
```

| Archivo | SERVICIO | N | Registros |
|---|---|---|---|
| `MEP_centros_publicos_1.geojson.gz` | `MEP_CEPUBCR_1` | 0 | 2000 |
| `MEP_centros_publicos_2.geojson.gz` | `MEP_CEPUBCR_1` | 2000 | 2000 |
| `MEP_centros_publicos_3.geojson.gz` | `MEP_CEPUBCR_1` | 4000 | 638 |
| `MEP_centros_privados.geojson.gz` | `MEP_CEPRIVCR_1` | 0 | 605 |

Si el MEP agrega centros, puede hacer falta otra página (`N` = 6000, ...). `validar.py` comprueba que los OBJECTID no se repitan ni falten.

## OpenStreetMap

`osm_lugares_culto.osm.pbf` contiene todos los objetos con `amenity=place_of_worship` del extracto de Costa Rica de Geofabrik (`https://download.geofabrik.de/central-america/costa-rica-latest.osm.pbf`), copiados sin cambios, más los nodos que necesitan para su geometría. El extracto completo (unos 40 MB) no se guarda aquí.

Para actualizar:

```
python capas/30_servicios/fuente/extraer_osm.py costa-rica-latest.osm.pbf capas/30_servicios/fuente/osm_lugares_culto.osm.pbf
```

y anotar en `capa.yaml` las huellas y la fecha de réplica que imprime el script.

© colaboradores de OpenStreetMap. Datos disponibles bajo la Open Database License (ODbL) 1.0: https://www.openstreetmap.org/copyright
