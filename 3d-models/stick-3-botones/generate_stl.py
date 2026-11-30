#!/usr/bin/env python3
"""Stick de 3 botones — modelo paramétrico (CadQuery).

    uv run --python 3.11 --with cadquery --with trimesh --with manifold3d \
        3d-models/stick-3-botones/generate_stl.py

Mando de mano con 3 switches Cherry MX que pulsa el pulgar; también funciona tumbado.
Sin tornillos: las dos carcasas se cierran deslizando 6 mm y las traba una lengüeta.

Piezas:
    trasera   espalda plana (la que apoya en la mesa), cuna de la RP2040-Zero y ventana USB-C,
              ganchos de cierre, lengüeta de traba y costillas que sujetan la placa de switches
    frontal   cara del pulgar: collares de las teclas (con nervios guía), asiento de la placa,
              enganches, aleta de traba y pisador sobre el USB-C
    placa     chapa de los 3 switches (queda atrapada entre las dos carcasas)
    tecla     keycap bajo de lados rectos con hendidura cóncava (× 3)

Ejes (mm): x = ancho (mirando la cara de las teclas, +x queda a la IZQUIERDA),
y = fondo (0 = espalda, FONDO = cara de las teclas), z = a lo largo del stick (0 = USB).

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
FONDO = 30.0            # grosor del stick (y): espalda → cara de las teclas
LARGO = 140.0           # largo (z)
CHAFLAN = 6.0           # chaflán a 45° de los bordes de espalda y cara (se imprime sin soportes)
# Contorno visto de frente: lado derecho como (semiancho, z, radio de la esquina); el izquierdo es su
# espejo. Rectas y arcos: así los desplazamientos (paredes y chaflanes) salen exactos.
PERFIL = [(15.5, 0.0, 8.0), (17.0, 14.0, 30.0), (16.5, 62.0, 24.0), (28.0, 80.0, 10.0),
          (28.0, 128.0, 12.0), (18.0, 140.0, 9.0)]
PARED = 2.4             # paredes laterales y cara
SUELO = 2.0             # espalda (la lengüeta de traba sale de aquí)
Y_CORTE = 15.0          # plano de unión trasera / frontal

# Teclas y switches. Cotas relativas a la cara superior de la placa de switches («w»).
Z_BAJAS = 94.0          # altura (z) de las dos teclas de abajo
X_BAJAS = 11.2          # semiseparación de las dos de abajo (centros a 22,4)
DZ_ALTA = 22.0          # la de arriba, 22 mm por encima (centros a 24,7 de las de abajo)
TECLA = 18.0            # lado de la tecla (como un 1u de teclado)
TECLA_R = 2.5           # radio de las esquinas
TECLA_PARED = 1.25
TECLA_W0 = 6.8          # canto inferior de la tecla en reposo (vástago a 0,2 sobre la carcasa MX, como el Accept)
TECLA_W1 = 13.8         # canto superior en reposo
TECLA_TECHO = 11.4      # cara inferior del techo
HUNDIDO = 0.9           # profundidad de la hendidura del pulgar
RECORRIDO = 4.0         # MX
POSTE_D = 5.5
CRUZ_L, CRUZ_A, CRUZ_F = 4.15, 1.35, 4.0   # hueco en cruz del vástago (probado en el NCH Accept)
HOLG_BROCAL = 1.0       # tecla ↔ brocal (lección del Accept: ≥ 1,0 para que no roce)
HOLG_GUIA = 0.30        # tecla ↔ nervio guía (4 por tecla). 1.0 los deja sin efecto
BROCAL_W = 9.8          # cara del stick sobre la placa: la tecla asoma 4,0 y a fondo queda enrasada
COLLAR = 1.6            # pared del collar de cada tecla

SW_HUECO = 14.1         # hueco MX en la placa
PLACA_T = 3.0           # grosor de la placa
PLACA_CHAPA = 1.5       # chapa alrededor del switch (rebaje por debajo)
PLACA_REBAJE = 18.0
HOLG_PLACA = 0.2

# RP2040-Zero (STEP oficial de Waveshare)
PCB_L, PCB_A, PCB_T = 23.5, 18.0, 1.1
PCB_HOLG = 0.15         # holgura lateral por lado
PCB_Y = 7.8             # cara inferior del PCB (deja 4,8 de aire bajo los componentes)
PCB_Z0 = 1.4            # canto USB del PCB = grosor de la pared inferior
USB_VUELA = 1.2         # el receptáculo sobresale del PCB
USB_CY = 1.17           # eje del USB-C sobre la cara superior del PCB
USB_TOP = 3.25          # techo del USB-C sobre la cara superior del PCB
USB_VENT_A, USB_VENT_H = 10.2, 4.8
LED_Z = PCB_Z0 + 12.2   # LED RGB de la placa
LED_D = 3.0             # mirilla en la cara (luz sin teñir por el color de la carcasa)

# Cierre sin tornillos
DESLIZA = 6.0           # la frontal baja desplazada +6 mm en z y se desliza hacia el USB
GANCHOS_Z = (30.0, 68.0, 129.5)   # un par en cada z
GANCHO_B, GANCHO_L = 3.5, 5.0     # sección del vástago (x) y largo (z)
GANCHO_SOLAPE = 1.4     # solape lateral diente ↔ enganche
GANCHO_Y = 16.0         # arranque del diente (45°)
GANCHO_HOLG = 0.15      # holgura vertical diente ↔ enganche
LENG_Z0, LENG_Z1 = 36.0, 60.0     # lengüeta de traba: raíz y punta
LENG_A, LENG_RANURA = 8.0, 0.8
DIENTE_Z, DIENTE_L, DIENTE_H = 56.5, 2.0, 1.2
ALETA_A, ALETA_L, ALETA_Y = 4.0, 10.0, 2.2

DENSIDAD = 1.26         # g/cm³ PLA
E_PLA = 3300.0          # MPa

# ───────────────────────── derivados ─────────────────────────
Y_PLACA1 = FONDO - BROCAL_W          # cara superior de la placa (y)
Y_PLACA0 = Y_PLACA1 - PLACA_T        # cara inferior
TECLAS = [("alta", 0.0, Z_BAJAS + DZ_ALTA), ("izquierda", X_BAJAS, Z_BAJAS),
          ("derecha", -X_BAJAS, Z_BAJAS)]   # vistas desde la cara
USB_Y = PCB_Y + PCB_T + USB_CY
PCB_MEDIO = PCB_A / 2 + PCB_HOLG
ALETA_Z1 = DIENTE_Z - 0.15
ALETA_Z0 = ALETA_Z1 - ALETA_L
APERTURA = TECLA + 2 * HOLG_BROCAL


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


# ───────────────────────── contorno y cuerpo ─────────────────────────
def _vertices():
    """Polígono completo, antihorario: (x, z, radio)."""
    return PERFIL + [(-x, z, r) for x, z, r in reversed(PERFIL)]


def contorno(d: float = 0.0, alto: float = 0.0) -> cq.Wire:
    """Contorno desplazado d hacia dentro, en el plano local z = alto. Requiere d < radios convexos."""
    v = _vertices()
    arcos = []
    for i, (x, z, r) in enumerate(v):
        p = np.array([x, z])
        a, c = np.array(v[i - 1][:2]), np.array(v[(i + 1) % len(v)][:2])
        u, w = (p - a) / np.linalg.norm(p - a), (c - p) / np.linalg.norm(c - p)
        n0, n1 = np.array([u[1], -u[0]]), np.array([w[1], -w[0]])    # normales exteriores
        giro = u[0] * w[1] - u[1] * w[0]
        s = 1.0 if giro > 0 else -1.0                                 # +1 convexo, −1 cóncavo
        bis = (n0 + n1) / np.linalg.norm(n0 + n1)
        centro = p - s * bis * r / float(np.dot(bis, n0))
        ro = r - s * d
        assert ro > 0.2, f"radio {r} demasiado pequeño para desplazar {d}"
        arcos.append(tuple(centro + s * ro * k for k in (n0, bis, n1)))
    pt = lambda q: cq.Vector(float(q[0]), float(q[1]), alto)
    aristas = []
    for i, (t0, tm, t1) in enumerate(arcos):
        aristas.append(cq.Edge.makeThreePointArc(pt(t0), pt(tm), pt(t1)))
        sig = arcos[(i + 1) % len(arcos)][0]
        aristas.append(cq.Edge.makeLine(pt(t1), pt(sig)))
    return cq.Wire.assembleEdges(aristas)


@lru_cache(None)
def _muestras():
    w = contorno()
    p = []
    for e in w.Edges():
        p += [e.positionAt(t) for t in np.linspace(0, 1, 200)]
    p = sorted(((q.y, q.x) for q in p if q.x > 5), key=lambda q: q[0])
    return np.array([q[0] for q in p]), np.array([q[1] for q in p])


def semiancho(z: float) -> float:
    zs, xs = _muestras()
    return float(np.interp(z, zs, xs))


def prisma_contorno(d: float, y0: float, y1: float, ch: float) -> cq.Workplane:
    """Contorno desplazado d, de y0 a y1, con chaflán a 45° de tamaño ch en las dos caras."""
    tramos = []
    niveles = [(0.0, d + ch), (ch, d), (y1 - y0 - ch, d), (y1 - y0, d + ch)]
    for (h0, d0), (h1, d1) in zip(niveles, niveles[1:]):
        tramos.append(cq.Solid.makeLoft([contorno(d0, h0), contorno(d1, h1)], True))
    s = tramos[0].fuse(*tramos[1:]).clean()
    # local (x, z, y) → mundo (x, y, z)
    return cq.Workplane("XY").add(s.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)
                                  .mirror("XZ").translate(cq.Vector(0, y0, 0)))


@lru_cache(None)
def exterior() -> cq.Workplane:
    return prisma_contorno(0.0, 0.0, FONDO, CHAFLAN)


@lru_cache(None)
def cavidad() -> cq.Workplane:
    # chaflán interior 1,6 menor que el exterior: la pared del chaflán queda en 2,0 mm
    return prisma_contorno(PARED, SUELO, FONDO - PARED, CHAFLAN - 1.6)


@lru_cache(None)
def cascara() -> cq.Workplane:
    return exterior().cut(cavidad())


def _ancho_interior(z0: float, z1: float) -> float:
    """Semiancho interior mínimo (pared vertical) entre z0 y z1."""
    return min(semiancho(z) for z in np.linspace(z0, z1, 25)) - PARED


# ───────────────────────── placa de switches ─────────────────────────
def contorno_placa(h: float, y0: float, y1: float) -> cq.Workplane:
    """Contorno de la placa crecido h."""
    lado = 21.6
    zc = Z_BAJAS
    partes = [redondeado(x, z, lado + 2 * h, lado + 2 * h, 3.0 + h, y0, y1) for _, x, z in TECLAS]
    m = lado / 2 + h
    partes.append(caja(-m, m, y0, y1, zc, zc + DZ_ALTA))
    return unir(partes[0], *partes[1:])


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
def geo_gancho(z: float):
    """x interior y exterior del vástago, punta del diente y pared, en el par de ganchos de altura z."""
    pared = _ancho_interior(z - GANCHO_L / 2 - DESLIZA, z + GANCHO_L / 2 + DESLIZA)
    punta = pared - 0.4                  # el diente no toca la pared
    vast = punta - GANCHO_SOLAPE - 0.4   # cara exterior del vástago
    return vast - GANCHO_B, vast, punta, pared


def gancho(z: float, lado: int) -> cq.Workplane:
    xi, xv, xp, _ = geo_gancho(z)
    a = xp - xv                       # vuelo del diente
    yd = GANCHO_Y
    pts = [(xi, SUELO - 0.2), (xv, SUELO - 0.2), (xv, yd), (xp, yd + a), (xp, yd + a + 1.2),
           (xp - 0.8, yd + a + 2.0), (xi, yd + a + 2.0)]
    pts = [(lado * x, y) for x, y in pts]
    g = prisma_z(pts, z - GANCHO_L / 2, z + GANCHO_L / 2)
    # nervio de refuerzo en la raíz, hacia el centro
    r = [(lado * (xi + 0.1), SUELO - 0.2), (lado * (xi - 2.5), SUELO - 0.2), (lado * (xi + 0.1), SUELO + 4.0)]
    return g.union(prisma_z(r, z - GANCHO_L / 2, z + GANCHO_L / 2))


def enganche(z: float, lado: int) -> cq.Workplane:
    """Cuña de la frontal que queda por debajo del diente (cara a 45° hasta la pared, sin soportes)."""
    _, xv, xp, pared = geo_gancho(z)
    x0 = xv + 0.4
    x1 = semiancho(z) - 0.6          # se funde con la pared
    cara = lambda x: GANCHO_Y + (x - xv) - GANCHO_HOLG * math.sqrt(2)
    tope = FONDO - PARED
    pts = [(x0, Y_CORTE), (x1, Y_CORTE), (x1, min(cara(x1), tope))]
    if cara(x1) > tope:
        pts.append((x0 + tope - cara(x0), tope))
    pts.append((x0, cara(x0)))
    pts = [(lado * x, y) for x, y in pts]
    return prisma_z(pts, z - GANCHO_L / 2, z + GANCHO_L / 2).intersect(exterior())


def diente_traba() -> cq.Workplane:
    """Diente de la lengüeta (cara vertical hacia la aleta; rampa del otro lado)."""
    y0, y1 = SUELO - 0.1, SUELO + DIENTE_H
    z0, z1 = DIENTE_Z, DIENTE_Z + DIENTE_L
    s = cq.Workplane("YZ").workplane(offset=-LENG_A / 2 + 0.6).polyline(
        [(y0, z0), (y1, z0), (y1, z1 - 0.9), (y1 - 0.9, z1), (y0, z1)]).close().extrude(LENG_A - 1.2)
    return s


def ranura_lengueta() -> cq.Workplane:
    """Corte en U de la lengüeta y muesca para la uña o un destornillador plano."""
    m, g = LENG_A / 2, LENG_RANURA
    cortes = [caja(s * m - g / 2, s * m + g / 2, -1, SUELO + 0.01, LENG_Z0, LENG_Z1 + g) for s in (-1, 1)]
    cortes.append(caja(-m - g / 2, m + g / 2, -1, SUELO + 0.01, LENG_Z1, LENG_Z1 + g))
    cortes += [cil_y(s * m, LENG_Z0, 1.8, -1, SUELO + 0.01) for s in (-1, 1)]   # raíz redondeada
    # muesca: rebaje en la espalda, más allá de la punta, que deja ver el canto de la lengüeta
    muesca = cq.Workplane("YZ").workplane(offset=-4).polyline(
        [(-0.1, LENG_Z1 - 0.2), (1.4, LENG_Z1 - 0.2), (1.4, LENG_Z1 + g + 0.6), (-0.1, LENG_Z1 + g + 3.4)]
    ).close().extrude(8)
    return unir(cortes[0], *cortes[1:], muesca)


# ───────────────────────── trasera ─────────────────────────
def cuna_placa() -> cq.Workplane:
    piezas = []
    z_fin = PCB_Z0 + PCB_L + 0.2
    for s in (-1, 1):
        a, b = sorted((s * 7.4, s * (PCB_MEDIO + 1.6)))
        piezas.append(caja(a, b, SUELO - 0.2, PCB_Y, PCB_Z0, z_fin))                      # apoyo del canto
        a, b = sorted((s * PCB_MEDIO, s * (PCB_MEDIO + 1.6)))
        piezas.append(caja(a, b, SUELO - 0.2, PCB_Y + PCB_T + 0.6, PCB_Z0, z_fin))        # guía lateral
        a, b = sorted((s * 6.8, s * (PCB_MEDIO + 1.6)))
        piezas.append(caja(a, b, SUELO - 0.2, PCB_Y + PCB_T + 0.6, z_fin, z_fin + 3.0))   # tope de esquina
    return unir(piezas[0], *piezas[1:])


def costillas_placa() -> cq.Workplane:
    """Sujetan la placa de switches contra la frontal, entre pines y cables."""
    y1 = Y_PLACA0 - 0.08
    zc, za = Z_BAJAS, Z_BAJAS + DZ_ALTA
    sitios = [(-20.9, zc - 6, 1.4, 7.0), (20.9, zc - 6, 1.4, 7.0), (-20.9, zc + 5, 1.4, 6.0),
              (20.9, zc + 5, 1.4, 6.0), (0.0, zc - 3, 1.8, 10.0), (-10.0, za + 3, 1.4, 6.0),
              (10.0, za + 3, 1.4, 6.0)]
    c = [caja(x - a / 2, x + a / 2, SUELO - 0.2, y1, z - l / 2, z + l / 2) for x, z, a, l in sitios]
    return unir(c[0], *c[1:])


def tope_final() -> cq.Workplane:
    """Columna de la trasera contra la que para la frontal al cerrar."""
    zi = LARGO - PARED
    col = caja(-5, 5, SUELO - 0.2, Y_CORTE - 0.2, zi - 1.8, zi + 0.4).intersect(exterior())
    return col.union(caja(-5, 5, Y_CORTE - 0.4, 17.5, zi - 1.8, zi - 0.1))


@lru_cache(None)
def make_trasera() -> cq.Workplane:
    b = cascara().intersect(caja(-40, 40, -1, Y_CORTE, -1, LARGO + 1))
    # pared inferior de 1,4 junto a la placa y paso de los componentes de la cara inferior
    b = b.cut(caja(-PCB_MEDIO, PCB_MEDIO, 6.6, Y_CORTE + 0.1, PCB_Z0, 8.0))
    b = b.union(cuna_placa().intersect(exterior()))
    b = b.union(costillas_placa()).union(tope_final())
    for z in GANCHOS_Z:
        for s in (-1, 1):
            b = b.union(gancho(z, s))
    b = b.cut(ranura_lengueta()).union(diente_traba())
    # ventana del receptáculo USB-C
    ventana = (cq.Workplane("XY").workplane(offset=-1)
               .center(0, USB_Y).rect(USB_VENT_A, USB_VENT_H).extrude(PCB_Z0 + 1.01)
               .edges("|Z").fillet(1.2))
    return b.cut(ventana)


# ───────────────────────── frontal ─────────────────────────
def bloque_teclas() -> cq.Workplane:
    """Collares de las teclas y asiento de la placa (cuelgan de la cara)."""
    bloque = contorno_placa(1.0, Y_PLACA0, FONDO - PARED + 0.1)
    for _, x, z in TECLAS:
        bloque = bloque.union(redondeado(x, z, APERTURA + 2 * COLLAR, APERTURA + 2 * COLLAR, 4.5,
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
        n = c.faces(">Y").chamfer(0.6)
        nervios.append(n)
    return unir(nervios[0], *nervios[1:])


@lru_cache(None)
def make_frontal() -> cq.Workplane:
    f = cascara().intersect(caja(-40, 40, Y_CORTE, FONDO + 1, -1, LARGO + 1))
    f = f.union(bloque_teclas())
    # paso de los ganchos de arriba junto a la esquina del asiento de la placa
    xi, z = geo_gancho(GANCHOS_Z[-1])[0], GANCHOS_Z[-1]
    for s in (-1, 1):
        x0, x1 = sorted((s * (xi - 0.3), s * (xi + 1.5)))
        f = f.cut(caja(x0, x1, Y_CORTE - 0.1, 20.2, z - GANCHO_L / 2 - DESLIZA - 0.2, z + GANCHO_L / 2 + 0.2))
    for _, x, z in TECLAS:
        f = f.cut(redondeado(x, z, APERTURA, APERTURA, TECLA_R + HOLG_BROCAL, Y_PLACA1, FONDO + 1))
    for _, x, z in TECLAS:
        f = f.union(nervios_guia(x, z))
    for z in GANCHOS_Z:
        for s in (-1, 1):
            f = f.union(enganche(z, s))
    # aleta de traba: baja hasta la lengüeta de la trasera
    aleta = caja(-ALETA_A / 2, ALETA_A / 2, ALETA_Y, FONDO - PARED + 0.1, ALETA_Z0, ALETA_Z1)
    aleta = aleta.edges("|X and <Y").chamfer(0.5)
    f = f.union(aleta)
    # pisador único sobre la carcasa metálica del USB-C (los cantos del PCB, libres para los cables)
    y_usb = PCB_Y + PCB_T + USB_TOP
    pisa = caja(-4, 4, y_usb + 0.15, FONDO - PARED + 0.1, 3.0, 7.0).edges("|X and <Y").chamfer(0.6)
    f = f.union(pisa)
    # mirilla del LED
    f = f.cut(cil_y(0, LED_Z, LED_D, FONDO - PARED - 1, FONDO + 1))
    return f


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
    sin_diente = tras.cut(diente_traba().translate((0, 0.001, 0))).cut(caja(-5, 5, SUELO, 6, DIENTE_Z - 0.1, DIENTE_Z + 3))
    base = sin_diente.union(brd)
    for dy in (14.0, 10.0, 6.0, 3.0, 1.0, 0.0):
        v = volumen_comun(movil.translate((0, dy, DESLIZA)), base)
        ok(v < 0.05, f"bajando, a {dy:4.1f} mm (desplazada {DESLIZA:.0f}): {v:.3f}")
    for s in (5.0, 4.0, 3.0, 2.0, 1.0, 0.0):
        v = volumen_comun(movil.translate((0, 0, s)), base)
        ok(v < 0.05, f"deslizando, faltan {s:3.1f} mm: {v:.3f}")
    pasa = volumen_comun(movil.translate((0, 0, DESLIZA)), diente_traba())
    ok(pasa > 0.5, f"la aleta pisa el diente a mitad de camino (la lengüeta tiene que ceder): {pasa:.1f}")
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
    ok(USB_Y - 4.5 >= 3.0, f"el capuchón queda {USB_Y - 4.5:.1f} mm por encima de la mesa: no levanta el stick")

    print("Tumbado en la mesa:")
    medio_apoyo = {z: semiancho(z) - CHAFLAN for z in (Z_BAJAS, Z_BAJAS + DZ_ALTA)}
    for _, x, z in TECLAS:
        margen = medio_apoyo[z] - abs(x)
        ok(margen > 5, f"tecla en x={x:+.1f}, z={z:.0f}: centro {margen:.1f} mm dentro del apoyo plano")
    ok(medio_apoyo[Z_BAJAS] >= X_BAJAS + TECLA / 2 - 0.5,
       f"apoyo plano de la cabeza {2 * medio_apoyo[Z_BAJAS]:.0f} mm (teclas de borde a borde {2 * X_BAJAS + TECLA:.1f})")

    print("Pared y cara:")
    for _, x, z in TECLAS:
        libre = semiancho(z) - CHAFLAN - (abs(x) + APERTURA / 2)
        ok(libre > 0.4, f"boca de la tecla en z={z:.0f}: {libre:.1f} mm hasta el chaflán")
    for z in GANCHOS_Z:
        xi = geo_gancho(z)[0]
        ok(xi > 6.0, f"ganchos z={z:.0f}: vástago en x=±{xi:.1f}…±{geo_gancho(z)[1]:.1f}")
    return fallos


def resistencia() -> None:
    print("Resistencia (PLA: deformación ≤ 2 %, rotura ~50 MPa en capa, ~30 MPa entre capas):")
    L = (DIENTE_Z + DIENTE_L / 2) - LENG_Z0
    h, b = SUELO, LENG_A
    for nombre, y in (("al cerrar / abrir (1,0 mm)", DIENTE_H - (ALETA_Y - SUELO)), ("abriendo de más (2,0 mm)", 2.0)):
        eps = 1.5 * h * y / L ** 2
        f = 3 * E_PLA * (b * h ** 3 / 12) * y / L ** 3
        print(f"  lengüeta, {nombre}: deformación {eps:.2%} · fuerza {f:.1f} N · margen ×{0.02 / eps:.1f}")
    brazo = GANCHO_Y + 1.0 - SUELO
    s = GANCHO_L * GANCHO_B ** 2 / 6
    for f in (10.0, 20.0):
        print(f"  gancho con {f:.0f} N de tirón: {f * brazo / s:.0f} MPa entre capas (6 ganchos: {6 * f:.0f} N en total)")
    print(f"  diente de traba con 30 N de empuje: {30 / (6.8 * DIENTE_L):.1f} MPa a cortante")
    brazo = FONDO - PARED - (SUELO + DIENTE_H / 2)
    print(f"  aleta de traba con 30 N: {30 * brazo / (ALETA_A * ALETA_L ** 2 / 6):.0f} MPa")
    chapa = (PLACA_REBAJE - SW_HUECO) / 2
    m = 100 / (4 * SW_HUECO) * chapa
    print(f"  chapa de la placa con 100 N sobre un switch: {6 * m / PLACA_CHAPA ** 2:.0f} MPa")
    vuelo = TECLA / 2 - POSTE_D / 2
    t = TECLA_W1 - TECLA_TECHO - 0.4
    for f in (20.0, 50.0):
        print(f"  techo de la tecla, {f:.0f} N en el borde (sin contar el faldón): {f * vuelo / (TECLA * t ** 2 / 6):.0f} MPa")
    area = 2 * 2.5 * PCB_T
    print(f"  topes del PCB con 20 N al enchufar: {20 / area:.0f} MPa de aplastamiento · "
          f"{10 * (PCB_Y + PCB_T / 2 - SUELO) / (3.9 * 3.0 ** 2 / 6):.0f} MPa en la raíz de cada tope")


# ───────────────────────── web ─────────────────────────
NEGRO = (0.075, 0.075, 0.08, 1.0)
BLANCO = (0.86, 0.86, 0.83, 1.0)
VERDE = (0.018, 0.80, 0.018, 1.0)      # #24e824 (LG Señal) en lineal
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
    lista = [("trasera", d(make_trasera(), -22), NEGRO), ("rp2040", d(placa_rp2040(), -6), PCB_COL),
             ("placa", d(make_placa(), 14), BLANCO), ("frontal", d(make_frontal(), 52), NEGRO)]
    for i, (n, x, z) in enumerate(TECLAS):
        lista.append((f"switch_{n}", d(sw_c.union(sw_v).translate((x, 0, z)), 26), OSCURO))
        lista.append((f"tecla_{n}", d(make_tecla().translate((x, 0, z)), 74), VERDE if n == "alta" else BLANCO))
    return lista


def en_placa(piezas: dict) -> list:
    sitios = {"trasera": (-62, 0), "frontal": (2, 0), "placa": (62, -42)}
    lista = [(n, piezas[n].translate((*sitios[n], 0)), BLANCO if n == "placa" else NEGRO) for n in sitios]
    for i in range(3):
        lista.append(("tecla", piezas["tecla"].translate((50 + 0, 10 + 23 * i, 0)), VERDE if i == 0 else BLANCO))
    return lista


def main() -> None:
    t0 = time.time()
    solidos = {"trasera": make_trasera(), "frontal": make_frontal(), "placa": make_placa(), "tecla": make_tecla()}
    print(f"Stick {2 * max(p[0] for p in PERFIL):.0f} × {FONDO:.0f} × {LARGO:.0f} mm "
          f"(agarre {2 * semiancho(40):.1f} × {FONDO:.0f}) · con teclas {Y_PLACA1 + TECLA_W1:.1f} mm de fondo")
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
