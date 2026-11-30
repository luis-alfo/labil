"""Piezas de prueba del stick: cortes de las piezas reales, en su misma orientación de impresión."""
from __future__ import annotations

import cadquery as cq

import generate_stl as g


def _asentar(piezas: list[cq.Workplane], sep: float = 6.0) -> cq.Workplane:
    """Pone las piezas en fila sobre la cama (z = 0), centradas, y las junta en un solo STL."""
    puestas, x = [], 0.0
    for p in piezas:
        bb = p.val().BoundingBox()
        puestas.append(p.translate((x - bb.xmin, -(bb.ymin + bb.ymax) / 2, -bb.zmin)))
        x += bb.xlen + sep
    ancho = x - sep
    solidos = [s for p in puestas for s in p.translate((-ancho / 2, 0, 0)).solids().vals()]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(solidos))


def exportar(nombre: str, piezas: list[cq.Workplane]) -> None:
    p = _asentar(piezas)
    v, t = p.val().tessellate(0.03, 0.2)
    import numpy as np
    import trimesh
    m = trimesh.Trimesh(np.array([[q.x, q.y, q.z] for q in v]), np.array(t), process=False)
    m.merge_vertices(digits_vertex=4)
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    cuerpos = m.split(only_watertight=False)
    m.export(g.AQUI / f"{nombre}.stl")
    web = m.copy()
    web.apply_transform([[-1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
    web.apply_scale(0.001)
    web = trimesh.graph.smooth_shade(web, angle=0.6)
    web.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        baseColorFactor=g.BLANCO, metallicFactor=0.0, roughnessFactor=0.6))
    g.WEB.mkdir(parents=True, exist_ok=True)
    web.export(g.WEB / f"stick_3_botones_{nombre}.glb")
    print(f"{nombre}: {len(cuerpos)} cuerpos · {m.volume / 1000:.1f} cm³ · estanca: {m.is_volume}")
    assert m.is_volume
