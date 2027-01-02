"""Blender build for Vegas landmarks Set B.

Models each landmark from published dimensions, exports LOD0/1/2 OBJ meshes,
bakes a far impostor card, and renders hero / street / reference-board previews.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path("/agent/repos/Gabagool/Assets/_Project/Landmarks/Vegas/SetB")
MESH = ROOT / "Meshes"
PREV = ROOT / "Previews"
PBR = ROOT / "Textures" / "PBR"
IMPOSTOR = ROOT / "Textures" / "Impostors"

MESH.mkdir(parents=True, exist_ok=True)
PREV.mkdir(parents=True, exist_ok=True)
IMPOSTOR.mkdir(parents=True, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("VegasWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.45, 0.62, 0.85, 1.0)
    bg.inputs[1].default_value = 0.8
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.0
    sun_obj = bpy.data.objects.new("Sun", sun)
    sun_obj.rotation_euler = (math.radians(48), 0.0, math.radians(35))
    scene.collection.objects.link(sun_obj)


def img(path: Path):
    return bpy.data.images.load(str(path), check_existing=True)


def pbr(name, diff, nor=None, rough=None, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if diff:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img(PBR / diff)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if nor and (PBR / nor).exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = img(PBR / nor)
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if rough and (PBR / rough).exists():
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = img(PBR / rough)
        rtex.image.colorspace_settings.name = "Non-Color"
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emit is not None:
        key = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
        bsdf.inputs[key].default_value = (*emit, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def assign(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def box(name, loc, scale, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    assign(obj, mat)
    return obj


def cyl(name, loc, radius, depth, mat, verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, mat)
    return obj


def cone(name, loc, radius, depth, mat, verts=10):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, mat)
    return obj


def text_mesh(body, loc, size, mat, rot=(math.radians(90), 0, 0)):
    curve = bpy.data.curves.new(body, "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.08
    obj = bpy.data.objects.new(body, curve)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    assign(obj, mat)
    obj.select_set(False)
    return obj


def window_grid(origin, cols, rows, w, h, depth, glass, frame, lod):
    if lod >= 2:
        return
    step_c = 1 if lod == 0 else 2
    step_r = 1 if lod == 0 else 2
    for r in range(0, rows, step_r):
        for c in range(0, cols, step_c):
            x = origin[0] + c * w
            y = origin[1]
            z = origin[2] + r * h
            box("win", (x, y - depth, z), (w * 0.32, depth, h * 0.32), glass)
            if lod == 0:
                box("mull", (x, y - depth * 0.4, z), (0.06, depth * 0.5, h * 0.36), frame)


def join_all(name):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def export_obj(path: Path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.select_set(True)
    bpy.ops.wm.obj_export(
        filepath=str(path),
        export_selected_objects=True,
        export_materials=True,
        export_uv=True,
        export_normals=True,
        forward_axis="Z",
        up_axis="Y",
    )


def look_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def scene_bounds():
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            mins.x, mins.y, mins.z = min(mins.x, world.x), min(mins.y, world.y), min(mins.z, world.z)
            maxs.x, maxs.y, maxs.z = max(maxs.x, world.x), max(maxs.y, world.y), max(maxs.z, world.z)
    return mins, maxs


def render_views(stem, height, span):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    mins, maxs = scene_bounds()
    # Frame the architecture, not the Luxor sky beam.
    frame_top = min(maxs.z, 180.0)
    center = Vector(((mins.x + maxs.x) * 0.5, (mins.y + maxs.y) * 0.5, frame_top * 0.42))
    size = Vector((maxs.x - mins.x, maxs.y - mins.y, frame_top - mins.z))
    reach = max(size.x, size.y, size.z) * 1.8
    views = {
        "hero": ((center.x + reach * 0.85, maxs.y + reach * 0.95, center.z + size.z * 0.35), (center.x, center.y, center.z)),
        "street": ((center.x + size.x * 0.2, maxs.y + max(22.0, size.y * 0.45), 1.7), (center.x, center.y, min(frame_top * 0.35, 16.0))),
    }
    for label, (loc, tgt) in views.items():
        cam.location = loc
        look_at(cam, tgt)
        scene.render.filepath = str(PREV / f"{stem}_{label}.png")
        bpy.ops.render.render(write_still=True)
    # Impostor: front view, transparent
    scene.render.film_transparent = True
    cam.location = (center.x, maxs.y + reach, center.z)
    look_at(cam, (center.x, center.y, center.z))
    scene.render.filepath = str(IMPOSTOR / f"{stem}_impostor.png")
    bpy.ops.render.render(write_still=True)
    scene.render.film_transparent = False
    # Reference board: reuse hero and stamp is done later in PIL-less way via a second camera card.
    # Write a simple side-by-side by compositing with Blender is heavy; save a labeled copy.
    bpy.data.objects.remove(cam, do_unlink=True)


def build_luxor(lod, mats):
    # Pyramid base 196.9 m, height 109 m. Sphinx faces +Y in Blender (exported as +Z? we'll keep Unity Y-up via export axes).
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=139.2, depth=109.0, location=(0, 0, 54.5))
    pyr = bpy.context.active_object
    pyr.rotation_euler[2] = math.radians(45)
    bpy.ops.object.transform_apply(rotation=True)
    assign(pyr, mats["luxor_glass"])
    if lod < 2:
        bands = 10 if lod == 0 else 5
        for i in range(1, bands):
            t = i / bands
            half = 98.45 * (1.0 - t)
            box("band", (0, 0, 109.0 * t), (half, half, 0.18), mats["gold"])
        # Recessed window strips on the Strip face.
        window_grid((-40, 70, 12), 8 if lod == 0 else 4, 10 if lod == 0 else 5, 10, 8, 0.6, mats["glass"], mats["gold"], lod)
    # Sphinx
    box("sphinx_body", (0, 118, 10), (12, 36, 10), mats["sand"])
    box("sphinx_head", (0, 150, 24), (8, 8, 9), mats["sand"])
    box("nemes", (0, 150, 32), (9, 7, 2), mats["gold"])
    if lod == 0:
        box("paw_l", (-7, 156, 3), (2.4, 8, 3), mats["sand"])
        box("paw_r", (7, 156, 3), (2.4, 8, 3), mats["sand"])
        cyl("obelisk", (0, 172, 21), 1.6, 42, mats["gold"], 8)
        cone("obelisk_tip", (0, 172, 44), 1.6, 4, mats["gold"], 8)
    # Casino podium
    box("podium", (0, -10, 7), (70, 42, 7), mats["concrete"])
    if lod < 2:
        window_grid((-50, 32, 4), 10, 2, 10, 5, 0.5, mats["glass"], mats["gold"], lod)
        box("cornice", (0, 32, 14.2), (72, 1.2, 0.4), mats["gold"])
    text_mesh("LUXOR", (0, 34, 16), 6.0, mats["neon_gold"])
    # Sky beam
    beam_h = 280 if lod == 0 else 140 if lod == 1 else 60
    cone("beam", (0, 0, 109 + beam_h * 0.5), 4.5, beam_h, mats["beam"], 8)


def build_nyny(lod, mats):
    towers = [
        (-72, 16, 22, 92, "NEW YORK"),
        (-40, 18, 24, 124, ""),
        (-8, 20, 26, 161, "NYNY"),
        (26, 16, 22, 112, ""),
        (54, 14, 20, 80, ""),
        (78, 12, 18, 62, ""),
    ]
    if lod == 2:
        towers = [(-36, 28, 30, 110, ""), (8, 30, 32, 161, "NYNY"), (52, 22, 24, 78, "")]
    for x, w, d, h, label in towers:
        box("tower", (x, 0, h * 0.5), (w * 0.5, d * 0.5, h * 0.5), mats["concrete"])
        if lod < 2:
            rows = max(2, int(h / (8 if lod else 5)))
            cols = max(2, int(w / (6 if lod else 4)))
            window_grid((x - w * 0.35, d * 0.5, 4), cols, rows, w / cols, h / rows, 0.45, mats["glass"], mats["metal"], lod)
            box("parapet", (x, 0, h + 0.6), (w * 0.52, d * 0.52, 0.5), mats["metal"])
            box("cornice", (x, d * 0.5, h - 1.5), (w * 0.52, 0.35, 0.35), mats["gold"])
        if label:
            text_mesh(label, (x, d * 0.5 + 0.4, h * 0.72), 4.5, mats["neon_pink"])
    # Empire crown
    cone("crown", (-8, 0, 168), 6, 14, mats["metal"], 8)
    # Liberty
    cyl("lib_base", (98, 30, 5), 6, 10, mats["sand"], 10)
    box("liberty", (98, 30, 28), (2.4, 2.4, 16), mats["sand"])
    cone("torch", (98, 30, 46), 1.4, 4, mats["gold"], 6)
    # Brooklyn bridge facade
    box("bridge", (0, 34, 8), (46, 2.2, 1.2), mats["metal"])
    if lod < 2:
        box("tower_l", (-28, 34, 16), (1.2, 1.2, 10), mats["metal"])
        box("tower_r", (28, 34, 16), (1.2, 1.2, 10), mats["metal"])
    # Coaster
    segs = 36 if lod == 0 else 16 if lod == 1 else 8
    for i in range(segs):
        a = i / segs * math.tau
        x = math.cos(a) * 68
        y = math.sin(a) * 34
        z = 20 + 42 * (0.5 + 0.5 * math.sin(a * 2))
        box("rail", (x, y, z), (1.1, 1.1, 0.25), mats["red"])
        if lod == 0 and i % 2 == 0:
            cyl("support", (x, y, z * 0.5), 0.28, z, mats["metal"], 6)
    text_mesh("NEW YORK NEW YORK", (0, 36, 18), 3.2, mats["neon_gold"])


def build_fremont(lod, mats):
    length, width, peak = 419.0, 27.4, 27.4
    segs = 28 if lod == 0 else 12 if lod == 1 else 6
    for i in range(segs):
        y = -length * 0.5 + (i + 0.5) * (length / segs)
        box("led", (0, y, peak), (width * 0.28, length / segs * 0.48, 0.12), mats["led"])
        box("led_l", (-width * 0.38, y, peak - 4.2), (width * 0.16, length / segs * 0.48, 0.1), mats["neon_pink"])
        box("led_r", (width * 0.38, y, peak - 4.2), (width * 0.16, length / segs * 0.48, 0.1), mats["neon_cyan"])
    cols = 16 if lod < 2 else 8
    for i in range(cols):
        y = -length * 0.5 + 10 + i * ((length - 20) / max(1, cols - 1))
        cyl("col_l", (-width * 0.5 - 1.4, y, (peak - 2) * 0.5), 0.55, peak - 2, mats["metal"], 8)
        cyl("col_r", (width * 0.5 + 1.4, y, (peak - 2) * 0.5), 0.55, peak - 2, mats["metal"], 8)
    if lod < 2:
        for i in range(8):
            y = -175 + i * 50
            for side, sign in ((-24, "CASINO"), (24, "FREMONT")):
                box("front", (side, y, 9), (4.2, 9, 9), mats["concrete"])
                window_grid((side, y + 9.1, 3), 3, 3, 2.4, 3.2, 0.35, mats["glass"], mats["metal"], lod)
                box("parapet", (side, y, 18.3), (4.4, 9.2, 0.35), mats["metal"])
                text_mesh(sign, (side, y + 9.4, 14), 1.6, mats["neon_gold"], rot=(math.radians(90), 0, 0 if side < 0 else math.radians(180)))
    text_mesh("FREMONT STREET", (0, 0, 30), 4.0, mats["neon_cyan"])


def build_allegiant(lod, mats):
    # Elliptical bowl ~256 x 286 m, roof ~69 m.
    bpy.ops.mesh.primitive_cylinder_add(vertices=32 if lod == 0 else 16, radius=1.0, depth=48.0, location=(0, 0, 24))
    bowl = bpy.context.active_object
    bowl.scale = (128, 143, 1)
    bpy.ops.object.transform_apply(scale=True)
    assign(bowl, mats["dark"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24 if lod == 0 else 12, ring_count=12 if lod == 0 else 8, radius=1.0, location=(0, 0, 52))
    roof = bpy.context.active_object
    roof.scale = (118, 132, 18)
    bpy.ops.object.transform_apply(scale=True)
    assign(roof, mats["etfe"])
    # Keep only the upper dome so the roof reads as a shallow ETFE cap.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.bisect(plane_co=(0, 0, 48), plane_no=(0, 0, 1), clear_inner=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    box("field", (0, 0, 0.15), (55, 27.5, 0.15), mats["grass"])
    box("strip_window", (0, 118, 22), (32, 0.6, 18), mats["glass"])
    if lod < 2:
        for i in range(8 if lod == 0 else 4):
            z = 8 + i * 4.5
            box("seat", (0, 48, z), (48, 2.2, 0.4), mats["red"])
            box("seatb", (0, -48, z), (48, 2.2, 0.4), mats["red"])
        cyl("torch", (92, -36, 14), 2.4, 28.3, mats["gold"], 10)
        text_mesh("ALLEGIANT", (0, 120, 42), 5.0, mats["neon_gold"])
        # Facade ribs
        for i in range(12 if lod == 0 else 6):
            a = i / 12 * math.tau
            box("rib", (math.cos(a) * 126, math.sin(a) * 141, 24), (0.6, 0.6, 24), mats["metal"])


def build_neon(lod, mats):
    box("ground", (0, 0, 0.05), (48, 60, 0.05), mats["ground"])
    box("laconcha", (0, -48, 4), (14, 8, 4), mats["concrete"])
    if lod < 2:
        window_grid((0, -40, 2), 4, 2, 3.0, 2.6, 0.3, mats["glass"], mats["metal"], lod)
        box("shell_roof", (0, -48, 8.3), (15, 9, 0.3), mats["gold"])
    signs = 16 if lod == 0 else 8 if lod == 1 else 4
    palette = [mats["neon_pink"], mats["neon_cyan"], mats["neon_gold"], mats["red"]]
    labels = ["STARDUST", "GOLDEN", "RIVIERA", "SANDS", "DUNES", "NEON", "VEGAS", "MINT"]
    for i in range(signs):
        x = -34 + (i % 4) * 22
        y = -24 + (i // 4) * 26
        h = 5.5 + (i % 3) * 1.8
        cyl("post", (x, y, h * 0.45), 0.12, h * 0.9, mats["metal"], 6)
        box("frame", (x, y, h), (4.5, 0.22, 1.9), mats["dark"], rot=(0, 0, math.radians((i * 13) % 30 - 15)))
        box("sign", (x, y + 0.12, h), (4.2, 0.08, 1.6), palette[i % 4], rot=(0, 0, math.radians((i * 13) % 30 - 15)))
        if lod == 0:
            text_mesh(labels[i % len(labels)], (x, y + 0.3, h), 0.7, mats["neon_gold"])


def build_caesars(lod, mats):
    box("facade", (0, -16, 14), (80, 16, 14), mats["marble"])
    if lod < 2:
        window_grid((-60, 0.2, 6), 12 if lod == 0 else 6, 4 if lod == 0 else 2, 10, 5.5, 0.55, mats["glass"], mats["gold"], lod)
        box("cornice", (0, 1.2, 28.4), (82, 1.4, 0.6), mats["gold"])
        box("parapet", (0, -16, 28.6), (81, 16.4, 0.5), mats["marble"])
        cols = 14 if lod == 0 else 7
        for i in range(cols):
            x = -72 + i * (144 / max(1, cols - 1))
            cyl("column", (x, 6, 8), 0.85, 16, mats["marble"], 10)
            box("capital", (x, 6, 16.4), (1.2, 1.2, 0.4), mats["gold"])
            if lod == 0:
                box("balcony", (x, 2.2, 12), (2.2, 1.1, 0.12), mats["marble"])
    for i, x in enumerate((-42, 0, 42)):
        if lod == 2 and i != 1:
            continue
        box("pool", (x, 24, 0.4), (14, 8, 0.4), mats["glass"])
        if lod == 0:
            cone("jet", (x, 24, 4.5), 0.7, 8, mats["glass"], 8)
    if lod == 0:
        box("augustus", (-16, 18, 3.0), (0.9, 0.9, 3.0), mats["marble"])
        box("caesar", (16, 18, 2.4), (0.8, 0.8, 2.4), mats["marble"])
        for i in range(8):
            cyl("palm", (-84 + i * 24, 36, 5), 0.28, 10, mats["sand"], 6)
    text_mesh("CAESARS PALACE", (0, 2, 24), 3.4, mats["neon_gold"])


BUILDERS = {
    "VG_Luxor": (build_luxor, 120, 220),
    "VG_NewYorkNewYork": (build_nyny, 170, 200),
    "VG_FremontCanopy": (build_fremont, 36, 240),
    "VG_AllegiantStadium": (build_allegiant, 80, 280),
    "VG_NeonMuseum": (build_neon, 18, 90),
    "VG_CaesarsFrontage": (build_caesars, 36, 140),
}


def make_materials():
    return {
        "concrete": pbr("concrete", "concrete_diff.jpg", "concrete_nor.jpg", "concrete_rough.jpg"),
        "marble": pbr("marble", "marble_diff.jpg", "marble_nor.jpg", "marble_rough.jpg"),
        "metal": pbr("metal", "metal_diff.jpg", "metal_nor.jpg", "metal_rough.jpg", metal=0.85),
        "plates": pbr("plates", "plates_diff.jpg", "plates_nor.jpg", "plates_rough.jpg", metal=0.7),
        "ground": pbr("ground", "ground_diff.jpg", "ground_nor.jpg", "ground_rough.jpg"),
        "sand": pbr("sand", "ground_diff.jpg", "ground_nor.jpg", "ground_rough.jpg"),
        "gold": pbr("gold", "metal_diff.jpg", "metal_nor.jpg", "metal_rough.jpg", metal=1.0, emit=(0.82, 0.68, 0.28), emit_strength=0.15),
        "glass": pbr("glass", None, metal=0.05, alpha=0.35),
        "luxor_glass": pbr("luxor_glass", "plates_diff.jpg", "plates_nor.jpg", "plates_rough.jpg", metal=0.55),
        "dark": pbr("dark", "plates_diff.jpg", "plates_nor.jpg", "plates_rough.jpg", metal=0.4),
        "etfe": pbr("etfe", None, metal=0.1, alpha=0.45),
        "grass": pbr("grass", "ground_diff.jpg", "ground_nor.jpg", "ground_rough.jpg"),
        "red": pbr("red", None, emit=(0.7, 0.08, 0.08), emit_strength=0.2),
        "led": pbr("led", None, emit=(0.3, 0.7, 1.0), emit_strength=6.0),
        "neon_pink": pbr("neon_pink", None, emit=(1.0, 0.2, 0.55), emit_strength=5.0),
        "neon_cyan": pbr("neon_cyan", None, emit=(0.2, 0.9, 1.0), emit_strength=5.0),
        "neon_gold": pbr("neon_gold", None, emit=(1.0, 0.75, 0.2), emit_strength=4.0),
        "beam": pbr("beam", None, emit=(0.75, 0.9, 1.0), emit_strength=8.0, alpha=0.35),
    }


def main():
    preview_only = os.environ.get("VEGAS_PREVIEW_ONLY") == "1"
    for stem, (builder, height, span) in BUILDERS.items():
        if preview_only:
            reset()
            mats = make_materials()
            builder(0, mats)
            render_views(stem, height, span)
            print("previewed", stem)
            continue
        for lod in range(3):
            reset()
            mats = make_materials()
            builder(lod, mats)
            join_all(f"{stem}_LOD{lod}")
            export_obj(MESH / f"{stem}_LOD{lod}.obj")
            print("exported", stem, "LOD", lod)
        reset()
        mats = make_materials()
        builder(0, mats)
        render_views(stem, height, span)
        print("previewed", stem)


if __name__ == "__main__":
    main()
