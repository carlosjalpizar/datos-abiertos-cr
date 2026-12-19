# Fuentes de la capa 20_censo

| Archivo | Qué es |
|---|---|
| `reResultadosEstimacionPoblacionVivienda2022.xlsx` | Archivo oficial del INEC, **sin modificar**: "Resultados Estimación Población y Vivienda 2022", página https://inec.cr/tabulados. Descargado el 19/12/2026 (el servidor del INEC lo marca modificado el 20/11/2026). SHA-256: `1da1a8e241e89ea45e2ee240b59471fba893a2c24f16f71a8211fb9c5dd3941c`. |
| `equivalencias_inec_dta.csv` | Elaboración de este proyecto: para cada distrito del INEC (provincia, cantón y distrito, como los escribe el INEC) su código actual `DIST_POL_COD`. |

## Verificación hecha el 19/12/2026

- La copia de trabajo anterior (`Censo2022.xlsx`, noviembre de 2024) tiene las mismas cifras que el archivo oficial en todas sus hojas; la única diferencia es el nombre del distrito 60806, que el INEC corrigió de "Gutiérrez Brown" a "Gutiérrez Braun" (igual que el TSE).
- Las cifras de control del comunicado del INEC del 9/11/2023 coinciden (`validar.py`).

## Para actualizar

Si el INEC publica una versión nueva: reemplazar el .xlsx, anotar su huella en `../capa.yaml`, revisar `equivalencias_inec_dta.csv` si cambian nombres o distritos, y correr `procesar.py` y `herramientas/validar_todo.py`.
