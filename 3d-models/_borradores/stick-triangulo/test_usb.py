#!/usr/bin/env python3
"""Prueba 3 · placa y USB-C: los 30 mm inferiores de la trasera, con la cuna de la RP2040-Zero.

[ ] La placa cae en la cuna sin forzar y sin juego lateral
[ ] El conector queda centrado en la ventana
[ ] El cable (con su capuchón) entra a fondo y el Mac reconoce la placa
[ ] Al enchufar y desenchufar, la placa no se mueve ni se parten los topes
"""
import generate_stl as g
from pruebas import exportar


def main() -> None:
    p = g.make_trasera().intersect(g.caja(-40, 40, -1, g.FONDO + 1, -1.0, 30.0))
    exportar("test_usb", [p.rotate((0, 0, 0), (1, 0, 0), 90)])


if __name__ == "__main__":
    main()
