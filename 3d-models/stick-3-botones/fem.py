#!/usr/bin/env python3
"""Elementos finitos (3D, elástico lineal) de lo que el cálculo de mano no sabe hacer bien:
la torsión del cuerpo (secciones abiertas con el alabeo impedido) y un golpe de 100 N en el borde
de una tecla. No corre en CI (gmsh, scikit-fem, pyamg): escribe `fem.json`, que lee resistencia.py.

    uv run --python 3.11 --with cadquery --with trimesh --with manifold3d --with scipy --with gmsh \\
        --with scikit-fem --with pyamg 3d-models/stick-3-botones/fem.py

Hipótesis:
- PLA Tough isótropo (E de la ficha en capa); la anisotropía entra al comparar cada componente de
  tensión con su límite (en capa / entre capas). Las capas son planos y = cte.
- Torsión: dos manos agarran los 22 mm de cada extremo por fuera y giran. Las dos carcasas solo se
  tocan ahí (se ignoran ganchos, escalón y contacto: del lado seguro) y se reparten el par según su
  rigidez. El alabeo (z) queda libre en las manos.
- Tecla, a fondo: 100 N en unos 4 × 4 mm (centro, borde y esquina). El vástago en cruz sujeta de lado
  las paredes de su hueco y hace tope en el fondo; el faldón apoya en los cuatro topes de la boca y el
  techo en la carcasa del switch cuando recorren su holgura (contacto, solo empujan).
- Se informa el percentil 99,5 en volumen (las puntas en las aristas vivas son singularidades de
  la malla) y también el máximo.
"""
from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from pathlib import Path

import cadquery as cq
import gmsh
import numpy as np
import pyamg
import skfem
from scipy.sparse.linalg import cg
from skfem.helpers import sym_grad
from skfem.models.elasticity import lame_parameters, linear_elasticity

sys.path.insert(0, str(Path(__file__).parent))
import generate_stl as g  # noqa: E402
from resistencia import huella  # noqa: E402

E, NU = 2330.0, 0.35
SALIDA = Path(__file__).with_name("fem.json")
H = float(next((a.split("=")[1] for a in sys.argv if a.startswith("--h=")), 1.3))
AGARRE = 22.0            # mm de cada extremo que cubre una mano
PAR = 2000.0             # N·mm


def mallar(wp: cq.Workplane, h: float) -> skfem.MeshTet:
    with tempfile.TemporaryDirectory() as d:
        paso = f"{d}/p.step"
        cq.exporters.export(wp, paso)
        gmsh.initialize()
        gmsh.option.setNumber("General.Verbosity", 0)
        gmsh.model.occ.importShapes(paso)
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMax", h)
        gmsh.option.setNumber("Mesh.MeshSizeMin", h * 0.35)
        gmsh.option.setNumber("Mesh.Algorithm3D", 10)
        gmsh.model.mesh.generate(3)
        gmsh.model.mesh.optimize("Netgen")
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        _, nodos = gmsh.model.mesh.getElementsByType(4)
        gmsh.finalize()
    p = xyz.reshape(-1, 3)
    orden = -np.ones(int(tags.max()) + 1, int)
    orden[tags.astype(int)] = np.arange(len(tags))
    t = orden[nodos.astype(int)].reshape(-1, 4)
    usados, t = np.unique(t, return_inverse=True)
    return skfem.MeshTet(np.ascontiguousarray(p[usados].T), np.ascontiguousarray(t.reshape(-1, 4).T))


class Pieza:
    def __init__(self, wp, h, nombre):
        t0 = time.time()
        self.m = mallar(wp, h)
        self.el = skfem.ElementVector(skfem.ElementTetP2())
        self.b = skfem.Basis(self.m, self.el, intorder=2)
        lam, mu = lame_parameters(E, NU)
        self.lam, self.mu = lam, mu
        self.K = linear_elasticity(lam, mu).assemble(self.b).tocsr()
        # coordenadas y componente de cada grado de libertad
        n = self.b.N
        self.x = np.zeros((3, n))
        self.comp = np.zeros(n, int)
        mid = self.m.p[:, self.m.edges].mean(axis=1)
        for dofs, pts in ((self.b.nodal_dofs, self.m.p), (self.b.edge_dofs, mid)):
            for c in range(3):
                self.x[:, dofs[c]] = pts
                self.comp[dofs[c]] = c
        # nodos (vértices y medios) en la superficie
        caras = self.m.boundary_facets()
        en_borde = np.zeros(n, bool)
        en_borde[self.b.get_dofs(facets=caras).all()] = True
        self.borde = en_borde
        print(f"  {nombre}: {self.m.t.shape[1]} tetraedros, {n} incógnitas ({time.time() - t0:.0f} s)")

    def resolver(self, fijos, valores, f=None):
        n = self.b.N
        u = np.zeros(n)
        u[fijos] = valores
        f = np.zeros(n) if f is None else f
        libres = np.setdiff1d(np.arange(n), fijos)
        rhs = f[libres] - self.K[libres][:, fijos] @ u[fijos]
        A = self.K[libres][:, libres].tocsr()
        # modos de sólido rígido para el multimalla
        x, y, z = self.x[:, libres]
        c = self.comp[libres]
        B = np.zeros((len(libres), 6))
        for k in range(3):
            B[c == k, k] = 1.0
        B[:, 3] = np.where(c == 0, -y, np.where(c == 1, x, 0))
        B[:, 4] = np.where(c == 1, -z, np.where(c == 2, y, 0))
        B[:, 5] = np.where(c == 2, -x, np.where(c == 0, z, 0))
        ml = pyamg.smoothed_aggregation_solver(A, B=B, smooth="energy", max_coarse=500)
        sol, info = cg(A, rhs, rtol=1e-7, maxiter=600, M=ml.aspreconditioner())
        if info != 0:
            raise RuntimeError(f"el sistema no converge ({info})")
        u[libres] = sol
        return u

    def tensiones(self, u):
        """σ en los puntos de integración, y volumen y posición de cada punto."""
        w = self.b.interpolate(u)
        e = sym_grad(w)
        tr = e[0, 0] + e[1, 1] + e[2, 2]
        s = 2 * self.mu * e
        for i in range(3):
            s[i, i] = s[i, i] + self.lam * tr
        pos = np.asarray(self.b.global_coordinates().value)
        return np.asarray(s), self.b.dx, pos


def medidas(s):
    """Las cuatro tensiones que se comparan con sus límites (capas = planos y = cte.)."""
    sxx, syy, szz = s[0, 0], s[1, 1], s[2, 2]
    sxy, syz, sxz = s[0, 1], s[1, 2], s[0, 2]
    plano = (sxx + szz) / 2 + np.sqrt(((sxx - szz) / 2) ** 2 + sxz ** 2)
    return {"entre_traccion": np.maximum(syy, 0), "entre_cortante": np.hypot(sxy, syz),
            "capa_traccion": np.maximum(plano, 0), "capa_compresion": -np.minimum((sxx + szz) / 2, 0) * 1.0}


def percentil(v, w, q):
    o = np.argsort(v, axis=None)
    vv, ww = v.ravel()[o], w.ravel()[o]
    a = np.cumsum(ww)
    return float(vv[np.searchsorted(a, q * a[-1])])


def resumen(s, dx, mascara):
    out = {}
    for k, v in medidas(s).items():
        out[k] = {"p995": round(percentil(v[mascara], dx[mascara], 0.995), 2), "max": round(float(v[mascara].max()), 2)}
    return out


def torsion(h: float) -> dict:
    yc = g.FONDO / 2
    piezas = {n: Pieza(p, h, n) for n, p in (("trasera", g.make_trasera()), ("frontal", g.make_frontal()))}
    sol, pares = {}, {}
    for n, p in piezas.items():
        x, y, z = p.x
        fuera = p.borde & ((np.abs(x) > g.ANCHO / 2 - 1.2) | (y < 0.05) | (y > g.FONDO - 0.05))
        abajo = fuera & (z < AGARRE) & (p.comp < 2)
        arriba = fuera & (z > g.LARGO - AGARRE) & (p.comp < 2)
        # un punto fijo en z para que no se vaya de largo
        zfijo = np.where(fuera & (z < AGARRE) & (p.comp == 2))[0][:1]
        fijos = np.concatenate([np.where(abajo | arriba)[0], zfijo])
        val = np.zeros(p.b.N)
        giro = 0.01                                   # rad, arriba
        val[arriba & (p.comp == 0)] = -giro * (y[arriba & (p.comp == 0)] - yc)
        val[arriba & (p.comp == 1)] = giro * x[arriba & (p.comp == 1)]
        u = p.resolver(fijos, val[fijos])
        r = p.K @ u
        a = np.where(arriba)[0]
        par = float(np.sum(np.where(p.comp[a] == 0, -(y[a] - yc) * r[a], x[a] * r[a])))
        sol[n], pares[n] = u, par
        print(f"  {n}: rigidez a torsión {par / giro / 1000:.1f} N·m/rad")
    total = sum(pares.values())
    k = PAR / total                                    # escala hasta el par pedido
    res = {"par_Nmm": PAR, "giro_grados": round(math.degrees(0.01 * k), 2), "agarre_mm": AGARRE, "h": h, "piezas": {}}
    for n, p in piezas.items():
        s, dx, pos = p.tensiones(sol[n] * k)
        libre = (pos[2] > AGARRE + 1.0) & (pos[2] < g.LARGO - AGARRE - 1.0)
        res["piezas"][n] = {"parte_del_par": round(pares[n] / total, 3), "entre_manos": resumen(s, dx, libre),
                            "toda": resumen(s, dx, np.ones_like(libre))}
    return res


def golpe_tecla(h: float, fuerza: float = 100.0) -> dict:
    t = g.make_tecla()
    p = Pieza(t, h, "tecla")
    x, y, z = p.x
    y0, ytop = g.Y_PLACA1 + g.TECLA_W0, g.Y_PLACA1 + g.TECLA_W1
    boca = g.CRUZ_BOCA + 0.05
    cruz = (((np.abs(x) <= g.CRUZ_L / 2 + boca) & (np.abs(z) <= g.CRUZ_A / 2 + boca)) |
            ((np.abs(z) <= g.CRUZ_L / 2 + boca) & (np.abs(x) <= g.CRUZ_A / 2 + boca))) & (y <= y0 + g.CRUZ_F + 0.05)
    # el vástago sujeta de lado las paredes de la cruz (la tecla puede deslizar) y hace tope en su fondo
    fondo = (np.abs(y - (y0 + g.CRUZ_F)) < 0.02) & cruz
    sujeta = np.where(p.borde & ((cruz & (p.comp != 1)) | (fondo & (p.comp == 1))))[0]
    # apoyos que solo empujan hacia +y: (nodos, cuánto puede bajar cada uno antes de tocar)
    hueco_sw = (g.Y_PLACA1 + g.TECLA_TECHO - g.RECORRIDO) - (g.Y_PLACA1 + 6.6)
    techo = np.where(p.borde & (p.comp == 1) & (np.abs(y - (g.Y_PLACA1 + g.TECLA_TECHO)) < 0.02)
                     & (np.abs(x) < 5.8) & (np.abs(z) < 6.0) & (np.hypot(x, z) > g.POSTE_D / 2 + 0.3))[0]
    bajo = p.borde & (p.comp == 1) & (np.abs(y - y0) < 0.02)
    a, w = g.TOPE_X, g.TOPE_L / 2
    topes = np.where(bajo & (((np.abs(x) >= a) & (np.abs(z) <= w)) | ((np.abs(z) >= a) & (np.abs(x) <= w))))[0]
    cand = np.concatenate([techo, topes])
    # los topes nominales entran 0,10 antes que el fondo del switch: aquí se toma holgura 0 (tocan justo)
    hueco_tope = max(g.TOPE_HOLG, 0.0)
    hueco = np.concatenate([np.full(len(techo), hueco_sw), np.full(len(topes), hueco_tope)])
    out = {"fuerza_N": fuerza, "h": h, "hueco_switch_mm": round(hueco_sw, 2), "hueco_tope_mm": hueco_tope, "casos": {}}
    medio = g.TECLA / 2
    zonas = {"centro": (-2.0, 2.0, -2.0, 2.0), "borde": (medio - 4.5, medio, -2.2, 2.2),
             "esquina": (medio - 5.0, medio, medio - 5.0, medio)}
    caras = p.m.boundary_facets()
    c = p.m.p[:, p.m.facets[:, caras]].mean(axis=1)
    for nombre, (xa, xb, za, zb) in zonas.items():
        arriba = caras[(c[1] > ytop - 1.2) & (c[0] > xa) & (c[0] < xb) & (c[2] > za) & (c[2] < zb)]
        fb = skfem.FacetBasis(p.m, p.el, facets=arriba, intorder=3)
        area = float(fb.dx.sum())

        @skfem.LinearForm
        def carga(v, w):
            return -fuerza / area * v.value[1]

        f = carga.assemble(fb)
        activos = np.array([], int)                      # índices dentro de «cand»
        for it in range(30):
            fijos = np.concatenate([sujeta, cand[activos]])
            val = np.concatenate([np.zeros(len(sujeta)), -hueco[activos]])
            u = p.resolver(fijos, val, f)
            r = p.K @ u - f
            nuevos = np.where(u[cand] < -hueco - 5e-4)[0]
            sueltos = activos[r[cand[activos]] < -0.02]
            sig = np.union1d(np.setdiff1d(activos, sueltos), nuevos)
            if np.array_equal(sig, activos):
                break
            activos = sig
        en_topes = float(r[cand[activos[activos >= len(techo)]]].sum()) if len(activos) else 0.0
        en_switch = float(r[cand[activos[activos < len(techo)]]].sum()) if len(activos) else 0.0
        s, dx, pos = p.tensiones(u)
        y_cuerpo = pos[1] > y0 + 0.6
        poste = (np.hypot(pos[0], pos[2]) < g.POSTE_D / 2 + 0.2) & (pos[1] < y0 + g.CRUZ_F + 0.5)
        bajo_carga = (pos[0] > xa - 0.6) & (pos[0] < xb + 0.6) & (pos[2] > za - 0.6) & (pos[2] < zb + 0.6) & (pos[1] > ytop - 1.4)
        desp = float(-u[p.comp == 1].min())
        print(f"  tecla, {nombre}: flecha máx {desp:.2f} mm · topes {en_topes:.0f} N · switch {en_switch:.0f} N "
              f"({it + 1} vueltas)")
        out["casos"][nombre] = {"topes_N": round(en_topes, 1), "switch_N": round(en_switch, 1),
                                "flecha_mm": round(desp, 3),
                                "cuerpo": resumen(s, dx, y_cuerpo & ~poste & ~bajo_carga),
                                "poste": resumen(s, dx, poste)}
    return out


def main() -> None:
    t0 = time.time()
    out = {"huella": huella()}
    if "--solo-tecla" not in sys.argv:
        out["torsion"] = torsion(H)
        print(json.dumps(out["torsion"], indent=1))
    if "--solo-torsion" not in sys.argv:
        out["tecla"] = golpe_tecla(min(H, 0.8))
        print(json.dumps(out["tecla"], indent=1))
    if not any(a.startswith("--solo") or a == "--prueba" for a in sys.argv):
        SALIDA.write_text(json.dumps(out, indent=1) + "\n")
        print("escrito", SALIDA)
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
