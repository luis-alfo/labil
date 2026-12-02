#!/usr/bin/env python3
"""Stick de 3 botones — modelo paramétrico (CadQuery).

    uv run --python 3.11 --with cadquery --with trimesh --with manifold3d \
        3d-models/stick-3-botones/generate_stl.py

Mando fino de mano con 3 switches Cherry MX en columna para el pulgar; también funciona tumbado.
Las teclas van por encima de la RP2040-Zero (a lo largo del stick), no encima de ella: abajo queda
una zona sin teclas donde va la placa y el stick puede ser 6 mm más fino (22 en vez de 28).
Radios del design system LG Señal («casi rectos»), por proporción: 4 en el cuerpo, 2 en las teclas.
Sin tornillos: la frontal baja desplazada 8 mm, se desliza hacia el USB y la traba una lengüeta.

Piezas:
    trasera   espalda plana (la que apoya en la mesa) y tapa de abajo entera con la ventana USB-C,
              cuna de la RP2040-Zero, 8 ganchos pegados a las paredes, escalón en el canto de las
              paredes, lengüeta de traba y costillas bajo la placa de switches
    frontal   cara de las teclas y tapa de arriba entera: collares con nervios guía, asiento de la
              placa, relleno a los lados, bolsillos de los ganchos, tapón de traba con la ranura de
              apertura y pisador sobre el USB-C
    placa     chapa de los 3 switches (queda atrapada entre las dos carcasas)
    tecla     keycap bajo de lados rectos con hendidura cóncava (× 3)

Ejes (mm): x = ancho, y = fondo (0 = espalda, FONDO = cara de las teclas),
z = a lo largo del stick (0 = USB).

Escribe los STL (en orientación de impresión) junto a este archivo, los GLB en docs/models/,
comprueba mallas, intersecciones, recorrido, montaje y cable, y llama a resistencia.py.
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
# Origen de cada holgura, porque se imprime a la primera:
#   [A6]  NCH Accept v6, impreso (PLA mate y basic en la A1)
#   [S2]  El Secadero V2, impreso y montado (PLA Tough): encajes deslizantes a 0,25
#   [sin] sin validar en impresión: elegido del lado holgado
ANCHO = 32.0            # x (8 × la rejilla de 4)
FONDO = 22.0            # y: espalda → cara (lo mínimo: suelo 2 + 1,9 bajo los pines + 8,3 de switch + 9,8 de brocal)
LARGO = 96.0            # z (24 × 4)
RADIO = 4.0             # radius-2 de LG Señal («paneles»): las cuatro aristas largas
CANTO = 1.0             # chaflán de los dos extremos

PARED = 2.4             # paredes laterales, cara y extremos
SUELO = 2.0             # espalda (la lengüeta de traba sale de aquí)
Y_CORTE = 8.0           # plano de unión trasera / frontal (por encima del USB-C: la frontal pasa por encima al deslizar)

# Teclas y switches. Cotas relativas a la cara superior de la placa de switches («w»).
Z_TECLA = 34.0          # centro de la tecla de abajo: sus pines quedan 3 mm por encima del canto de la RP2040
PASO = 22.0             # entre centros (18 de tecla + 4 de la rejilla)
TECLA = 18.0            # lado de la tecla (como un 1u de teclado)
TECLA_R = 2.0           # radius-1 de LG Señal («controles»)
TECLA_PARED = 1.8       # faldón (con 1,25 un golpe lateral de 30 N daba 21 MPa entre capas; con 1,8, 11)
FALDON_ABOCA = 0.4      # abocardado del faldón abajo (boca de 15,2; arriba 14,4)
TECLA_W0 = 6.8          # canto inferior de la tecla en reposo (como el NCH Accept)
TECLA_W1 = 13.8         # canto superior en reposo
TECLA_TECHO = 11.0      # cara inferior del techo (2,8 de techo: con 2,4 un golpe de 50 N en el canto daba 44 MPa)
HUNDIDO = 0.9           # profundidad de la hendidura del pulgar
RECORRIDO = 4.0         # MX
POSTE_D = 5.5
POSTE_CONO = 0.4        # chaflán en la raíz del poste (queda por encima de la carcasa del switch a fondo)
CRUZ_L, CRUZ_A, CRUZ_F = 4.15, 1.35, 4.0   # hueco en cruz del vástago [A6]
CRUZ_A_REPUESTO = 1.40  # teclas de repuesto, por si la de 1,35 entra dura o raja [sin]
CRUZ_BOCA = 0.0         # sin chaflán: con 0,2 la primera capa del poste salía en 4 trocitos sueltos y se
                        # rompía (impresión de Luis, dic 2026). El pie de elefante ya no cuenta: la tecla imprime sobre balsa
HOLG_BROCAL = 1.0       # tecla ↔ boca [A6: con 0,4 rozaba; 1,0 es lo que se decidió]
BOCA_R = 2.0            # radius-1 de LG Señal; con la tecla en R2 la holgura nunca baja de 1,0
HOLG_GUIA = 0.35        # tecla ↔ nervio guía (4 por tecla) [sin]. 1.0 los deja sin efecto
TOPE_HOLG = -0.30       # el faldón apoya en 4 topes 0,3 ANTES del fondo del switch: recorrido útil 3,7 (actúa
                        # a 2,0 ± 0,4). La altura real de la tecla sobre el switch no está validada: así los topes
                        # siguen llegando a tiempo aunque la tecla asiente hasta 0,3 más alta [sin]
TOPE_L, TOPE_X = 10.0, 8.15   # largo de cada tope y hasta dónde entra (la brida del switch llega a 7,8)
BROCAL_W = 9.8          # cara del stick sobre la placa: la tecla asoma 4,0 y a fondo queda enrasada
COLLAR = 1.6            # pared del collar de cada tecla

SW_HUECO = 14.1         # hueco MX en la placa (14,0 + 0,1) [A6]
SW_BAJO = 8.3           # de la cara superior de la placa a la punta de los pines
PLACA_T = 3.0           # grosor de la placa
PLACA_CHAPA = 1.5       # chapa alrededor del switch (rebaje por debajo) [A6]
PLACA_REBAJE = 18.0
PLACA_MEDIO = 9.8       # semiancho de la placa
HOLG_PLACA = 0.2        # placa ↔ su asiento [A6 usó 0,15]
ASIENTO = 1.6           # pared del asiento de la placa en la frontal, a los lados (x)
ASIENTO_Z = 3.4         # y en los extremos (z): ahí empuja la placa en una caída de punta (con 3,0, FS 1,8)

# RP2040-Zero (STEP oficial de Waveshare), en la zona sin teclas
PCB_L, PCB_A, PCB_T = 23.5, 18.0, 1.1
PCB_HOLG = 0.3          # holgura lateral por lado [A6]
PCB_Y = 3.2             # cara inferior del PCB (1,2 de aire para los componentes de abajo; A6: 1,3)
PCB_Z0 = 1.4            # canto USB del PCB = grosor de la pared inferior
USB_VUELA = 1.2         # el receptáculo sobresale del PCB
USB_CY = 1.17           # eje del USB-C sobre la cara superior del PCB
USB_TOP = 3.25          # techo del USB-C sobre la cara superior del PCB
USB_VENT_A, USB_VENT_H = 10.2, 4.8   # ventana del receptáculo [A6]
PCB_TOPE_Z = 0.2        # holgura a lo largo [A6]
PISADOR_HOLG = 0.25     # pisador ↔ carcasa del USB-C [sin; v7 del Accept usaba 0,15]
GUIA_T = 2.0            # guías laterales de la cuna (0,8 se doblaban entre capas en una caída de canto)

# Cierre sin tornillos
DESLIZA = 9.0           # la frontal baja desplazada +9 mm en z y se desliza hacia el USB
HOLG = 0.25             # caras que deslizan [S2]
GANCHOS_Z = (16.0, 40.0, 64.0, 88.0)   # un par (izquierda y derecha) en cada z
GANCHO_L = 9.0          # largo de cada gancho (z); con 8, FS 2,0 justo
GANCHO_XI = 11.8        # cara interior del vástago (x)
GANCHO_XV = 13.35       # cara exterior del vástago, 0,25 de la pared de la frontal [S2]
GANCHO_VUELO = 1.0      # el diente entra 1,0 en la pared de la frontal
GANCHO_Y = 9.2          # arranque del diente (cara a 45°)
GANCHO_HOLG = 0.2       # holgura diente ↔ labio del bolsillo, normal a la cara de 45° [sin]
BOLSILLO_X = 14.65      # fondo del bolsillo en la pared (deja 1,35 de piel)
LENG_Z0, LENG_Z1 = LARGO - 40.0, LARGO - PARED - 0.2   # lengüeta de traba: raíz y punta (37,4 mm: con 30, fatiga FS 1,4)
LENG_A, LENG_RANURA = 8.0, 0.8
RANURA_A, RANURA_H = 6.0, 1.0   # ranura de apertura en la tapa de arriba, justo por dentro de la lengüeta
LABIO_Y = 0.8           # escalón en el canto exterior de las paredes de la trasera: la frontal encaja
LABIO_X = 1.35          # por dentro y no se mueve de lado (1,35 de grueso, 0,8 de alto; con 1,2, FS 1,8)
DIENTE_Z, DIENTE_L, DIENTE_H = LARGO - 4.65, 1.6, 1.2
TAPON_A, TAPON_Z0, TAPON_Y = 10.0, LARGO - 6.4, SUELO + HOLG   # tapón de la frontal que cierra el extremo de arriba

# ───────────────────────── derivados ─────────────────────────
Y_PLACA1 = FONDO - BROCAL_W          # cara superior de la placa (y)
Y_PLACA0 = Y_PLACA1 - PLACA_T        # cara inferior
Y_PINES = Y_PLACA1 - SW_BAJO         # punta de los pines de los switches
TECLAS = [("arriba", 0.0, Z_TECLA + 2 * PASO), ("medio", 0.0, Z_TECLA + PASO), ("abajo", 0.0, Z_TECLA)]
USB_Y = PCB_Y + PCB_T + USB_CY
PCB_MEDIO = PCB_A / 2 + PCB_HOLG
PCB_FIN = PCB_Z0 + PCB_L             # canto de la RP2040 opuesto al USB
APERTURA = TECLA + 2 * HOLG_BROCAL
RECORRIDO_UTIL = RECORRIDO + min(TOPE_HOLG, 0.0)   # lo que baja la tecla hasta los topes
X_PARED = ANCHO / 2 - PARED          # cara interior de las paredes laterales
APOYO = ANCHO / 2 - RADIO + RADIO * (math.sqrt(2) - 1)   # semiancho plano de espalda y cara
PLACA_Z0 = Z_TECLA - 11.0
PLACA_Z1 = Z_TECLA + 2 * PASO + 11.0
Z_TAPA = LARGO - PARED                # la tapa de arriba (entera) es de la frontal; la de abajo, de la trasera
RELLENO_Y = 11.6                      # la frontal es maciza a los lados por encima de esto (torsión y asiento)
NERVIO_X = 11.8                       # la trasera es maciza de aquí a la pared, hasta el plano de unión (torsión)
GANCHO_TOP = GANCHO_Y + GANCHO_VUELO + 0.6 + 0.6       # alto del gancho (y)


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


def simetrico(f):
    """f(lado) para lado = −1 y +1, unidos."""
    return f(-1).union(f(1))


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
def contorno_placa(hx: float, hz: float, y0: float, y1: float) -> cq.Workplane:
    """Contorno de la placa crecido hx a los lados y hz en los extremos."""
    largo = PLACA_Z1 - PLACA_Z0
    return redondeado(0, (PLACA_Z0 + PLACA_Z1) / 2, 2 * (PLACA_MEDIO + hx), largo + 2 * hz, TECLA_R + min(hx, hz), y0, y1)


@lru_cache(None)
def make_placa() -> cq.Workplane:
    p = contorno_placa(0.0, 0.0, Y_PLACA0, Y_PLACA1)
    for _, x, z in TECLAS:
        p = p.cut(caja(x - PLACA_REBAJE / 2, x + PLACA_REBAJE / 2, Y_PLACA0 - 1, Y_PLACA1 - PLACA_CHAPA,
                       z - PLACA_REBAJE / 2, z + PLACA_REBAJE / 2))
        p = p.cut(caja(x - SW_HUECO / 2, x + SW_HUECO / 2, Y_PLACA0 - 1, Y_PLACA1 + 1,
                       z - SW_HUECO / 2, z + SW_HUECO / 2))
    return p


# ───────────────────────── tecla ─────────────────────────
@lru_cache(None)
def make_tecla(cruz_a: float = CRUZ_A) -> cq.Workplane:
    """Tecla centrada en (x, z) = (0, 0), con «y» en su posición de reposo. Las de repuesto (cruz más
    holgada) llevan un punto hundido bajo el techo para distinguirlas."""
    y0, y1 = Y_PLACA1 + TECLA_W0, Y_PLACA1 + TECLA_W1
    t = redondeado(0, 0, TECLA, TECLA, TECLA_R, y0, y1)
    t = t.faces(">Y").edges().chamfer(0.4)
    int_l = TECLA - 2 * TECLA_PARED
    t = t.cut(redondeado(0, 0, int_l, int_l, max(TECLA_R - TECLA_PARED, 0.4), y0 - 1, Y_PLACA1 + TECLA_TECHO))
    t = t.union(cil_y(0, 0, POSTE_D, y0, Y_PLACA1 + TECLA_TECHO + 0.3))
    cono = cq.Solid.makeCone(POSTE_D / 2, POSTE_D / 2 + POSTE_CONO, POSTE_CONO, cq.Vector(0, Y_PLACA1 + TECLA_TECHO - POSTE_CONO + 0.01, 0),
                             cq.Vector(0, 1, 0))
    t = t.union(cq.Workplane("XY").add(cono))                       # raíz del poste ensanchada
    for a, c in ((CRUZ_L, cruz_a), (cruz_a, CRUZ_L)):
        t = t.cut(caja(-a / 2, a / 2, y0 - 1, y0 + CRUZ_F, -c / 2, c / 2))
        b = CRUZ_BOCA
        rect = lambda h, y: cq.Wire.makePolygon([cq.Vector(sx * h[0], y, sz * h[1]) for sx, sz in
                                                 ((1, 1), (-1, 1), (-1, -1), (1, -1))], close=True)
        boca = cq.Solid.makeLoft([rect((a / 2 + b, c / 2 + b), y0 - 0.001), rect((a / 2, c / 2), y0 + b)], True)
        t = t.cut(cq.Workplane("XY").add(boca))
    if cruz_a != CRUZ_A:
        t = t.cut(cil_y(4.6, 4.6, 1.6, Y_PLACA1 + TECLA_TECHO - 0.1, Y_PLACA1 + TECLA_TECHO + 0.4))
    # boca del faldón abocardada: más sitio junto a la carcasa del switch cuando la tecla está abajo [sin]
    cuad = lambda h, y: cq.Wire.makePolygon([cq.Vector(sx * h, y, sz * h) for sx, sz in
                                             ((1, 1), (-1, 1), (-1, -1), (1, -1))], close=True)
    boca_f = cq.Workplane("XY").add(cq.Solid.makeLoft([cuad(int_l / 2 + FALDON_ABOCA, y0 - 0.001),
                                                       cuad(int_l / 2, y0 + 1.5)], True))
    m = int_l / 2 - 0.05
    t = t.cut(boca_f.cut(caja(-m, m, y0 - 1, y0 + 2, -m, m)))          # solo el faldón: el poste no se toca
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
    """Gancho de la trasera: vástago pegado a la pared hasta el plano de unión y diente a 45° que entra
    en un bolsillo de la pared de la frontal. Rígido: no flexa al montar."""
    xi, xv, a, yd = GANCHO_XI, GANCHO_XV, GANCHO_VUELO, GANCHO_Y
    pts = [(xi, SUELO - 0.2), (X_PARED + 0.4, SUELO - 0.2), (X_PARED + 0.4, Y_CORTE - 0.4), (xv, Y_CORTE),
           (xv, yd), (xv + a, yd + a), (xv + a, yd + a + 0.6), (xv + a - 0.6, GANCHO_TOP), (xi, GANCHO_TOP)]
    pts = [(lado * x, y) for x, y in pts]
    return prisma_z(pts, z - GANCHO_L / 2, z + GANCHO_L / 2).intersect(exterior())


def bolsillo(z: float, lado: int) -> cq.Workplane:
    """Hueco del gancho en la pared de la frontal: entrada vertical (con la frontal desplazada) y
    bolsillo hasta la posición cerrada. El labio de abajo tiene la cara a 45°, paralela al diente."""
    xv, a, yd, h = GANCHO_XV, GANCHO_VUELO, GANCHO_Y, GANCHO_HOLG * math.sqrt(2)
    techo = GANCHO_TOP + 0.25
    labio = lambda x: yd + (x - xv) - h
    perfil = [(xv - 0.4, labio(xv - 0.4)), (BOLSILLO_X, labio(BOLSILLO_X)), (BOLSILLO_X, techo), (xv - 0.4, techo)]
    perfil = [(lado * x, y) for x, y in perfil]
    entrada = caja(*sorted((lado * (xv - 0.4), lado * BOLSILLO_X)), Y_CORTE - 1, techo,
                   z - DESLIZA - GANCHO_L / 2 - 0.3, z - DESLIZA + GANCHO_L / 2 + 0.3)
    corredor = prisma_z(perfil, z - DESLIZA - GANCHO_L / 2 - 0.3, z + GANCHO_L / 2 + 0.4)   # el tope es la tapa de abajo
    return entrada.union(corredor)


def diente_traba() -> cq.Workplane:
    """Diente de la lengüeta (cara vertical hacia el labio del tapón; rampa del otro lado)."""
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
    cortes += [cil_y(s * m, LENG_Z0, 1.8, -1, SUELO + 0.01) for s in (-1, 1)]   # raíz redondeada (R 0,9)
    return unir(cortes[0], *cortes[1:])


def labio_trasera(lado: int) -> cq.Workplane:
    """Escalón por fuera, en el canto de las paredes de la trasera: la pared de la frontal encaja por
    dentro y no se mueve de lado (sin cargar los ganchos)."""
    a, b = sorted((lado * (ANCHO / 2 - LABIO_X), lado * (ANCHO / 2 + 1)))
    return caja(a, b, Y_CORTE - 0.2, Y_CORTE + LABIO_Y, PARED - 0.1, Z_TAPA - 0.1).intersect(exterior())


def rebaje_frontal(lado: int) -> cq.Workplane:
    a, b = sorted((lado * (ANCHO / 2 - LABIO_X - HOLG), lado * (ANCHO / 2 + 1)))
    return caja(a, b, Y_CORTE - 1, Y_CORTE + LABIO_Y + HOLG, -1, Z_TAPA)


# ───────────────────────── trasera ─────────────────────────
def cuna_placa() -> cq.Workplane:
    piezas = []
    z_fin = PCB_FIN + PCB_TOPE_Z
    alto = PCB_Y + PCB_T + 0.6
    for s in (-1, 1):
        a, b = sorted((s * 7.4, s * (PCB_MEDIO + 0.8)))
        piezas.append(caja(a, b, SUELO - 0.2, PCB_Y, PCB_Z0, z_fin))                       # apoyo del canto
        a, b = sorted((s * PCB_MEDIO, s * (PCB_MEDIO + GUIA_T)))
        piezas.append(caja(a, b, SUELO - 0.2, alto, PCB_Z0, z_fin))                        # guía lateral
        a, b = sorted((s * 6.8, s * (PCB_MEDIO + GUIA_T)))
        piezas.append(caja(a, b, SUELO - 0.2, alto, z_fin, z_fin + 3.0))                   # tope de esquina
    return unir(piezas[0], *piezas[1:])


def costillas_placa() -> list[tuple[float, float, float, float]]:
    """Costillas bajo la placa de switches: (x0, x1, z0, z1) por lado, siempre bajo chapa de 3 mm
    (entre los rebajes de los switches) y fuera del canal de los cables (|x| < 7,4)."""
    z_fin = PCB_FIN + PCB_TOPE_Z
    c = [(7.4, PCB_MEDIO + GUIA_T, z_fin, z_fin + 3.0)]                     # sobre el tope de la cuna
    for _, _, z in TECLAS[:2]:                                              # arriba y medio
        c.append((7.4, 9.7, z - PASO / 2 - 2.0, z - PASO / 2 + 2.0))        # entre teclas
    c.append((7.4, 9.7, PLACA_Z1 - 1.8, PLACA_Z1 - 0.2))                     # extremo de arriba
    c.append((8.6, PLACA_MEDIO + 0.15, z_fin, PLACA_Z1 - 0.2))                   # carril bajo el marco (1,35 de grueso)
    return c


def costillas() -> cq.Workplane:
    y1 = Y_PLACA0 - 0.08
    piezas = []
    for x0, x1, z0, z1 in costillas_placa():
        for s in (-1, 1):
            a, b = sorted((s * x0, s * x1))
            piezas.append(caja(a, b, SUELO - 0.2, y1, z0, z1))
    return unir(piezas[0], *piezas[1:])


@lru_cache(None)
def make_trasera() -> cq.Workplane:
    b = cascara().intersect(caja(-40, 40, -1, Y_CORTE, -1, Z_TAPA - 0.1))
    b = b.union(cascara().intersect(caja(-40, 40, -1, FONDO + 1, -1, PARED)))      # tapa de abajo, entera
    b = b.union(simetrico(labio_trasera))
    # paso del tapón de la frontal por el extremo de arriba
    b = b.cut(caja(-TAPON_A / 2 - HOLG, TAPON_A / 2 + HOLG, SUELO, Y_CORTE + 0.1, TAPON_Z0 - HOLG, LARGO + 1))
    # pared inferior de 1,4 junto a la placa
    b = b.cut(caja(-PCB_MEDIO, PCB_MEDIO, SUELO, Y_CORTE + 0.1, PCB_Z0, PARED + 0.1))
    b = b.union(cuna_placa().intersect(exterior()))
    b = b.union(costillas())
    for s in (-1, 1):                                                   # nervio macizo junto a cada pared
        a, c = sorted((s * NERVIO_X, s * (X_PARED + 0.4)))
        b = b.union(caja(a, c, SUELO - 0.2, Y_CORTE - 0.1, PARED - 0.1, Z_TAPA - 0.1).intersect(exterior()))
    for z in GANCHOS_Z:
        b = b.union(simetrico(lambda s: gancho(z, s)))
    b = b.cut(ranura_lengueta()).union(diente_traba())
    # ventana del USB-C: 0,3 alrededor del receptáculo, que asoma en ella (los tirones van a la tapa)
    ventana = (cq.Workplane("XY").workplane(offset=-1)
               .center(0, USB_Y).rect(USB_VENT_A, USB_VENT_H).extrude(PCB_Z0 + 1.01)
               .edges("|Z").fillet(1.2))
    return b.cut(ventana)


# ───────────────────────── frontal ─────────────────────────
def bloque_teclas() -> cq.Workplane:
    """Collares de las teclas y asiento de la placa (cuelgan de la cara)."""
    bloque = contorno_placa(ASIENTO, ASIENTO_Z, Y_PLACA0, FONDO - PARED + 0.1)
    for _, x, z in TECLAS:
        bloque = bloque.union(redondeado(x, z, APERTURA + 2 * COLLAR, APERTURA + 2 * COLLAR, RADIO,
                                         Y_PLACA1, FONDO - PARED + 0.1))
    return bloque.cut(contorno_placa(HOLG_PLACA, HOLG_PLACA, Y_PLACA0 - 1, Y_PLACA1))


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


def topes_tecla(x: float, z: float) -> cq.Workplane:
    """Cuatro resaltes en la boca, apoyados en la placa: si se golpea la tecla en un borde, el faldón
    apoya en ellos y el golpe no dobla el poste del vástago (como el faldón del Accept v4)."""
    y1 = Y_PLACA1 + TECLA_W0 - RECORRIDO - TOPE_HOLG
    a, m, w = TOPE_X, APERTURA / 2 + 0.1, TOPE_L / 2
    p = [caja(x + s * a if s > 0 else x - m, x + m if s > 0 else x - a, Y_PLACA1, y1, z - w, z + w) for s in (-1, 1)]
    p += [caja(x - w, x + w, Y_PLACA1, y1, z + a if s > 0 else z - m, z + m if s > 0 else z - a) for s in (-1, 1)]
    return unir(p[0], *p[1:])


def pisador() -> cq.Workplane:
    """Pisador único sobre la carcasa metálica del USB-C (los cantos del PCB, libres para los cables)."""
    y_usb = PCB_Y + PCB_T + USB_TOP
    return caja(-4, 4, y_usb + PISADOR_HOLG, FONDO - PARED + 0.1, 3.0, 7.0).edges("|X and <Y").chamfer(0.6)


@lru_cache(None)
def make_frontal() -> cq.Workplane:
    f = cascara().intersect(caja(-40, 40, Y_CORTE, FONDO + 1, PARED + 0.1, LARGO + 1))
    f = f.union(cascara().intersect(caja(-40, 40, -1, FONDO + 1, Z_TAPA, LARGO + 1)))      # tapa de arriba, entera
    f = f.union(bloque_teclas())
    # relleno a los lados, por encima de los ganchos: hace de la pared y el collar una viga gruesa (torsión)
    for s in (-1, 1):
        a, b = sorted((s * (PLACA_MEDIO + ASIENTO - 0.05), s * (X_PARED + 0.1)))
        f = f.union(caja(a, b, RELLENO_Y, FONDO - PARED + 0.1, PARED + 0.1, Z_TAPA + 0.1))
    for _, x, z in TECLAS:
        f = f.cut(redondeado(x, z, APERTURA, APERTURA, BOCA_R, Y_PLACA1, FONDO + 1))
    for _, x, z in TECLAS:
        f = f.union(nervios_guia(x, z)).union(topes_tecla(x, z))
    # tapón de traba: cierra el extremo de arriba y aloja el diente de la lengüeta
    tapon = exterior().intersect(caja(-TAPON_A / 2, TAPON_A / 2, TAPON_Y, Y_CORTE + 0.1, TAPON_Z0, LARGO + 1))
    tapon = tapon.union(caja(-TAPON_A / 2, TAPON_A / 2, Y_CORTE, FONDO - PARED + 0.1, TAPON_Z0, LARGO - PARED + 0.1))
    tapon = tapon.cut(caja(-LENG_A / 2 - 0.4, LENG_A / 2 + 0.4, TAPON_Y - 0.1, SUELO + DIENTE_H + 0.25,
                           DIENTE_Z - 0.15, DIENTE_Z + DIENTE_L + 0.25))
    f = f.union(tapon).union(pisador())
    # ranura de apertura: un destornillador plano (o la uña) entra por la tapa y, girándolo, baja la lengüeta
    f = f.cut(caja(-RANURA_A / 2, RANURA_A / 2, SUELO, SUELO + RANURA_H, LENG_Z1 - 0.5, LARGO + 1))
    for z in GANCHOS_Z:
        f = f.cut(simetrico(lambda s: bolsillo(z, s)))
    return f.cut(simetrico(rebaje_frontal))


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
    pines = caja(-5.5, 5.5, p - SW_BAJO, p - 5.0, -6.0, 6.0)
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


def soldaduras() -> cq.Workplane:
    """Envolvente de las soldaduras y la salida de los cables en el canto alto de la RP2040
    (GP9…GP13, 5 pads a 2,54): 1,5 mm por encima del PCB y 2 mm más allá del canto."""
    top = PCB_Y + PCB_T
    return caja(-6.5, 6.5, top, top + 1.5, PCB_FIN - 2.5, PCB_FIN + 2.0)


CABLE_D = 1.3           # AWG 28 de silicona (≈ 1,2–1,3 de diámetro exterior)


def pads() -> dict[str, tuple[float, float, float]]:
    """Almohadillas según el plano oficial de Waveshare (cara de componentes, USB abajo): GP9, GP11 y GP13
    en el canto opuesto al USB (a 3,92 / 6,46… del canto, paso 2,54) y GND la 2.ª del lado (1,59 + 2,54).
    «x» positiva queda a la izquierda mirando las teclas."""
    y = PCB_Y + PCB_T + CABLE_D / 2
    z = PCB_FIN - 1.38
    return {"GP9": (5.08, y, z), "GP11": (0.0, y, z), "GP13": (-5.08, y, z), "GND": (-7.62, y, PCB_Z0 + 4.13)}


def rutas_cables() -> dict[str, list[tuple[float, float, float]]]:
    """Camino de cada hilo, de junto a los pines de su switch a su almohadilla."""
    p = pads()
    z_ar, z_me, z_ab = (k[2] for k in TECLAS)
    sube = PCB_FIN + 2.3          # pasados los pines de la tecla de abajo, cada hilo va a su almohadilla
    return {
        # arriba: pasillo izquierdo (x +6,15), junto a los pines
        "GP9": [(6.15, 5.4, z_ar), (6.15, 5.4, sube), (5.08, 5.6, PCB_FIN + 0.8), p["GP9"]],
        # medio: por el centro, por debajo de las puntas de los pines
        "GP11": [(0.0, SUELO + 0.75, z_me), (0.0, SUELO + 0.75, sube), (0.0, 5.4, PCB_FIN + 0.9), p["GP11"]],
        # abajo: pasillo derecho (x −6,15)
        "GP13": [(-6.15, 5.15, z_ab), (-6.15, 5.15, sube), (-5.08, 5.4, PCB_FIN + 0.8), p["GP13"]],
        # masa: puente por los tres switches (pasillo derecho, arriba) y baja por encima del botón
        "GND": [(-6.15, 6.52, z_ar), (-6.15, 6.52, sube), (-7.2, 7.9, 20.0), (-7.6, 7.9, 14.0), p["GND"]],
    }


def tubo(puntos, d: float) -> cq.Workplane:
    piezas = []
    for a, b in zip(puntos, puntos[1:]):
        va, vb = cq.Vector(*a), cq.Vector(*b)
        v = vb - va
        piezas.append(cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, v.Length, va, v.normalized())))
    for q in puntos[1:-1]:
        piezas.append(cq.Workplane("XY").add(cq.Solid.makeSphere(d / 2, cq.Vector(*q), angleDegrees1=-90,
                                                                 angleDegrees2=90, angleDegrees3=360)))
    return unir(piezas[0], *piezas[1:])


def largo_ruta(pts) -> float:
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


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
    rep = make_tecla(CRUZ_A_REPUESTO).rotate((0, 0, 0), (1, 0, 0), 90)
    for n, p in (("trasera", tras), ("frontal", fron), ("placa", plac), ("tecla", tec), ("tecla_repuesto", rep)):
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
    for h, estado in ((0.0, "reposo"), (RECORRIDO_UTIL - 0.01, "a fondo")):
        peor = {}
        for n, t in teclas_montadas(h):
            for b, p in fijas.items():
                peor[b] = max(peor.get(b, 0.0), volumen_comun(t, p))
            _, x, z = next(k for k in TECLAS if k[0] == n)
            _, vast = switch_mx(h)
            peor["vástago"] = max(peor.get("vástago", 0.0), volumen_comun(t, vast.translate((x, 0, z))))
        ok(max(peor.values()) < 0.01, f"teclas {estado}: máx {max(peor.values()):.3f} contra " + ", ".join(peor))
    y0 = Y_PLACA1 + TECLA_W0
    corona = cil_y(0, 0, POSTE_D, y0 + CRUZ_BOCA, y0 + CRUZ_BOCA + 0.2)
    corona = corona.cut(caja(-CRUZ_L / 2, CRUZ_L / 2, y0, y0 + 2, -CRUZ_A / 2, CRUZ_A / 2)).cut(
        caja(-CRUZ_A / 2, CRUZ_A / 2, y0, y0 + 2, -CRUZ_L / 2, CRUZ_L / 2))
    ok(volumen_comun(make_tecla(), corona) > 0.98 * corona.val().Volume(), "el poste de la tecla llega entero hasta abajo (vástago en cruz completo)")
    ts = [t for _, t in teclas_montadas()]
    ok(all(volumen_comun(ts[i], ts[j]) < 0.01 for i in range(3) for j in range(i + 1, 3)), "tecla ∩ tecla: 0")
    a_fondo = [t for _, t in teclas_montadas(RECORRIDO_UTIL)]
    cara = max(t.val().BoundingBox().ymax for t in a_fondo)
    mas = [t for _, t in teclas_montadas(RECORRIDO_UTIL + 0.1)]
    ok(all(volumen_comun(t, fron) > 0.01 for t in mas), f"los topes de la boca paran la tecla a {RECORRIDO_UTIL:.1f} mm de recorrido")
    ok(-0.05 < cara - FONDO < 0.35, f"a fondo la tecla queda casi enrasada con la cara ({cara - FONDO:+.2f} mm)")

    print("Electrónica y cables:")
    sold = soldaduras()
    ok(max(volumen_comun(sold, tras), volumen_comun(sold, fron), volumen_comun(sold, sw), volumen_comun(sold, plac)) < 0.01,
       "soldaduras del canto alto de la RP2040 libres (ni switches ni costillas encima)")
    margen = (Z_TECLA - 6.0) - PCB_FIN
    ok(margen >= 2.9, f"de los pines de la tecla de abajo al canto de la RP2040: {margen:.1f} mm")
    ok(Y_PINES - SUELO >= 1.8, f"bajo la punta de los pines hasta la espalda: {Y_PINES - SUELO:.1f} mm (cable y soldadura)")
    hilos = {n: tubo(p, CABLE_D) for n, p in rutas_cables().items()}
    for n, h in hilos.items():
        peor = max(volumen_comun(h, q) for q in (tras, fron, plac, sw))
        otros = max(volumen_comun(h, o) for m_, o in hilos.items() if m_ != n)
        ok(peor < 0.01 and otros < 0.35, f"hilo {n} (Ø {CABLE_D}): cabe en su recorrido, {largo_ruta(rutas_cables()[n]):.0f} mm "
           f"+ 40 de holgura (choque {peor:.3f}, con otros hilos {otros:.2f} mm³)")
    canal = caja(-6.7, 6.7, SUELO + 0.01, Y_PINES - 0.01, PCB_FIN + 2.0, PLACA_Z1)
    ok(volumen_comun(canal, tras) < 0.01, "canal de cables bajo los switches (|x| < 6,7) libre de costillas y ganchos")
    canal_lado = caja(5.6, 6.7, SUELO + 0.01, Y_PLACA1 - 5.0, PCB_FIN + 2.0, PLACA_Z1)
    ok(volumen_comun(canal_lado, tras) < 0.01 and volumen_comun(canal_lado, sw) < 0.01,
       "pasillo junto a los pines (5,6 < |x| < 6,7, bajo el cuerpo del switch) para cables de 1 mm")

    print("Montaje (la frontal baja desplazada y se desliza):")
    movil = unir(fron, plac, sw, *[t for _, t in teclas_montadas()])
    sin_diente = tras.cut(caja(-LENG_A / 2, LENG_A / 2, SUELO + 0.001, 6, DIENTE_Z - 0.2, DIENTE_Z + DIENTE_L + 0.2))
    base = sin_diente.union(brd)
    for dy in (14.0, 10.0, 6.0, 3.0, 1.0, 0.0):
        v = volumen_comun(movil.translate((0, dy, DESLIZA)), base)
        ok(v < 0.05, f"bajando, a {dy:4.1f} mm (desplazada {DESLIZA:.0f}): {v:.3f}")
    for s in (8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0, 0.0):
        v = volumen_comun(movil.translate((0, 0, s)), base)
        ok(v < 0.05, f"deslizando, faltan {s:3.1f} mm: {v:.3f}")
    pasa = volumen_comun(movil.translate((0, 0, 1.8)), diente_traba())
    ok(pasa > 0.5, f"al final del recorrido el tapón pisa el diente (la lengüeta tiene que ceder): {pasa:.1f}")
    ok(volumen_comun(movil, diente_traba()) < 0.01, "cerrado, la lengüeta vuelve a su sitio (sin tensión)")
    abre = volumen_comun(movil.translate((0, 0, 1.0)), diente_traba())
    ok(abre > 0.5, f"cerrado no retrocede: a 1 mm choca con el diente ({abre:.1f})")
    lev = volumen_comun(movil.translate((0, 1.0, 0)), tras)
    ok(lev > 0.5, f"cerrado no se separa: a 1 mm los labios chocan con los dientes ({lev:.1f})")
    for dx in (-0.6, 0.6):
        lado = volumen_comun(movil.translate((dx, 0, 0)), tras)
        ok(lado > 0.1, f"cerrado no se desplaza de lado: a {dx:+.1f} mm toca ({lado:.2f})")
    tope = volumen_comun(movil.translate((0, 0, -0.6)), tras)
    ok(tope > 0.1, f"tope al final del recorrido: la frontal apoya en la tapa de abajo ({tope:.2f})")
    print("Montaje con la placa de switches en 4 mm de hundido (tecla pisada al cerrar):")
    movil4 = unir(fron, plac, sw, *[t for _, t in teclas_montadas(RECORRIDO_UTIL - 0.01)])
    ok(volumen_comun(movil4, tras.union(brd)) < 0.05, "cerrado con las teclas a fondo: nada choca")

    print("Cable USB-C:")
    cap = capuchon()
    ok(max(volumen_comun(cap, tras), volumen_comun(cap, fron)) < 0.01, "capuchón de 15 × 9 libre contra el extremo")
    boca = PCB_Z0 - USB_VUELA
    ok(0.0 <= boca <= 0.5, f"boca del receptáculo a {boca:.1f} mm de la cara inferior (enchufa a fondo)")
    ok(USB_Y - 4.5 >= 0.5, f"el capuchón queda {USB_Y - 4.5:.1f} mm por encima de la mesa: no levanta el stick")
    clavija = caja(-4.2, 4.2, USB_Y - 1.25, USB_Y + 1.25, -8.0, PCB_Z0 + 5.0)
    ok(max(volumen_comun(clavija, tras), volumen_comun(clavija, fron)) < 0.01, "la clavija (8,4 × 2,5) entra por la ventana sin tocar")

    print("Tumbado en la mesa:")
    for n, x, z in TECLAS:
        margen = APOYO - abs(x)
        ok(margen > 5 and CANTO < z < LARGO - CANTO, f"tecla {n} (z={z:.0f}): centro {margen:.1f} mm dentro del apoyo plano")
    print(f"  · apoyo plano {2 * APOYO:.1f} × {LARGO - 2 * CANTO:.0f} mm · tecla {TECLA:.0f} mm de ancho")
    print("Pared y cara:")
    ok(APOYO - APERTURA / 2 >= 1.5, f"de la boca de la tecla al canto de la cara: {APOYO - APERTURA / 2:.1f} mm")
    ok(X_PARED - (APERTURA / 2 + COLLAR) >= 1.0, f"collar ↔ pared: {X_PARED - APERTURA / 2 - COLLAR:.1f} mm")
    ok(GANCHO_XI - (PLACA_MEDIO + ASIENTO) >= 0.3, f"asiento de la placa ↔ gancho: {GANCHO_XI - PLACA_MEDIO - ASIENTO:.1f} mm")
    ok(Y_PLACA1 - GANCHO_TOP >= 0.3, f"gancho ↔ collares: {Y_PLACA1 - GANCHO_TOP:.1f} mm")
    ok(ANCHO / 2 - BOLSILLO_X >= 1.2, f"piel de la pared por fuera del bolsillo: {ANCHO / 2 - BOLSILLO_X:.2f} mm")
    return fallos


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
    print(f"Stick {ANCHO:.0f} × {FONDO:.0f} × {LARGO:.0f} mm · con teclas {Y_PLACA1 + TECLA_W1:.1f} mm de fondo · "
          f"zona sin teclas abajo: {Z_TECLA - TECLA / 2:.0f} mm")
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
    import resistencia
    avisos = resistencia.calcular()          # lo que no llega se avisa; no para la generación

    glb(piezas_montadas(), "stick_3_botones.glb")
    glb(piezas_montadas(abierto=True), "stick_3_botones_abierto.glb")
    glb(piezas_montadas(), "stick_3_botones_tumbado.glb", tumbar=True)
    glb(en_placa(piezas), "stick_3_botones_placa.glb")
    (WEB / "version.txt").write_text(f"{int(time.time())}\n")
    print(f"Listo en {time.time() - t0:.0f} s")
    if avisos:
        print(f"Avisos de resistencia ({len(avisos)}): ver arriba y APRENDIZAJES.md")
    if mal:
        sys.exit("FALLOS:\n  " + "\n  ".join(mal))


if __name__ == "__main__":
    main()
