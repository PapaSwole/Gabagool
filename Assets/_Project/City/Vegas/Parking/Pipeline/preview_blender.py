#!/usr/bin/env python3
"""Offline Blender previews of parking kits using the same CC0 textures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
PREVIEW = ROOT / "Assets/_Project/City/Vegas/Parking/Previews"
MESH = ROOT / "Assets/_Project/City/Vegas/Parking/Meshes"

TEXTURES = {
    "asphalt": ROOT / "Assets/_Project/Art/CC0/PolyHaven/worn_asphalt/worn_asphalt_Albedo.jpg",
    "concrete": ROOT / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg",
    "stucco": ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg",
    "metal": ROOT / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg",
    "travertine": ROOT / "Assets/_Project/Art/CC0/PolyHaven/concrete_pavement/concrete_pavement_Albedo.jpg",
}


def run():
    import bpy

    PREVIEW.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("VegasSky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.62, 0.78, 1)
    bg.inputs[1].default_value = 1.1

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.5
    sun.angle = 0.02
    sun_ob = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(sun_ob)
    sun_ob.rotation_euler = (math.radians(48), math.radians(15), math.radians(35))

    def mat(name, tex_path, tint=(1, 1, 1, 1)):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = tint
        if tex_path.exists():
            img = bpy.data.images.load(str(tex_path))
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.55
        return m

    mats = {
        "asphalt": mat("asphalt", TEXTURES["asphalt"]),
        "concrete": mat("concrete", TEXTURES["concrete"]),
        "stucco": mat("stucco", TEXTURES["stucco"]),
        "metal": mat("metal", TEXTURES["metal"], (0.7, 0.7, 0.72, 1)),
        "travertine": mat("travertine", TEXTURES["travertine"]),
        "bronze": mat("bronze", TEXTURES["metal"], (0.72, 0.52, 0.28, 1)),
        "paint": mat("paint", TEXTURES["stucco"], (0.92, 0.9, 0.82, 1)),
        "taxi": mat("taxi", TEXTURES["stucco"], (0.95, 0.78, 0.12, 1)),
        "rideshare": mat("rideshare", TEXTURES["stucco"], (0.15, 0.55, 0.85, 1)),
        "sign": mat("sign", TEXTURES["metal"], (0.12, 0.18, 0.28, 1)),
        "lamp": mat("lamp", TEXTURES["stucco"], (1, 0.92, 0.7, 1)),
        "shadow": mat("shadow", TEXTURES["concrete"], (0.18, 0.18, 0.2, 1)),
        "roof": mat("roof", TEXTURES["concrete"]),
    }

    def import_obj(path: Path, loc=(0, 0, 0)):
        if not path.exists():
            return
        bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Z", up_axis="Y")
        obj = bpy.context.selected_objects[0]
        obj.location = loc
        for slot in obj.material_slots:
            key = (slot.material.name if slot.material else "concrete").split(".")[0]
            slot.material = mats.get(key, mats["concrete"])
        return obj

    # Ground
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.data.materials.append(mats["asphalt"])

    garage = next(MESH.glob("park_*_LOD0.obj"), None)
    if garage:
        import_obj(garage, (0, 0, 0))
    import_obj(MESH / "Kit_Porte_LOD0.obj", (28, 0, 0))
    import_obj(MESH / "Kit_Taxi_LOD0.obj", (28, -12, 0))
    import_obj(MESH / "Kit_Rideshare_LOD0.obj", (28, 12, 0))

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (42, -48, 22)
    cam.rotation_euler = (math.radians(68), 0, math.radians(40))

    scene.render.filepath = str(PREVIEW / "parking_kits_day.png")
    bpy.ops.render.render(write_still=True)

    # Night pass
    bg.inputs[0].default_value = (0.02, 0.03, 0.06, 1)
    bg.inputs[1].default_value = 0.15
    sun.energy = 0.15
    lamp = bpy.data.lights.new("Canopy", "AREA")
    lamp.energy = 800
    lamp.size = 8
    lamp_ob = bpy.data.objects.new("Canopy", lamp)
    scene.collection.objects.link(lamp_ob)
    lamp_ob.location = (28, 0, 5.2)
    scene.render.filepath = str(PREVIEW / "parking_kits_night.png")
    bpy.ops.render.render(write_still=True)
    print("wrote previews", PREVIEW)


if __name__ == "__main__":
    run()
