#!/usr/bin/env python3
"""Blender previews for bank and syndicate kits, including a street-through-glass shot."""
import math
import os

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Docs/Renders")
TEX = {
    "plaster": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg"),
    "cream": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Albedo.jpg"),
    "tile": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/terracotta_floor_tiles/terracotta_floor_tiles_Albedo.jpg"),
    "clay": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/clay_plaster/clay_plaster_Albedo.jpg"),
    "concrete": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg"),
    "metal": os.path.join(ROOT, "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg"),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 85
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = -0.6
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.04, 0.045, 0.05, 1)
    bg.inputs[1].default_value = 0.35


def mat(name, path, color, emit=0.0, rough=0.4, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    if path and os.path.isfile(path) and os.path.getsize(path) > 200:
        img = bpy.data.images.load(path)
        tex = m.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def box(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.data.materials.append(material)
    return ob


def cyl(name, loc, scale, material):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.data.materials.append(material)
    return ob


def light(loc, color, energy, size=1.4):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.active_object
    lamp.data.energy = energy
    lamp.data.color = color
    lamp.data.size = size
    lamp.rotation_euler = (math.radians(90), 0, 0)


def camera(loc, look_at):
    bpy.ops.object.empty_add(location=look_at)
    target = bpy.context.active_object
    target.name = "LookTarget"
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    cam.data.lens = 28
    track = cam.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    bpy.context.view_layer.update()
    bpy.context.scene.camera = cam


def shell(w, d, h, wall, floor, ceil):
    box("Floor", (0, 0, -0.05), (w, d, 0.1), floor)
    box("Ceiling", (0, 0, h), (w, d, 0.08), ceil)
    box("WallL", (-w / 2, 0, h / 2), (0.12, d, h), wall)
    box("WallR", (w / 2, 0, h / 2), (0.12, d, h), wall)
    box("WallB", (0, d / 2, h / 2), (w, 0.12, h), wall)
    # Front wall with a 2.4 m opening.
    side = (w - 2.4) / 2
    box("FrontL", (-1.2 - side / 2, -d / 2, h / 2), (side, 0.12, h), wall)
    box("FrontR", (1.2 + side / 2, -d / 2, h / 2), (side, 0.12, h), wall)
    box("Header", (0, -d / 2, 2.8 + (h - 2.8) / 2), (2.4, 0.12, h - 2.8), wall)
    glass = mat("Glass", None, (0.55, 0.7, 0.8), rough=0.05)
    glass.blend_method = "BLEND"
    bsdf = glass.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Alpha"].default_value = 0.18
    bsdf.inputs["Transmission Weight"].default_value = 0.85
    box("StorefrontGlassL", (-2.6, -d / 2 - 0.02, 1.5), (2.4, 0.04, 2.4), glass)
    box("StorefrontGlassR", (2.6, -d / 2 - 0.02, 1.5), (2.4, 0.04, 2.4), glass)


def build_bank():
    reset()
    wall = mat("Wall", TEX["plaster"], (0.95, 0.94, 0.9), rough=0.45)
    floor = mat("Floor", TEX["tile"], (0.9, 0.88, 0.84), rough=0.28)
    ceil = mat("Ceil", TEX["cream"], (0.7, 0.68, 0.64), rough=0.6)
    gold = mat("Gold", TEX["metal"], (0.85, 0.68, 0.28), emit=1.6, rough=0.3, metal=0.8)
    wood = mat("Wood", TEX["concrete"], (0.35, 0.22, 0.12), rough=0.45)
    metal = mat("Metal", TEX["metal"], (0.7, 0.72, 0.74), rough=0.3, metal=0.85)
    screen = mat("Screen", None, (0.2, 0.9, 0.55), emit=4.0, rough=0.2)
    velvet = mat("Velvet", None, (0.35, 0.08, 0.12), rough=0.7)
    # Blender Y is depth; kit +Z maps to +Y, door at -Y.
    w, d, h = 10.0, 14.0, 3.6
    shell(w, d, h, wall, floor, ceil)
    box("Teller", ( -0.4, 1.2, 0.55), (6.2, 0.7, 1.1), wood)
    box("TellerTop", (-0.4, 1.2, 1.14), (6.4, 0.8, 0.08), gold)
    for i, x in enumerate((-2.2, -0.4, 1.4)):
        box(f"Glass{i}", (x, 0.85, 1.7), (0.8, 0.04, 1.0), mat("G", None, (0.6, 0.75, 0.8), rough=0.05))
    box("ATM_L", (-2.3, -5.5, 0.75), (0.7, 0.45, 1.5), metal)
    box("ATM_R", (2.3, -5.5, 0.75), (0.7, 0.45, 1.5), metal)
    box("ScreenL", (-2.3, -5.75, 1.15), (0.4, 0.04, 0.3), screen)
    box("ScreenR", (2.3, -5.75, 1.15), (0.4, 0.04, 0.3), screen)
    box("Sign", (0, -6.7, 2.95), (2.4, 0.08, 0.36), gold)
    box("RateBoard", (-4.3, -4.4, 1.7), (0.08, 0.9, 1.1), gold)
    box("Brochure", (4.3, -4.3, 0.7), (0.32, 0.7, 1.4), wood)
    cyl("PlantL", (-3.6, -4.0, 0.45), (0.42, 0.42, 0.9), velvet)
    cyl("PlantR", (3.6, -4.0, 0.45), (0.42, 0.42, 0.9), velvet)
    box("ChairL", (-3.5, -2.4, 0.35), (0.55, 0.55, 0.7), velvet)
    box("ChairR", (3.5, -2.4, 0.35), (0.55, 0.55, 0.7), velvet)
    box("Vault", (3.4, 5.6, 1.3), (1.6, 0.2, 2.6), metal)
    box("Desk", (-3.4, 5.2, 0.4), (1.5, 0.75, 0.8), wood)
    light((0, -2, 3.2), (1.0, 0.94, 0.82), 90)
    light((0, 3, 3.2), (0.75, 0.85, 1.0), 70)
    light((0, -6.2, 2.6), (1.0, 0.82, 0.5), 40, 0.8)


def build_syndicate():
    reset()
    wall = mat("Wall", TEX["clay"], (0.72, 0.64, 0.56), rough=0.5)
    floor = mat("Floor", TEX["tile"], (0.55, 0.52, 0.48), rough=0.4)
    ceil = mat("Ceil", TEX["concrete"], (0.4, 0.38, 0.36), rough=0.65)
    neon = mat("Neon", None, (1.0, 0.35, 0.55), emit=5.0, rough=0.25)
    warm = mat("Warm", None, (1.0, 0.78, 0.45), emit=2.2, rough=0.3)
    metal = mat("Metal", TEX["metal"], (0.6, 0.62, 0.64), rough=0.35, metal=0.8)
    wood = mat("Wood", TEX["concrete"], (0.32, 0.2, 0.12), rough=0.5)
    felt = mat("Felt", None, (0.08, 0.32, 0.16), rough=0.75)
    w, d, h = 10.0, 14.0, 3.6
    shell(w, d, h, wall, floor, ceil)
    for i, x in enumerate((-2.15, 2.15)):
        for k, y in enumerate((-4.8, -3.7)):
            cyl(f"Wash{i}{k}", (x, y, 0.55), (0.72, 0.72, 1.1), metal)
    box("Fold", (-1.6, -3.6, 0.45), (1.1, 0.6, 0.9), wood)
    box("Menu", (-4.4, -4.6, 1.85), (0.08, 1.1, 0.9), neon)
    box("Open", (0, -6.7, 2.55), (1.6, 0.08, 0.32), neon)
    box("Soap", (4.3, -4.2, 0.8), (0.4, 0.7, 1.6), metal)
    box("Partition", (0, 1.4, 1.8), (7.4, 0.16, 3.6), wall)
    cyl("Card", (-3.2, 2.2, 0.4), (1.1, 1.1, 0.08), felt)
    box("Safe", (3.4, 5.4, 0.7), (0.8, 0.6, 1.4), metal)
    box("Sofa", (-3.2, 4.4, 0.32), (1.5, 0.65, 0.64), mat("Seat", None, (0.35, 0.08, 0.16), rough=0.7))
    box("Cigar", (4.4, 3.2, 0.7), (0.36, 0.6, 1.4), wood)
    light((0, -3.5, 3.2), (0.85, 0.92, 1.0), 140)
    light((0, 3.0, 3.1), (1.0, 0.72, 0.42), 110)
    light((0, -6.3, 2.5), (1.0, 0.45, 0.6), 70, 0.7)


def render(path):
    os.makedirs(OUT, exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("wrote", path)


def main():
    build_bank()
    camera((0.0, -5.2, 1.7), (0.0, 1.6, 1.2))
    render(os.path.join(OUT, "bank_interior_m.jpg"))
    camera((0.0, -9.6, 1.7), (0.0, -3.4, 1.25))
    render(os.path.join(OUT, "bank_street_glass.jpg"))

    build_syndicate()
    camera((-0.4, -6.1, 1.65), (1.6, -4.2, 0.9))
    render(os.path.join(OUT, "syndicate_interior_m.jpg"))
    camera((0.0, -9.6, 1.7), (0.0, -3.6, 1.25))
    render(os.path.join(OUT, "syndicate_street_glass.jpg"))


if __name__ == "__main__":
    main()
