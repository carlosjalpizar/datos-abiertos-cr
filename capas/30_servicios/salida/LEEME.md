# Salidas de la capa 30_servicios

Generadas por `../procesar.py`; no editar a mano. Columnas comunes: `DIST_POL_COD` y los nombres "código - nombre" del distrito donde cae el punto; `UBICACION` (`DENTRO` o `FUERA`); para los puntos `FUERA`, `DISTRITO_CERCANO` y `DISTANCIA_M` como referencia; `LAT` y `LON` en WGS84.

- `sedes_salud_ccss.csv`, `ebais_ccss.csv`: CCSS (CC BY 4.0 para la elaboración; fuente CCSS).
- `centros_educativos_mep.csv`: MEP (CC BY 4.0 para la elaboración; fuente MEP).
- `lugares_culto_osm.csv` y `lugares_culto_osm_mapa.geojson`: **ODbL 1.0**, © colaboradores de OpenStreetMap. `OSM_ID` permite abrir el objeto en `https://www.openstreetmap.org/<OSM_ID>`.
- `servicios_por_distrito.csv`: conteo por distrito (los puntos `FUERA` no se cuentan).
- `*_mapa.geojson`: puntos para el tablero.
