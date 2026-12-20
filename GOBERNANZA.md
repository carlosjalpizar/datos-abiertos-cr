# Gobernanza

## Propósito

Ofrecer, como datos abiertos, una base organizada de información territorial, demográfica y de servicios de Costa Rica, a partir de fuentes públicas. El proyecto no es fuente oficial ni ejerce funciones de ninguna institución.

## Responsables

| Rol | Quién | Qué hace |
|---|---|---|
| Mantenedor | Carlos Alpízar (@carlosjalpizar) | Aprueba los cambios, publica el tablero y responde consultas. |
| Institución destinataria (propuesta) | Colegio de Farmacéuticos de Costa Rica | Si acepta la donación, designa a sus mantenedores y asume las decisiones del proyecto. |

Si el Colegio acepta el proyecto, este archivo se actualiza con sus mantenedores y el repositorio se transfiere a la cuenta u organización que el Colegio indique.

## Cómo se aprueban los cambios

1. Todo cambio entra por un *pull request*.
2. Las validaciones automáticas deben pasar.
3. Un mantenedor revisa y aprueba.
4. Los cambios de metodología (por ejemplo, el mercado estimado) se documentan en `docs/` antes de aprobarse.

## Principios

- **Fuentes primero:** se usan fuentes oficiales y abiertas; cada dato indica de dónde viene y con qué fecha de corte.
- **Lo oficial y lo propio, separados:** las estimaciones y clasificaciones propias van en su propia capa y se presentan como tales.
- **Reproducible:** cada capa se reconstruye desde su fuente con un solo comando.
- **Privacidad:** no se publican datos de personas individuales.
