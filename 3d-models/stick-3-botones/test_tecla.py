#!/usr/bin/env python3
"""Prueba 2 · una tecla (la de arriba): cupón de la cara con su collar y sus nervios guía, cupón de la placa
de switches y una tecla, cada uno en su orientación de impresión.

[ ] El switch hace clic en la placa y no se sale al pulsar
[ ] La tecla entra en el vástago sin rajarlo
[ ] La tecla no baila a los lados ni roza el brocal al bajar y al subir
[ ] A fondo (4 mm) la tecla queda enrasada y no toca nada antes que el switch
[ ] La hendidura se nota con el pulgar; el canto no molesta
"""
import generate_stl as g
from pruebas import exportar


def main() -> None:
    z = g.TECLAS[0][2]
    corte = g.caja(-13, 13, g.Y_PLACA0, g.FONDO + 1, z - 11.6, z + 11.6)
    cara = g.make_frontal().intersect(corte)
    cara = cara.solids(cq_mayor()).translate((0, 0, -z)).rotate((0, 0, 0), (1, 0, 0), -90)
    placa = g.make_placa().intersect(g.caja(-13, 13, 0, 40, z - 10.6, z + 10.6)).translate((0, 0, -z))
    placa = placa.rotate((0, 0, 0), (1, 0, 0), -90)
    tecla = g.make_tecla().rotate((0, 0, 0), (1, 0, 0), 90)
    exportar("test_tecla", [cara, placa, tecla])


def cq_mayor():
    """Selector: el sólido de más volumen (descarta virutas que deje el corte)."""
    import cadquery as cq

    class Mayor(cq.Selector):
        def filter(self, objetos):
            return [max(objetos, key=lambda s: s.Volume())]

    return Mayor()


if __name__ == "__main__":
    main()
