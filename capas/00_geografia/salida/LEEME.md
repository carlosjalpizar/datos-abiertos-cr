# Salidas de la capa 00_geografia

| Archivo | Uso |
|---|---|
| `distritos.csv`, `cantones.csv`, `provincias.csv` | Tablas de códigos, nombres y área geométrica. |
| `distritos.geojson.gz` | **Geometría precisa** (unión de los polígonos de la fuente, sin simplificar). Usar para cálculos. |
| `*_mapa.geojson` | Versiones simplificadas **solo para visualización** (a menos de 25 m de la precisa). |

Todo se genera con `procesar.py`; no se edita a mano.
