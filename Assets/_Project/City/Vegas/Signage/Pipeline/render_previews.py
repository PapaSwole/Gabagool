#!/usr/bin/env python3
"""Blender CLI previews of the Vegas signage kit. Run with: blender -b -P render_previews.py"""

from __future__ import annotations

import math
from pathlib import Path

PIPE = Path(__file__).resolve().parent
SIGNAGE = PIPE.parent
MESH = SIGNAGE / "Meshes"
TEX = SIGNAGE / "Textures"
OUT = SIGNAGE / "Previews"

MAT_LOOK = {
    0: ("PaintedMetal_Dust_Albedo.jpg", "PaintedMetal_Normal.jpg", (0.72, 0.70, 0.66), 0.55, 0.42, None),
    1: ("Metal_Dust_Albedo.jpg", "Metal_Normal.jpg", (0.70, 0.71, 0.72), 0.88, 0.38, None),
    2: ("Concrete_Dust_Albedo.jpg", "Concrete_Normal.jpg", (0.62, 0.60, 0.56), 0.04, 0.72, None),
    3: ("Metal009_Albedo.jpg", "Metal009_Normal.jpg", (0.55, 0.38, 0.22), 0.82, 0.40, None),
    4: ("Sign_FaceAtlas.png", "PaintedMetal_Normal.jpg", (0.95, 0.93, 0.88), 0.08, 0.35, (0.55, 0.42, 0.22)),
    5: ("NeonEmit_Pink.png", "Metal_Normal.jpg", (1.0, 0.28, 0.55), 0.05, 0.18, (1.0, 0.22, 0.55)),
    6: ("Sign_LedPixels.png", "Metal_Normal.jpg", (0.25, 0.35, 0.55), 0.12, 0.28, (0.35, 0.7, 1.0)),
    7: ("Stucco_Dust_Albedo.jpg", "Stucco_Normal.jpg", (0.78, 0.72, 0.62), 0.02, 0.68, None),
    8: ("Sign_ImpostorAtlas.png", None, (1, 1, 1), 0.1, 0.4, (0.8, 0.4, 0.5)),
    9: ("Sign_FaceAtlas.png", "PaintedMetal_Normal.jpg", (0.12, 0.38, 0.22), 0.2, 0.4, None),
    10: ("Metal009_Albedo.jpg", "Metal009_Normal.jpg", (0.83, 0.68, 0.28), 0.9, 0.22, (0.45, 0.32, 0.08)),
}


def clear():
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_image(path: Path):
    import bpy

    if path is None or not path.exists():
        return None
    return bpy.data.images.load(str(path))


def make_mat(idx: int, night: bool):
    import bpy

    albedo_name, normal_name, color, metallic, rough, emit = MAT_LOOK[idx]
    mat = bpy.data.materials.new(f"mat_{idx}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    albedo = load_image(TEX / albedo_name)
    if albedo is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = albedo
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1)
    if normal_name:
        nimg = load_image(TEX / normal_name)
        if nimg is not None:
            nimg.colorspace_settings.name = "Non-Color"
            ntex = nt.nodes.new("ShaderNodeTexImage")
            ntex.image = nimg
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if emit is not None:
        strength = 18.0 if night else (2.5 if idx in (5, 6) else 0.4)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emit, 1)
            bsdf.inputs["Emission Strength"].default_value = strength
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emit, 1)
    return mat


def import_obj(path: Path, night: bool):
    import bpy

    bpy.ops.wm.obj_import(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    mats = [make_mat(i, night) for i in range(11)]
    # Remap imported slots named mat_N onto the matching PBR material.
    remap = {}
    for i, slot in enumerate(obj.data.materials):
        name = slot.name if slot else ""
        idx = 0
        if name.startswith("mat_"):
            try:
                idx = int(name.split("_")[1].split(".")[0])
            except Exception:
                idx = 0
        remap[i] = idx
    face_ids = [remap.get(poly.material_index, 0) for poly in obj.data.polygons]
    obj.data.materials.clear()
    for mat in mats:
        obj.data.materials.append(mat)
    for poly, idx in zip(obj.data.polygons, face_ids):
        poly.material_index = idx
    return obj


def setup_world(night: bool):
    import bpy

    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    if night:
        bg.inputs[0].default_value = (0.015, 0.02, 0.05, 1)
        bg.inputs[1].default_value = 0.35
    else:
        bg.inputs[0].default_value = (0.62, 0.70, 0.86, 1)
        bg.inputs[1].default_value = 1.15
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 1.2 if night else 5.5
    sun.color = (1.0, 0.78, 0.55) if not night else (0.45, 0.55, 0.9)
    sun_ob = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (math.radians(42), math.radians(18), math.radians(35))
    fill = bpy.data.lights.new("Fill", "AREA")
    fill.energy = 80 if night else 250
    fill.size = 8
    fill.color = (1.0, 0.55, 0.75) if night else (1.0, 0.95, 0.88)
    fill_ob = bpy.data.objects.new("Fill", fill)
    bpy.context.collection.objects.link(fill_ob)
    fill_ob.location = (4.0, -6.0, 5.0)


def setup_camera(obj):
    import bpy
    from mathutils import Vector

    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    minc = Vector((min(v.x for v in bbox), min(v.y for v in bbox), min(v.z for v in bbox)))
    maxc = Vector((max(v.x for v in bbox), max(v.y for v in bbox), max(v.z for v in bbox)))
    center = (minc + maxc) * 0.5
    size = max((maxc - minc).length, 1.5)
    cam = bpy.data.cameras.new("Cam")
    cam.lens = 50
    cam_ob = bpy.data.objects.new("Cam", cam)
    bpy.context.collection.objects.link(cam_ob)
    cam_ob.location = center + Vector((size * 0.55, -size * 0.95, size * 0.28))
    direction = center - cam_ob.location
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_ob


def render(path: Path):
    import bpy

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Filmic"
    bpy.ops.render.render(write_still=True)


def preview_kit(kit: str, night: bool):
    clear()
    setup_world(night)
    obj = import_obj(MESH / f"{kit}_LOD0.obj", night)
    setup_camera(obj)
    suffix = "night" if night else "day"
    render(OUT / f"{kit}_{suffix}.png")


def preview_lineup(night: bool):
    import bpy
    from mathutils import Vector

    clear()
    setup_world(night)
    x = 0.0
    objs = []
    for kit in ("Sign_WelcomeGateway", "Sign_StripPylon", "Sign_DowntownVintage", "Sign_FremontBlade", "Sign_CasinoLedBoard"):
        obj = import_obj(MESH / f"{kit}_LOD0.obj", night)
        obj.location.x = x
        objs.append(obj)
        x += 11.0
    # camera looking at lineup
    cam = bpy.data.cameras.new("Cam")
    cam.lens = 35
    cam_ob = bpy.data.objects.new("Cam", cam)
    bpy.context.collection.objects.link(cam_ob)
    cam_ob.location = Vector((20.0, -28.0, 9.0))
    direction = Vector((20.0, 0.0, 5.0)) - cam_ob.location
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_ob
    suffix = "night" if night else "day"
    render(OUT / f"kit_lineup_{suffix}.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    preview_lineup(False)
    preview_lineup(True)
    for kit in ("Sign_WelcomeGateway", "Sign_StripPylon", "Sign_FremontBlade", "Sign_StorefrontFascia"):
        preview_kit(kit, False)
        preview_kit(kit, True)


if __name__ == "__main__":
    main()
