# Llaves comunes

Las capas se unen entre sí solo por estas llaves. Todas se guardan como **texto**, con los ceros a la izquierda.

| Llave | Qué identifica | Formato | Ejemplo | Origen |
|---|---|---|---|---|
| `PROV_COD` | Provincia | 1 dígito | `1` | División Territorial Administrativa (DTA) |
| `CANTON_COD` | Cantón | 3 dígitos: provincia (1) + cantón (2) | `101` | DTA |
| `DIST_POL_COD` | Distrito administrativo (político) | 5 dígitos: provincia (1) + cantón (2) + distrito (2) | `10101` | DTA, según el TSE/SNIT |
| `CODELEC` | Distrito electoral | 6 dígitos: provincia (1) + cantón (2) + distrito electoral (3) | `101001` | `distelec` del TSE |
| `NO_OPERACION` | Establecimiento farmacéutico | Número de operación del Colegio de Farmacéuticos | `10014` | Padrón del Colegio |

## Reglas

- **Distrito administrativo y distrito electoral no son lo mismo.** Un distrito administrativo puede tener varios distritos electorales. La relación está en la capa `10_tse` (`CODELEC` → `DIST_POL_COD`).
- **Nombres:** para los distritos electorales manda el nombre de `distelec` del TSE; para la división administrativa, el de la DTA del TSE/SNIT. Si el Decreto 9-2025 usa otro nombre, se guarda en un campo aparte.
- **Campos "código - nombre":** cada nivel lleva también una etiqueta con el código completo y el nombre, por ejemplo `PROVINCIA_NOMBRE` = `1 - SAN JOSE`, `CANTON_NOMBRE` = `101 - SAN JOSE`, `DISTRITO_NOMBRE` = `10101 - EL CARMEN`.
- **Coordenadas:** WGS84 (EPSG:4326), columnas `LAT` y `LON` en grados decimales.
