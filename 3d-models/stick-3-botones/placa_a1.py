#!/usr/bin/env python3
"""Proyecto de Bambu Studio para la A1: `stick_3_botones_A1.3mf`, con todo lo que se imprime: 3 placas,
una por color, sin purgas entre piezas (1 gris PLA Tough · 2 blanco · 3 rojo). Las dos de teclas llevan una
tecla de repuesto con la cruz un poco más holgada (1,40; punto hundido bajo el techo). No corre en CI:
descarga los perfiles oficiales de Bambu (llaveros/st26/fuente/bbl_profiles.py). Antes: generate_stl.py.

    uv run --with trimesh --with numpy --with matplotlib 3d-models/stick-3-botones/placa_a1.py
"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from datetime import date
from pathlib import Path

import matplotlib
import numpy as np
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "llaveros" / "st26" / "fuente"))
from bbl_profiles import resolved  # noqa: E402
from make_3mf import APP_VERSION, META_KEYS, MODEL_HEAD, mesh_xml, project_settings  # noqa: E402

COLORES = ["#8E9089", "#FFFFFF", "#C12E1F"]       # 1 gris · 2 blanco · 3 rojo
GRIS = "Bambu PLA Tough @BBL A1"                    # la base, en PLA Tough (decisión de Luis)
COLOR = "Bambu PLA Basic @BBL A1"                   # las teclas
CAMA = 256.0
PASO = CAMA * 1.2                                   # separación entre placas en Bambu Studio

# (nombre, STL, filamento, centro en su placa)
STICK = [
    ("1 · base (gris, PLA Tough)", [("trasera", "trasera", 1, (80, 128)), ("frontal", "frontal", 1, (128, 128)),
                                    ("placa de switches", "placa", 1, (170, 128))]),
    ("2 · teclas blancas", [("tecla del medio", "tecla", 2, (102, 128)), ("tecla de abajo", "tecla", 2, (128, 128)),
                            ("repuesto blanco, cruz 1,40", "tecla_repuesto", 2, (154, 128))]),
    ("3 · tecla roja (arriba)", [("tecla de arriba", "tecla", 3, (115, 128)),
                                 ("repuesto rojo, cruz 1,40", "tecla_repuesto", 3, (141, 128))]),
]


# Ajustes propios de cada tecla (impresión de Luis, dic 2026: se rompían en la primera capa y la hendidura
# enseñaba los escalones de las capas). Balsa: el poste y el faldón apoyan enteros sobre ella en vez de en
# cuatro trocitos de 1 mm². Capas de 0,08 y planchado arriba: la hendidura (0,9 de hondo) pasa de 4-5
# escalones de 0,2 a 11 de 0,08, y el planchado alisa cada uno.
TECLA_AJUSTES = {
    "raft_layers": "3",
    "layer_height": "0.08",
    "ironing_type": "top",
    "top_surface_pattern": "concentric",
    "brim_type": "no_brim",
}


def ajustes():
    over = {
        "wall_loops": "4",
        "sparse_infill_density": "25%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "curr_bed_type": "Textured PEI Plate",
        "enable_prime_tower": "0",
        "flush_volumes_matrix": ["0", "300", "300", "420", "0", "420", "420", "300", "0"],
        "flush_volumes_vector": ["140"] * (2 * len(COLORES)),
        "flush_multiplier": "1",
    }
    cfg = project_settings("Bambu Lab A1 0.4 nozzle", "0.20mm Standard @BBL A1", GRIS, COLORES, over)
    # las ranuras 2 y 3 llevan su propio perfil (PLA Basic)
    basico = resolved("filament", COLOR)
    for k, v in basico.items():
        if k in META_KEYS or not isinstance(v, list) or len(v) != 1:
            continue
        if isinstance(cfg.get(k), list) and len(cfg[k]) == len(COLORES):
            cfg[k] = [cfg[k][0], v[0], v[0]]
    gris = resolved("filament", GRIS)
    cfg["filament_settings_id"] = [GRIS, COLOR, COLOR]
    cfg["filament_ids"] = [gris.get("filament_id", ""), basico.get("filament_id", ""), basico.get("filament_id", "")]
    cfg["default_filament_profile"] = [GRIS]
    # Lo que la interfaz de Bambu Studio 2.9 exige: sin esto dice «Invalid configuration file» y abre las
    # placas vacías (la línea de comandos sí lo tragaba, así que laminar por CLI no lo detecta)
    cfg["filament_self_index"] = [str(i + 1) for i in range(len(COLORES))]
    cfg["filament_map"] = ["1"] * len(COLORES)
    cfg["flush_multiplier"] = ["1"]
    cfg.pop("different_settings_to_system", None)
    cfg.pop("inherits_group", None)
    return cfg


def miniatura(piezas) -> bytes:
    fig = plt.figure(figsize=(5.12, 5.12), dpi=100, facecolor="#e9ebe9")
    ax = fig.add_axes([0, 0, 1, 1])
    for m, color, (cx, cy) in piezas:
        caras = m.faces[np.argsort(m.triangles[:, :, 2].mean(1))]
        n = np.cross(m.vertices[caras[:, 1]] - m.vertices[caras[:, 0]], m.vertices[caras[:, 2]] - m.vertices[caras[:, 0]])
        arriba = n[:, 2] > 0
        luz = 0.55 + 0.45 * np.clip(n[arriba, 2] / (np.linalg.norm(n[arriba], axis=1) + 1e-9), 0, 1)
        base = np.array(matplotlib.colors.to_rgb(color))
        ax.add_collection(PolyCollection(m.vertices[caras[arriba]][:, :, :2] + (cx, cy),
                                         facecolors=np.clip(base[None] * luz[:, None], 0, 1), linewidths=0))
    ax.set_xlim(0, CAMA)
    ax.set_ylim(0, CAMA)
    ax.set_aspect("equal")
    ax.axis("off")
    b = io.BytesIO()
    fig.savefig(b, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return b.getvalue()


def escribir(ruta: Path, titulo: str, placas) -> None:
    columnas = int(np.ceil(np.sqrt(len(placas))))
    archivos, recursos, build, cfg_obj, cfg_placa, montaje, rels, miniaturas = {}, [], [], [], [], [], [], []
    k = 0
    for p, (nombre_placa, piezas) in enumerate(placas):
        ox, oy = (p % columnas) * PASO, -(p // columnas) * PASO
        instancias, vista = [], []
        for nombre, stl, extrusor, (cx, cy) in piezas:
            k += 1
            m = trimesh.load(AQUI / f"{stl}.stl", force="mesh")
            m.apply_translation(-(m.bounds[0] + m.bounds[1]) / 2)
            alto = m.extents[2]
            vista.append((m, COLORES[extrusor - 1], (cx, cy)))
            malla_id, obj_id = 2 * k - 1, 2 * k
            sub = f"/3D/Objects/object_{k}.model"
            archivos[sub.lstrip("/")] = (MODEL_HEAD + ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
                                         + mesh_xml(malla_id, f"{k:04x}0000-81cb-4c03-9d28-80fed5dfa1dc", m)
                                         + " </resources>\n <build/>\n</model>\n")
            rels.append(f' <Relationship Target="{sub}" Id="rel-{k}" '
                        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n')
            recursos.append(f'  <object id="{obj_id}" p:UUID="{k:08x}-61cb-4c03-9d28-80fed5dfa1dc" type="model">\n   <components>\n'
                            f'    <component p:path="{sub}" objectid="{malla_id}" p:UUID="{k:04x}0000-b206-40ff-9872-83e8017abed1" '
                            'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n')
            t = f"1 0 0 0 1 0 0 0 1 {ox + cx:.3f} {oy + cy:.3f} {alto / 2:.4f}"
            build.append(f'  <item objectid="{obj_id}" p:UUID="{obj_id:08x}-b1ec-4553-aec9-835e5b724bb4" transform="{t}" printable="1"/>\n')
            extra = "".join(f'    <metadata key="{a}" value="{b}"/>\n' for a, b in (TECLA_AJUSTES if stl.startswith("tecla") else {}).items())
            cfg_obj.append(f'  <object id="{obj_id}">\n    <metadata key="name" value="{nombre}"/>\n'
                           f'    <metadata key="extruder" value="{extrusor}"/>\n' + extra + f'    <metadata face_count="{len(m.faces)}"/>\n'
                           f'    <part id="{malla_id}" subtype="normal_part">\n      <metadata key="name" value="{nombre}"/>\n'
                           '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                           f'      <metadata key="extruder" value="{extrusor}"/>\n'
                           f'      <mesh_stat face_count="{len(m.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" '
                           'facets_reversed="0" backwards_edges="0"/>\n    </part>\n  </object>')
            instancias.append(f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n'
                              f'      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{100 + k}"/>\n'
                              '    </model_instance>')
            montaje.append(f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="{t}" offset="0 0 0" />')
        miniaturas.append(miniatura(vista))
        cfg_placa.append(f'  <plate>\n    <metadata key="plater_id" value="{p + 1}"/>\n'
                         f'    <metadata key="plater_name" value="{nombre_placa}"/>\n    <metadata key="locked" value="false"/>\n'
                         f'    <metadata key="thumbnail_file" value="Metadata/plate_{p + 1}.png"/>\n'
                         + "\n".join(instancias) + "\n  </plate>")
    hoy = date.today().isoformat()
    meta = {"Application": f"BambuStudio-{APP_VERSION}", "BambuStudio:3mfVersion": "1", "Title": titulo,
            "CreationDate": hoy, "ModificationDate": hoy, "Designer": "", "Description": "", "License": ""}
    principal = (MODEL_HEAD + "".join(f' <metadata name="{a}">{b}</metadata>\n' for a, b in sorted(meta.items()))
                 + " <resources>\n" + "".join(recursos) + " </resources>\n"
                 + ' <build p:UUID="2c7c17d8-22b5-4d84-8835-1976022ea369">\n' + "".join(build) + " </build>\n</model>\n")
    config = "\n".join(['<?xml version="1.0" encoding="UTF-8"?>', "<config>", *cfg_obj, *cfg_placa,
                        "  <assemble>", *montaje, "  </assemble>", "</config>"]) + "\n"
    cab = '<?xml version="1.0" encoding="UTF-8"?>\n'
    tipos = (cab + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
             ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
             ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
             ' <Default Extension="png" ContentType="image/png"/>\n'
             ' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
    r = cab + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
    raiz = (r + ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
            ' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>\n'
            "</Relationships>\n")
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", raiz)
        z.writestr("3D/3dmodel.model", principal)
        z.writestr("3D/_rels/3dmodel.model.rels", r + "".join(rels) + "</Relationships>\n")
        for n, c in archivos.items():
            z.writestr(n, c)
        z.writestr("Metadata/model_settings.config", config)
        z.writestr("Metadata/project_settings.config", json.dumps(ajustes(), indent=4, ensure_ascii=False))
        for i, png in enumerate(miniaturas):
            z.writestr(f"Metadata/plate_{i + 1}.png", png)
    print(ruta.name, f"· {len(placas)} placa(s), {k} piezas")


if __name__ == "__main__":
    escribir(AQUI / "stick_3_botones_A1.3mf", "Stick de 3 botones", STICK)
