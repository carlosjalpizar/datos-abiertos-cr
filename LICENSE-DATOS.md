# Licencias y atribución de los datos

## Datos elaborados en este proyecto

Las tablas, clasificaciones, ubicaciones corregidas, estimaciones y cruces que produce este proyecto se publican bajo la licencia **Creative Commons Atribución 4.0 Internacional (CC BY 4.0)**: https://creativecommons.org/licenses/by/4.0/deed.es

Al reutilizarlos, cite: *Datos abiertos del Registro de Establecimientos Farmacéuticos de Costa Rica*, con el enlace a este repositorio y la fecha de corte de los datos.

Los datos elaborados por este proyecto son **estimaciones o clasificaciones propias, no datos oficiales**. Cuando se derivan de una fuente, esa fuente se cita también.

## Fuentes

Cada capa indica en su `capa.yaml` la fuente exacta, la fecha de corte y la atribución. Esta tabla resume las fuentes previstas. Las condiciones de uso son las que publica cada institución; si alguna cambia, prevalece la de la institución.

| Fuente | Qué se usa | Atribución |
|---|---|---|
| Tribunal Supremo de Elecciones (TSE) | División territorial electoral, distritos electorales, centros de votación, poblados (Decreto 9-2025) y totales de electores por distrito | Fuente: Tribunal Supremo de Elecciones de Costa Rica |
| TSE, Unidad de Estadística | Informe Power BI del Padrón Nacional Electoral (setiembre 2026): conteos por distrito electoral, sexo, edad y origen | Fuente: Tribunal Supremo de Elecciones (TSE), Unidad de Estadística. Contenido bajo CC BY-SA 4.0 |
| Sistema Nacional de Información Territorial (SNIT) | Capas geográficas del TSE publicadas en el SNIT | Fuente: TSE, vía SNIT |
| Instituto Nacional de Estadística y Censos (INEC) | Censo Nacional de Población y Vivienda 2022 | Fuente: INEC, Censo 2022 |
| Caja Costarricense de Seguro Social (CCSS) | Sedes físicas de salud y EBAIS (servicio de la CCSS en el SNIT) | Fuente: CCSS |
| Ministerio de Educación Pública (MEP) | Centros educativos públicos y privados (servicio del SIGMEP en el SNIT) | Fuente: MEP, Sistema de Información Geográfica (SIGMEP) |
| Colegio de Farmacéuticos de Costa Rica | Padrón de establecimientos farmacéuticos | Fuente: Colegio de Farmacéuticos de Costa Rica |
| OpenStreetMap | Lugares de culto (iglesias y templos) y otros puntos de referencia | © colaboradores de OpenStreetMap, datos disponibles bajo la Open Database License (ODbL) |

### Contenido del sitio del TSE (CC BY-SA 4.0)

El sitio del TSE publica su contenido bajo **Creative Commons Atribución-CompartirIgual 4.0**. Lo que se deriva del informe del padrón se comparte con esa misma licencia: hoy son `capas/15_tse_perfil/` (fuente y salidas) y `capas/50_estimaciones_territoriales/salida/`, que usa sus electores como pesos.

### OpenStreetMap

Los datos de OpenStreetMap se distribuyen bajo la **Open Database License (ODbL) 1.0**: https://opendatacommons.org/licenses/odbl/

- Toda salida que contenga datos de OpenStreetMap lleva la atribución "© colaboradores de OpenStreetMap" con enlace a https://www.openstreetmap.org/copyright.
- Las bases de datos derivadas de OpenStreetMap que se publiquen en este repositorio se comparten también bajo ODbL, como exige esa licencia. Esas salidas se marcan en su `capa.yaml`. Hoy son: `capas/30_servicios/fuente/osm_lugares_culto.osm.pbf` y `capas/30_servicios/salida/lugares_culto_osm.*`.
- El tablero muestra la atribución en el mapa.

## Datos que no se publican

- Registros individuales del padrón electoral: solo se publican totales por distrito.
- Números de cédula de personas físicas (Ley 8968 de Protección de la Persona frente al Tratamiento de sus Datos Personales).
- Datos comerciales con licencia de terceros o internos de empresas.
