# Fuente de la capa 15_tse_perfil

Informe "Padrón Nacional Electoral Setiembre 2026" de la Unidad de Estadística del TSE, publicado como Power BI en https://www.tse.go.cr/padron-elec2026.html. No tiene descarga.

`extraer_tse_powerbi.py` consulta el servicio de datos del propio informe y pide **solo conteos agregados** por distrito electoral y categoría (sexo, edad, lugar de nacimiento, nuevo electorado, primer dígito de la cédula) y los catálogos de códigos. El script rechaza por diseño los campos individuales que existen en el modelo del informe (cédula, nombre, apellidos, fechas exactas).

Para actualizar:

```
python capas/15_tse_perfil/fuente/extraer_tse_powerbi.py carpeta_temporal
```

comprimir cada CSV con `gzip -9 -n`, copiarlo aquí y anotar huellas y registros en `../capa.yaml`. Si el TSE publica un informe nuevo, la clave del informe (`CLAVE`) y el servidor (`BASE`) pueden cambiar: se leen de la página del informe.

Notas de la fuente:
- La columna `PCD` está armada sin ceros (San Rafael de Escazú 10203 aparece como 12003); se usa `PCDE` (= ID_DTE).
- `LUGAR_NACIMIENTO` vacío = nacido en Costa Rica.
- `territorial_tse_pbi.csv` tiene 538 filas (incluye códigos de división anteriores y el extranjero); se usan solo los 492 distritos vigentes.

Fuente: Tribunal Supremo de Elecciones (TSE), Unidad de Estadística. Contenido del sitio del TSE bajo Creative Commons BY-SA 4.0.
