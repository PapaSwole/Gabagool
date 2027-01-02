#!/usr/bin/env python3
"""Blender preview of the shared Vegas facade kits.

Run:
  blender -b -P Tools/CityPipeline/city/preview_facades.py

Uses CC0 Poly Haven and ambientCG maps already in Assets/_Project/Art/CC0.
Writes PNGs under Assets/_Project/City/Vegas/Coordinator/Previews/.
"""

from __future__ import annotations

import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CC0 = os.path.join(ROOT, "Assets/_Project/Art/CC0")
OUT = os.path.join(ROOT, "Assets/_Project/City/Vegas/Coordinator/Previews")

KITS = [
    {
        "id": "strip_resort_tower",
        "wall": "PolyHaven/brushed_concrete",
        "wall_prefix": "brushed_concrete",
        "glass": (0.72, 0.55, 0.22, 1.0),
        "metal": (0.45, 0.32, 0.16, 1.0),
        "floors": 8,
        "width": 18.0,
        "depth": 12.0,
        "gold": True,
        "roof": "flat",
        "awning": False,
        "balcony": True,
    },
    {
        "id": "downtown_midcentury",
        "wall": "PolyHaven/clay_plaster",
        "wall_prefix": "clay_plaster",
        "glass": (0.25, 0.32, 0.36, 1.0),
        "metal": (0.2, 0.2, 0.22, 1.0),
        "floors": 4,
        "width": 16.0,
        "depth": 10.0,
        "gold": False,
        "roof": "flat",
        "awning": False,
        "balcony": False,
    },
    {
        "id": "fremont_vintage",
        "wall": "PolyHaven/brick_wall_001",
        "wall_prefix": "brick_wall_001",
        "glass": (0.18, 0.16, 0.14, 1.0),
        "metal": (0.15, 0.12, 0.1, 1.0),
        "floors": 3,
        "width": 12.0,
        "depth": 9.0,
        "gold": False,
        "roof": "parapet",
        "awning": True,
        "balcony": False,
    },
    {
        "id": "stucco_strip_mall",
        "wall": "PolyHaven/white_stucco",
        "wall_prefix": "white_stucco",
        "glass": (0.3, 0.38, 0.42, 1.0),
        "metal": (0.25, 0.22, 0.18, 1.0),
        "floors": 1,
        "width": 20.0,
        "depth": 10.0,
        "gold": False,
        "roof": "parapet",
        "awning": True,
        "balcony": False,
    },
    {
        "id": "summerlin_mediterranean",
        "wall": "PolyHaven/clay_plaster",
        "wall_prefix": "clay_plaster",
        "glass": (0.22, 0.28, 0.3, 1.0),
        "metal": (0.28, 0.2, 0.14, 1.0),
        "floors": 2,
        "width": 14.0,
        "depth": 11.0,
        "gold": False,
        "roof": "tile",
        "awning": False,
        "balcony": True,
    },
    {
        "id": "industrial_tilt_up",
        "wall": "PolyHaven/brushed_concrete",
        "wall_prefix": "brushed_concrete",
        "glass": (0.2, 0.22, 0.24, 1.0),
        "metal": (0.35, 0.36, 0.38, 1.0),
        "floors": 1,
        "width": 22.0,
        "depth": 14.0,
        "gold": False,
        "roof": "flat",
        "awning": False,
        "balcony": False,
    },
]


def mathutils_look(origin, target):
    direction = Vector(target) - Vector(origin)
    return direction.to_track_quat("-Z", "Y").to_euler()


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_image(path):
    if not os.path.exists(path) or os.path.getsize(path) < 200:
        return None
    return bpy.data.images.load(path)


def pbr_material(name, folder, prefix, tint=None, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    albedo = load_image(os.path.join(CC0, folder, f"{prefix}_Albedo.jpg"))
    normal = load_image(os.path.join(CC0, folder, f"{prefix}_Normal.jpg"))
    rough = load_image(os.path.join(CC0, folder, f"{prefix}_Roughness.jpg"))
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = albedo
    if tint:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["Factor"].default_value = 0.35
        links.new(tex.outputs["Color"], mix.inputs["A"])
        mix.inputs["B"].default_value = tint
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if rough:
        rtex = nodes.new("ShaderNodeTexImage")
        rtex.image = rough
        rtex.image.colorspace_settings.name = "Non-Color"
        links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness
    if normal:
        ntex = nodes.new("ShaderNodeTexImage")
        ntex.image = normal
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nodes.new("ShaderNodeNormalMap")
        links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def solid(name, color, metallic=0.0, roughness=0.4, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    return mat


def cube(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=2.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def build_kit(kit, origin_x):
    wall = pbr_material(kit["id"] + "_wall", kit["wall"], kit["wall_prefix"])
    glass = solid(kit["id"] + "_glass", kit["glass"], metallic=0.85 if kit["gold"] else 0.15, roughness=0.08, transmission=0.35)
    metal = solid(kit["id"] + "_metal", kit["metal"], metallic=0.8, roughness=0.35)
    floor_h = 3.6 if kit["floors"] > 1 else 4.2
    height = kit["floors"] * floor_h
    w, d = kit["width"], kit["depth"]
    # Shell with real depth: front wall is separate so windows can recess.
    cube("shell", (origin_x, 0, height / 2), (w / 2, d / 2, height / 2), wall)
    cols = max(2, int(w / 3.2))
    for floor in range(kit["floors"]):
        z = floor * floor_h + floor_h * 0.55
        for col in range(cols):
            x = origin_x - w / 2 + (col + 0.5) * (w / cols)
            # Recessed window, frame, sill, mullion.
            cube("reveal", (x, -d / 2 + 0.08, z), (0.7, 0.08, 1.05), wall)
            cube("glass", (x, -d / 2 - 0.02, z), (0.55, 0.02, 0.9), glass)
            cube("frame_l", (x - 0.62, -d / 2 - 0.04, z), (0.04, 0.05, 1.0), metal)
            cube("frame_r", (x + 0.62, -d / 2 - 0.04, z), (0.04, 0.05, 1.0), metal)
            cube("sill", (x, -d / 2 - 0.08, z - 1.0), (0.72, 0.08, 0.05), metal)
            cube("mullion", (x, -d / 2 - 0.05, z), (0.025, 0.03, 0.9), metal)
            if kit["balcony"] and floor > 0:
                cube("balcony", (x, -d / 2 - 0.45, z - 1.15), (0.8, 0.4, 0.04), metal)
    # Cornice, parapet, rooftop plant.
    cube("cornice", (origin_x, -d / 2 - 0.12, height + 0.15), (w / 2 + 0.15, 0.16, 0.12), metal)
    cube("parapet", (origin_x, 0, height + 0.45), (w / 2, d / 2, 0.35), wall)
    cube("rtu", (origin_x + w * 0.2, 0.4, height + 1.1), (1.2, 0.8, 0.45), metal)
    cube("tank", (origin_x - w * 0.25, -0.3, height + 1.4), (0.7, 0.7, 0.8), metal)
    if kit["awning"]:
        cube("awning", (origin_x, -d / 2 - 0.7, 3.1), (w / 2 - 0.4, 0.7, 0.05), metal)
        cube("bracket", (origin_x - w / 3, -d / 2 - 0.3, 2.7), (0.04, 0.3, 0.04), metal)
    if kit["roof"] == "tile":
        tile = pbr_material(kit["id"] + "_tile", "PolyHaven/clay_roof_tiles_02", "clay_roof_tiles_02")
        cube("roof", (origin_x, 0, height + 1.1), (w / 2 + 0.3, d / 2 + 0.3, 0.18), tile)
    # Ground-floor door, 2.4 x 2.8, recessed.
    cube("door", (origin_x, -d / 2 - 0.03, 1.4), (1.2, 0.04, 1.4), glass)
    cube("canopy", (origin_x, -d / 2 - 0.8, 3.0), (2.2, 0.8, 0.06), metal)


def setup_world():
    world = bpy.data.worlds.new("VegasSky")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    hdr = os.path.join(CC0, "PolyHaven/qwantani_sunset_puresky/qwantani_sunset_puresky_2k.hdr")
    if os.path.exists(hdr) and os.path.getsize(hdr) > 200:
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdr)
        world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.8
    else:
        bg.inputs["Color"].default_value = (0.55, 0.62, 0.75, 1)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.0
    sun.angle = math.radians(2.5)
    sun_obj = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(35))


def render_kit(kit, index):
    clear_scene()
    setup_world()
    build_kit(kit, 0.0)
    ground = solid("ground", (0.45, 0.42, 0.38, 1), roughness=0.85)
    cube("ground", (0, 0, -0.05), (40, 40, 0.05), ground)
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    height = kit["floors"] * 3.6
    pull = 18.0 if kit["floors"] >= 6 else 8.0
    cam.location = (kit["width"] * 1.35, -kit["depth"] * 2.6 - pull, height * 0.5 + 4.0)
    direction = (-cam.location[0] * 0.15, -cam.location[1], height * 0.45 - cam.location[2])
    # Point the camera at the facade center.
    look = mathutils_look(cam.location, (0.0, 0.0, height * 0.45))
    cam.rotation_euler = look
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.filepath = os.path.join(OUT, kit["id"] + ".png")
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, kit in enumerate(KITS):
        render_kit(kit, i)


if __name__ == "__main__":
    main()
