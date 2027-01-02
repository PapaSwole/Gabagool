#!/usr/bin/env python3
"""Reference-scale South Strip heroes with facade depth and CC0 PBR.

Run:
  blender --background --python Assets/_Project/City/Data/vegas/south_strip/build_heroes_blender.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[6]
HERO = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Heroes"
PREV = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Previews"
CC0 = ROOT / "Assets/_Project/Art/CC0"
EXTRA = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Materials/CC0"
HDRI = CC0 / "PolyHaven/qwantani_sunset_puresky/qwantani_sunset_puresky_2k.hdr"


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def find_map(folder: Path, tokens: tuple[str, ...]) -> Path | None:
    if not folder.exists():
        return None
    files = list(folder.rglob("*"))
    for tok in tokens:
        for f in files:
            if f.suffix.lower() in {".jpg", ".png", ".jpeg"} and tok.lower() in f.name.lower():
                return f
    return None


def pbr(name, albedo=None, normal=None, rough=None, metal=0.0, color=(0.7, 0.65, 0.55, 1), rough_val=0.45, emit=None, tile=2.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = metal
    if emit is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emit
            bsdf.inputs["Emission Strength"].default_value = 6.0
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emit
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0 / tile, 1.0 / tile, 1.0 / tile)
    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])
    if albedo and Path(albedo).exists():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(albedo))
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal and Path(normal).exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(str(normal))
        ntex.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mapping.outputs["Vector"], ntex.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.7
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if rough and Path(rough).exists():
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = bpy.data.images.load(str(rough))
        rtex.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mapping.outputs["Vector"], rtex.inputs["Vector"])
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def mats():
    stucco = CC0 / "PolyHaven/white_stucco"
    plaster = CC0 / "PolyHaven/clay_plaster"
    conc = CC0 / "PolyHaven/brushed_concrete"
    metal = CC0 / "ambientCG/Metal009"
    trav = EXTRA / "Travertine009"
    gold = EXTRA / "Metal006"
    return {
        "stucco": pbr("stucco", stucco / "white_stucco_Albedo.jpg", stucco / "white_stucco_Normal.jpg", stucco / "white_stucco_Roughness.jpg", color=(0.86, 0.82, 0.74, 1), rough_val=0.62, tile=2.0),
        "plaster": pbr("plaster", plaster / "clay_plaster_Albedo.jpg", plaster / "clay_plaster_Normal.jpg", plaster / "clay_plaster_Roughness.jpg", color=(0.78, 0.7, 0.58, 1), rough_val=0.58, tile=2.0),
        "concrete": pbr("concrete", conc / "brushed_concrete_Albedo.jpg", conc / "brushed_concrete_Normal.jpg", conc / "brushed_concrete_Roughness.jpg", color=(0.55, 0.53, 0.5, 1), rough_val=0.7, tile=2.5),
        "travertine": pbr("travertine", find_map(trav, ("Color",)), find_map(trav, ("NormalGL", "Normal")), find_map(trav, ("Roughness",)), color=(0.76, 0.7, 0.58, 1), rough_val=0.38, tile=1.8),
        "gold_metal": pbr("gold_metal", find_map(gold, ("Color",)), find_map(gold, ("NormalGL",)), find_map(gold, ("Roughness",)), metal=0.92, color=(0.83, 0.62, 0.22, 1), rough_val=0.22, tile=1.2),
        "gold_glass": pbr("gold_glass", None, metal=0.95, color=(0.72, 0.52, 0.16, 1), rough_val=0.06),
        "black_glass": pbr("black_glass", None, metal=0.92, color=(0.025, 0.03, 0.035, 1), rough_val=0.04),
        "green_glass": pbr("green_glass", None, metal=0.9, color=(0.08, 0.28, 0.18, 1), rough_val=0.05),
        "bronze": pbr("bronze", metal / "Metal009_Albedo.jpg", metal / "Metal009_Normal.jpg", metal / "Metal009_Roughness.jpg", metal=0.88, color=(0.42, 0.26, 0.12, 1), rough_val=0.28, tile=1.0),
        "dark_metal": pbr("dark_metal", metal / "Metal009_Albedo.jpg", metal / "Metal009_Normal.jpg", metal / "Metal009_Roughness.jpg", metal=0.8, color=(0.08, 0.08, 0.09, 1), rough_val=0.32, tile=1.5),
        "neon": pbr("neon", None, color=(1.0, 0.78, 0.18, 1), rough_val=0.18, emit=(1.0, 0.72, 0.12, 1)),
        "red": pbr("red_roof", plaster / "clay_plaster_Albedo.jpg", plaster / "clay_plaster_Normal.jpg", None, color=(0.55, 0.08, 0.07, 1), rough_val=0.42, tile=1.5),
        "blue": pbr("blue_roof", plaster / "clay_plaster_Albedo.jpg", plaster / "clay_plaster_Normal.jpg", None, color=(0.1, 0.16, 0.42, 1), rough_val=0.4, tile=1.5),
        "asphalt": pbr("asphalt", CC0 / "PolyHaven/worn_asphalt/worn_asphalt_Albedo.jpg", CC0 / "PolyHaven/worn_asphalt/worn_asphalt_Normal.jpg", CC0 / "PolyHaven/worn_asphalt/worn_asphalt_Roughness.jpg", color=(0.12, 0.12, 0.12, 1), rough_val=0.78, tile=4.0),
    }


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def cube(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    assign(obj, mat)
    return obj


def cyl(name, loc, radius, depth, mat, verts=28):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, mat)
    return obj


def cone(name, loc, r1, depth, mat, verts=20):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=0.04, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, mat)
    return obj


def punched_facade(prefix, center, size, glass, frame, wall, floors, cols, recess=0.22):
    """Recessed window grid on the four vertical faces of a box volume."""
    cx, cy, cz = center
    sx, sy, sz = size
    fh = sz / max(1, floors)
    faces = (
        ("s", (cx, cy - sy * 0.5, cz), (1, 0, 0), (0, -1, 0), sx),
        ("n", (cx, cy + sy * 0.5, cz), (-1, 0, 0), (0, 1, 0), sx),
        ("e", (cx + sx * 0.5, cy, cz), (0, 1, 0), (1, 0, 0), sy),
        ("w", (cx - sx * 0.5, cy, cz), (0, -1, 0), (-1, 0, 0), sy),
    )
    for face, origin, u_axis, n_axis, span in faces:
        cw = span / max(1, cols)
        for f in range(floors):
            for c in range(cols):
                u = -span * 0.5 + cw * (c + 0.5)
                z = cz - sz * 0.5 + fh * (f + 0.55)
                px = origin[0] + u_axis[0] * u + n_axis[0] * (-recess * 0.5)
                py = origin[1] + u_axis[1] * u + n_axis[1] * (-recess * 0.5)
                ww, wh = cw * 0.62, fh * 0.52
                if abs(n_axis[1]) > 0.5:
                    cube(f"{prefix}_{face}_{f}_{c}", (px, py, z), (ww, recess, wh), glass)
                    cube(f"{prefix}_{face}f_{f}_{c}", (px, origin[1] + n_axis[1] * 0.04, z), (ww + 0.12, 0.06, wh + 0.12), frame)
                    cube(f"{prefix}_{face}s_{f}_{c}", (px, origin[1] + n_axis[1] * 0.08, z - wh * 0.5 - 0.04), (ww + 0.18, 0.14, 0.07), frame)
                else:
                    cube(f"{prefix}_{face}_{f}_{c}", (px, py, z), (recess, ww, wh), glass)
                    cube(f"{prefix}_{face}f_{f}_{c}", (origin[0] + n_axis[0] * 0.04, py, z), (0.06, ww + 0.12, wh + 0.12), frame)
                    cube(f"{prefix}_{face}s_{f}_{c}", (origin[0] + n_axis[0] * 0.08, py, z - wh * 0.5 - 0.04), (0.14, ww + 0.18, 0.07), frame)


def curtain(prefix, center, size, glass, mullion, floors, cols):
    cx, cy, cz = center
    sx, sy, sz = size
    cube(prefix + "_glass", (cx, cy, cz), (sx, sy, sz), glass)
    fh = sz / max(1, floors)
    for face, y, axis in (("s", cy - sy * 0.5 - 0.04, "x"), ("n", cy + sy * 0.5 + 0.04, "x")):
        for c in range(cols + 1):
            x = cx - sx * 0.5 + sx * c / cols
            cube(f"{prefix}_{face}v{c}", (x, y, cz), (0.08, 0.08, sz), mullion)
        for r in range(floors + 1):
            z = cz - sz * 0.5 + fh * r
            cube(f"{prefix}_{face}h{r}", (cx, y, z), (sx, 0.08, 0.08), mullion)
    for face, x in (("e", cx + sx * 0.5 + 0.04), ("w", cx - sx * 0.5 - 0.04)):
        for c in range(max(2, cols // 2) + 1):
            y = cy - sy * 0.5 + sy * c / max(2, cols // 2)
            cube(f"{prefix}_{face}v{c}", (x, y, cz), (0.08, 0.08, sz), mullion)
        for r in range(floors + 1):
            z = cz - sz * 0.5 + fh * r
            cube(f"{prefix}_{face}h{r}", (x, cy, z), (0.08, sy, 0.08), mullion)


def luxor(m):
    # Real Luxor: 107 m black-glass pyramid, ~197 m base, 33 m sphinx, sky beam.
    base = 96.0
    height = 107.0
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=base * math.sqrt(2), radius2=0.6, depth=height, location=(0, 0, height * 0.5))
    pyr = bpy.context.active_object
    pyr.name = "LuxorPyramid"
    pyr.rotation_euler[2] = math.radians(45)
    assign(pyr, m["black_glass"])
    # Slope panel grid on the south face.
    for i in range(28):
        t = (i + 1) / 29.0
        z = 3.0 + t * (height - 8.0)
        half = base * (1.0 - t)
        cube(f"LuxorH{i}", (0, -half * 0.98, z), (half * 1.85, 0.12, 0.1), m["bronze"])
    for i in range(-16, 17):
        cube(f"LuxorV{i}", (i * 5.4, -base * 0.52, height * 0.38), (0.09, 0.09, height * 0.72), m["bronze"])
    # Sphinx, about 33 m tall and 53 m long, facing the Strip.
    cube("SphinxPlinth", (0, -128, 1.4), (62, 36, 2.8), m["travertine"])
    cube("SphinxBody", (2, -126, 12), (18, 36, 16), m["travertine"])
    cube("SphinxHaunch", (0, -114, 14), (22, 16, 20), m["travertine"])
    cube("SphinxChest", (0, -138, 16), (16, 12, 18), m["travertine"])
    cube("SphinxHead", (0, -146, 26), (12, 11, 14), m["travertine"])
    cube("SphinxNemes", (0, -145, 32), (15, 13, 8), m["travertine"])
    cube("SphinxPawL", (-8, -152, 3.4), (7, 18, 5), m["travertine"])
    cube("SphinxPawR", (8, -152, 3.4), (7, 18, 5), m["travertine"])
    cube("LuxorPodium", (0, -78, 5), (70, 28, 10), m["travertine"])
    cube("LuxorCanopy", (0, -96, 11.2), (54, 16, 1.1), m["gold_glass"])
    for i, x in enumerate((-18, -6, 6, 18)):
        cyl(f"LuxorCol{i}", (x, -96, 5.2), 0.7, 10.2, m["travertine"])
    cube("LuxorBeam", (0, 0, height + 18), (1.6, 1.6, 36), m["neon"])
    cube("LuxorRoofPlant", (28, 20, 8), (10, 6, 3), m["dark_metal"])


def mandalay(m):
    # Gold reflective curtain wall, curved tower mass, travertine podium. Height 146 m.
    cube("MandalayPodium", (0, 8, 9), (190, 110, 18), m["travertine"])
    punched_facade("pod", (0, 8, 9), (190, 110, 18), m["black_glass"], m["bronze"], m["travertine"], 4, 22, 0.28)
    # Main gold tower, slight plan curve built from three slabs.
    curtain("MBMain", (-18, 6, 82), (78, 32, 128), m["gold_glass"], m["bronze"], 36, 16)
    curtain("MBWing", (42, 14, 70), (52, 28, 104), m["gold_glass"], m["bronze"], 28, 12)
    cube("MBCrown", (-18, 6, 148), (80, 34, 4), m["gold_metal"])
    cube("MandalayCanopy", (0, -58, 8.5), (78, 24, 1.6), m["bronze"])
    for i, x in enumerate((-28, -14, 0, 14, 28)):
        cyl(f"MandalayCol{i}", (x, -58, 4.1), 0.75, 8.2, m["travertine"])
    cube("MandalaySign", (0, -70, 14), (28, 0.4, 3.2), m["neon"])


def excalibur(m):
    # White castle, four corner towers, colored conical roofs, gate and drawbridge.
    cube("ExcaliburKeep", (0, 0, 40), (108, 84, 80), m["stucco"])
    punched_facade("ex", (0, 0, 40), (108, 84, 80), m["black_glass"], m["travertine"], m["stucco"], 18, 16, 0.24)
    for i in range(-10, 11):
        cube(f"ExMerlonF{i}", (i * 5.0, -42.6, 81.4), (2.2, 1.4, 2.6), m["stucco"])
        cube(f"ExMerlonB{i}", (i * 5.0, 42.6, 81.4), (2.2, 1.4, 2.6), m["stucco"])
    towers = [(-58, -46, 62, m["red"]), (58, -46, 68, m["blue"]), (-58, 46, 60, m["blue"]), (58, 46, 64, m["red"]), (0, 8, 78, m["red"])]
    for i, (x, y, h, roof) in enumerate(towers):
        cyl(f"ExTower{i}", (x, y, h * 0.5), 11, h, m["stucco"], 20)
        punched_facade(f"exT{i}", (x, y, h * 0.5), (16, 16, h * 0.72), m["black_glass"], m["travertine"], m["stucco"], max(6, int(h / 4.2)), 3, 0.18)
        cone(f"ExRoof{i}", (x, y, h + 9), 13.5, 18, roof)
        cube(f"ExFlag{i}", (x, y, h + 20), (0.18, 0.18, 7), m["bronze"])
    cube("ExcaliburGate", (0, -50, 9), (26, 12, 18), m["travertine"])
    cube("ExcaliburDraw", (0, -60, 1.1), (18, 12, 0.5), m["bronze"])
    cube("ExcaliburCanopy", (0, -54, 16), (30, 8, 0.8), m["gold_metal"])


def nyny(m):
    # Manhattan cluster: stepped Empire-like tower, darker slabs, coaster, Liberty.
    slabs = [
        (-36, 4, 48, 22, 18, 96, m["bronze"]),
        (-10, 8, 78, 20, 16, 156, m["concrete"]),
        (16, -2, 58, 24, 20, 116, m["bronze"]),
        (38, 10, 42, 16, 14, 84, m["concrete"]),
        (2, -22, 24, 62, 22, 48, m["plaster"]),
    ]
    for i, (x, y, z, sx, sy, sz, mat) in enumerate(slabs):
        cube(f"NYNY{i}", (x, y, z), (sx, sy, sz), mat)
        punched_facade(f"ny{i}", (x, y, z), (sx, sy, sz), m["black_glass"], m["bronze"], mat, max(8, int(sz / 3.8)), max(4, int(sx / 3.2)), 0.2)
    # Empire setbacks and mast.
    cube("NYNYSet1", (-10, 8, 160), (14, 12, 10), m["concrete"])
    cube("NYNYSet2", (-10, 8, 170), (9, 8, 10), m["concrete"])
    cyl("NYNYMast", (-10, 8, 184), 0.7, 18, m["bronze"], 10)
    # Chrysler-like crown bands on the east slab.
    for i, z in enumerate((104, 110, 116)):
        cube(f"NYNYCrown{i}", (16, -2, z), (18 - i * 3, 14 - i * 2, 3.2), m["bronze"])
    # Coaster ribbon wrapping the front.
    for i in range(18):
        t = i / 17
        x = -48 + t * 96
        y = -40 - math.sin(t * math.pi * 2) * 8
        z = 16 + math.sin(t * math.pi * 3) * 10
        cube(f"Coaster{i}", (x, y, z), (6.2, 1.3, 0.7), m["red"])
    # Statue of Liberty replica, about 46 m.
    cube("LibertyPlinth", (52, -36, 4), (12, 12, 8), m["travertine"])
    cyl("LibertyBody", (52, -36, 24), 3.2, 32, m["travertine"], 12)
    cube("LibertyArm", (56, -36, 36), (8, 1.2, 1.2), m["travertine"])
    cone("LibertyTorch", (60, -36, 42), 1.4, 4, m["gold_metal"], 8)


def mgm(m):
    # Emerald glass towers, travertine podium, bronze porte-cochere, lion.
    cube("MGMPodium", (0, 6, 11), (210, 120, 22), m["travertine"])
    punched_facade("mgp", (0, 6, 11), (210, 120, 22), m["green_glass"], m["bronze"], m["travertine"], 4, 24, 0.26)
    curtain("MGMLeft", (-58, 12, 56), (62, 32, 90), m["green_glass"], m["bronze"], 24, 14)
    curtain("MGMRight", (58, 12, 56), (62, 32, 90), m["green_glass"], m["bronze"], 24, 14)
    cube("MGMBridge", (0, 12, 78), (54, 16, 8), m["green_glass"])
    cube("MGMPorte", (0, -68, 9), (56, 28, 2.2), m["bronze"])
    for i, x in enumerate((-20, -7, 7, 20)):
        cyl(f"MGMCol{i}", (x, -72, 4.2), 0.8, 8.4, m["travertine"])
    cube("MGMLionBody", (0, -88, 6), (8, 14, 7), m["gold_metal"])
    cube("MGMLionHead", (0, -96, 10), (6, 5, 6), m["gold_metal"])


def tropicana(m):
    # Classic white Tropicana slab, neon canopy, columned porte-cochere.
    cube("TropicanaMain", (0, 4, 28), (128, 72, 56), m["stucco"])
    punched_facade("tr", (0, 4, 28), (128, 72, 56), m["black_glass"], m["bronze"], m["stucco"], 14, 18, 0.22)
    cube("TropicanaWing", (78, 10, 18), (36, 48, 36), m["stucco"])
    punched_facade("trw", (78, 10, 18), (36, 48, 36), m["black_glass"], m["bronze"], m["stucco"], 9, 6, 0.2)
    cube("TropicanaCanopy", (0, -42, 7.2), (48, 20, 1.2), m["neon"])
    for i, x in enumerate((-16, -5, 5, 16)):
        cyl(f"TropCol{i}", (x, -42, 3.4), 0.55, 6.8, m["travertine"])
    cube("TropicanaSign", (0, -54, 12), (22, 0.5, 4), m["neon"])
    cube("TropRoof", (20, 8, 57.4), (8, 5, 2.4), m["dark_metal"])


def welcome(m):
    cube("WelcomeBase", (0, 0, 1.3), (4.2, 4.2, 2.6), m["concrete"])
    cube("WelcomeFace", (0, -0.15, 5.4), (9.4, 0.28, 3.8), m["neon"])
    cube("WelcomeBack", (0, 0.2, 5.4), (9.1, 0.18, 3.5), m["stucco"])
    cyl("WelcomePoleL", (-3.7, 0, 2.7), 0.16, 5.4, m["bronze"])
    cyl("WelcomePoleR", (3.7, 0, 2.7), 0.16, 5.4, m["bronze"])
    cube("WelcomeStar", (0, -0.35, 7.6), (1.2, 0.12, 1.2), m["neon"])


def allegiant(m):
    # Dark metallic bowl, translucent roof ring, glass base, plaza. Height ~69 m.
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=118, depth=46, location=(0, 0, 23))
    bowl = bpy.context.active_object
    bowl.name = "AllegiantBowl"
    bowl.scale = (1.15, 1.0, 1.0)
    assign(bowl, m["dark_metal"])
    for i in range(48):
        ang = i / 48 * math.tau
        x = math.cos(ang) * 132
        y = math.sin(ang) * 116
        fin = cube(f"AllegiantFin{i}", (x, y, 28), (1.1, 0.35, 42), m["bronze"])
        fin.rotation_euler[2] = ang
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=128, depth=5, location=(0, 0, 48))
    roof = bpy.context.active_object
    roof.name = "AllegiantRoof"
    roof.scale = (1.12, 1.0, 1.0)
    assign(roof, m["black_glass"])
    cyl("AllegiantGlass", (0, 0, 6), 124, 12, m["black_glass"], 64)
    cube("AllegiantPlaza", (0, -150, 0.18), (180, 48, 0.36), m["travertine"])
    cube("AllegiantTorch", (70, -130, 16), (3, 3, 32), m["dark_metal"])
    cone("AllegiantFlame", (70, -130, 34), 2.4, 6, m["neon"], 10)


def tmobile(m):
    # Bronze arena drum, glass base, marquee, Toshiba plaza.
    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=74, depth=34, location=(0, 0, 20))
    arena = bpy.context.active_object
    arena.name = "TMobileArena"
    assign(arena, m["bronze"])
    for i in range(36):
        ang = i / 36 * math.tau
        x = math.cos(ang) * 74.4
        y = math.sin(ang) * 74.4
        seam = cube(f"ArenaSeam{i}", (x, y, 20), (0.18, 0.7, 32), m["dark_metal"])
        seam.rotation_euler[2] = ang
    cyl("ArenaGlass", (0, 0, 5), 76, 10, m["black_glass"], 56)
    cube("ToshibaPlaza", (0, -100, 0.16), (96, 58, 0.32), m["travertine"])
    cube("ArenaMarquee", (0, -78, 12), (40, 2.2, 7), m["neon"])
    cube("ArenaCanopy", (0, -82, 8), (46, 10, 0.7), m["bronze"])


def setup_world(night=False):
    world = bpy.data.worlds.new("VegasWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    if HDRI.exists() and not night:
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI))
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.05
    else:
        bg.inputs["Color"].default_value = (0.015, 0.02, 0.04, 1) if night else (0.55, 0.62, 0.75, 1)
        bg.inputs["Strength"].default_value = 0.35 if night else 1.0


def setup_camera_light(target=(0, 0, 20), dist=220, night=False):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 35
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = (dist * 0.72, -dist, dist * 0.42)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 0.4 if night else 4.8
    sun.angle = math.radians(2.2)
    sun_obj = bpy.data.objects.new("Sun", sun)
    bpy.context.scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(42), math.radians(12), math.radians(38))
    fill = bpy.data.lights.new("Fill", "AREA")
    fill.energy = 200 if night else 900
    fill.size = 50
    fill_obj = bpy.data.objects.new("Fill", fill)
    bpy.context.scene.collection.objects.link(fill_obj)
    fill_obj.location = (-dist * 0.3, -dist * 0.2, dist * 0.25)


def ground(m):
    cube("Ground", (0, 0, -0.2), (520, 520, 0.4), m["asphalt"])


def unwrap_meshes():
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or obj.name == "Ground":
            continue
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=2.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        obj.select_set(False)


def export_and_render(name: str, night=False):
    HERO.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    unwrap_meshes()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj.name != "Ground"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    bpy.ops.wm.obj_export(filepath=str(HERO / f"{name}.obj"), export_materials=True, export_selected_objects=True)
    if hasattr(bpy.ops.export_scene, "gltf"):
        bpy.ops.export_scene.gltf(filepath=str(HERO / f"{name}.glb"), export_format="GLB", use_selection=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    suffix = "_night" if night else ""
    scene.render.filepath = str(PREV / f"{name}{suffix}.png")
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


BUILDERS = {
    "luxor": (luxor, (0, -30, 40), 320),
    "mandalay_bay": (mandalay, (0, 0, 60), 300),
    "excalibur": (excalibur, (0, 0, 36), 260),
    "nyny": (nyny, (0, -10, 60), 300),
    "mgm_grand": (mgm, (0, 0, 40), 320),
    "tropicana": (tropicana, (0, 0, 24), 240),
    "welcome_sign": (welcome, (0, 0, 4), 28),
    "allegiant_stadium": (allegiant, (0, 0, 24), 380),
    "tmobile_arena": (tmobile, (0, -20, 16), 260),
}


def main():
    only = None
    night = False
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            only = args[0]
        night = "night" in args
    names = [only] if only and only != "night" else list(BUILDERS)
    for name in names:
        clear()
        m = mats()
        setup_world(night=night)
        ground(m)
        builder, target, dist = BUILDERS[name]
        builder(m)
        setup_camera_light(target, dist, night=night)
        export_and_render(name, night=night)
        print("rendered", name, "night" if night else "day", flush=True)


if __name__ == "__main__":
    main()
