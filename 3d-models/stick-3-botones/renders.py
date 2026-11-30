#!/usr/bin/env python3
"""Renders del stick (PNG en renders/). No corre en CI: necesita VTK (viene con cadquery) y matplotlib.

    uv run --python 3.11 --with cadquery --with trimesh --with manifold3d --with matplotlib \
        3d-models/stick-3-botones/renders.py [ruta al STEP de la RP2040-Zero]

Sin el STEP oficial de Waveshare (no está en este repo) la placa se dibuja con su envolvente.
La mano y los cables son esquemáticos: sirven para ver escala y recorrido, no son medidas.
"""
import sys
from pathlib import Path

import cadquery as cq
import matplotlib
import numpy as np
import vtk

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import generate_stl as g  # noqa: E402

OUT = Path(__file__).parent / "renders"
STEP = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    Path.home() / "larc/proyectos/nch/keyboard/cad/ref/rp2040-zero/RP2040_Zero.stp")

FONDO_IMG = (0.93, 0.94, 0.93)
CUERPO, BLANCO, ROJO = (0.50, 0.52, 0.50), (0.95, 0.95, 0.92), (0.78, 0.17, 0.11)
CLARO = (0.68, 0.70, 0.68)
PCB, METAL, SW = (0.08, 0.22, 0.55), (0.75, 0.77, 0.8), (0.22, 0.22, 0.25)
PIEL, MESA = (0.86, 0.66, 0.54), (0.72, 0.62, 0.50)


# ───────────────────────── VTK ─────────────────────────
def poly(v, t):
    pts = vtk.vtkPoints()
    for p in v:
        pts.InsertNextPoint(*map(float, p))
    cells = vtk.vtkCellArray()
    for tri in t:
        cells.InsertNextCell(3, [int(i) for i in tri])
    pd = vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetPolys(cells)
    return pd


def malla(wp, color, **k):
    m = g.malla(wp, 0.03, 0.15)
    return dict(pd=poly(m.vertices, m.faces), color=color, **k)


def tubo(puntos, radio, color, **k):
    pts = vtk.vtkPoints()
    for p in puntos:
        pts.InsertNextPoint(*map(float, p))
    sp = vtk.vtkParametricSpline()
    sp.SetPoints(pts)
    src = vtk.vtkParametricFunctionSource()
    src.SetParametricFunction(sp)
    src.SetUResolution(120)
    tb = vtk.vtkTubeFilter()
    tb.SetInputConnection(src.GetOutputPort())
    tb.SetRadius(radio)
    tb.SetNumberOfSides(24)
    tb.CappingOn()
    tb.Update()
    return dict(pd=tb.GetOutput(), color=color, **k)


def bola(p, r, color, **k):
    s = vtk.vtkSphereSource()
    s.SetCenter(*p)
    s.SetRadius(r)
    s.SetThetaResolution(32)
    s.SetPhiResolution(32)
    s.Update()
    return dict(pd=s.GetOutput(), color=color, **k)


def vista(path, items, direccion, arriba=(0, 0, 1), zoom=1.15, tam=(1400, 1400), corte=None, titulo=None):
    """direccion: desde el centro hacia la cámara. corte: (origen, normal) → se quita el lado contrario."""
    ren = vtk.vtkRenderer()
    ren.SetBackground(*FONDO_IMG)
    for it in items:
        pd = it["pd"]
        if corte is not None and not it.get("entero"):
            pl = vtk.vtkPlane()
            pl.SetOrigin(*corte[0])
            pl.SetNormal(*corte[1])
            c = vtk.vtkClipPolyData()
            c.SetInputData(pd)
            c.SetClipFunction(pl)
            c.Update()
            pd = c.GetOutput()
        n = vtk.vtkPolyDataNormals()
        n.SetInputData(pd)
        n.SetFeatureAngle(35)
        n.SplittingOn()
        mp = vtk.vtkPolyDataMapper()
        mp.SetInputConnection(n.GetOutputPort())
        a = vtk.vtkActor()
        a.SetMapper(mp)
        pr = a.GetProperty()
        pr.SetColor(*it["color"])
        pr.SetAmbient(0.22)
        pr.SetDiffuse(0.75)
        pr.SetSpecular(0.18)
        pr.SetSpecularPower(25)
        pr.SetOpacity(it.get("alfa", 1.0))
        if corte is not None and not it.get("entero"):
            bp = vtk.vtkProperty()
            bp.SetColor(*(min(1, 0.35 + 0.65 * v) for v in it["color"]))
            bp.SetAmbient(0.75)
            bp.SetDiffuse(0.25)
            a.SetBackfaceProperty(bp)
        ren.AddActor(a)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*tam)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    ren.RemoveAllLights()
    for pos, i in (((-0.6, 0.8, 1.0), 0.75), ((1.0, 0.3, 0.2), 0.35), ((0.1, -1.0, 0.4), 0.25)):
        l = vtk.vtkLight()
        l.SetLightTypeToCameraLight()
        l.SetPosition(pos[0], pos[2], pos[1])
        l.SetFocalPoint(0, 0, 0)
        l.SetIntensity(i)
        ren.AddLight(l)
    cam = ren.GetActiveCamera()
    cam.ParallelProjectionOn()
    cam.SetFocalPoint(0, 0, 0)
    cam.SetPosition(*direccion)
    cam.SetViewUp(*arriba)
    cam.OrthogonalizeViewUp()
    ren.ResetCamera()
    cam.Zoom(zoom)
    ren.ResetCameraClippingRange()
    win.Render()
    w = vtk.vtkWindowToImageFilter()
    w.SetInput(win)
    w.Update()
    wr = vtk.vtkPNGWriter()
    wr.SetFileName(str(path))
    wr.SetInputConnection(w.GetOutputPort())
    wr.Write()


def lamina(path, paneles, columnas, ancho=6.0, alto=6.0, titulo=None):
    """Une varias vistas en una lámina con pie."""
    filas = (len(paneles) + columnas - 1) // columnas
    fig, axs = plt.subplots(filas, columnas, figsize=(ancho * columnas, alto * filas), dpi=140, squeeze=False)
    fig.patch.set_facecolor(FONDO_IMG)
    for ax in axs.flat:
        ax.axis("off")
    for ax, (img, pie) in zip(axs.flat, paneles):
        ax.imshow(plt.imread(img))
        ax.set_title(pie, fontsize=12, color="#1d1d1d")
    if titulo:
        fig.suptitle(titulo, fontsize=17, color="#111111", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, facecolor=FONDO_IMG)
    plt.close(fig)


# ───────────────────────── escena ─────────────────────────
def placa_real():
    if not STEP.exists():
        return [malla(g.placa_rp2040(), PCB)]
    solidos = cq.importers.importStep(str(STEP)).solids().vals()
    items = []
    for s in solidos:
        # STEP: USB en +y, componentes en +z, canto en x = 0…18 → stick: USB abajo, componentes hacia +y
        bb = s.BoundingBox()
        r = s.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90)
        r = r.translate(cq.Vector(-8.95, g.PCB_Y + g.PCB_T, g.PCB_Z0 + 23.61))
        v = s.Volume()
        color = PCB if v > 300 else (METAL if bb.ymax > 23 else (SW if v > 8 else METAL))
        items.append(malla(cq.Workplane().add(r), color))
    return items


def switches(h=0.0, color=SW):
    c, v = g.switch_mx(h)
    items = []
    for _, x, z in g.TECLAS:
        items += [malla(c.translate((x, 0, z)), color), malla(v.translate((x, 0, z)), (0.55, 0.33, 0.18))]
    return items


def teclas(h=0.0):
    return [malla(t, ROJO if n == "arriba" else BLANCO) for n, t in g.teclas_montadas(h)]


def montado(h=0.0):
    return ([malla(g.make_trasera(), CUERPO), malla(g.make_frontal(), CUERPO), malla(g.make_placa(), BLANCO)]
            + placa_real() + switches(h) + teclas(h))


def cables():
    """Recorrido: de cada switch baja pegado a la espalda (bajo las puntas de los pines o por los
    pasillos de los lados) hasta el canto alto de la RP2040. Pines MX hacia el USB:
    señal en (−3,81; −2,54) y masa en (+2,54; −5,08) respecto al centro de la tecla."""
    y_pin = g.Y_PINES
    y_pad = g.PCB_Y + g.PCB_T
    z_pad = g.PCB_FIN - 1.2
    colores = {"arriba": (0.9, 0.15, 0.1), "medio": (0.95, 0.75, 0.1), "abajo": (0.2, 0.55, 0.95)}
    pads = {"arriba": 5.08, "medio": 0.0, "abajo": -5.08}           # GP9, GP11, GP13 (verificar serigrafía)
    carril = {"arriba": 6.1, "medio": 4.4, "abajo": -4.4}
    items = []
    for n, x, z in g.TECLAS:
        px, c = pads[n], carril[n]
        recta = [(c, 3.0, zz) for zz in np.arange(z - 8.0, g.PCB_FIN + 4.0, -4.0)]
        pts = [(x - 3.81, y_pin + 0.6, z - 2.54), (x - 3.81, y_pin - 0.3, z - 3.6), (0.5 * (x - 3.81 + c), 3.1, z - 5.5),
               *recta, (c, 3.0, g.PCB_FIN + 4.0), (px, y_pad + 1.6, g.PCB_FIN + 0.8), (px, y_pad + 0.4, z_pad)]
        items.append(tubo(pts, 0.5, colores[n], entero=True))
    # masa: de switch a switch por el pasillo izquierdo y, por encima del canto de la placa, a la 2.ª almohadilla
    xg = -6.1
    for n, x, z in g.TECLAS:
        items.append(tubo([(x + 2.54, y_pin + 0.6, z - 5.08), (x + 2.54, y_pin - 0.3, z - 6.0), (-1.0, 3.1, z - 7.0),
                           (xg, 3.0, z - 8.0)], 0.5, (0.05, 0.05, 0.05), entero=True))
    z_alto = g.TECLAS[0][2]
    recta = [(xg, 3.0, zz) for zz in np.arange(z_alto - 8.0, g.PCB_FIN + 3.0, -4.0)]
    items.append(tubo([*recta, (xg, 3.0, g.PCB_FIN + 3.0), (-7.6, 7.2, g.PCB_FIN - 2.0),
                       (-7.6, 7.2, g.PCB_Z0 + 7.0), (-7.6, y_pad + 0.4, g.PCB_Z0 + 4.1)], 0.5, (0.05, 0.05, 0.05),
                      entero=True))
    return items


def mano():
    """Mano IZQUIERDA esquemática, como en el boceto de Luis: la espalda del stick en la palma, los dedos
    lo rodean por la derecha (vista de frente) y el pulgar sube por la izquierda hasta la tecla roja."""
    items = []
    for k, z in enumerate((12, 29, 46, 62)):
        r = (6.8, 7.8, 8.2, 7.8)[k]
        p = [(30, -6, z - 6), (8, -r - 0.5, z - 1), (-17 - r * 0.6, -4, z), (-17 - r, 12, z + 1),
             (-17 - r * 0.4, 22, z + 1)]
        items += [tubo(p, r, PIEL), bola(p[-1], r, PIEL), bola(p[0], r, PIEL)]
    for z in (10, 28, 46):
        items.append(tubo([(40, 8, z - 22), (28, -9, z - 8), (8, -17, z)], 10.0, PIEL))
    zr = g.TECLAS[0][2]
    base, nudillo, yema = (34, 2, 34), (31, 28, 58), (5.0, g.FONDO + 7.5, zr - 1)
    items += [tubo([base, (36, 16, 46), nudillo], 11.0, PIEL), tubo([nudillo, (20, 36, zr - 12), yema], 8.0, PIEL),
              bola(yema, 8.0, PIEL), bola(nudillo, 11.0, PIEL), bola(base, 11.0, PIEL),
              tubo([(42, 0, -26), (40, 2, 10), base], 14.0, PIEL)]
    return items


# ───────────────────────── esquema de ergonomía ─────────────────────────
def esquema(path):
    w, l, c = g.ANCHO / 2, g.LARGO, g.CANTO
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 9), dpi=140, gridspec_kw={"width_ratios": [1, 1]})
    fig.patch.set_facecolor(FONDO_IMG)
    for ax in (a, b):
        ax.set_aspect("equal")
        ax.axis("off")
    color = "#8e9089"
    a.add_patch(Polygon([(-w + c, 0), (w - c, 0), (w, c), (w, l - c), (w - c, l), (-w + c, l), (-w, l - c), (-w, c)],
                        closed=True, fc=color, ec="#333333"))
    for s in (-1, 1):
        a.plot([s * g.APOYO] * 2, [c, l - c], color="#5c5e58", ls="--", lw=1)
    pines = {"arriba": "GP9", "medio": "GP11", "abajo": "GP13"}
    for n, x, z in g.TECLAS:
        a.add_patch(FancyBboxPatch((x - 7, z - 7), 14, 14, boxstyle="round,pad=2,rounding_size=2",
                                   fc="#c12e1f" if n == "arriba" else "#ffffff", ec="#222222"))
        a.add_patch(Circle((x, z), 6.5, fill=False, ec="#999999", lw=0.8))
        a.text(x, z, pines[n], ha="center", va="center", fontsize=9, color="white" if n == "arriba" else "#222222")

    def cota(ax, p, q, texto, dx=0, dy=0):
        ax.annotate("", p, q, arrowprops=dict(arrowstyle="<->", color="#333333", lw=0.9))
        ax.text((p[0] + q[0]) / 2 + dx, (p[1] + q[1]) / 2 + dy, texto, ha="center", va="center", fontsize=9.5,
                bbox=dict(fc=FONDO_IMG, ec="none", pad=1))

    z = [k[2] for k in g.TECLAS]
    cota(a, (-w - 9, 0), (-w - 9, l), f"{l:.0f}")
    cota(a, (-w, l + 7), (w, l + 7), f"{g.ANCHO:.0f}")
    cota(a, (w + 7, z[1]), (w + 7, z[0]), f"{g.PASO:.0f}", dx=5)
    cota(a, (w + 7, z[2]), (w + 7, z[1]), f"{g.PASO:.0f}", dx=5)
    cota(a, (w + 7, 0), (w + 7, z[2]), f"{z[2]:.0f}", dx=5)
    cota(a, (-9, -7), (9, -7), f"tecla {g.TECLA:.0f}", dy=-4)
    a.add_patch(FancyBboxPatch((-g.PCB_A / 2, g.PCB_Z0), g.PCB_A, g.PCB_L, boxstyle="square,pad=0",
                               fc="none", ec="#1c3f8f", ls="--", lw=1.1))
    a.text(0, g.PCB_Z0 + g.PCB_L / 2, "RP2040-Zero\n(debajo)\nzona sin teclas", ha="center", va="center",
           fontsize=9, color="#1c3f8f")
    a.text(0, -17, "USB-C ↓", ha="center", fontsize=10)
    a.set_xlim(-34, 34)
    a.set_ylim(-22, 108)
    a.set_title("cara de las teclas (mm)", fontsize=13)

    ww = g.seccion()
    pts = [(p.x, p.y) for e in ww.Edges() for p in [e.positionAt(t) for t in np.linspace(0, 1, 30)]]
    ang = np.argsort([np.arctan2(y - g.FONDO / 2, x) for x, y in pts])
    b.add_patch(Polygon(np.array(pts)[ang], closed=True, fc=color, ec="#333333"))
    antes = 28.0
    b.add_patch(FancyBboxPatch((-w, 0), 2 * w, antes, boxstyle=f"round,pad=0,rounding_size={g.RADIO}",
                               fc="none", ec="#b2321f", ls="--", lw=1.2))
    b.text(w - 1, antes + 1.2, f"antes: {antes:.0f}", ha="right", fontsize=9, color="#b2321f")
    b.plot([-30, 30], [-0.4, -0.4], color="#8a6d4b", lw=3)
    per = ww.Length()
    cota(b, (-w, g.FONDO + 7), (w, g.FONDO + 7), f"{g.ANCHO:.0f}", dy=3)
    cota(b, (w + 6, 0), (w + 6, g.FONDO), f"{g.FONDO:.0f}", dx=5)
    cota(b, (-g.APOYO, -6), (g.APOYO, -6), f"apoyo plano {2 * g.APOYO:.1f}", dy=-4)
    b.text(0, g.FONDO / 2, f"sección\nR{g.RADIO:.0f} (radius-2)\nperímetro {per:.0f}\n≈ cilindro Ø {per / np.pi:.0f}",
           ha="center", va="center", fontsize=10)
    b.set_xlim(-34, 34)
    b.set_ylim(-34, 64)
    b.set_title("sección y apoyo en la mesa", fontsize=13)
    fig.tight_layout()
    fig.savefig(path, facecolor=FONDO_IMG)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    tmp = OUT / "_tmp"
    tmp.mkdir(exist_ok=True)
    v = lambda n: tmp / f"{n}.png"
    alto = (900, 1300)

    # 1 · vista general
    todo = montado()
    vista(v("g1"), todo, (-0.6, 1.0, 0.35), tam=alto)
    vista(v("g2"), todo, (-1.0, 0.1, 0.05), tam=alto)
    vista(v("g3"), todo, (0.55, -1.0, 0.45), tam=alto)
    vista(v("g4"), todo, (0.0, 0.35, -1.0), arriba=(0, 1, 0), tam=alto, zoom=0.7)
    lamina(OUT / "vista_general.png", [(v("g1"), "tres cuartos"), (v("g2"), "de lado"),
                                       (v("g3"), "espalda: lengüeta de traba"), (v("g4"), "extremo del USB-C")],
           4, 4.2, 6.4)
    mesa = malla(g.caja(-70, 70, -4, -0.02, -25, 125), MESA)
    vista(v("m1"), todo + [mesa], (-0.8, 0.75, -1.0), arriba=(0, 1, 0), tam=(1500, 1000), zoom=1.35)
    vista(v("m2"), todo + [mesa], (-1.0, 0.04, 0.0), arriba=(0, 1, 0), tam=(1500, 1000), zoom=1.3)
    lamina(OUT / "tumbado.png", [(v("m1"), "sobre la mesa"), (v("m2"), "de canto: apoya de punta a punta")], 2, 7.5, 5.4)

    # 2 · en la mano
    con_mano = montado() + mano()
    vista(v("h1"), con_mano, (0.05, 1.0, 0.35), tam=alto)
    vista(v("h2"), con_mano, (0.9, 0.65, 0.3), tam=alto)
    vista(v("h3"), con_mano, (-0.9, 0.6, 0.3), tam=alto)
    lamina(OUT / "en_la_mano.png", [(v("h1"), "de frente: el pulgar en la roja"), (v("h2"), "lado del pulgar"),
                                    (v("h3"), "lado de los dedos")], 3, 4.8, 7.2,
           "en la mano (mano esquemática, solo para la escala)")
    esquema(OUT / "esquema_ergonomia.png")

    # 3 · sección
    vista(v("s1"), todo, (1, 0, 0), corte=((0.01, 0, 0), (-1, 0, 0)), tam=(1000, 1500), zoom=1.2)
    zm = g.TECLAS[1][2]
    cab = lambda h: [malla(g.make_trasera(), CLARO), malla(g.make_frontal(), CUERPO), malla(g.make_placa(), BLANCO)] + \
        placa_real() + switches(h) + teclas(h)
    for n, h in (("s2", 0.0), ("s3", g.RECORRIDO)):
        vista(v(n), cab(h), (0, 0, 1), arriba=(0, 1, 0), corte=((0, 0, zm), (0, 0, -1)), tam=(1000, 1000))
    lamina(OUT / "seccion.png", [(v("s1"), "corte longitudinal (x = 0)"), (v("s2"), "por la tecla del medio · reposo"),
                                 (v("s3"), "el mismo corte · a fondo (4 mm)")], 3, 5.5, 7)

    # 4 · teclas
    t = g.make_tecla()
    vista(v("k1"), [malla(t, ROJO)], (0.6, 1.0, 0.7), tam=(900, 900))
    vista(v("k2"), [malla(t, ROJO)], (0.5, -1.0, 0.6), tam=(900, 900))
    c, vs = g.switch_mx()
    vista(v("k3"), [malla(t, ROJO), malla(c, SW), malla(vs, (0.55, 0.33, 0.18)),
                    malla(g.make_placa().translate((0, 0, -zm)).intersect(g.caja(-12, 12, 0, 30, -11, 11)), BLANCO)],
          (1, 0, 0), arriba=(0, 1, 0), corte=((0.01, 0, 0), (-1, 0, 0)), tam=(900, 900))
    vista(v("k4"), [malla(g.make_frontal(), CUERPO)] + teclas(), (-0.35, 1.0, 0.3), tam=(900, 900), zoom=1.2)
    lamina(OUT / "teclas.png", [(v("k1"), "18 × 18, R2, lados rectos, hendidura 0,9"),
                                (v("k2"), "por debajo: vástago en cruz"),
                                (v("k3"), "sección sobre el switch"), (v("k4"), "en el stick")], 4, 5, 5.6)

    # 5 · interior
    tras = [malla(g.make_trasera(), CLARO)] + placa_real()
    vista(v("i1"), tras + cables(), (-0.55, 1.0, 0.35), tam=alto)
    vista(v("i4"), tras + cables(), (0, 1, 0), tam=alto)
    vista(v("i2"), [malla(g.make_frontal(), CLARO), malla(g.make_placa(), BLANCO)] + switches(), (0.55, -1.0, 0.3), tam=alto)
    vista(v("i3"), [malla(g.make_trasera().intersect(g.caja(-20, 20, -1, 20, -1, 33)), CLARO)] + placa_real(),
          (-0.5, 1.0, 0.7), tam=(900, 1300))
    lamina(OUT / "interior.png", [(v("i1"), "trasera: RP2040-Zero y cables"), (v("i4"), "de frente: GP9 · GP11 · GP13 y GND"),
                                  (v("i2"), "frontal por dentro: placa y tapón"),
                                  (v("i3"), "cuna de la placa")], 4, 4.4, 7.0)

    # 6 · cierre
    mov = [malla(g.make_frontal(), CUERPO), malla(g.make_placa(), BLANCO)] + switches() + teclas()
    base = [malla(g.make_trasera(), CLARO)] + placa_real()
    desp = lambda items, dy, dz: [dict(pd=_mover(i["pd"], (0, dy, dz)), color=i["color"]) for i in items]
    for nombre, dy, dz in (("c1", 28, g.DESLIZA), ("c2", 0, g.DESLIZA), ("c3", 0, 0)):
        vista(v(nombre), base + desp(mov, dy, dz), (-1, 0.12, 0.05), tam=alto)
    tramo = g.caja(-30, 30, -1, 14, g.LENG_Z0 - 4, g.LARGO + 1)
    vista(v("c4"), [malla(g.make_trasera().intersect(tramo), CLARO)], (0.45, -1.0, 0.55), tam=(900, 900), zoom=1.2)
    zona = g.caja(-30, 30, -1, 14, g.LARGO - 14, g.LARGO + 1)
    vista(v("c5"), [malla(g.make_trasera().intersect(zona), CLARO), malla(g.make_frontal().intersect(zona), ROJO)],
          (1, 0, 0), corte=((0.01, 0, 0), (-1, 0, 0)), tam=(900, 900), zoom=1.15)
    lamina(OUT / "cierre.png", [(v("c1"), "1 · bajar la frontal 8 mm adelantada"), (v("c2"), "2 · apoyar"),
                                (v("c3"), "3 · deslizar hacia el USB: clic"), (v("c4"), "lengüeta (37 mm) en la espalda"),
                                (v("c5"), "corte: tapón y tapa (rojo), diente y ranura")], 5, 4.2, 6.2,
           "cierre sin tornillos")
    for f in tmp.glob("*.png"):
        f.unlink()
    tmp.rmdir()
    print("renders en", OUT)


def _mover(pd, d):
    t = vtk.vtkTransform()
    t.Translate(*d)
    f = vtk.vtkTransformPolyDataFilter()
    f.SetInputData(pd)
    f.SetTransform(t)
    f.Update()
    return f.GetOutput()


if __name__ == "__main__":
    main()
