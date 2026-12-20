# Fuente de la capa 50_estimaciones_territoriales

Esta capa no tiene archivos externos: es una **estimación propia** calculada con salidas de capas anteriores.

- `00_geografia/salida/distritos_electorales.csv`: los 2130 distritos electorales con polígono y su distrito administrativo.
- `15_tse_perfil/salida/perfil_distrito_electoral.csv`: electores por distrito electoral (padrón de setiembre de 2026) y tipo de distrito.
- `20_censo/salida/distritos_censo.csv`: población y viviendas 2022 del INEC por distrito.

**Método:** cada cifra del INEC se reparte entre los distritos electorales de su distrito en proporción a los electores, con redondeo por resto mayor (el grupo suma exactamente la cifra del INEC). Las viviendas individuales no se asignan a los distritos especiales (centros penales, hogares de larga estancia, salud mental). Los distritos 30206, 30404, 40207 y 61103, creados después del censo, forman grupo con su distrito de origen.

**Supuesto:** dentro de un distrito del INEC, la población total (incluidos los menores de edad) se distribuye igual que los electores. Donde haya muchos menores o muchas personas extranjeras no naturalizadas, la estimación puede quedar corta o larga.
