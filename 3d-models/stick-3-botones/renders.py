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
NEGRO, BLANCO, VERDE = (0.13, 0.135, 0.14), (0.93, 0.93, 0.90), (0.14, 0.86, 0.14)
GRIS, PCB, METAL, SW = (0.42, 0.44, 0.47), (0.08, 0.22, 0.55), (0.75, 0.77, 0.8), (0.22, 0.22, 0.25)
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
    return [malla(t, VERDE if n == "alta" else BLANCO) for n, t in g.teclas_montadas(h)]


def montado(h=0.0):
    return ([malla(g.make_trasera(), NEGRO), malla(g.make_frontal(), NEGRO), malla(g.make_placa(), BLANCO)]
            + placa_real() + switches(h) + teclas(h))


def cables():
    """Recorrido: de cada switch baja por la espalda del hueco hasta el extremo alto de la RP2040."""
    y_pin = g.Y_PLACA1 - 8.3
    z_pad = g.PCB_Z0 + g.PCB_L - 1.2
    y_pad = g.PCB_Y + g.PCB_T
    colores = [VERDE, (0.95, 0.75, 0.1), (0.2, 0.55, 0.95)]
    pads = {"alta": 0.0, "izquierda": 5.08, "derecha": -5.08}           # GP11, GP9, GP13
    carril = {"alta": 3.8, "izquierda": 6.8, "derecha": -4.6}
    items = []
    for (n, x, z), col in zip(g.TECLAS, colores):
        px = pads[n]
        items.append(tubo([(x - 3.8, y_pin + 0.5, z + 2.5), (x * 0.45 + carril[n] * 0.55, 8.0, z - 12),
                           (carril[n], 5.5, 70), (carril[n] * 0.9, 5.0, 48), (px * 1.1, 8.0, 33),
                           (px, y_pad + 0.4, z_pad)], 0.65, col, entero=True))
    # masa: puente por los tres switches y bajada hasta la 2.ª almohadilla del lado derecho
    a, i, d = ((x + 2.5, z + 5.0) for _, x, z in g.TECLAS)
    items.append(tubo([(i[0], y_pin + 0.4, i[1]), (a[0], 9.5, a[1]), (d[0], y_pin + 0.4, d[1]),
                       (-8.0, 6.5, 76), (-7.0, 5.5, 50), (-7.4, 7.5, 31), (-8.2, y_pad + 2.2, 15),
                       (-7.6, y_pad + 0.4, g.PCB_Z0 + 4.1)], 0.65, (0.05, 0.05, 0.05), entero=True))
    return items


def mano():
    """Mano derecha esquemática: dedos que rodean el mango y pulgar sobre las teclas."""
    items = []
    def tubo(p, r, c, **k):                       # mirando las teclas, la mano derecha entra por −x
        return globals()["tubo"]([(-q[0], q[1], q[2]) for q in p], r, c, **k)

    def bola(p, r, c, **k):
        return globals()["bola"]((-p[0], p[1], p[2]), r, c, **k)

    for k, z in enumerate((17, 35, 53, 68)):
        r = (7.2, 8.4, 8.8, 8.4)[k]
        w = g.semiancho(z)
        items.append(tubo([(-w - 9, -6, z - 3), (-w - r + 0.5, 12, z - 1), (-w + 1, g.FONDO + r - 1, z),
                           (w - 4, g.FONDO + r, z + 1), (w + r - 1, 20, z + 1)], r, PIEL, alfa=1.0))
        items += [bola((w + r - 1, 20, z + 1), r, PIEL), bola((-w - 9, -6, z - 3), r, PIEL)]
    # palma
    for z in (17, 35, 53):
        items.append(tubo([(-27, -7, z - 3), (-10, -11, z - 6), (12, -9, z - 10), (30, 2, z - 14)], 9.0, PIEL))
    # pulgar: de la base (abajo, lado opuesto a los dedos) a la tecla central
    base, nudillo, yema = (31, 4, 38), (30, 40, 70), (12.5, 43.0, 92)
    items += [tubo([base, (33, 22, 52), nudillo], 11.0, PIEL), tubo([nudillo, (23, 45, 82), yema], 8.2, PIEL),
              bola(yema, 8.2, PIEL), bola(nudillo, 11.0, PIEL), bola(base, 11.0, PIEL),
              tubo([(30, 2, 4), (31, 4, 22), base], 13.0, PIEL)]
    return items


# ───────────────────────── esquema de ergonomía ─────────────────────────
def esquema(path):
    zs, xs = g._muestras()
    cont = np.concatenate([np.c_[xs, zs], np.c_[-xs[::-1], zs[::-1]]])
    fig, (a, b) = plt.subplots(1, 2, figsize=(14, 10), dpi=140, gridspec_kw={"width_ratios": [1.15, 1]})
    fig.patch.set_facecolor(FONDO_IMG)
    for ax in (a, b):
        ax.set_aspect("equal")
        ax.axis("off")
    a.add_patch(Polygon(cont, closed=True, fc="#22252a", ec="#111111"))
    d = g.CHAFLAN
    int_ = np.concatenate([np.c_[np.maximum(xs - d, 0), zs.clip(d, g.LARGO - d)],
                           np.c_[-np.maximum(xs[::-1] - d, 0), zs[::-1].clip(d, g.LARGO - d)]])
    a.add_patch(Polygon(int_, closed=True, fill=False, ec="#6b7078", ls="--", lw=1))
    nombres = {"alta": "GP11", "izquierda": "GP9", "derecha": "GP13"}
    for n, x, z in g.TECLAS:
        sx = -x                                   # mirando la cara, +x queda a la izquierda
        a.add_patch(FancyBboxPatch((sx - 9 + 2.5, z - 9 + 2.5), 13, 13, boxstyle="round,pad=2.5",
                                   fc="#24e824" if n == "alta" else "#eeeee8", ec="#111111"))
        a.add_patch(Circle((sx, z), 6.5, fill=False, ec="#555555", lw=0.8))
        a.text(sx, z, nombres[n], ha="center", va="center", fontsize=9)
    pivote = (34, 40)
    for _, x, z in g.TECLAS:
        r = np.hypot(-x - pivote[0], z - pivote[1])
        a.plot([pivote[0], -x], [pivote[1], z], color="#d9480f", lw=0.8, ls=":")
        a.text((pivote[0] - x) / 2 + 2, (pivote[1] + z) / 2, f"{r:.0f}", color="#d9480f", fontsize=9)
    a.add_patch(Circle(pivote, 1.6, color="#d9480f"))
    a.text(pivote[0] + 3, pivote[1] - 6, "base del pulgar\n(supuesta, mano derecha)", color="#d9480f", fontsize=9)
    a.add_patch(Arc(pivote, 2 * 66, 2 * 66, theta1=92, theta2=150, color="#d9480f", lw=1, ls="--"))

    def cota(ax, p, q, texto, dx=0, dy=0):
        ax.annotate("", p, q, arrowprops=dict(arrowstyle="<->", color="#333333", lw=0.9))
        ax.text((p[0] + q[0]) / 2 + dx, (p[1] + q[1]) / 2 + dy, texto, ha="center", va="center", fontsize=9.5,
                bbox=dict(fc=FONDO_IMG, ec="none", pad=1))

    cota(a, (-40, 0), (-40, g.LARGO), f"{g.LARGO:.0f}")
    cota(a, (-28, 148), (28, 148), "56 (cabeza)")
    cota(a, (-g.semiancho(40), 24), (g.semiancho(40), 24), f"{2 * g.semiancho(40):.1f} (mango)", dy=-5)
    cota(a, (-g.X_BAJAS, g.Z_BAJAS - 14), (g.X_BAJAS, g.Z_BAJAS - 14), f"{2 * g.X_BAJAS:.1f}", dy=-5)
    cota(a, (36, g.Z_BAJAS), (36, g.Z_BAJAS + g.DZ_ALTA), f"{g.DZ_ALTA:.0f}", dx=6)
    for z, t in ((8, ""), (76, "")):
        a.plot([-46, -44], [z, z], color="#333333", lw=0.8)
    a.plot([-45, -45], [8, 76], color="#333333", lw=2)
    a.text(-49, 42, "4 dedos (~70)", rotation=90, ha="center", va="center", fontsize=9)
    a.text(0, -8, "USB-C ↓", ha="center", fontsize=10)
    a.set_xlim(-56, 62)
    a.set_ylim(-14, 156)
    a.set_title("cara del pulgar (cotas en mm)", fontsize=13)

    # secciones: mango y cabeza, con el apoyo en la mesa
    for k, (z, nombre) in enumerate(((40, "sección del mango"), (g.Z_BAJAS, "sección de la cabeza"))):
        w, c, f, y0 = g.semiancho(z), g.CHAFLAN, g.FONDO, 62 * (1 - k)
        oct_ = [(-w + c, y0), (w - c, y0), (w, y0 + c), (w, y0 + f - c), (w - c, y0 + f), (-w + c, y0 + f),
                (-w, y0 + f - c), (-w, y0 + c)]
        b.add_patch(Polygon(oct_, closed=True, fc="#22252a", ec="#111111"))
        b.plot([-36, 36], [y0 - 0.4, y0 - 0.4], color="#8a6d4b", lw=3)
        per = 2 * (2 * w - 2 * c) + 2 * (f - 2 * c) + 4 * c * 2 ** 0.5
        cota(b, (-w, y0 + f + 6), (w, y0 + f + 6), f"{2 * w:.1f}", dy=4)
        cota(b, (w + 6, y0), (w + 6, y0 + f), f"{f:.0f}", dx=5)
        cota(b, (-w + c, y0 - 5), (w - c, y0 - 5), f"apoyo {2 * (w - c):.0f}", dy=-4)
        b.text(0, y0 + f / 2, f"{nombre} (z = {z:.0f})\nperímetro {per:.0f} ≈ Ø {per / np.pi:.0f}",
               color="white", ha="center", va="center", fontsize=9.5)
    b.set_xlim(-42, 46)
    b.set_ylim(-14, 108)
    b.set_title("tumbado: apoya en toda la espalda plana", fontsize=13)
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
    vista(v("g1"), todo, (-0.55, 1.0, 0.35), tam=alto)
    vista(v("g2"), todo, (-1.0, 0.12, 0.05), tam=alto)
    vista(v("g3"), todo, (0.55, -1.0, 0.25), tam=alto)
    vista(v("g4"), todo, (0, 0.25, -1.0), arriba=(0, 1, 0), tam=alto, zoom=1.0)
    lamina(OUT / "vista_general.png", [(v("g1"), "tres cuartos"), (v("g2"), "de lado"),
                                       (v("g3"), "espalda: lengüeta de traba"), (v("g4"), "extremo del USB-C")],
           4, 4.2, 6.2)
    # tumbado
    mesa = malla(g.caja(-90, 90, -4, -0.02, -25, 170), MESA)
    vista(v("m1"), todo + [mesa], (-0.8, 0.75, -1.0), arriba=(0, 1, 0), tam=(1500, 1000), zoom=1.35)
    vista(v("m2"), todo + [mesa], (-1.0, 0.04, 0.0), arriba=(0, 1, 0), tam=(1500, 1000), zoom=1.3)
    lamina(OUT / "tumbado.png", [(v("m1"), "sobre la mesa"), (v("m2"), "de canto: apoya de punta a punta")], 2, 7.5, 5.2)

    # 2 · en la mano
    con_mano = montado() + mano()
    vista(v("h1"), con_mano, (0.25, 1.0, 0.45), tam=alto)
    vista(v("h2"), con_mano, (1.0, 0.45, 0.2), tam=alto)
    vista(v("h3"), con_mano, (-1.0, 0.5, 0.25), tam=alto)
    lamina(OUT / "en_la_mano.png", [(v("h1"), "de frente: el pulgar sobre las teclas"), (v("h2"), "lado del pulgar"),
                                    (v("h3"), "lado de los dedos")], 3, 4.8, 6.9,
           "en la mano (mano esquemática, solo para la escala)")
    esquema(OUT / "esquema_ergonomia.png")

    # 3 · sección
    corte = ((0.01, 0, 0), (-1, 0, 0))
    vista(v("s1"), todo, (1, 0, 0), corte=corte, tam=(1000, 1500), zoom=1.2)
    cab = [malla(g.make_trasera(), GRIS), malla(g.make_frontal(), NEGRO), malla(g.make_placa(), BLANCO)] + \
        placa_real() + switches() + teclas()
    vista(v("s2"), cab, (0, 0, 1), arriba=(0, 1, 0), corte=((0, 0, g.Z_BAJAS), (0, 0, -1)), tam=(1300, 800))
    cab_f = [malla(g.make_trasera(), GRIS), malla(g.make_frontal(), NEGRO), malla(g.make_placa(), BLANCO)] + \
        placa_real() + switches(g.RECORRIDO) + teclas(g.RECORRIDO)
    vista(v("s3"), cab_f, (0, 0, 1), arriba=(0, 1, 0), corte=((0, 0, g.Z_BAJAS), (0, 0, -1)), tam=(1300, 800))
    lamina(OUT / "seccion.png", [(v("s1"), "corte longitudinal (x = 0)"),
                                 (v("s2"), "corte por las teclas de abajo · reposo"),
                                 (v("s3"), "el mismo corte · a fondo (4 mm)")], 3, 6, 7)

    # 4 · teclas
    t = g.make_tecla()
    kt = [malla(t, VERDE)]
    vista(v("k1"), kt, (0.6, 1.0, 0.7), tam=(900, 900))
    vista(v("k2"), kt, (0.5, -1.0, 0.6), tam=(900, 900))
    c, vs = g.switch_mx()
    vista(v("k3"), [malla(t.translate((0, 0, 0)), VERDE), malla(c, SW), malla(vs, (0.55, 0.33, 0.18)),
                    malla(g.make_placa().translate((0, 0, -g.Z_BAJAS)).translate((-g.X_BAJAS, 0, 0)), BLANCO)],
          (1, 0, 0), arriba=(0, 1, 0), corte=((0.01, 0, 0), (-1, 0, 0)), tam=(900, 900))
    vista(v("k4"), [malla(g.make_frontal(), NEGRO)] + teclas(), (-0.35, 1.0, -0.55), arriba=(0, 0, 1), tam=(900, 900),
          zoom=1.2)
    lamina(OUT / "teclas.png", [(v("k1"), "18 × 18, lados rectos, hendidura de 0,9"),
                                (v("k2"), "por debajo: vástago en cruz"),
                                (v("k3"), "sección sobre el switch"), (v("k4"), "en el stick")], 4, 5, 5.4)

    # 5 · interior
    tras = [malla(g.make_trasera(), GRIS)] + placa_real()
    vista(v("i1"), tras + cables(), (-0.45, 1.0, 0.25), tam=alto)
    dentro_f = [malla(g.make_frontal(), GRIS), malla(g.make_placa(), BLANCO)] + switches()
    vista(v("i2"), dentro_f, (0.45, -1.0, 0.3), tam=alto)
    vista(v("i3"), tras, (-0.55, 1.0, 0.8), tam=(1100, 1100), zoom=2.6,
          corte=((0, 0, 40), (0, 0, -1)))
    vista(v("i4"), [malla(g.make_trasera(), GRIS)] + placa_real() + cables(), (0, 1, 0), tam=alto)
    lamina(OUT / "interior.png", [(v("i1"), "trasera: RP2040-Zero y cables"), (v("i4"), "de frente: GP9 · GP11 · GP13 y GND"),
                                  (v("i2"), "frontal por dentro: placa, switches y aleta"),
                                  (v("i3"), "cuna de la placa")], 4, 4.4, 7.0)

    # 6 · cierre
    mov = [malla(g.make_frontal(), NEGRO), malla(g.make_placa(), BLANCO)] + switches() + teclas()
    base = [malla(g.make_trasera(), GRIS)] + placa_real()
    desp = lambda items, dy, dz: [dict(pd=_mover(i["pd"], (0, dy, dz)), color=i["color"]) for i in items]
    for nombre, dy, dz in (("c1", 30, g.DESLIZA), ("c2", 0, g.DESLIZA), ("c3", 0, 0)):
        vista(v(nombre), base + desp(mov, dy, dz), (-1, 0.12, 0.05), tam=alto)
    tramo = g.caja(-30, 30, -1, 6, 30, 72)
    vista(v("c4"), [malla(g.make_trasera().intersect(tramo), GRIS)], (0.45, -1.0, 0.55), tam=(900, 900), zoom=1.2)
    zona = g.caja(-30, 30, -1, 12, 38, 70)
    vista(v("c5"), [malla(g.make_trasera().intersect(zona), GRIS), malla(g.make_frontal().intersect(zona), VERDE)],
          (1, 0, 0), corte=((0.01, 0, 0), (-1, 0, 0)), tam=(900, 900), zoom=1.15)
    lamina(OUT / "cierre.png", [(v("c1"), "1 · bajar la frontal 6 mm adelantada"), (v("c2"), "2 · apoyar"),
                                (v("c3"), "3 · deslizar hacia el USB: clic"), (v("c4"), "lengüeta y muesca para la uña"),
                                (v("c5"), "corte: aleta (verde) contra el diente")], 5, 4.2, 6.0,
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
