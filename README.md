# Datos abiertos del Registro de Establecimientos Farmacéuticos de Costa Rica

Este repositorio reúne y organiza información pública sobre los establecimientos farmacéuticos de Costa Rica y su entorno territorial y demográfico. Se basa en el padrón de establecimientos que publica el Colegio de Farmacéuticos de Costa Rica, pero **no es el registro oficial** ni sustituye sus funciones. Para cualquier trámite o dato oficial, consulte al Colegio.

El proyecto se construye para ser donado al Colegio de Farmacéuticos de Costa Rica, de forma que pueda mantenerlo, ampliarlo y usarlo.

## Qué contiene

La información está organizada en **capas**, de la más estable en el tiempo a la que cambia más seguido. Cada capa depende solo de las anteriores y se une a ellas por llaves comunes (ver [`esquema/llaves.md`](esquema/llaves.md)).

| Capa | Contenido | Cambia | Estado |
|---|---|---|---|
| `00_geografia` | Provincias, cantones, distritos y los 2130 distritos electorales, con sus polígonos | Con cada decreto de división territorial | **Validada (v1.1)** |
| `10_tse` | Distritos electorales, centros de votación y electores por distrito electoral (solo totales del padrón) | Por elección; los electores, cada mes | **Validada (v1.0)**; poblados del Decreto 9-2025, pendiente |
| `15_tse_perfil` | Electores por distrito electoral según sexo, edad, lugar de nacimiento y nuevo electorado (solo conteos agregados; CC BY-SA 4.0) | Con cada informe del padrón del TSE | **Validada (v1.1)** |
| `20_censo` | Población y viviendas 2022 del INEC (estimación oficial), por distrito | Cada censo | **Validada (v1.0)** |
| `30_servicios` | Puntos de referencia: sedes de salud y EBAIS de la CCSS, centros educativos del MEP y lugares de culto de OpenStreetMap, por distrito y distrito electoral | Varias veces al año | **Validada (v1.2)** |
| `40_colfar` | Establecimientos farmacéuticos según el padrón publicado por el Colegio | Cada mes | Pendiente |
| `50_estimaciones_territoriales` | **Estimación propia:** población y viviendas 2022 del INEC repartidas por distrito electoral según sus electores | Cuando cambian el censo o el padrón | **Validada (v1.0)** |
| `60_estimaciones_farmacias` | Clasificación y ubicación revisadas, mercado estimado (con su metodología) y regentes necesarios | Cuando cambian las capas anteriores | Pendiente |

## Cómo está organizado

```
capas/NN_nombre/      una carpeta por capa
  capa.yaml           ficha: fuente, licencia, fecha, frecuencia, llaves, responsable
  fuente/             archivos originales o instrucciones para descargarlos
  procesar.py         convierte la fuente en la salida, sin pasos manuales
  validar.py          comprobaciones de la capa (conteos, llaves, totales)
  salida/             datos listos para usar (CSV y GeoJSON)
capas/_plantilla/     punto de partida para una capa nueva
esquema/              llaves comunes y diccionario de datos
tablero/              código del tablero (mapa) que se publica
publicaciones/        qué capas incluye cada publicación del tablero
herramientas/         validación general y armado de las publicaciones
docs/                 metodología y notas
```

## Cómo se actualiza

1. Reemplazar el archivo de `fuente/` de la capa (por ejemplo, el padrón mensual del Colegio).
2. Correr `python capas/NN_nombre/procesar.py`.
3. Correr `python herramientas/validar_todo.py`. Si algo no cuadra, la validación lo dice.
4. Proponer el cambio con un *pull request*. Al aprobarlo, el tablero se vuelve a publicar solo.

El detalle está en [`CONTRIBUIR.md`](CONTRIBUIR.md).

## Tablero

El tablero público se publica con GitHub Pages a partir de [`publicaciones/publica.yaml`](publicaciones/publica.yaml). Cada publicación es una combinación de capas: así se pueden armar ediciones distintas para públicos distintos sin mezclar los datos.

## Licencias

- Código: [Apache-2.0](LICENSE).
- Datos elaborados en este proyecto: CC BY 4.0.
- Cada fuente conserva su licencia y su atribución, detalladas en [`LICENSE-DATOS.md`](LICENSE-DATOS.md). Por ejemplo, los datos de OpenStreetMap se distribuyen bajo ODbL: © colaboradores de OpenStreetMap.

## Qué no incluye

- Datos de personas: del padrón electoral solo se publican totales por distrito; de los propietarios de farmacias, solo las cédulas jurídicas.
- Datos comerciales con licencia o internos de empresas.

## Gobernanza

Quién mantiene el proyecto y cómo se aprueban los cambios: [`GOBERNANZA.md`](GOBERNANZA.md).
