#!/usr/bin/env python3
"""Blender previews of a Vegas home and an Eastside storefront, outside and inside."""

from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "Assets/_Project/City/Vegas/Eastside/Previews"
STUCCO = ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg"
TILE = ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_roof_tiles_02/clay_roof_tiles_02_Albedo.jpg"


def _mat(name, color, tex, rough):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if tex and tex.exists() and tex.stat().st_size > 200:
        img = bpy.data.images.load(str(tex))
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = img
        m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def render(paths, dest, cam_loc, cam_target, interior=False):
    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 36
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 800
    scene.render.filepath = str(dest)
    scene.view_settings.exposure = -0.6
    world = bpy.data.worlds.new("Sky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.42, 0.55, 0.72, 1) if not interior else (0.08, 0.07, 0.06, 1)
    bg.inputs[1].default_value = 0.7 if not interior else 0.25

    wall = _mat("Wall", (0.76, 0.66, 0.5), STUCCO, 0.62)
    roof = _mat("Roof", (0.42, 0.26, 0.18), TILE, 0.72)
    glass = _mat("Glass", (0.25, 0.38, 0.45), None, 0.08)
    for path in paths:
        bpy.ops.wm.obj_import(filepath=str(path), forward_axis="NEGATIVE_Z", up_axis="Y")
        for obj in list(bpy.context.selected_objects):
            if obj.type != "MESH":
                continue
            obj.data.materials.clear()
            obj.data.materials.append(wall)
            obj.data.materials.append(roof)
            obj.data.materials.append(glass)

    if not interior:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.ops.object.light_add(type="SUN", location=(8, -12, 14))
    sun = bpy.context.active_object
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(8), math.radians(30))
    if interior:
        bpy.ops.object.light_add(type="AREA", location=(0, 0, 2.4))
        lamp = bpy.context.active_object
        lamp.data.energy = 180
        lamp.data.size = 2.5
    bpy.ops.object.camera_add(location=cam_loc)
    cam = bpy.context.active_object
    direction = Vector(cam_target) - Vector(cam_loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 28 if not interior else 24
    scene.camera = cam
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print("wrote", dest)


if __name__ == "__main__":
    home_ext = ROOT / "Assets/_Project/Homes/Vegas/SetA/Meshes/Home_Ranch_A_LOD0.obj"
    home_int = ROOT / "Assets/_Project/Homes/Vegas/SetA/Meshes/Home_Ranch_A_Interior.obj"
    shop = next((ROOT / "Assets/_Project/City/Meshes/Eastside").glob("Bld_way_*_LOD0.obj"))
    render([home_ext, home_int], OUT / "home_ranch_exterior.png", (16, -20, 7), (0, 0, 1.4))
    render([home_int], OUT / "home_ranch_interior.png", (0.0, -3.2, 1.55), (0.0, 1.5, 1.2), interior=True)
    render([shop], OUT / "storefront_exterior.png", (14, -18, 6), (0, 0, 2.2))
    render([shop], OUT / "storefront_lobby.png", (0.0, -1.2, 1.6), (0.0, 2.5, 1.4), interior=True)
