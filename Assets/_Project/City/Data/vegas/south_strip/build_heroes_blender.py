#!/usr/bin/env python3
"""Blender CLI: model South Strip hero landmarks and render CC0 PBR previews.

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


def pbr(name: str, albedo: Path | None, normal: Path | None = None, rough: Path | None = None,
        metal=0.0, color=(0.7, 0.65, 0.55, 1), rough_val=0.45, emit=None):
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
            bsdf.inputs["Emission Strength"].default_value = 4.0
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emit
    if albedo and albedo.exists():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(albedo))
        tex.location = (-400, 200)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal and normal.exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(str(normal))
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if rough and rough.exists():
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = bpy.data.images.load(str(rough))
        rtex.image.colorspace_settings.name = "Non-Color"
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def mats():
    stucco_a = CC0 / "PolyHaven/white_stucco/white_stucco_Albedo.jpg"
    stucco_n = CC0 / "PolyHaven/white_stucco/white_stucco_Normal.jpg"
    stucco_r = CC0 / "PolyHaven/white_stucco/white_stucco_Roughness.jpg"
    plaster_a = CC0 / "PolyHaven/clay_plaster/clay_plaster_Albedo.jpg"
    conc_a = CC0 / "PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg"
    conc_n = CC0 / "PolyHaven/brushed_concrete/brushed_concrete_Normal.jpg"
    metal_a = CC0 / "ambientCG/Metal009/Metal009_Albedo.jpg"
    metal_n = CC0 / "ambientCG/Metal009/Metal009_Normal.jpg"
    trav_dir = EXTRA / "Travertine009"
    trav_a = find_map(trav_dir, ("Color", "Albedo", "diff"))
    trav_n = find_map(trav_dir, ("NormalGL", "Normal"))
    trav_r = find_map(trav_dir, ("Roughness",))
    gold_dir = EXTRA / "Metal006"
    gold_a = find_map(gold_dir, ("Color", "Albedo"))
    return {
        "stucco": pbr("stucco", stucco_a, stucco_n, stucco_r, color=(0.86, 0.82, 0.74, 1), rough_val=0.62),
        "plaster": pbr("plaster", plaster_a, color=(0.78, 0.7, 0.58, 1), rough_val=0.58),
        "concrete": pbr("concrete", conc_a, conc_n, color=(0.55, 0.53, 0.5, 1), rough_val=0.7),
        "travertine": pbr("travertine", trav_a or conc_a, trav_n or conc_n, trav_r, color=(0.76, 0.7, 0.58, 1), rough_val=0.4),
        "gold_glass": pbr("gold_glass", None, metal=0.92, color=(0.83, 0.62, 0.22, 1), rough_val=0.08),
        "black_glass": pbr("black_glass", None, metal=0.95, color=(0.03, 0.035, 0.04, 1), rough_val=0.05),
        "green_glass": pbr("green_glass", None, metal=0.88, color=(0.10, 0.32, 0.20, 1), rough_val=0.07),
        "bronze": pbr("bronze", metal_a, metal_n, metal=0.9, color=(0.45, 0.28, 0.12, 1), rough_val=0.28),
        "neon": pbr("neon", None, color=(1.0, 0.82, 0.2, 1), rough_val=0.2, emit=(1.0, 0.75, 0.15, 1)),
        "red": pbr("red_roof", None, color=(0.45, 0.08, 0.08, 1), rough_val=0.45),
        "blue": pbr("blue_roof", None, color=(0.12, 0.18, 0.42, 1), rough_val=0.4),
        "asphalt": pbr("asphalt", CC0 / "PolyHaven/worn_asphalt/worn_asphalt_Albedo.jpg",
                       CC0 / "PolyHaven/worn_asphalt/worn_asphalt_Normal.jpg",
                       color=(0.12, 0.12, 0.12, 1), rough_val=0.75),
    }


def assign(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def cube(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    assign(obj, mat)
    return obj


def cyl(name, loc, radius, depth, mat, verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, mat)
    return obj


def cone(name, loc, r1, depth, mat):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r1, radius2=0.05, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, mat)
    return obj


def windows_on_box(prefix, origin, size, mat_glass, mat_frame, floors, cols, recess=0.18):
    ox, oy, oz = origin
    sx, sy, sz = size
    fh = sz / max(1, floors)
    cw = sx / max(1, cols)
    for f in range(floors):
        for c in range(cols):
            x = ox - sx * 0.5 + cw * (c + 0.5)
            z = oy + fh * (f + 0.55)
            # front face -Y
            cube(f"{prefix}_f_{f}_{c}", (x, oy - sy * 0.5 + recess * 0.5, z), (cw * 0.62, recess, fh * 0.55), mat_glass)
            cube(f"{prefix}_ff_{f}_{c}", (x, oy - sy * 0.5 - 0.03, z), (cw * 0.7, 0.06, fh * 0.62), mat_frame)


def luxor(m):
    # Pyramid ~107 m, black glass with a panel grid, sphinx in front.
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=98, radius2=0.4, depth=107, location=(0, 0, 53.5))
    pyr = bpy.context.active_object
    pyr.name = "LuxorPyramid"
    pyr.rotation_euler[2] = math.radians(45)
    assign(pyr, m["black_glass"])
    # Panel mullions climbing the south face.
    for i in range(18):
        t = (i + 1) / 19.0
        z = 4 + t * 96
        half = 90 * (1.0 - t)
        cube(f"LuxorMullH{i}", (0, -half * 0.72, z), (half * 1.35, 0.18, 0.18), m["bronze"])
    for i in range(-8, 9):
        cube(f"LuxorMullV{i}", (i * 8.5, -42, 40), (0.16, 0.16, 78), m["bronze"])
    # Sphinx: body, haunches, nemes head, paws, plinth.
    cube("SphinxPlinth", (0, -138, 1.2), (48, 28, 2.4), m["travertine"])
    cube("SphinxBody", (0, -136, 9), (34, 12, 12), m["travertine"])
    cube("SphinxHaunch", (0, -128, 10), (16, 14, 14), m["travertine"])
    cube("SphinxHead", (0, -150, 18), (10, 9, 12), m["travertine"])
    cube("SphinxNemes", (0, -150, 22), (12, 10, 5), m["travertine"])
    cube("SphinxPawL", (-7, -154, 3.2), (6, 14, 4), m["travertine"])
    cube("SphinxPawR", (7, -154, 3.2), (6, 14, 4), m["travertine"])
    cube("LuxorPorte", (0, -78, 6), (42, 16, 12), m["bronze"])
    cube("LuxorCanopy", (0, -86, 12.4), (46, 10, 1.2), m["gold_glass"])
    cube("LuxorBeam", (0, 0, 128), (1.4, 1.4, 42), m["neon"])


def mandalay(m):
    cube("MandalayPodium", (0, 0, 8), (180, 90, 16), m["travertine"])
    cube("MandalayTowerA", (-40, 0, 70), (55, 28, 124), m["gold_glass"])
    cube("MandalayTowerB", (35, 8, 62), (48, 26, 108), m["gold_glass"])
    # Curtain-wall mullions on the street faces.
    for tower, cx, w, h, z0 in (("A", -40, 55, 124, 8), ("B", 35, 48, 108, 8)):
        cols = 12
        rows = 22 if tower == "A" else 18
        for c in range(cols + 1):
            x = cx - w * 0.5 + w * c / cols
            cube(f"MB{tower}V{c}", (x, -14.2 if tower == "A" else -5.2, z0 + h * 0.5), (0.12, 0.12, h), m["bronze"])
        for r in range(rows + 1):
            z = z0 + h * r / rows
            cube(f"MB{tower}H{r}", (cx, -14.2 if tower == "A" else -5.2, z), (w, 0.12, 0.12), m["bronze"])
    cube("MandalayCanopy", (0, -55, 7), (70, 22, 2.2), m["bronze"])
    for i, x in enumerate((-24, -8, 8, 24)):
        cyl(f"MandalayCol{i}", (x, -55, 3.5), 0.7, 7, m["travertine"])


def excalibur(m):
    cube("ExcaliburKeep", (0, 0, 28), (90, 70, 56), m["stucco"])
    windows_on_box("ex", (0, 0, 0), (90, 70, 56), m["black_glass"], m["travertine"], 12, 14)
    # Battlements
    for i in range(-8, 9):
        cube(f"ExMerlonF{i}", (i * 5.2, -35.4, 57.2), (2.4, 1.2, 2.4), m["stucco"])
        cube(f"ExMerlonB{i}", (i * 5.2, 35.4, 57.2), (2.4, 1.2, 2.4), m["stucco"])
    towers = [(-48, -38, 38, m["red"]), (48, -38, 42, m["blue"]), (-48, 38, 36, m["blue"]), (48, 38, 40, m["red"]), (0, 0, 52, m["red"])]
    for i, (x, y, h, mat) in enumerate(towers):
        cyl(f"ExTower{i}", (x, y, h * 0.5), 9, h, m["stucco"], 16)
        cone(f"ExRoof{i}", (x, y, h + 8), 11, 16, mat)
        cube(f"ExFlag{i}", (x, y, h + 18), (0.2, 0.2, 6), m["bronze"])
    cube("ExcaliburGate", (0, -42, 8), (22, 10, 16), m["travertine"])
    cube("ExcaliburDraw", (0, -50, 1.2), (16, 10, 0.6), m["bronze"])


def nyny(m):
    # Cluster of Manhattan-like slabs.
    slabs = [
        (-30, 0, 55, 18, 16, 110),
        (-8, 6, 70, 16, 14, 140),
        (14, -4, 48, 20, 18, 96),
        (32, 8, 40, 14, 12, 80),
        (0, -18, 22, 50, 20, 44),
    ]
    for i, (x, y, z, sx, sy, sz) in enumerate(slabs):
        cube(f"NYNY{i}", (x, y, z), (sx, sy, sz), m["bronze"] if i % 2 == 0 else m["concrete"])
        windows_on_box(f"ny{i}", (x, y, z - sz * 0.5), (sx, sy, sz), m["black_glass"], m["bronze"], max(6, int(sz / 4)), max(3, int(sx / 3)))
    cube("NYNYCoaster", (0, -40, 18), (80, 4, 2), m["red"])
    cyl("NYNYLiberty", (42, -28, 16), 3, 18, m["travertine"])


def mgm(m):
    cube("MGMPodium", (0, 0, 10), (200, 110, 20), m["travertine"])
    cube("MGMTowerL", (-55, 10, 62), (50, 28, 104), m["green_glass"])
    cube("MGMTowerR", (55, 10, 62), (50, 28, 104), m["green_glass"])
    windows_on_box("mgmL", (-55, 10, 10), (50, 28, 104), m["green_glass"], m["bronze"], 16, 9)
    windows_on_box("mgmR", (55, 10, 10), (50, 28, 104), m["green_glass"], m["bronze"], 16, 9)
    cube("MGMPorte", (0, -70, 8), (48, 24, 3), m["bronze"])
    cube("MGMLion", (0, -82, 7), (10, 16, 12), m["gold_glass"])


def tropicana(m):
    cube("TropicanaMain", (0, 0, 18), (120, 70, 36), m["stucco"])
    windows_on_box("tr", (0, 0, 0), (120, 70, 36), m["black_glass"], m["bronze"], 8, 16)
    cube("TropicanaCanopy", (0, -48, 6), (40, 18, 1.6), m["neon"])
    for i, x in enumerate((-12, 0, 12)):
        cyl(f"TropCol{i}", (x, -48, 3), 0.55, 6, m["travertine"])


def welcome(m):
    cube("WelcomeBase", (0, 0, 1.2), (3.2, 3.2, 2.4), m["concrete"])
    cube("WelcomeFace", (0, 0, 5.2), (9.2, 0.35, 3.6), m["neon"])
    cube("WelcomeBack", (0, 0.2, 5.2), (9.0, 0.2, 3.4), m["stucco"])
    cyl("WelcomePoleL", (-3.6, 0, 2.6), 0.18, 5.2, m["bronze"])
    cyl("WelcomePoleR", (3.6, 0, 2.6), 0.18, 5.2, m["bronze"])


def allegiant(m):
    # Dark bowl with translucent roof ring.
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=110, depth=42, location=(0, 0, 21))
    bowl = bpy.context.active_object
    bowl.name = "AllegiantBowl"
    assign(bowl, m["concrete"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=118, depth=4, location=(0, 0, 44))
    roof = bpy.context.active_object
    roof.name = "AllegiantRoof"
    assign(roof, m["black_glass"])
    cube("AllegiantPlaza", (0, -140, 0.2), (160, 40, 0.4), m["travertine"])


def tmobile(m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=72, depth=38, location=(0, 0, 19))
    arena = bpy.context.active_object
    arena.name = "TMobileArena"
    assign(arena, m["bronze"])
    cube("ToshibaPlaza", (0, -90, 0.15), (80, 50, 0.3), m["travertine"])
    cube("ArenaMarquee", (0, -74, 10), (36, 2, 8), m["neon"])


def setup_world():
    world = bpy.data.worlds.new("VegasWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    if HDRI.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI))
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.1
    else:
        bg.inputs["Color"].default_value = (0.55, 0.62, 0.75, 1)


def setup_camera_light(target=(0, 0, 20), dist=220):
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = (dist * 0.7, -dist, dist * 0.45)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.5
    sun.angle = math.radians(2.5)
    sun_obj = bpy.data.objects.new("Sun", sun)
    bpy.context.scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(35))
    fill = bpy.data.lights.new("Fill", "AREA")
    fill.energy = 800
    fill.size = 40
    fill_obj = bpy.data.objects.new("Fill", fill)
    bpy.context.scene.collection.objects.link(fill_obj)
    fill_obj.location = (-80, -60, 50)


def ground(m):
    cube("Ground", (0, 0, -0.2), (420, 420, 0.4), m["asphalt"])


def export_and_render(name: str):
    HERO.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    gltf_path = str(HERO / f"{name}.glb")
    if hasattr(bpy.ops.wm, "obj_export"):
        bpy.ops.wm.obj_export(filepath=str(HERO / f"{name}.obj"), export_materials=True)
    if hasattr(bpy.ops.export_scene, "gltf"):
        bpy.ops.export_scene.gltf(filepath=gltf_path, export_format="GLB")
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = str(PREV / f"{name}.png")
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


BUILDERS = {
    "luxor": (luxor, (0, -20, 40), 280),
    "mandalay_bay": (mandalay, (0, 0, 50), 260),
    "excalibur": (excalibur, (0, 0, 30), 220),
    "nyny": (nyny, (0, 0, 50), 240),
    "mgm_grand": (mgm, (0, 0, 40), 280),
    "tropicana": (tropicana, (0, 0, 18), 200),
    "welcome_sign": (welcome, (0, 0, 4), 28),
    "allegiant_stadium": (allegiant, (0, 0, 20), 320),
    "tmobile_arena": (tmobile, (0, -20, 16), 240),
}


def main():
    only = None
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            only = args[0]
    names = [only] if only else list(BUILDERS)
    for name in names:
        clear()
        m = mats()
        setup_world()
        ground(m)
        builder, target, dist = BUILDERS[name]
        builder(m)
        setup_camera_light(target, dist)
        export_and_render(name)
        print("rendered", name, flush=True)


if __name__ == "__main__":
    main()
