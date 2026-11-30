#!/usr/bin/env python3
"""Stick de 3 botones — modelo paramétrico (CadQuery).

    uv run --python 3.11 --with cadquery --with trimesh --with manifold3d \
        3d-models/stick-3-botones/generate_stl.py

Mando fino de mano con 3 switches Cherry MX en columna para el pulgar; también funciona tumbado.
Radios del design system LG Señal («casi rectos»), por proporción: 4 en el cuerpo, 2 en las teclas.
Sin tornillos: la frontal se desliza 8 mm sobre la trasera y la traba una lengüeta.

Piezas:
    trasera   espalda plana (la que apoya en la mesa), cuna de la RP2040-Zero y ventana USB-C,
              ganchos de cierre, lengüeta de traba y costillas que sujetan la placa de switches
    frontal   cara de las teclas: collares con nervios guía, asiento de la placa, enganches,
              tapón de traba (extremo de arriba) y pisador sobre el USB-C
    placa     chapa de los 3 switches (queda atrapada entre las dos carcasas)
    tecla     keycap bajo de lados rectos con hendidura cóncava (× 3)

Ejes (mm): x = ancho, y = fondo (0 = espalda, FONDO = cara de las teclas),
z = a lo largo del stick (0 = USB).

Escribe los STL (en orientación de impresión) junto a este archivo, los GLB en docs/models/
y comprueba mallas, intersecciones, recorrido, montaje, cable y resistencia.
El .3mf de la A1 lo escribe placa_a1.py y los PNG, renders.py (no corren en CI).
"""
from __future__ import annotations

import math
import sys
import time
from functools import lru_cache
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

AQUI = Path(__file__).resolve().parent
WEB = AQUI.parents[1] / "docs" / "models"

# ───────────────────────── parámetros (mm) ─────────────────────────
ANCHO = 32.0            # x (8 × la rejilla de 4)
FONDO = 28.0            # y: espalda → cara de las teclas (7 × 4)
LARGO = 88.0            # z (22 × 4)
RADIO = 4.0             # radius-2 de LG Señal («paneles»): las cuatro aristas largas
CANTO = 1.0             # chaflán de los dos extremos

PARED = 2.4             # paredes laterales, cara y extremos
SUELO = 2.0             # espalda (la lengüeta de traba sale de aquí)
Y_CORTE = 11.5          # plano de unión trasera / frontal

# Teclas y switches. Cotas relativas a la cara superior de la placa de switches («w»).
Z_TECLA = 20.0          # centro de la tecla de abajo
PASO = 22.0             # entre centros (18 de tecla + 4 de la rejilla)
TECLA = 18.0            # lado de la tecla (como un 1u de teclado)
TECLA_R = 2.0           # radius-1 de LG Señal («controles»)
TECLA_PARED = 1.25
TECLA_W0 = 6.8          # canto inferior de la tecla en reposo (como el NCH Accept)
TECLA_W1 = 13.8         # canto superior en reposo
TECLA_TECHO = 11.4      # cara inferior del techo
HUNDIDO = 0.9           # profundidad de la hendidura del pulgar
RECORRIDO = 4.0         # MX
POSTE_D = 5.5
CRUZ_L, CRUZ_A, CRUZ_F = 4.15, 1.35, 4.0   # hueco en cruz del vástago (probado en el NCH Accept)
HOLG_BROCAL = 1.0       # tecla ↔ boca (lección del Accept: ≥ 1,0 para que no roce)
HOLG_GUIA = 0.30        # tecla ↔ nervio guía (4 por tecla). 1.0 los deja sin efecto
BROCAL_W = 9.8          # cara del stick sobre la placa: la tecla asoma 4,0 y a fondo queda enrasada
COLLAR = 1.6            # pared del collar de cada tecla

SW_HUECO = 14.1         # hueco MX en la placa
PLACA_T = 3.0           # grosor de la placa
PLACA_CHAPA = 1.5       # chapa alrededor del switch (rebaje por debajo)
PLACA_REBAJE = 18.0
PLACA_MEDIO = 9.8       # semiancho de la placa
HOLG_PLACA = 0.2

# RP2040-Zero (STEP oficial de Waveshare), debajo de las teclas
PCB_L, PCB_A, PCB_T = 23.5, 18.0, 1.1
PCB_HOLG = 0.15         # holgura lateral por lado
PCB_Y = 3.2             # cara inferior del PCB (1,2 de aire para los componentes de abajo)
PCB_Z0 = 1.4            # canto USB del PCB = grosor de la pared inferior
USB_VUELA = 1.2         # el receptáculo sobresale del PCB
USB_CY = 1.17           # eje del USB-C sobre la cara superior del PCB
USB_TOP = 3.25          # techo del USB-C sobre la cara superior del PCB
USB_VENT_A, USB_VENT_H = 10.2, 4.8

# Cierre sin tornillos
DESLIZA = 8.0           # la frontal baja desplazada +8 mm en z y se desliza hacia el USB
GANCHOS_Z = (15.0, 40.0, 70.0)    # un par en cada z; el de arriba lleva además el tope
GANCHO_B, GANCHO_L = 2.4, 7.0     # sección del vástago (x) y largo (z)
GANCHO_VAST, GANCHO_PUNTA = 12.0, 13.3   # cara exterior del vástago y punta del diente (x)
GANCHO_Y = 12.4         # arranque del diente (45°)
GANCHO_HOLG = 0.15      # holgura vertical diente ↔ enganche
LENG_Z0, LENG_Z1 = 63.0, 85.2     # lengüeta de traba: raíz y punta
LENG_A, LENG_RANURA = 8.0, 0.8
DIENTE_Z, DIENTE_L, DIENTE_H = 83.35, 1.6, 1.2
TAPON_A, TAPON_Z0, TAPON_Y = 10.0, 81.6, 2.2   # tapón de la frontal que cierra el extremo de arriba

DENSIDAD = 1.26         # g/cm³ PLA
E_PLA = 3300.0          # MPa

# ───────────────────────── derivados ─────────────────────────
Y_PLACA1 = FONDO - BROCAL_W          # cara superior de la placa (y)
Y_PLACA0 = Y_PLACA1 - PLACA_T        # cara inferior
TECLAS = [("arriba", 0.0, Z_TECLA + 2 * PASO), ("medio", 0.0, Z_TECLA + PASO), ("abajo", 0.0, Z_TECLA)]
USB_Y = PCB_Y + PCB_T + USB_CY
PCB_MEDIO = PCB_A / 2 + PCB_HOLG
APERTURA = TECLA + 2 * HOLG_BROCAL
X_PARED = ANCHO / 2 - PARED          # cara interior de las paredes laterales
APOYO = ANCHO / 2 - RADIO + RADIO * (math.sqrt(2) - 1)   # semiancho plano de espalda y cara
PLACA_Z0 = Z_TECLA - 10.0
PLACA_Z1 = Z_TECLA + 2 * PASO + 10.0


# ───────────────────────── utilidades ─────────────────────────
def caja(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def prisma_y(puntos, y0, y1) -> cq.Workplane:
    """Polígono (x, z) extruido de y0 a y1."""
    v = [cq.Vector(x, y0, z) for x, z in puntos]
    w = cq.Wire.makePolygon(v, close=True)
    return cq.Workplane("XY").add(cq.Solid.extrudeLinear(w, [], cq.Vector(0, y1 - y0, 0)))


def prisma_z(puntos, z0, z1) -> cq.Workplane:
    """Polígono (x, y) extruido de z0 a z1."""
    return cq.Workplane("XY").workplane(offset=z0).polyline(puntos).close().extrude(z1 - z0)


def redondeado(x, z, lado_x, lado_z, r, y0, y1) -> cq.Workplane:
    b = caja(x - lado_x / 2, x + lado_x / 2, y0, y1, z - lado_z / 2, z + lado_z / 2)
    return b.edges("|Y").fillet(r) if r > 0 else b


def cil_y(x, z, d, y0, y1) -> cq.Workplane:
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def unir(base, *otras):
    for o in otras:
        base = base.union(o)
    return base


# ───────────────────────── cuerpo ─────────────────────────
def seccion() -> cq.Wire:
    """Sección (x, y): rectángulo de radio RADIO cuyas esquinas arrancan a 45° desde la cara plana,
    para que las dos carcasas se impriman sin soportes."""
    w, r, k = ANCHO / 2, RADIO, math.sqrt(0.5)
    cx, cy0, cy1 = w - r, r, FONDO - r
    v = lambda x, y: cq.Vector(x, y, 0)
    p45b = (cx + r * k, cy0 - r * k)
    p45a = (cx + r * k, cy1 + r * k)
    e = []
    for s in (1, -1):
        arco = lambda a, b, c: cq.Edge.makeThreePointArc(v(s * a[0], a[1]), v(s * b[0], b[1]), v(s * c[0], c[1]))
        recta = lambda a, b: cq.Edge.makeLine(v(s * a[0], a[1]), v(s * b[0], b[1]))
        c, sn = math.cos(math.pi / 8), math.sin(math.pi / 8)
        e += [recta((APOYO, 0), p45b), arco(p45b, (cx + r * c, cy0 - r * sn), (w, cy0)), recta((w, cy0), (w, cy1)),
              arco((w, cy1), (cx + r * c, cy1 + r * sn), p45a), recta(p45a, (APOYO, FONDO))]
    e += [cq.Edge.makeLine(v(APOYO, 0), v(-APOYO, 0)), cq.Edge.makeLine(v(APOYO, FONDO), v(-APOYO, FONDO))]
    return cq.Wire.assembleEdges(e)


@lru_cache(None)
def exterior() -> cq.Workplane:
    s = cq.Solid.extrudeLinear(seccion(), [], cq.Vector(0, 0, LARGO))
    return cq.Workplane("XY").add(s).faces(">Z or <Z").chamfer(CANTO)


@lru_cache(None)
def cavidad() -> cq.Workplane:
    x, y0, y1, c = X_PARED, SUELO, FONDO - PARED, 0.8
    pts = [(-x + c, y0), (x - c, y0), (x, y0 + c), (x, y1 - c), (x - c, y1), (-x + c, y1), (-x, y1 - c), (-x, y0 + c)]
    return prisma_z(pts, PARED, LARGO - PARED)


@lru_cache(None)
def cascara() -> cq.Workplane:
    return exterior().cut(cavidad())


# ───────────────────────── placa de switches ─────────────────────────
def contorno_placa(h: float, y0: float, y1: float) -> cq.Workplane:
    """Contorno de la placa crecido h."""
    largo = PLACA_Z1 - PLACA_Z0
    return redondeado(0, (PLACA_Z0 + PLACA_Z1) / 2, 2 * (PLACA_MEDIO + h), largo + 2 * h, 2.0 + h, y0, y1)


@lru_cache(None)
def make_placa() -> cq.Workplane:
    p = contorno_placa(0.0, Y_PLACA0, Y_PLACA1)
    for _, x, z in TECLAS:
        p = p.cut(caja(x - PLACA_REBAJE / 2, x + PLACA_REBAJE / 2, Y_PLACA0 - 1, Y_PLACA1 - PLACA_CHAPA,
                       z - PLACA_REBAJE / 2, z + PLACA_REBAJE / 2))
        p = p.cut(caja(x - SW_HUECO / 2, x + SW_HUECO / 2, Y_PLACA0 - 1, Y_PLACA1 + 1,
                       z - SW_HUECO / 2, z + SW_HUECO / 2))
    return p


# ───────────────────────── tecla ─────────────────────────
@lru_cache(None)
def make_tecla() -> cq.Workplane:
    """Tecla centrada en (x, z) = (0, 0), con «y» en su posición de reposo."""
    y0, y1 = Y_PLACA1 + TECLA_W0, Y_PLACA1 + TECLA_W1
    t = redondeado(0, 0, TECLA, TECLA, TECLA_R, y0, y1)
    t = t.faces(">Y").edges().chamfer(0.4)
    int_l = TECLA - 2 * TECLA_PARED
    t = t.cut(redondeado(0, 0, int_l, int_l, TECLA_R - 0.8, y0 - 1, Y_PLACA1 + TECLA_TECHO))
    t = t.union(cil_y(0, 0, POSTE_D, y0, Y_PLACA1 + TECLA_TECHO + 0.3))
    for a, c in ((CRUZ_L, CRUZ_A), (CRUZ_A, CRUZ_L)):
        t = t.cut(caja(-a / 2, a / 2, y0 - 1, y0 + CRUZ_F, -c / 2, c / 2))
    # hendidura esférica del pulgar: radio del casquete en el borde 8,2
    r_h = 8.2
    radio = (r_h ** 2 + HUNDIDO ** 2) / (2 * HUNDIDO)
    esfera = cq.Solid.makeSphere(radio, cq.Vector(0, y1 - HUNDIDO + radio, 0),
                                 cq.Vector(0, 1, 0), angleDegrees1=-90, angleDegrees2=90, angleDegrees3=360)
    return t.cut(cq.Workplane("XY").add(esfera))


def teclas_montadas(hundida: float = 0.0):
    return [(n, make_tecla().translate((x, -hundida, z))) for n, x, z in TECLAS]


# ───────────────────────── cierre ─────────────────────────
def gancho(z: float, lado: int) -> cq.Workplane:
    xv, xp = GANCHO_VAST, GANCHO_PUNTA
    xi = xv - GANCHO_B
    a = xp - xv                       # vuelo del diente
    yd = GANCHO_Y
    pts = [(xi, SUELO - 0.2), (xv, SUELO - 0.2), (xv, yd), (xp, yd + a), (xp, yd + a + 0.6),
           (xp - 0.6, yd + a + 1.2), (xi, yd + a + 1.2)]
    pts = [(lado * x, y) for x, y in pts]
    return prisma_z(pts, z - GANCHO_L / 2, z + GANCHO_L / 2)


def tope(lado: int) -> cq.Workplane:
    """Resalte en el par de ganchos de arriba: ahí para la frontal al cerrar."""
    z = GANCHOS_Z[-1] - GANCHO_L / 2
    x0, x1 = sorted((lado * (GANCHO_VAST - GANCHO_B), lado * 13.1))
    return caja(x0, x1, SUELO - 0.2, GANCHO_Y + 0.8, z - 1.6, z + 0.05)


def enganche(z: float, lado: int) -> cq.Workplane:
    """Cuña de la frontal que queda por debajo del diente (cara a 45°, sin soportes)."""
    x0, x1 = GANCHO_VAST + 0.4, X_PARED + 0.6
    cara = lambda x: GANCHO_Y + (x - GANCHO_VAST) - GANCHO_HOLG * math.sqrt(2)
    pts = [(x0, Y_CORTE), (x1, Y_CORTE), (x1, cara(x1)), (x0, cara(x0))]
    pts = [(lado * x, y) for x, y in pts]
    l = GANCHO_L / 2 - 0.1
    return prisma_z(pts, z - l, z + l).intersect(exterior())


def diente_traba() -> cq.Workplane:
    """Diente de la lengüeta (cara vertical hacia la aleta; rampa del otro lado)."""
    y0, y1 = SUELO - 0.1, SUELO + DIENTE_H
    z0, z1 = DIENTE_Z, DIENTE_Z + DIENTE_L
    s = cq.Workplane("YZ").workplane(offset=-LENG_A / 2 + 0.6).polyline(
        [(y0, z0), (y1, z0), (y1, z1 - 0.9), (y1 - 0.9, z1), (y0, z1)]).close().extrude(LENG_A - 1.2)
    return s


def ranura_lengueta() -> cq.Workplane:
    """Corte en U de la lengüeta y muesca para la uña en el extremo de arriba."""
    m, g = LENG_A / 2, LENG_RANURA
    cortes = [caja(s * m - g / 2, s * m + g / 2, -1, SUELO + 0.01, LENG_Z0, LENG_Z1 + g) for s in (-1, 1)]
    cortes.append(caja(-m - g / 2, m + g / 2, -1, SUELO + 0.01, LENG_Z1, LENG_Z1 + g))
    cortes += [cil_y(s * m, LENG_Z0, 1.8, -1, SUELO + 0.01) for s in (-1, 1)]   # raíz redondeada
    cortes.append(caja(-3.5, 3.5, -1, 1.4, LENG_Z1 + 0.4, LARGO + 1))           # muesca
    return unir(cortes[0], *cortes[1:])


# ───────────────────────── trasera ─────────────────────────
def cuna_placa() -> cq.Workplane:
    piezas = []
    z_fin = PCB_Z0 + PCB_L + 0.2
    alto = PCB_Y + PCB_T + 0.6
    for s in (-1, 1):
        a, b = sorted((s * 7.4, s * (PCB_MEDIO + 0.8)))
        piezas.append(caja(a, b, SUELO - 0.2, PCB_Y, PCB_Z0, z_fin))                       # apoyo del canto
        a, b = sorted((s * PCB_MEDIO, s * (PCB_MEDIO + 0.8)))
        piezas.append(caja(a, b, SUELO - 0.2, alto, PCB_Z0, z_fin))                        # guía lateral
        a, b = sorted((s * 6.8, s * (PCB_MEDIO + 0.8)))
        piezas.append(caja(a, b, SUELO - 0.2, alto, z_fin, z_fin + 3.0))                   # tope de esquina
    return unir(piezas[0], *piezas[1:])


def costillas_placa() -> cq.Workplane:
    """Sujetan la placa de switches contra la frontal, a los lados de los switches."""
    y1 = Y_PLACA0 - 0.08
    c = []
    for s in (-1, 1):
        a, b = sorted((s * PCB_MEDIO, s * (PCB_MEDIO + 0.8)))
        c.append(caja(a, b, SUELO - 0.2, y1, 11.5, 15.5))                                  # sobre la cuna
        a, b = sorted((s * 7.4, s * 9.7))
        for z in (31.0, 53.0, 73.0):
            c.append(caja(a, b, SUELO - 0.2, y1, z - 2.0, z + 2.0))
    return unir(c[0], *c[1:])


@lru_cache(None)
def make_trasera() -> cq.Workplane:
    b = cascara().intersect(caja(-40, 40, -1, Y_CORTE, -1, LARGO + 1))
    # paso del tapón de la frontal por el extremo de arriba
    b = b.cut(caja(-TAPON_A / 2 - 0.2, TAPON_A / 2 + 0.2, SUELO, Y_CORTE + 0.1, TAPON_Z0 - 0.2, LARGO + 1))
    # pared inferior de 1,4 junto a la placa
    b = b.cut(caja(-PCB_MEDIO, PCB_MEDIO, SUELO, Y_CORTE + 0.1, PCB_Z0, PARED + 0.1))
    b = b.union(cuna_placa().intersect(exterior()))
    b = b.union(costillas_placa())
    for z in GANCHOS_Z:
        for s in (-1, 1):
            b = b.union(gancho(z, s))
    for s in (-1, 1):
        b = b.union(tope(s))
    b = b.cut(ranura_lengueta()).union(diente_traba())
    ventana = (cq.Workplane("XY").workplane(offset=-1)
               .center(0, USB_Y).rect(USB_VENT_A, USB_VENT_H).extrude(PCB_Z0 + 1.01)
               .edges("|Z").fillet(1.2))
    return b.cut(ventana)


# ───────────────────────── frontal ─────────────────────────
def bloque_teclas() -> cq.Workplane:
    """Collares de las teclas y asiento de la placa (cuelgan de la cara)."""
    bloque = contorno_placa(1.2, Y_PLACA0, FONDO - PARED + 0.1)
    for _, x, z in TECLAS:
        bloque = bloque.union(redondeado(x, z, APERTURA + 2 * COLLAR, APERTURA + 2 * COLLAR, 4.0,
                                         Y_PLACA1, FONDO - PARED + 0.1))
    return bloque.cut(contorno_placa(HOLG_PLACA, Y_PLACA0 - 1, Y_PLACA1))


def nervios_guia(x: float, z: float) -> cq.Workplane:
    """Cuatro nervios redondeados en la boca de cada tecla: frenan el cabeceo sin rozar paredes."""
    r = 0.8
    sale = HOLG_BROCAL - HOLG_GUIA
    d = APERTURA / 2 + r - sale
    y0, y1 = Y_PLACA1 + 3.0, FONDO - 0.8
    nervios = []
    for dx, dz in ((d, 0), (-d, 0), (0, d), (0, -d)):
        c = cil_y(x + dx, z + dz, 2 * r, y0, y1)
        nervios.append(c.faces(">Y").chamfer(0.6))
    return unir(nervios[0], *nervios[1:])


@lru_cache(None)
def make_frontal() -> cq.Workplane:
    f = cascara().intersect(caja(-40, 40, Y_CORTE, FONDO + 1, -1, LARGO + 1))
    f = f.union(bloque_teclas())
    for _, x, z in TECLAS:
        f = f.cut(redondeado(x, z, APERTURA, APERTURA, TECLA_R + HOLG_BROCAL, Y_PLACA1, FONDO + 1))
    for _, x, z in TECLAS:
        f = f.union(nervios_guia(x, z))
    for z in GANCHOS_Z:
        for s in (-1, 1):
            f = f.union(enganche(z, s))
    # tapón de traba: cierra el extremo de arriba y aloja el diente de la lengüeta
    tapon = exterior().intersect(caja(-TAPON_A / 2, TAPON_A / 2, TAPON_Y, Y_CORTE + 0.1, TAPON_Z0, LARGO + 1))
    tapon = tapon.union(caja(-TAPON_A / 2, TAPON_A / 2, Y_CORTE, FONDO - PARED + 0.1, TAPON_Z0, LARGO - PARED + 0.1))
    tapon = tapon.cut(caja(-LENG_A / 2 - 0.4, LENG_A / 2 + 0.4, TAPON_Y - 0.1, SUELO + DIENTE_H + 0.25,
                           DIENTE_Z - 0.15, DIENTE_Z + DIENTE_L + 0.25))
    f = f.union(tapon)
    # pisador único sobre la carcasa metálica del USB-C (los cantos del PCB, libres para los cables)
    y_usb = PCB_Y + PCB_T + USB_TOP
    pisa = caja(-4, 4, y_usb + 0.15, FONDO - PARED + 0.1, 3.0, 7.0).edges("|X and <Y").chamfer(0.6)
    return f.union(pisa)


# ───────────────────────── envolventes (no se imprimen) ─────────────────────────
def switch_mx(hundido: float = 0.0):
    """Envolvente simplificada de un Cherry MX en (0, 0): (cuerpo fijo, vástago móvil)."""
    p = Y_PLACA1
    cuerpo = caja(-6.98, 6.98, p - 5.0, p, -6.98, 6.98)
    cuerpo = cuerpo.union(caja(-7.8, 7.8, p, p + 1.0, -7.8, 7.8))
    alto = cq.Solid.makeLoft([
        cq.Wire.makePolygon([cq.Vector(sx * 7.3, p + 1.0, sz * 7.3) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))], close=True),
        cq.Wire.makePolygon([cq.Vector(sx * 5.8, p + 6.6, sz * 6.0) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))], close=True),
    ], True)
    cuerpo = cuerpo.union(cq.Workplane("XY").add(alto))
    cuerpo = cuerpo.cut(cil_y(0, 0, 7.0, p + 2.4, p + 7))
    pines = caja(-5.5, 5.5, p - 8.3, p - 5.0, -6.0, 6.0)
    cuerpo = cuerpo.union(pines)
    vast = caja(-2.0, 2.0, p + 6.8 - hundido, p + 10.4 - hundido, -0.6, 0.6).union(
        caja(-0.6, 0.6, p + 6.8 - hundido, p + 10.4 - hundido, -2.0, 2.0))
    return cuerpo, vast


def switches():
    c, _ = switch_mx()
    s = [c.translate((x, 0, z)) for _, x, z in TECLAS]
    return unir(s[0], *s[1:])


def placa_rp2040() -> cq.Workplane:
    """Envolvente de la RP2040-Zero según el STEP oficial (x_stick = x_step − 9, z desde el USB)."""
    zu = PCB_Z0
    top = PCB_Y + PCB_T
    p = caja(-PCB_A / 2, PCB_A / 2, PCB_Y, top, zu, zu + PCB_L)
    usb = caja(-4.8, 4.8, PCB_Y + 0.2, top + USB_TOP, zu - USB_VUELA, zu + 6.2).edges("|Z").fillet(1.3)
    chip = caja(-3.6, 3.6, PCB_Y - 1.0, PCB_Y, zu + 8.5, zu + 15.7)
    botones = [caja(s * 6.0 - 1.55, s * 6.0 + 1.55, top, top + 2.5, zu + 13.6, zu + 18.4) for s in (-1, 1)]
    return unir(p, usb, chip, *botones)


def capuchon() -> cq.Workplane:
    """Capuchón grande de un cable USB-C (15 × 9, como el nicho del Accept)."""
    return caja(-7.5, 7.5, USB_Y - 4.5, USB_Y + 4.5, -25.0, 0.0)


# ───────────────────────── comprobaciones ─────────────────────────
def volumen_comun(a: cq.Workplane, b: cq.Workplane) -> float:
    s = a.val().intersect(b.val())
    return sum(x.Volume() for x in s.Solids())


def malla(wp: cq.Workplane, tol=0.03, ang=0.2) -> trimesh.Trimesh:
    v, t = wp.val().tessellate(tol, ang)
    m = trimesh.Trimesh(np.array([[p.x, p.y, p.z] for p in v]), np.array(t), process=False)
    m.merge_vertices(digits_vertex=4)
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    return m


def para_imprimir() -> dict[str, cq.Workplane]:
    """Cada pieza en su orientación de impresión, apoyada en z = 0 y centrada."""
    tras = make_trasera().rotate((0, 0, 0), (1, 0, 0), 90)          # espalda en la cama
    fron = make_frontal().rotate((0, 0, 0), (1, 0, 0), -90)         # cara en la cama
    plac = make_placa().rotate((0, 0, 0), (1, 0, 0), -90)           # cara superior en la cama
    tec = make_tecla().rotate((0, 0, 0), (1, 0, 0), 90)             # canto inferior en la cama, hendidura arriba
    out = {}
    for n, p in (("trasera", tras), ("frontal", fron), ("placa", plac), ("tecla", tec)):
        bb = p.val().BoundingBox()
        out[n] = p.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))
    return out


def comprobar() -> list[str]:
    fallos: list[str] = []

    def ok(cond, texto):
        print(("  ✓ " if cond else "  ✗ ") + texto)
        if not cond:
            fallos.append(texto)

    tras, fron, plac = make_trasera(), make_frontal(), make_placa()
    sw, brd = switches(), placa_rp2040()
    print("Intersecciones en reposo y a fondo (mm³):")
    fijas = {"trasera": tras, "frontal": fron, "placa": plac, "switches": sw, "rp2040": brd}
    nombres = list(fijas)
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            v = volumen_comun(fijas[a], fijas[b])
            ok(v < 0.01, f"{a} ∩ {b}: {v:.3f}")
    for h, estado in ((0.0, "reposo"), (RECORRIDO, "a fondo")):
        peor = {}
        for n, t in teclas_montadas(h):
            for b, p in fijas.items():
                peor[b] = max(peor.get(b, 0.0), volumen_comun(t, p))
            _, x, z = next(k for k in TECLAS if k[0] == n)
            _, vast = switch_mx(h)
            peor["vástago"] = max(peor.get("vástago", 0.0), volumen_comun(t, vast.translate((x, 0, z))))
        ok(max(peor.values()) < 0.01, f"teclas {estado}: máx {max(peor.values()):.3f} contra " + ", ".join(peor))
    ts = [t for _, t in teclas_montadas()]
    ok(all(volumen_comun(ts[i], ts[j]) < 0.01 for i in range(3) for j in range(i + 1, 3)), "tecla ∩ tecla: 0")

    print("Montaje (la frontal baja desplazada y se desliza):")
    movil = unir(fron, plac, sw, *[t for _, t in teclas_montadas()])
    sin_diente = tras.cut(caja(-LENG_A / 2, LENG_A / 2, SUELO + 0.001, 6, DIENTE_Z - 0.2, DIENTE_Z + DIENTE_L + 0.2))
    base = sin_diente.union(brd)
    for dy in (14.0, 10.0, 6.0, 3.0, 1.0, 0.0):
        v = volumen_comun(movil.translate((0, dy, DESLIZA)), base)
        ok(v < 0.05, f"bajando, a {dy:4.1f} mm (desplazada {DESLIZA:.0f}): {v:.3f}")
    for s in (7.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0, 0.0):
        v = volumen_comun(movil.translate((0, 0, s)), base)
        ok(v < 0.05, f"deslizando, faltan {s:3.1f} mm: {v:.3f}")
    pasa = volumen_comun(movil.translate((0, 0, 1.8)), diente_traba())
    ok(pasa > 0.5, f"al final del recorrido el tapón pisa el diente (la lengüeta tiene que ceder): {pasa:.1f}")
    ok(volumen_comun(movil, diente_traba()) < 0.01, "cerrado, la lengüeta vuelve a su sitio (sin tensión)")
    abre = volumen_comun(movil.translate((0, 0, 1.0)), diente_traba())
    ok(abre > 0.5, f"cerrado no retrocede: a 1 mm choca con el diente ({abre:.1f})")
    lev = volumen_comun(movil.translate((0, 1.0, 0)), tras)
    ok(lev > 0.5, f"cerrado no se separa: a 1 mm los enganches chocan con los dientes ({lev:.1f})")
    tope = volumen_comun(movil.translate((0, 0, -0.6)), tras)
    ok(tope > 0.1, f"tope al final del recorrido ({tope:.2f})")

    print("Cable USB-C:")
    cap = capuchon()
    ok(max(volumen_comun(cap, tras), volumen_comun(cap, fron)) < 0.01, "capuchón de 15 × 9 libre contra el extremo")
    boca = PCB_Z0 - USB_VUELA
    ok(0.0 <= boca <= 0.5, f"boca del receptáculo a {boca:.1f} mm de la cara inferior (enchufa a fondo)")
    ok(USB_Y - 4.5 >= 0.5, f"el capuchón queda {USB_Y - 4.5:.1f} mm por encima de la mesa: no levanta el stick")

    print("Tumbado en la mesa:")
    for n, x, z in TECLAS:
        margen = APOYO - abs(x)
        ok(margen > 5 and CANTO < z < LARGO - CANTO, f"tecla {n} (z={z:.0f}): centro {margen:.1f} mm dentro del apoyo plano")
    print(f"  · apoyo plano {2 * APOYO:.1f} × {LARGO - 2 * CANTO:.0f} mm · tecla {TECLA:.0f} mm de ancho")
    print("Pared y cara:")
    ok(APOYO - APERTURA / 2 >= 1.5, f"de la boca de la tecla al canto de la cara: {APOYO - APERTURA / 2:.1f} mm")
    ok(X_PARED - (APERTURA / 2 + COLLAR) >= 1.0, f"collar ↔ pared: {X_PARED - APERTURA / 2 - COLLAR:.1f} mm")
    ok(Y_PLACA1 - 8.3 - (PCB_Y + PCB_T + USB_TOP) >= 2.0,
       f"hueco para soldar entre los pines y el USB-C: {Y_PLACA1 - 8.3 - (PCB_Y + PCB_T + USB_TOP):.1f} mm")
    return fallos


def resistencia() -> None:
    print("Resistencia (PLA, supuestos prudentes: deformación ≤ 2 %, ~45 MPa en capa, ~30 MPa entre capas):")
    L = (DIENTE_Z + DIENTE_L / 2) - LENG_Z0
    h, b = SUELO, LENG_A
    for nombre, y in (("al cerrar / abrir (1,0 mm)", DIENTE_H - (TAPON_Y - SUELO)), ("abriendo de más (2,0 mm)", 2.0)):
        eps = 1.5 * h * y / L ** 2
        f = 3 * E_PLA * (b * h ** 3 / 12) * y / L ** 3
        print(f"  lengüeta, {nombre}: deformación {eps:.2%} · fuerza {f:.1f} N · margen ×{0.02 / eps:.1f}")
    brazo = GANCHO_Y + 1.0 - SUELO
    s = GANCHO_L * GANCHO_B ** 2 / 6
    for f in (10.0, 20.0):
        print(f"  gancho con {f:.0f} N de tirón: {f * brazo / s:.0f} MPa entre capas (6 ganchos: {6 * f:.0f} N en total)")
    print(f"  diente de traba con 30 N de empuje: {30 / ((LENG_A - 1.2) * DIENTE_L):.1f} MPa a cortante")
    labio = DIENTE_Z - 0.15 - TAPON_Z0
    print(f"  labio del tapón con 30 N ({labio:.1f} mm de grueso): "
          f"{30 * DIENTE_H / 2 / (LENG_A * labio ** 2 / 6):.0f} MPa · al tapón en su raíz: "
          f"{30 * (Y_CORTE - SUELO) / (TAPON_A * (LARGO - TAPON_Z0) ** 2 / 6):.0f} MPa")
    chapa = (PLACA_REBAJE - SW_HUECO) / 2
    m = 100 / (4 * SW_HUECO) * chapa
    print(f"  chapa de la placa con 100 N sobre un switch: {6 * m / PLACA_CHAPA ** 2:.0f} MPa")
    vuelo = TECLA / 2 - POSTE_D / 2
    t = TECLA_W1 - TECLA_TECHO - 0.4
    for f in (20.0, 50.0):
        print(f"  techo de la tecla, {f:.0f} N en el borde (sin contar el faldón): {f * vuelo / (TECLA * t ** 2 / 6):.0f} MPa")
    area = 2 * 2.5 * PCB_T
    print(f"  topes del PCB con 20 N al enchufar: {20 / area:.0f} MPa de aplastamiento · "
          f"{10 * (PCB_Y + PCB_T / 2 - SUELO) / (3.15 * 3.0 ** 2 / 6):.0f} MPa en la raíz de cada tope")


# ───────────────────────── web ─────────────────────────
GRIS = (0.27, 0.285, 0.27, 1.0)        # PLA Tough gris
BLANCO = (0.86, 0.86, 0.83, 1.0)
ROJO = (0.53, 0.028, 0.015, 1.0)
PCB_COL = (0.02, 0.09, 0.30, 1.0)
METAL = (0.55, 0.57, 0.60, 1.0)
OSCURO = (0.03, 0.03, 0.035, 1.0)


def glb(piezas, nombre: str, tumbar: bool = False) -> None:
    escena = trimesh.Scene()
    for i, (n, wp, color) in enumerate(piezas):
        m = malla(wp, 0.06, 0.25) if isinstance(wp, cq.Workplane) else wp.copy()
        t = np.eye(4)
        # modelo (x, y, z) → glTF (−x, z, y): sin espejo y con la cara mirando a la cámara
        t[:3, :3] = [[-1, 0, 0], [0, 0, 1], [0, 1, 0]]
        if tumbar:
            t[:3, :3] = [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]
        m.apply_transform(t)
        m.apply_scale(0.001)
        m = trimesh.graph.smooth_shade(m, angle=math.radians(35))
        m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=f"m{i}", baseColorFactor=color, metallicFactor=0.0, roughnessFactor=0.55))
        escena.add_geometry(m, geom_name=f"{n}_{i}", node_name=f"{n}_{i}")
    WEB.mkdir(parents=True, exist_ok=True)
    escena.export(WEB / nombre)


def piezas_montadas(abierto: bool = False):
    d = (lambda p, y: p.translate((0, y, 0))) if abierto else (lambda p, y: p)
    sw_c, sw_v = switch_mx()
    lista = [("trasera", d(make_trasera(), -18), GRIS), ("rp2040", d(placa_rp2040(), -4), PCB_COL),
             ("placa", d(make_placa(), 10), GRIS), ("frontal", d(make_frontal(), 40), GRIS)]
    for n, x, z in TECLAS:
        lista.append((f"switch_{n}", d(sw_c.union(sw_v).translate((x, 0, z)), 20), OSCURO))
        lista.append((f"tecla_{n}", d(make_tecla().translate((x, 0, z)), 58), ROJO if n == "arriba" else BLANCO))
    return lista


def en_placa(piezas: dict) -> list:
    sitios = {"trasera": (-38, 0), "frontal": (0, 0), "placa": (34, 0)}
    lista = [(n, piezas[n].translate((*sitios[n], 0)), GRIS) for n in sitios]
    for i in range(3):
        lista.append(("tecla", piezas["tecla"].translate((60, 23 * (i - 1), 0)), ROJO if i == 0 else BLANCO))
    return lista


def main() -> None:
    t0 = time.time()
    solidos = {"trasera": make_trasera(), "frontal": make_frontal(), "placa": make_placa(), "tecla": make_tecla()}
    print(f"Stick {ANCHO:.0f} × {FONDO:.0f} × {LARGO:.0f} mm · con teclas {Y_PLACA1 + TECLA_W1:.1f} mm de fondo")
    mal = []
    for n, s in solidos.items():
        n_sol = len(s.solids().vals())
        if n_sol != 1 or not s.val().isValid():
            mal.append(f"{n}: {n_sol} sólidos, válido={s.val().isValid()}")
    piezas = para_imprimir()
    print("Piezas (orientación de impresión):")
    total = 0.0
    for n, p in piezas.items():
        m = malla(p)
        m.export(AQUI / f"{n}.stl")
        total += m.volume / 1000 * (3 if n == "tecla" else 1)
        print(f"  {n:8s} {m.extents[0]:6.1f} × {m.extents[1]:6.1f} × {m.extents[2]:5.1f} mm · "
              f"{m.volume / 1000:5.1f} cm³ · estanca: {m.is_volume} · cuerpos: {len(m.split(only_watertight=False))}")
        if not m.is_volume or len(m.split(only_watertight=False)) != 1:
            mal.append(f"{n}: malla no estanca o suelta")
    print(f"  volumen macizo total (con 3 teclas): {total:.1f} cm³")
    mal += comprobar()
    resistencia()

    glb(piezas_montadas(), "stick_3_botones.glb")
    glb(piezas_montadas(abierto=True), "stick_3_botones_abierto.glb")
    tumbado = piezas_montadas()
    glb(tumbado, "stick_3_botones_tumbado.glb", tumbar=True)
    glb(en_placa(piezas), "stick_3_botones_placa.glb")
    (WEB / "version.txt").write_text(f"{int(time.time())}\n")
    print(f"Listo en {time.time() - t0:.0f} s")
    if mal:
        sys.exit("FALLOS:\n  " + "\n  ".join(mal))


if __name__ == "__main__":
    main()
