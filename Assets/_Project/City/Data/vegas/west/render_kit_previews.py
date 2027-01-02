#!/usr/bin/env python3
"""Render the actual Vegas West facade-kit OBJs with the same CC0 textures."""

from __future__ import annotations

import math
from pathlib import Path

import bpy
import mathutils

ROOT = Path(__file__).resolve().parents[6]
PREV = ROOT / "Assets/_Project/City/Vegas/West/Previews"
TEX = {
    "stucco": ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg",
    "stucco_n": ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Normal.jpg",
    "plaster": ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_plaster/clay_plaster_Albedo.jpg",
    "plaster_n": ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_plaster/clay_plaster_Normal.jpg",
    "tile": ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_roof_tiles_02/clay_roof_tiles_02_Albedo.jpg",
    "tile_n": ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_roof_tiles_02/clay_roof_tiles_02_Normal.jpg",
    "stone": ROOT / "Assets/_Project/City/Vegas/West/Textures/travertine/travertine_albedo.jpg",
    "stone_n": ROOT / "Assets/_Project/City/Vegas/West/Textures/travertine/travertine_normal.jpg",
    "trim": ROOT / "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Albedo.jpg",
    "concrete": ROOT / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg",
    "metal": ROOT / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg",
    "roof": ROOT / "Assets/_Project/Art/CC0/ambientCG/Concrete034/Concrete034_Albedo.jpg",
}


def reset():
    MATS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    world = bpy.data.worlds.new("desert")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.68, 0.88, 1)
    bg.inputs[1].default_value = 0.7
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 5.0
    sun.angle = 0.06
    sun_obj = bpy.data.objects.new("sun", sun)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (0.85, 0.15, 0.7)
    return scene


def make_mat(name, albedo=None, normal=None, rough=0.55, metal=0.0, color=(0.7, 0.7, 0.7, 1)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Base Color"].default_value = color
    if albedo and Path(albedo).exists() and Path(albedo).stat().st_size > 200:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(albedo))
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal and Path(normal).exists() and Path(normal).stat().st_size > 200:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(str(normal))
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return m


MATS = {}


def mats():
    if MATS:
        return MATS
    MATS.update({
        "stucco": make_mat("stucco", TEX["stucco"], TEX["stucco_n"], 0.72),
        "plaster": make_mat("plaster", TEX["plaster"], TEX["plaster_n"], 0.66),
        "tile": make_mat("tile", TEX["tile"], TEX["tile_n"], 0.58),
        "travertine": make_mat("travertine", TEX["stone"], TEX["stone_n"], 0.42),
        "trim": make_mat("trim", TEX["trim"], rough=0.5),
        "concrete": make_mat("concrete", TEX["concrete"], rough=0.7),
        "roof": make_mat("roof", TEX["roof"], rough=0.75, color=(0.62, 0.58, 0.52, 1)),
        "metal": make_mat("metal", TEX["metal"], rough=0.35, metal=0.8),
        "bronze": make_mat("bronze", TEX["metal"], rough=0.28, metal=0.9, color=(0.55, 0.36, 0.16, 1)),
        "glass": make_mat("glass", rough=0.04, metal=0.15, color=(0.45, 0.62, 0.70, 1)),
        "goldglass": make_mat("goldglass", rough=0.05, metal=0.4, color=(0.72, 0.55, 0.28, 1)),
        "foliage": make_mat("foliage", rough=0.7, color=(0.16, 0.28, 0.12, 1)),
    })
    return MATS


def import_obj(path: Path):
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Z", up_axis="Y")
    lookup = mats()
    for obj in bpy.data.objects:
        if obj in before or obj.type != "MESH":
            continue
        keys = []
        for slot in obj.material_slots:
            raw = slot.material.name if slot.material else obj.name
            keys.append(raw.split(".")[0])
        if not obj.material_slots:
            obj.data.materials.append(lookup["stucco"])
            continue
        for i, key in enumerate(keys):
            chosen = lookup.get(key, lookup["stucco"])
            obj.data.materials[i] = chosen
        print("assigned", obj.name, [slot.material.name if slot.material else None for slot in obj.material_slots], flush=True)


def frame(target, dist, height):
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = (target[0] + dist * 0.72, target[1] - dist, height)
    loc = mathutils.Vector(cam.location)
    tgt = mathutils.Vector(target)
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    ground = make_mat("ground", TEX["concrete"], rough=0.85)
    bpy.ops.mesh.primitive_plane_add(size=180, location=(0, 0, -0.02))
    bpy.context.active_object.data.materials.append(ground)


def render(name, obj_name, target, dist, height):
    reset()
    import_obj(PREV / obj_name)
    frame(target, dist, height)
    path = PREV / f"{name}.png"
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("wrote", path, flush=True)


def main():
    render("summerlin_mediterranean", "house_kit.obj", (0, -1, 4.0), 22, 9)
    render("stucco_strip_mall", "mall_kit.obj", (0, -2, 4.0), 28, 10)
    render("red_rock_hero", "redrock_kit.obj", (0, -16, 22), 110, 36)


if __name__ == "__main__":
    main()
