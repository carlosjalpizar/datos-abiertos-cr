# Instrucciones para Claude en este repositorio

Proyecto: "Datos abiertos del Registro de Establecimientos Farmacéuticos de Costa Rica". Se donará al Colegio de Farmacéuticos de Costa Rica. Idioma de trabajo: español de Costa Rica (documentos, nombres de archivos, mensajes de commit).

## Reglas del proyecto

- **No es el registro oficial.** Nunca presentar el proyecto como registro oficial ni como herramienta de fiscalización; esas son funciones del Colegio.
- **Capas:** `capas/NN_nombre/`, con `capa.yaml`, `fuente/`, `procesar.py`, `validar.py` y `salida/`. Una capa solo usa capas de número menor. Ver `CONTRIBUIR.md` y `esquema/llaves.md`.
- **Llaves como texto** con ceros a la izquierda: `DIST_POL_COD` (5), `CODELEC` (6), `CANTON_COD` (3), `NO_OPERACION`.
- **Nombres:** distritos electorales según `distelec` del TSE; división administrativa según la DTA del TSE/SNIT; el nombre del Decreto 9-2025, en campo aparte. Cada nivel lleva un campo "código - nombre".
- **Lo oficial y lo propio, separados:** estimaciones y clasificaciones propias van en capas de estimación (`50_estimaciones_territoriales`, `60_estimaciones_farmacias`) y se presentan como "estimación propia". La unidad base del mapa es el distrito electoral (`CODELEC`); lo que solo existe por distrito administrativo se lleva a distrito electoral en una capa de estimación. El mercado estimado se publica con su metodología; nunca se publica el modelo MZAC original.
- **Privacidad:** del padrón electoral solo totales por distrito; ninguna cédula de persona física; nada de datos comerciales con licencia o internos (IQVIA, CEFA, Dokka). Las ediciones privadas viven en otro repositorio.
- **Licencias:** respetar y citar la licencia de cada fuente (`LICENSE-DATOS.md`). Datos de OpenStreetMap: ODbL, con "© colaboradores de OpenStreetMap".
- **Entrega:** cada cambio en una rama propia y con *pull request* para que el mantenedor lo revise. Correr `python herramientas/validar_todo.py` antes de proponerlo.
- Archivos de salida: CSV UTF-8 y GeoJSON WGS84; ninguno de más de 50 MB (simplificar geometrías si hace falta).
