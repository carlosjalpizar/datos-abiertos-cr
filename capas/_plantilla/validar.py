"""Comprobaciones de la capa. Termina con error si algo no cuadra.

Copiar a capas/NN_nombre/validar.py y completar. Ejemplos de comprobaciones:
- la cantidad de filas esperada (p. ej. 492 distritos);
- que la llave no se repita ni venga vacía;
- que los totales coincidan con la fuente (p. ej. población nacional);
- que toda llave exista en la capa de la que depende.
"""
from pathlib import Path

CAPA = Path(__file__).resolve().parent
SALIDA = CAPA / "salida"

errores: list[str] = []


def comprobar(condicion: bool, mensaje: str) -> None:
    if not condicion:
        errores.append(mensaje)


def main() -> None:
    # Ejemplo:
    # import csv
    # filas = list(csv.DictReader(open(SALIDA / "tabla.csv", encoding="utf-8")))
    # comprobar(len(filas) == 492, f"Se esperaban 492 filas y hay {len(filas)}")
    # llaves = [f["DIST_POL_COD"] for f in filas]
    # comprobar(len(set(llaves)) == len(llaves), "DIST_POL_COD repetido")
    if errores:
        raise SystemExit("\n".join(errores))
    print(f"{CAPA.name}: validación correcta")


if __name__ == "__main__":
    main()
