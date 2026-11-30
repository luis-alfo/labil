#!/usr/bin/env python3
"""Prueba 1 · cierre sin tornillos: el tramo z = 24…74 de las dos carcasas (lengüeta, aleta y dos pares
de ganchos).

[ ] La frontal baja desplazada 6 mm y se desliza con la mano hasta un «clic»
[ ] Cerrada no se abre tirando ni agitando, y no baila
[ ] Con la uña (o un destornillador plano) en la muesca, la lengüeta cede ~1 mm y se abre
[ ] Tras 20 aperturas no hay marcas blancas en la raíz de la lengüeta ni en los ganchos
"""
import generate_stl as g
from pruebas import exportar


def main() -> None:
    tramo = g.caja(-40, 40, -1, g.FONDO + 1, 24.0, 74.0)
    tras = g.make_trasera().intersect(tramo).rotate((0, 0, 0), (1, 0, 0), 90)
    fron = g.make_frontal().intersect(tramo).rotate((0, 0, 0), (1, 0, 0), -90)
    exportar("test_cierre", [tras, fron])


if __name__ == "__main__":
    main()
