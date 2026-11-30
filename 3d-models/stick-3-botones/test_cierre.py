#!/usr/bin/env python3
"""Prueba 1 · cierre sin tornillos: el tramo de arriba (z = 52…96) de las dos carcasas, con la lengüeta
entera (37 mm), el tapón con su ranura de apertura, la tapa de arriba y dos pares de ganchos.
Sin la tapa de abajo, en la prueba la frontal no tiene tope al final: se para con el clic de la traba.

[ ] La frontal baja desplazada 8 mm (los dientes entran por las ranuras de las paredes) y se desliza
    con la mano hasta el clic
[ ] Cerrada no se abre tirando ni agitando, no baila y no se mueve de lado (escalón de las paredes)
[ ] Con un destornillador plano en la ranura de la tapa de arriba, girándolo, la lengüeta baja ~1 mm
    y la frontal sale deslizando hacia arriba
[ ] Tras 20 aperturas no hay marcas blancas en la raíz de la lengüeta ni en los ganchos
"""
import generate_stl as g
from pruebas import exportar

Z0 = 52.0


def main() -> None:
    tramo = g.caja(-40, 40, -1, g.FONDO + 1, Z0, g.LARGO + 1)
    tras = g.make_trasera().intersect(tramo).rotate((0, 0, 0), (1, 0, 0), 90)
    fron = g.make_frontal().intersect(tramo).rotate((0, 0, 0), (1, 0, 0), -90)
    exportar("test_cierre", [tras, fron])


if __name__ == "__main__":
    main()
