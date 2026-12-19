# Fuente de la capa 00_geografia

- **Archivo:** `TSE_Division_Territorial_Electoral.geojson.gz`
- **Qué es:** la capa *Division_Territorial_Electoral* (comicios 2026) que publica el Tribunal Supremo de Elecciones en el SNIT (https://www.snitcr.go.cr), servicio WFS del TSE. 2130 polígonos de distritos electorales, en WGS84, con su código de distrito administrativo (`ID_DTA`).
- **Descarga:** 28/11/2026.
- **Integridad:** el `.gz` contiene el GeoJSON descargado **sin ninguna modificación** (compresión sin pérdida). Huella SHA-256 del GeoJSON descomprimido: `4a3a6517cd597f1d37395e869e894e8a01d4559f24534a76a56fd1996ef1d2ac` (80 290 411 bytes). `validar.py` la comprueba en cada cambio.

## Para actualizar

1. Descargar de nuevo la capa desde el SNIT en formato GeoJSON (WGS84).
2. Comprimir sin cambiar nada: `gzip -9 -n -c archivo.geojson > TSE_Division_Territorial_Electoral.geojson.gz`.
3. Anotar en `../capa.yaml` la nueva fecha de corte y la huella (`sha256sum archivo.geojson`).
4. Correr `python capas/00_geografia/procesar.py` y `python herramientas/validar_todo.py`.
