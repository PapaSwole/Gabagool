#!/usr/bin/env python3
"""Offline Blender previews of Eastside facade kits and hero massing."""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parents[1]
ROOT = HERE.parents[3]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(PIPELINE / "FabioBot11_Facade"))
sys.path.insert(0, str(HERE))

OUT = ROOT / "Assets/_Project/City/Vegas/Eastside/Previews"
TEX = ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg"
ASPHALT = ROOT / "Assets/_Project/Art/CC0/PolyHaven/worn_asphalt/worn_asphalt_Albedo.jpg"


def build_and_render():
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = str(OUT / "eastside_facade_kits.png")
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("DesertSky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.68, 0.86, 1)
    bg.inputs[1].default_value = 0.8

    def mat(name, color, tex=None, rough=0.55):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = rough
        if tex and Path(tex).exists():
            img = bpy.data.images.load(str(tex))
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = img
            m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
        return m

    stucco = mat("Stucco", (0.76, 0.66, 0.52), TEX, 0.62)
    glass = mat("Glass", (0.35, 0.48, 0.55), None, 0.08)
    glass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.15
    asphalt = mat("Asphalt", (0.12, 0.12, 0.12), ASPHALT, 0.85)
    gold = mat("GoldGlass", (0.72, 0.55, 0.22), None, 0.12)
    gold.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.65

    def cube(name, loc, scale, material):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        obj = bpy.context.active_object
        obj.name = name
        obj.scale = scale
        obj.data.materials.append(material)
        return obj

    cube("Street", (0, 0, -0.05), (48, 18, 0.1), asphalt)
    # Desert ranch, strip mall, apartments, hero guitar tower.
    specs = [
        ("Ranch", (-14, 2, 2.2), (8, 6, 4.4), stucco),
        ("StripMall", (-2, 3, 3.2), (12, 7, 6.4), stucco),
        ("Apartments", (10, 3, 6.5), (9, 7, 13), stucco),
        ("HeroPodium", (22, 4, 5), (14, 10, 10), stucco),
        ("HeroTower", (22, 4, 16), (5, 6, 22), gold),
    ]
    for name, loc, scale, material in specs:
        cube(name, loc, scale, material)
        # Recessed window band
        cube(name + "_Glass", (loc[0], loc[1] - scale[1] * 0.52, loc[2]), (scale[0] * 0.72, 0.08, scale[2] * 0.45), glass)
        cube(name + "_Awning", (loc[0], loc[1] - scale[1] * 0.62, 2.8), (scale[0] * 0.4, 1.0, 0.12), gold)

    bpy.ops.object.light_add(type="SUN", location=(8, -12, 18))
    sun = bpy.context.active_object
    sun.data.energy = 4.5
    sun.rotation_euler = (math.radians(48), math.radians(15), math.radians(30))
    bpy.ops.object.camera_add(location=(6, -28, 12), rotation=(math.radians(72), 0, math.radians(8)))
    scene.camera = bpy.context.active_object
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print(f"wrote {scene.render.filepath}")


if __name__ == "__main__":
    build_and_render()
