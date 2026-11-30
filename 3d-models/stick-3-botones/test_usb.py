#!/usr/bin/env python3
"""Prueba 3 · placa y USB-C: los 30 mm de abajo de la trasera (tapa con la ventana, cuna de la
RP2040-Zero, primer par de ganchos) y los 22 mm de abajo de la frontal (pisador del USB-C), que
cierran entre sí deslizando 8 mm contra la tapa de abajo.

[ ] La placa cae en la cuna sin forzar y sin juego lateral
[ ] El receptáculo queda centrado en la ventana, con aire alrededor (0,3 mm)
[ ] La frontal baja desplazada, se desliza hasta la tapa y el pisador aprieta el USB-C sin juego
[ ] El cable (con su capuchón) entra a fondo y el Mac reconoce la placa
[ ] Al enchufar, desenchufar y tirar del cable de lado, la placa no se mueve ni se parten los topes
"""
import generate_stl as g
from pruebas import exportar


def main() -> None:
    tras = g.make_trasera().intersect(g.caja(-40, 40, -1, g.FONDO + 1, -1.0, 30.0))
    fron = g.make_frontal().intersect(g.caja(-40, 40, -1, g.FONDO + 1, -1.0, 22.0))
    exportar("test_usb", [tras.rotate((0, 0, 0), (1, 0, 0), 90), fron.rotate((0, 0, 0), (1, 0, 0), -90)])


if __name__ == "__main__":
    main()
