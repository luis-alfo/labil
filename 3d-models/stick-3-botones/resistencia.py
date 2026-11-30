#!/usr/bin/env python3
"""Resistencia del stick en PLA Tough, para usarlo trasteando. Lo llama generate_stl.py (también
corre solo) y todo sale de los parámetros y de la geometría real: si cambia una cota, cambian
los números.

Método: cálculo de mano (vigas, placas, contacto) más secciones reales cortadas del modelo para
flexión y torsión (Saint-Venant por diferencias finitas). Las cargas son supuestas y se dicen.
La caída se trata como una carga estática equivalente: es una estimación, no una garantía.

Orientación de capa (lo débil es entre capas):
    trasera  espalda en la cama → capas paralelas a la espalda (planos y = cte.)
    frontal  cara en la cama    → capas paralelas a la cara (planos y = cte.)
    placa    plana              → capas y = cte.
    tecla    de pie              → capas y = cte. (el faldón trabaja entre capas, el techo en capa)
Todo lo que se dobla con tensión a lo largo de «y» (paredes, ganchos, faldones) trabaja entre capas.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

import generate_stl as g

# ───────────────── material: Bambu PLA Tough, ficha técnica V1.0 ─────────────────
# ISO 527 / 178 / 179, probetas impresas al 100 %, recocidas y secas (lo real queda por debajo).
FICHA = {"E_xy": 2330, "E_z": 2110, "traccion_xy": 44, "traccion_z": 39, "alarg_xy": 8.2, "alarg_z": 5.6,
         "flexion_xy": 92, "flexion_z": 71, "charpy_xy": 31.2, "densidad": 1.26}
E = FICHA["E_xy"]
S_CAPA = 40.0           # diseño, a lo largo de las capas: 44 − 2 desviaciones (ficha)
S_ENTRE = 20.0          # SUPUESTO: la mitad de los 39 de la ficha (paredes finas, ventilador al 100 %, sin recocer)
T_CAPA, T_ENTRE = 0.6 * S_CAPA, 0.6 * S_ENTRE        # cortante ≈ 0,6 de la tracción (SUPUESTO)
S_FATIGA = 0.5 * FICHA["traccion_xy"]                # SUPUESTO: 10⁴ ciclos, en capa
EPS_UNA = 0.025         # SUPUESTO: deformación admisible una vez (la ficha rompe al 8,2 %)
KT_RAIZ = 1.3           # SUPUESTO: concentración en la raíz redondeada (R 0,9) de la lengüeta
G = E / (2 * 1.35)      # módulo de cortadura (ν ≈ 0,35)

# ───────────────── electrónica y uso (SUPUESTOS) ─────────────────
M_SWITCH = 3.5e-3       # kg, Cherry MX con pines
M_RP2040 = 2.0e-3
M_CABLES = 1.0e-3
ALTURA = 0.75           # m, de la mesa al suelo
TAU = 0.4e-3            # s, duración del choque en suelo duro (0,3–1 ms en aparatos de plástico)
MU = 0.2                # rozamiento PLA–PLA

OBJ_USO, OBJ_ABUSO, OBJ_CAIDA = 2.0, 2.0, 2.0      # se imprime una sola vez: FS ≥ 2 en todo
F_GOLPE = 100.0         # N, golpe sobre una tecla
F_CABLE = 20.0          # N, tirar, empujar o torcer el cable
FEM = Path(__file__).with_name("fem.json")
TORSION = 2000.0        # N·mm: retorcerlo con las dos manos (agarre ~300 N, μ 0,5, radio 13 mm)


def masas() -> dict[str, float]:
    """kg. Las piezas impresas, como si fueran macizas (cota superior: la inercia sale por arriba)."""
    v = lambda wp: wp.val().Volume() * 1e-9
    d = FICHA["densidad"] * 1000
    m = {"trasera": v(g.make_trasera()) * d, "frontal": v(g.make_frontal()) * d, "placa": v(g.make_placa()) * d,
         "tecla": v(g.make_tecla()) * d}
    m["conjunto"] = m["placa"] + 3 * (M_SWITCH + m["tecla"])           # lo que va en la placa de switches
    m["total"] = m["trasera"] + m["frontal"] + m["conjunto"] + M_RP2040 + M_CABLES
    return m


# ───────────────── secciones reales ─────────────────
def poligonos(pieza, z: float) -> list:
    """Corte de la pieza en z como polígonos de shapely. Sin `polygons_full` de trimesh, que pide rtree
    (el CI no lo instala): los contornos se combinan por par-impar, como en costes.py."""
    m = g.malla(pieza, 0.05, 0.3)
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    anillos = [shapely.geometry.Polygon(p[:, :2]).buffer(0) for p in s.discrete if len(p) >= 4]
    geo = shapely.geometry.Polygon()
    for a in sorted(anillos, key=lambda q: -q.area):
        geo = geo.symmetric_difference(a)
    partes = getattr(geo, "geoms", [geo])
    return [p for p in partes if p.geom_type == "Polygon" and p.area > 0.05]


def momentos(polys) -> tuple[float, float, float, float, float, tuple]:
    """Área, centroide (x, y), inercias centroidales Ixx (flexión con carga en y) e Iyy, y extremos."""
    a = sx = sy = ixx = iyy = 0.0
    for p in polys:
        p = shapely.geometry.polygon.orient(p, 1.0)
        for anillo in [p.exterior, *p.interiors]:
            x, y = np.array(anillo.coords).T
            x0, y0, x1, y1 = x[:-1], y[:-1], x[1:], y[1:]
            c = x0 * y1 - x1 * y0
            a += c.sum() / 2
            sx += ((x0 + x1) * c).sum() / 6
            sy += ((y0 + y1) * c).sum() / 6
            ixx += ((y0 ** 2 + y0 * y1 + y1 ** 2) * c).sum() / 12
            iyy += ((x0 ** 2 + x0 * x1 + x1 ** 2) * c).sum() / 12
    cx, cy = sx / a, sy / a
    b = shapely.union_all(polys).bounds
    return a, cx, cy, ixx - a * cy ** 2, iyy - a * cx ** 2, b


def torsion(polys, h: float = 0.1) -> tuple[float, float]:
    """Saint-Venant con la función de Prandtl (∇²φ = −2, φ = 0 en el borde; los huecos interiores se
    tratan como bordes libres, del lado seguro). Devuelve J (mm⁴) y |∇φ| máx (mm): τ = T·|∇φ|/ΣJ."""
    geo = shapely.union_all(polys)
    x0, y0, x1, y1 = geo.bounds
    xs = np.arange(x0 - h, x1 + 2 * h, h)
    ys = np.arange(y0 - h, y1 + 2 * h, h)
    X, Y = np.meshgrid(xs, ys)
    dentro = shapely.contains_xy(geo, X, Y)
    idx = -np.ones(X.shape, int)
    n = int(dentro.sum())
    idx[dentro] = np.arange(n)
    filas, cols, vals = [np.arange(n)], [np.arange(n)], [np.full(n, 4.0)]
    ii, jj = np.nonzero(dentro)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        vi, vj = ii + di, jj + dj
        k = idx[vi, vj]
        ok = k >= 0
        filas.append(idx[ii[ok], jj[ok]])
        cols.append(k[ok])
        vals.append(np.full(ok.sum(), -1.0))
    A = coo_matrix((np.concatenate(vals), (np.concatenate(filas), np.concatenate(cols))), shape=(n, n)).tocsr()
    phi = spsolve(A, np.full(n, 2 * h * h))
    F = np.zeros(X.shape)
    F[dentro] = phi
    gy, gx = np.gradient(F, h)
    grad = np.hypot(gx, gy)[dentro].max()
    return 2 * phi.sum() * h * h, grad


def huella() -> str:
    """Resumen de la geometría que analiza fem.py: si cambia, fem.json queda caducado."""
    v = []
    for p in (g.make_trasera(), g.make_frontal(), g.make_tecla()):
        s = p.val()
        v += [round(s.Volume(), -1), round(s.Area(), -1)]
    return hashlib.sha1(json.dumps(v).encode()).hexdigest()[:12]


def peor_fem(bloques: dict) -> tuple[str, float, float, str, float]:
    """De varios resúmenes de fem.py, la tensión con menos margen: (dónde, σ p99,5, límite, capa, máx)."""
    lim = {"entre_traccion": (S_ENTRE, "entre capas"), "entre_cortante": (T_ENTRE, "cortante, ent."),
           "capa_traccion": (S_CAPA, "en capa")}
    lista = [(lim[k][0] / max(r[k]["p995"], 1e-6), n, r[k]["p995"], lim[k][0], lim[k][1], r[k]["max"])
             for n, r in bloques.items() for k in lim]
    _, n, s, l, capa, mx = min(lista)
    return n, s, l, capa, mx


# ───────────────── tabla ─────────────────
class Tabla:
    def __init__(self):
        self.filas, self.fallos = [], []

    def caso(self, grupo, punto, carga, sigma, limite, capa, objetivo, nota="", unidad="MPa"):
        fs = limite / sigma if sigma > 0 else float("inf")
        bien = fs >= objetivo
        self.filas.append((grupo, punto, carga, sigma, limite, capa, fs, objetivo, bien, nota))
        marca = "✓" if bien else "✗"
        print(f"  {marca} {grupo:22s} {punto:44s} {carga:22s} {sigma:6.1f} {unidad} / {limite:4.1f} ({capa:11s}) "
              f"FS {fs:5.1f} (≥ {objetivo:.1f}){'  · ' + nota if nota else ''}")
        if not bien:
            self.fallos.append(f"{grupo} · {punto}: FS {fs:.2f} < {objetivo}")


def calcular() -> list[str]:
    t = Tabla()
    m = masas()
    v = math.sqrt(2 * 9.81 * ALTURA)
    a = math.pi * v / (2 * TAU)
    print(f"Resistencia (PLA Tough, ficha V1.0: E {E} MPa, tracción {FICHA['traccion_xy']} en capa / "
          f"{FICHA['traccion_z']} entre capas, rotura al {FICHA['alarg_xy']} %)")
    print(f"  diseño: {S_CAPA:.0f} MPa en capa, {S_ENTRE:.0f} entre capas (supuesto), cortante ×0,6, fatiga "
          f"{S_FATIGA:.0f} MPa a 10⁴ ciclos (supuesto)")
    print(f"  masas: stick {m['total'] * 1000:.0f} g (piezas macizas) · placa con switches y teclas "
          f"{m['conjunto'] * 1000:.1f} g · frontal {m['frontal'] * 1000:.1f} g · trasera {m['trasera'] * 1000:.1f} g")
    print(f"  caída de {ALTURA} m: llega a {v:.2f} m/s; choque de {TAU * 1000:.1f} ms → pico ≈ {a / 9.81:.0f} g "
          f"(supuesto; con 1 ms serían {a * TAU / 1e-3 / 9.81:.0f} g)")

    # ── caídas ──
    gr = "caída plana: espalda"
    f = m["conjunto"] * a
    marco = shapely.box(-g.PLACA_MEDIO, g.PLACA_Z0, g.PLACA_MEDIO, g.PLACA_Z1)
    for _, x, z in g.TECLAS:
        marco = marco.difference(shapely.box(x - g.PLACA_REBAJE / 2, z - g.PLACA_REBAJE / 2,
                                               x + g.PLACA_REBAJE / 2, z + g.PLACA_REBAJE / 2))
    costillas = shapely.union_all([shapely.box(s * x0, z0, s * x1, z1) if s > 0 else shapely.box(-x1, z0, -x0, z1)
                                   for x0, x1, z0, z1 in g.costillas_placa() for s in (-1, 1)])
    apoyo = marco.intersection(costillas).area
    t.caso(gr, "placa de switches sobre las costillas", f"{f:.0f} N", f / apoyo, S_CAPA, "compresión", OBJ_CAIDA,
           f"{apoyo:.0f} mm² de apoyo")
    f = M_RP2040 * a
    area = 2 * (g.PCB_A / 2 - 7.4) * g.PCB_L
    t.caso(gr, "RP2040 sobre sus apoyos", f"{f:.0f} N", f / area, S_CAPA, "compresión", OBJ_CAIDA)

    gr = "caída plana: cara"
    f = (M_SWITCH + m["tecla"]) * a
    brida = 15.6 ** 2 - g.SW_HUECO ** 2
    t.caso(gr, "switch con su tecla sobre la chapa", f"{f:.0f} N", f / brida, S_CAPA, "compresión", OBJ_CAIDA,
           "las teclas llegan a fondo justo cuando la cara toca el suelo (enrasadas)")

    gr = "caída de canto"
    f = (m["conjunto"] - 3 * m["tecla"]) * a
    w = f / (g.PLACA_Z1 - g.PLACA_Z0)
    tt = g.ASIENTO - g.HOLG_PLACA
    brazo_a = g.RELLENO_Y - (g.Y_PLACA0 + g.PLACA_T / 2)          # por encima, el relleno lo une a la pared
    t.caso(gr, f"asiento de la placa, a los lados ({tt:.1f} mm)", f"{f:.0f} N", 6 * w * brazo_a / tt ** 2,
           S_ENTRE, "entre capas", OBJ_CAIDA, f"brazo {brazo_a:.1f} mm hasta el relleno")
    f = M_RP2040 * a
    brazo = g.PCB_Y + g.PCB_T / 2 - g.SUELO
    t.caso(gr, f"guía lateral de la RP2040 ({g.GUIA_T:.1f} mm)", f"{f:.0f} N",
           6 * f * brazo / (g.PCB_L * g.GUIA_T ** 2), S_ENTRE, "entre capas", OBJ_CAIDA)
    f = (m["frontal"] + m["conjunto"]) * a
    w = f / (g.Z_TAPA - g.PARED)
    t.caso(gr, f"escalón de las paredes ({g.LABIO_X:.1f} × {g.LABIO_Y:.1f})", f"{f:.0f} N",
           6 * w * g.LABIO_Y / 2 / g.LABIO_X ** 2, S_ENTRE, "entre capas", OBJ_CAIDA,
           "sin él, los ganchos se llevaban el golpe")
    f = m["tecla"] * a
    solape = (g.FONDO - 0.8) - (g.Y_PLACA1 + g.TECLA_W0)
    t.caso(gr, "tecla contra un nervio guía", f"{f:.0f} N", f / (solape * 1.0), S_CAPA, "aplastamiento", OBJ_CAIDA,
           f"{solape:.1f} mm de contacto")

    gr = "caída sobre un extremo"
    f = (m["conjunto"] - 3 * m["tecla"]) * a
    tt = g.ASIENTO_Z - g.HOLG_PLACA
    t.caso(gr, f"asiento de la placa, en el extremo ({tt:.1f} mm)", f"{f:.0f} N",
           6 * f * g.PLACA_T / 2 / (2 * g.PLACA_MEDIO * tt ** 2), S_ENTRE, "entre capas", OBJ_CAIDA)
    f = (m["frontal"] + m["conjunto"]) * a
    af = momentos(poligonos(g.make_frontal(), g.PARED + 1.0))[0]
    t.caso(gr, "la frontal empuja la tapa de abajo", f"{f:.0f} N", f / af, S_CAPA, "compresión", OBJ_CAIDA,
           "tapas enteras: la traba no recibe el golpe (antes: labio 48 MPa)")
    f = (m["trasera"] + M_RP2040) * a
    at = momentos(poligonos(g.make_trasera(), g.Z_TAPA - 1.0))[0]
    t.caso(gr, "la trasera empuja la tapa de arriba", f"{f:.0f} N", f / at, S_CAPA, "compresión", OBJ_CAIDA)
    f = M_RP2040 * a
    ancho = g.PCB_MEDIO + g.GUIA_T - 6.8
    t.caso(gr, "topes de esquina de la RP2040", f"{f:.0f} N",
           6 * f * brazo / (2 * ancho * 3.0 ** 2), S_ENTRE, "entre capas", OBJ_CAIDA)

    # ── teclas ──
    fem = json.loads(FEM.read_text()) if FEM.exists() else None
    if fem is None or fem.get("huella") != huella():
        t.fallos.append("fem.json no existe o es de otra geometría: ejecutar fem.py")
        print("  ✗ fem.json no existe o es de otra geometría: ejecutar fem.py")
    gr = "golpe sobre una tecla"
    if fem and "tecla" in fem:
        for caso, c in fem["tecla"]["casos"].items():
            n, s, l, capa, mx = peor_fem({"poste": c["poste"], "faldón y techo": c["cuerpo"]})
            t.caso(gr, f"FEM, en el {caso}: {n}", f"{F_GOLPE:.0f} N", s, l, capa, OBJ_ABUSO,
                   f"topes {c['topes_N']:.0f} N, flecha {c['flecha_mm']:.2f} mm, máx. puntual {mx:.0f} MPa")
    f = F_GOLPE
    vuelo = (g.PLACA_REBAJE - g.SW_HUECO) / 2
    t.caso(gr, "chapa de la placa alrededor del switch", f"{f:.0f} N",
           6 * (f / (4 * g.SW_HUECO) * vuelo) / g.PLACA_CHAPA ** 2, S_CAPA, "en capa", OBJ_ABUSO,
           "el marco apoya en un carril continuo")
    cruz = 2 * g.CRUZ_L * g.CRUZ_A - g.CRUZ_A ** 2
    t.caso(gr, "poste en cruz, todo el golpe por el vástago", f"{f:.0f} N", f / (math.pi * g.POSTE_D ** 2 / 4 - cruz),
           S_CAPA, "compresión", OBJ_ABUSO)
    tope = 4 * g.TOPE_L * (g.APERTURA / 2 - g.TOPE_X)
    t.caso(gr, "topes de la boca (un solo tope)", f"{f:.0f} N", f / (tope / 4), S_CAPA, "compresión", OBJ_ABUSO)

    gr = "golpe lateral en tecla"
    f = 30.0
    brazo = g.TECLA_TECHO - ((g.TECLA_W0 + (g.FONDO - 0.8 - g.Y_PLACA1)) / 2)
    t.caso(gr, f"faldón contra el nervio ({g.TECLA_PARED:.1f} mm)", f"{f:.0f} N",
           6 * f * brazo / (g.TECLA * g.TECLA_PARED ** 2), S_ENTRE, "entre capas", OBJ_ABUSO,
           "viga en voladizo del ancho de la tecla (del lado seguro)")
    gr = "tirón de una tecla"
    f = 30.0
    vuelo = (g.PLACA_REBAJE - g.SW_HUECO) / 2
    mto = f / (4 * g.SW_HUECO) * vuelo
    t.caso(gr, "chapa de la placa (clips del switch)", f"{f:.0f} N", 6 * mto / g.PLACA_CHAPA ** 2, S_CAPA,
           "en capa", OBJ_ABUSO, f"y a los 8 ganchos, {f / 8:.1f} N cada uno")

    # ── con la mano ──
    gr = "apretar con la mano"
    f, largo = 300.0, 70.0
    q = f / (largo * g.FONDO)
    l = g.RELLENO_Y - g.SUELO
    t.caso(gr, f"paredes laterales (vano {l:.1f} mm)", f"{f:.0f} N en {largo:.0f} mm", 0.75 * q * l ** 2 / g.PARED ** 2,
           S_ENTRE, "entre capas", OBJ_ABUSO, "por encima, el relleno lateral")
    q = f / (largo * g.ANCHO)
    l = 2 * g.X_PARED
    t.caso(gr, f"espalda, de cara a espalda (vano {l:.1f})", f"{f:.0f} N en {largo:.0f} mm",
           0.75 * q * l ** 2 / g.SUELO ** 2, S_CAPA, "en capa", OBJ_ABUSO, "sin contar costillas ni cuna")

    lengueta = g.caja(-g.LENG_A / 2 - 0.5, g.LENG_A / 2 + 0.5, -1, g.SUELO + g.DIENTE_H + 0.3, g.LENG_Z0, g.LARGO)
    piezas = {"trasera": g.make_trasera().cut(lengueta), "frontal": g.make_frontal()}
    zs = {"zona de la placa": 14.0, "entre teclas": g.Z_TECLA + g.PASO / 2, "tecla del medio": g.TECLAS[1][2],
          "lengüeta": g.LENG_Z0 + 8.0}
    secc = {n: {k: poligonos(p, z) for k, p in piezas.items()} for n, z in zs.items()}

    gr = "doblar con las manos"
    f, vano = 200.0, 80.0
    mf = f * vano / 4
    for eje, ii in (("cara-espalda", 3), ("de lado", 4)):
        peor = (0, "")
        for n, ps in secc.items():
            props = {k: momentos(p) for k, p in ps.items()}
            itot = sum(pr[ii] for pr in props.values())
            for k, pr in props.items():
                if ii == 3:
                    c = max(pr[5][3] - pr[2], pr[2] - pr[5][1])
                else:
                    c = max(pr[5][2] - pr[1], pr[1] - pr[5][0])
                s = mf * c / itot
                if s > peor[0]:
                    peor = (s, f"{k}, {n}")
        t.caso(gr, f"{eje}: {peor[1]}", f"{f:.0f} N, vano {vano:.0f}", peor[0], S_CAPA, "en capa", OBJ_ABUSO,
               "las dos carcasas sin trabajar juntas (del lado seguro)")

    gr = "retorcer"
    if fem and "torsion" in fem:
        tf = fem["torsion"]
        for pieza, d in tf["piezas"].items():
            n, s, l, capa, mx = peor_fem({pieza: d["entre_manos"]})
            t.caso(gr, f"FEM, {pieza} entre las manos", f"{tf['par_Nmm'] / 1000:.0f} N·m", s, l, capa, OBJ_ABUSO,
                   f"se lleva el {d['parte_del_par']:.0%} del par, máx. puntual {mx:.1f} MPa, giro {tf['giro_grados']:.1f}°")
    abierto = {n: {k: torsion(p) for k, p in ps.items()} for n, ps in secc.items()}
    sv = max(TORSION * r[1] / sum(x[0] for x in res.values()) for res in abierto.values() for r in res.values())
    print(f"  · cota pesimista sin extremos que frenen el alabeo (Saint-Venant, secciones abiertas): {sv:.1f} MPa; "
          "es el método que daba FS 1,0 y no representa un cuerpo de 52 mm libres entre dos tapas macizas")

    # ── cable ──
    gr = "cable USB, empujar"
    topes = 2 * (g.PCB_MEDIO - 6.8) * g.PCB_T
    t.caso(gr, "canto de la RP2040 contra los topes de esquina", f"{F_CABLE:.0f} N", F_CABLE / topes, S_CAPA,
           "compresión", OBJ_ABUSO)
    ancho = g.PCB_MEDIO + g.GUIA_T - 6.8
    t.caso(gr, "raíz de los topes de esquina", f"{F_CABLE:.0f} N",
           6 * F_CABLE * (g.PCB_Y + g.PCB_T / 2 - g.SUELO) / (2 * ancho * 3.0 ** 2), S_ENTRE, "entre capas", OBJ_ABUSO)
    gr = "cable USB, tirar"
    apoyo = (g.PCB_A - g.USB_VENT_A) * g.PCB_T
    t.caso(gr, "canto de la RP2040 contra la pared, junto a la ventana", f"{F_CABLE:.0f} N", F_CABLE / apoyo, S_CAPA,
           "compresión", OBJ_ABUSO, "el conector a la placa lo aguantan sus soldaduras: sin calcular")
    gr = "cable USB tirado de lado"
    f, cap, ins = F_CABLE, 25.0, 6.5
    fv = f * (1 + cap / ins)
    area = (g.PCB_Z0 - (g.PCB_Z0 - g.USB_VUELA)) * (g.USB_TOP + g.PCB_T - 0.2)
    t.caso(gr, "receptáculo contra el borde de la ventana", f"{f:.0f} N a {cap:.0f} mm",
           fv / area, S_CAPA, "aplastamiento", OBJ_ABUSO,
           f"{fv:.0f} N en la ventana (0,3 de holgura); la soldadura del conector, sin calcular")

    # ── cierre ──
    L = (g.DIENTE_Z + g.DIENTE_L / 2) - g.LENG_Z0
    h, b = g.SUELO, g.LENG_A
    suelta = g.DIENTE_H - (g.TAPON_Y - g.SUELO)
    gr = "abrir y cerrar (fatiga)"
    y = suelta + 0.5
    eps = 1.5 * h * y / L ** 2
    t.caso(gr, f"lengüeta {L:.0f} mm, flecha {y:.1f} (suelta a {suelta:.1f})", "10⁴ veces", KT_RAIZ * E * eps,
           S_FATIGA, "en capa", OBJ_USO, f"deformación {eps:.2%}; cerrar empuja {3 * E * b * h ** 3 / 12 * suelta / L ** 3:.1f} N")
    t.caso(gr, "ganchos", "10⁴ veces", 0.0, S_FATIGA, "—", OBJ_USO, "son rígidos: no flexan al montar, solo rozan")
    gr = "abrir de más"
    y = 3.0
    eps = 1.5 * h * y / L ** 2
    t.caso(gr, f"lengüeta a {y:.0f} mm (destornillador ancho)", "una vez", KT_RAIZ * eps * 100, EPS_UNA * 100,
           "deformación", OBJ_ABUSO, unidad="%  ", nota= f"llegaría al {EPS_UNA:.1%} hacia {EPS_UNA * L ** 2 / (1.5 * h) / KT_RAIZ:.0f} mm de flecha")
    gr = "tirar sin soltar la traba"
    f = 30.0
    labio = g.DIENTE_Z - 0.15 - g.TAPON_Z0
    t.caso(gr, f"labio del tapón ({labio:.1f} mm)", f"{f:.0f} N",
           6 * f * (g.DIENTE_H / 2) / ((g.LENG_A + 0.8) * labio ** 2), S_ENTRE, "entre capas", OBJ_ABUSO)
    t.caso(gr, "base del diente", f"{f:.0f} N", f / ((g.LENG_A - 1.2) * g.DIENTE_L), T_ENTRE, "cortante, ent.",
           OBJ_ABUSO)
    gr = "separar las carcasas"
    f = 30.0
    fx = f * (1 - MU) / (1 + MU)
    brazo = g.GANCHO_Y + g.GANCHO_VUELO / 2 - g.Y_CORTE
    bb = g.GANCHO_XV - g.GANCHO_XI
    t.caso(gr, f"vástago de un gancho ({bb:.1f} × {g.GANCHO_L:.0f})", f"{f:.0f} N en uno solo",
           6 * fx * brazo / (g.GANCHO_L * bb ** 2), S_ENTRE, "entre capas", OBJ_ABUSO,
           f"cuña a 45° con rozamiento {MU}")
    labio = (g.GANCHO_Y - g.GANCHO_HOLG * math.sqrt(2) + (g.X_PARED - g.GANCHO_XV)) - g.Y_CORTE
    largo_l = min(g.GANCHO_L, g.DESLIZA - 0.3)
    t.caso(gr, f"labio del bolsillo ({labio:.1f} mm en su borde)", f"{f:.0f} N en uno solo",
           6 * f * (g.GANCHO_VUELO / 2) / (largo_l * labio ** 2), S_ENTRE, "entre capas", OBJ_ABUSO)

    duro = 0.25e-3
    peor = min((fi for fi in t.filas if fi[0].startswith("caída")), key=lambda fi: fi[6])
    print(f"  · si el suelo fuera más duro ({duro * 1000:.2f} ms en vez de {TAU * 1000:.1f}), las caídas bajan a "
          f"FS × {duro / TAU:.2f}: la peor quedaría en {peor[6] * duro / TAU:.1f} ({peor[1]})")
    minimo = min(fi[6] for fi in t.filas)
    print(f"  {len(t.filas)} comprobaciones · FS mínimo {minimo:.1f}")
    if t.fallos:
        print("  NO LLEGA:\n    " + "\n    ".join(t.fallos))
    print("  Sin calcular: retención de los clips del switch en la placa (dato de Cherry desconocido), soldaduras y "
          "conector USB-C, rotura por impacto con entalla (Charpy) y el desgaste de las caras de 45°.")
    return t.fallos


if __name__ == "__main__":
    import sys
    calcular()
