# Fuentes de la capa 10_tse

| Archivo | Origen | Cómo actualizar |
|---|---|---|
| `distelec.txt` | Descarga del padrón nacional electoral del TSE (zip "Padrón completo"). Se guarda tal cual (latin-1). | Reemplazar por el del zip nuevo y anotar su huella en `capa.yaml`. |
| `Leame.txt` | Mismo zip: descripción oficial de los campos. | Igual que distelec. |
| `electores_por_codelec.csv` | **Conteo** de electores por CODELEC hecho con `../contar_padron.py` sobre `PADRON_COMPLETO.txt`. El padrón trae datos de personas y **no se sube** al repositorio. | Descomprimir el padrón en la computadora, correr `python capas/10_tse/contar_padron.py RUTA/PADRON_COMPLETO.txt capas/10_tse/fuente/electores_por_codelec.csv` y anotar en `capa.yaml` la huella del padrón y el total que imprime. |
| `TSE_Distritos_Electorales.geojson.gz` | Capa *Distritos_Electorales* del TSE en el SNIT (comicios 2026), comprimida sin cambios. | Descargar de nuevo del SNIT, `gzip -9 -n`, anotar la huella del GeoJSON. |
| `TSE_Centros_Votacion.geojson.gz` | Capa *Centros_Votacion* del TSE en el SNIT (comicios 2026), comprimida sin cambios. | Igual. |

Después: `python capas/10_tse/procesar.py` y `python herramientas/validar_todo.py`.

Nota: la descarga publicada por el TSE como "actualizado al 30 de noviembre de 2026" (descargada el 19/12/2026) contiene un `PADRON_COMPLETO.txt` fechado 11/11/2026. La fecha de corte de la capa es la del archivo.
