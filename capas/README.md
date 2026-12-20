# Capas

Cada carpeta `NN_nombre/` es una capa. El número indica el orden de construcción: una capa solo puede usar capas de número menor.

`_plantilla/` es el punto de partida para crear una capa nueva (ver [`CONTRIBUIR.md`](../CONTRIBUIR.md)). Las carpetas que empiezan con `_` no son capas y la validación las ignora.

| Capa | Estado |
|---|---|
| `00_geografia` | Validada (v1.1): incluye los 2130 distritos electorales |
| `10_tse` | Validada (v1.0); falta agregar los poblados del Decreto 9-2025 |
| `15_tse_perfil` | Validada (v1.1) |
| `20_censo` | Validada (v1.0) |
| `30_servicios` | Validada (v1.2) |
| `50_estimaciones_territoriales` | Validada (v1.0), estimación propia |

Las capas de establecimientos farmacéuticos (`40_colfar`, `60_estimaciones_farmacias`) no forman parte de este repositorio: usan datos de uso restringido y viven solo en ediciones privadas.
