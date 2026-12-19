"""Convierte la fuente de la capa en sus archivos de salida.

Copiar a capas/NN_nombre/procesar.py y completar. Reglas:
- Lee solo de fuente/ y de las salidas de capas de número menor.
- Escribe solo en salida/.
- No requiere pasos manuales: correr este archivo debe bastar.
"""
from pathlib import Path

CAPA = Path(__file__).resolve().parent
FUENTE = CAPA / "fuente"
SALIDA = CAPA / "salida"
CAPAS = CAPA.parent


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    # 1. Leer la fuente, por ejemplo:
    #    import pandas as pd
    #    df = pd.read_excel(FUENTE / "archivo_original.xlsx", dtype=str)
    # 2. Limpiar, codificar y unir por las llaves de esquema/llaves.md.
    # 3. Guardar:
    #    df.to_csv(SALIDA / "tabla.csv", index=False, encoding="utf-8")
    raise SystemExit("Plantilla: completar procesar.py para esta capa.")


if __name__ == "__main__":
    main()
