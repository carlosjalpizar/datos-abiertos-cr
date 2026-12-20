# Llaves comunes

Las capas se unen entre sí solo por estas llaves. Todas se guardan como **texto**, con los ceros a la izquierda.

| Llave | Qué identifica | Formato | Ejemplo | Origen |
|---|---|---|---|---|
| `PROV_COD` | Provincia | 1 dígito | `1` | División Territorial Administrativa (DTA) |
| `CANTON_COD` | Cantón | 3 dígitos: provincia (1) + cantón (2) | `101` | DTA |
| `DIST_POL_COD` | Distrito administrativo (político) | 5 dígitos: provincia (1) + cantón (2) + distrito (2) | `10101` | DTA, según el TSE/SNIT |
| `CODELEC` | Distrito electoral | 6 dígitos: provincia (1) + cantón (2) + distrito electoral (3) | `101001` | `distelec` del TSE |
| `NO_OPERACION` | Establecimiento farmacéutico (solo ediciones privadas) | Número de operación del Colegio de Farmacéuticos | `10014` | Padrón del Colegio (uso restringido, no se publica aquí) |

## Reglas

- **Distrito administrativo y distrito electoral no son lo mismo.** Un distrito administrativo puede tener varios distritos electorales. La relación está en la capa `10_tse` (`CODELEC` → `DIST_POL_COD`).
- **Nombres:** para los distritos electorales manda el nombre de `distelec` del TSE; para la división administrativa, el de la DTA del TSE/SNIT. Si el Decreto 9-2025 usa otro nombre, se guarda en un campo aparte.
- **Campos "código - nombre":** cada nivel lleva también una etiqueta con el código completo y el nombre, por ejemplo `PROVINCIA_NOMBRE` = `1 - SAN JOSE`, `CANTON_NOMBRE` = `101 - SAN JOSE`, `DISTRITO_NOMBRE` = `10101 - EL CARMEN`.
- **Coordenadas:** WGS84 (EPSG:4326), columnas `LAT` y `LON` en grados decimales.

## De 2130 distritos electorales a 492 distritos administrativos

El archivo `distelec.txt` del TSE lista los distritos **electorales** (2130 en el país, más 49 consulados). Su código `CODELEC` tiene 6 dígitos: provincia (1), cantón (2) y número de distrito electoral (3). Ese número **no es** el del distrito administrativo, y distelec no dice a qué distrito administrativo pertenece cada uno.

Esa relación la publica el TSE en sus capas del SNIT: cada distrito electoral trae `ID_DTA` (el `DIST_POL_COD` de 5 dígitos) e `ID_DTE` (8 dígitos). Se cumple siempre que:

- `DIST_POL_COD = ID_DTE[0:5]`
- `CODELEC = ID_DTE[0:3] + ID_DTE[5:8]`

Al agrupar los 2130 distritos electorales por `DIST_POL_COD` quedan los **492 distritos administrativos** que usan el INEC y la División Territorial Administrativa. Un distrito administrativo puede tener desde 1 hasta 28 distritos electorales. La capa `10_tse` comprueba esta relación en cada actualización.

## Unidad base del mapa (desde la fase 5)

El tablero usa como unidad base los **2130 distritos electorales con polígono** (`CODELEC`), que el TSE publica en su capa de división territorial electoral (`00_geografia/salida/distritos_electorales*.`). Cada distrito electoral pertenece a un solo distrito administrativo (`DIST_POL_COD` = primeros 5 dígitos de `ID_DTE`).

- Los datos que existen por distrito electoral (padrón del TSE, servicios ubicados por coordenadas) se publican a ese nivel.
- Los que solo existen por distrito administrativo (censo del INEC) se llevan a distrito electoral en una capa de estimación (`50_estimaciones_territoriales`), con su método documentado.
- Los 49 consulados y los 5 códigos pendientes no tienen polígono: aparecen en las tablas, no en el mapa.
