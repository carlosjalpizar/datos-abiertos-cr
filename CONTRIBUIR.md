# Cómo contribuir

## Requisitos

- Python 3.11 o más reciente.
- Instalar las dependencias: `pip install -r requirements.txt`

## Actualizar una capa existente

1. Poner el archivo nuevo en `capas/NN_nombre/fuente/` (o seguir las instrucciones de descarga de esa carpeta).
2. Actualizar en `capas/NN_nombre/capa.yaml` la fecha de corte (`fuente.fecha_corte`) y la versión.
3. Correr:
   ```
   python capas/NN_nombre/procesar.py
   python herramientas/validar_todo.py
   ```
4. Revisar el resultado en `capas/NN_nombre/salida/`.
5. Abrir un *pull request* con una descripción corta: qué cambió, de qué fuente y con qué fecha.

## Crear una capa nueva

1. Copiar `capas/_plantilla/` a `capas/NN_nombre/`. El número indica el orden: una capa solo puede usar capas de número menor.
2. Llenar `capa.yaml`.
3. Escribir `procesar.py` y `validar.py` a partir de la plantilla.
4. Agregar la capa a la publicación que corresponda en `publicaciones/`.

## Reglas

- Nada se edita a mano en `salida/`: todo sale de `procesar.py`.
- Las uniones entre capas se hacen solo por las llaves de `esquema/llaves.md`.
- Los nombres de columnas van en mayúsculas, sin tildes, con guion bajo (`DIST_POL_COD`).
- Cada nivel territorial lleva también un campo "código - nombre" (por ejemplo `CANTON_NOMBRE` = `101 - SAN JOSE`) para que las listas queden ordenadas.
- Archivos de salida: CSV en UTF-8 y GeoJSON en WGS84 (EPSG:4326). Ningún archivo de más de 50 MB.
- No se suben datos de personas individuales ni datos con licencia de terceros que no permita publicarlos.

## Validaciones automáticas

Cada *pull request* ejecuta `herramientas/validar_todo.py`, que revisa:

- que cada capa tenga su `capa.yaml` completo;
- que corran los `validar.py` de cada capa;
- que ningún archivo supere el tamaño máximo;
- que las publicaciones solo nombren capas que existen.
