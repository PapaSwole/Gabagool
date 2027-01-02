#!/usr/bin/env python3
"""Headless Blender previews for Vegas nightlife kits. Run with blender -b -P."""
import math
import os

import bpy
import mathutils

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Docs/Renders")
CARDS = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Nightlife/Textures")
TEX = {
    "plaster": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Albedo.jpg"),
    "brick": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/brick_wall_001/brick_wall_001_Albedo.jpg"),
    "tile": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/terracotta_floor_tiles/terracotta_floor_tiles_Albedo.jpg"),
    "concrete": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg"),
    "metal": os.path.join(ROOT, "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg"),
    "clay": os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/clay_plaster/clay_plaster_Albedo.jpg"),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 28
    scene.view_settings.exposure = -0.35
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 80
    scene.view_settings.view_transform = "Filmic"
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.015, 0.012, 0.02, 1)
    bg.inputs[1].default_value = 0.25


def mat(name, path, color, emit=0.0, rough=0.4, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 0.99 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.02
    if path and os.path.isfile(path) and os.path.getsize(path) > 200:
        img = bpy.data.images.load(path)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        mapping = nt.nodes.new("ShaderNodeMapping")
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping.inputs["Scale"].default_value = (2.5, 2.5, 2.5)
        nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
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


def light(loc, color, energy, size=1.2):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.active_object
    lamp.data.energy = energy
    lamp.data.color = color
    lamp.data.size = size
    lamp.rotation_euler = (math.radians(90), 0, 0)


def camera(loc, look):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    direction = mathutils.Vector(look) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam


def storefront(glass, frame):
    # Street slab and a glazed opening so the camera can look through the glass.
    box("Sidewalk", (0, -2.4, -0.04), (8, 3.2, 0.08), frame)
    box("GlassPane", (0, -7.12, 1.4), (2.28, 0.03, 2.65), glass)
    box("Mullion", (0, -7.16, 2.82), (2.5, 0.08, 0.1), frame)
    box("JambL", (-1.22, -7.14, 1.4), (0.08, 0.1, 2.8), frame)
    box("JambR", (1.22, -7.14, 1.4), (0.08, 0.1, 2.8), frame)
    box("Sill", (0, -7.14, 0.08), (2.5, 0.12, 0.12), frame)


def build_club(street=False):
    plaster = mat("plaster", TEX["plaster"], (0.7, 0.65, 0.62), rough=0.45)
    tile = mat("tile", TEX["tile"], (0.4, 0.3, 0.25), rough=0.35)
    metal = mat("metal", TEX["metal"], (0.6, 0.6, 0.62), rough=0.3)
    neon = mat("neon", None, (0.85, 0.18, 0.55), emit=3.5)
    gold = mat("gold", None, (1.0, 0.72, 0.28), emit=2.2)
    wood = mat("wood", TEX["concrete"], (0.35, 0.22, 0.14), rough=0.4)
    glass = mat("glass", None, (0.45, 0.62, 0.72), rough=0.04, alpha=0.32)
    velvet = mat("velvet", None, (0.28, 0.05, 0.1), rough=0.7)
    box("Floor", (0, 0, 0), (10, 14, 0.08), tile)
    box("Ceil", (0, 0, 3.6), (10, 14, 0.08), plaster)
    box("WallL", (-5, 0, 1.8), (0.12, 14, 3.6), plaster)
    box("WallR", (5, 0, 1.8), (0.12, 14, 3.6), plaster)
    box("WallB", (0, 7, 1.8), (10, 0.12, 3.6), plaster)
    box("FrontL", (-3.1, -7, 1.8), (3.8, 0.12, 3.6), plaster)
    box("FrontR", (3.1, -7, 1.8), (3.8, 0.12, 3.6), plaster)
    box("Header", (0, -7, 3.2), (2.4, 0.12, 0.8), plaster)
    box("BaseL", (-4.85, 0, 0.1), (0.08, 13.6, 0.18), wood)
    box("CrownL", (-4.85, 0, 3.45), (0.1, 13.6, 0.14), wood)
    box("Bar", (3.6, 1.2, 0.55), (0.9, 5.2, 1.1), wood)
    box("BarTop", (3.55, 1.2, 1.14), (1.1, 5.4, 0.08), metal)
    dance = mat("dance", None, (0.35, 0.08, 0.28), emit=0.7)
    box("Dance", (0, 1.5, 0.06), (4.2, 4.0, 0.04), dance)
    box("DanceEdge", (0, 1.5, 0.09), (4.4, 4.2, 0.02), neon)
    box("DJ", (-2.4, 5.4, 0.55), (2.2, 0.7, 1.1), wood)
    box("Neon", (0, 6.85, 2.6), (3.2, 0.06, 0.28), gold)
    box("Marquee", (0, -6.85, 3.05), (2.1, 0.08, 0.28), neon)
    box("Host", (-1.9, -4.7, 0.55), (0.7, 0.55, 1.1), wood)
    box("BottleGlow", (1.9, -4.8, 1.6), (0.7, 0.16, 1.3), gold)
    box("Booth", (-3.6, -2.2, 0.4), (1.6, 0.7, 0.55), velvet)
    for i, z in enumerate((-3, 0, 3)):
        box(f"Coffer{i}", (0, z, 3.42), (9.2, 0.16, 0.12), wood)
    for i in range(5):
        cyl(f"Glass{i}", (3.2, -0.4 + i * 0.35, 1.22), (0.07, 0.07, 0.12), glass)
    cyl("Pendant", (-1.6, -4.4, 2.9), (0.2, 0.2, 0.16), neon)
    light((0, -1.5, 3.15), (1.0, 0.72, 0.52), 90, 2.0)
    light((0, 1.5, 2.9), (0.95, 0.35, 0.7), 40, 1.4)
    light((3.2, 1.2, 2.3), (1.0, 0.78, 0.5), 55, 1.1)
    light((0, -5.2, 2.6), (1.0, 0.8, 0.55), 70, 1.6)
    if street:
        storefront(glass, metal)
        light((0, -8.5, 2.4), (0.7, 0.8, 1.0), 25, 2.0)
        camera((0.0, -11.2, 1.75), (0.15, -2.4, 1.35))
    else:
        camera((-2.8, -4.6, 1.9), (0.8, 2.4, 1.15))


def build_bar(street=False):
    brick = mat("brick", TEX["brick"], (0.5, 0.3, 0.25), rough=0.55)
    tile = mat("tile", TEX["tile"], (0.4, 0.3, 0.25), rough=0.4)
    wood = mat("wood", TEX["concrete"], (0.32, 0.2, 0.12), rough=0.42)
    metal = mat("metal", TEX["metal"], (0.55, 0.55, 0.58), rough=0.28)
    led = mat("led", None, (0.25, 0.4, 0.85), emit=2.4)
    red = mat("red", None, (1.0, 0.22, 0.16), emit=3.0)
    glass = mat("glass", None, (0.5, 0.66, 0.76), rough=0.04, alpha=0.32)
    booth = mat("booth", None, (0.35, 0.08, 0.08), rough=0.65)
    box("Floor", (0, 0, 0), (10, 14, 0.08), tile)
    box("Ceil", (0, 0, 3.45), (9.4, 13.4, 0.06), led)
    box("WallL", (-5, 0, 1.8), (0.12, 14, 3.6), brick)
    box("WallR", (5, 0, 1.8), (0.12, 14, 3.6), brick)
    box("WallB", (0, 7, 1.8), (10, 0.12, 3.6), brick)
    box("FrontL", (-3.1, -7, 1.8), (3.8, 0.12, 3.6), brick)
    box("FrontR", (3.1, -7, 1.8), (3.8, 0.12, 3.6), brick)
    box("Header", (0, -7, 3.2), (2.4, 0.12, 0.8), brick)
    box("Bar", (-3.6, 0.4, 0.55), (0.9, 7.2, 1.1), wood)
    box("BarTop", (-3.5, 0.4, 1.14), (1.15, 7.4, 0.08), wood)
    box("Pool", (0.4, 3.4, 0.4), (2.3, 1.25, 0.8), wood)
    box("Booth", (3.6, -1.5, 0.4), (1.5, 1.6, 0.8), booth)
    box("Neon", (0, 6.85, 2.55), (3.0, 0.06, 0.22), red)
    box("Marquee", (0, -6.85, 3.05), (2.1, 0.08, 0.28), red)
    box("Host", (1.9, -4.7, 0.55), (0.7, 0.55, 1.1), wood)
    box("Taps", (-2.0, -4.6, 1.5), (0.5, 0.16, 0.7), metal)
    box("Juke", (4.3, -4.9, 0.85), (0.7, 0.45, 1.7), wood)
    box("BaseR", (4.85, 0, 0.1), (0.08, 13.6, 0.18), wood)
    for i in range(6):
        cyl(f"Bottle{i}", (-4.4, -1.2 + i * 0.28, 1.85), (0.07, 0.07, 0.16), glass)
    light((0, -1.2, 3.05), (1.0, 0.7, 0.48), 80, 2.0)
    light((-3.2, 0.4, 2.2), (1.0, 0.4, 0.28), 45, 1.2)
    light((0, -5.0, 2.5), (1.0, 0.55, 0.35), 60, 1.5)
    if street:
        storefront(glass, metal)
        light((0, -8.6, 2.3), (0.55, 0.7, 1.0), 22, 2.0)
        camera((0.0, -11.2, 1.75), (0.1, -2.2, 1.3))
    else:
        camera((2.6, -4.4, 1.85), (-0.8, 2.0, 1.1))


def render(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("wrote", path, os.path.getsize(path))


def shrink_card(src, dst):
    # Re-save a smaller card for the distant LOD texture.
    img = bpy.data.images.load(src)
    img.scale(640, 360)
    img.filepath_raw = dst
    img.file_format = "JPEG"
    img.save()
    print("card", dst, os.path.getsize(dst))


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(CARDS, exist_ok=True)
    reset()
    build_club(False)
    render(os.path.join(OUT, "nightlife_nightclub_strip.jpg"))
    reset()
    build_bar(False)
    render(os.path.join(OUT, "nightlife_bar_fremont.jpg"))
    reset()
    build_club(True)
    street_club = os.path.join(OUT, "nightlife_nightclub_street.jpg")
    render(street_club)
    reset()
    build_bar(True)
    street_bar = os.path.join(OUT, "nightlife_bar_street.jpg")
    render(street_bar)
    shrink_card(street_club, os.path.join(CARDS, "windowcard_nightclub.jpg"))
    shrink_card(street_bar, os.path.join(CARDS, "windowcard_bar.jpg"))


if __name__ == "__main__":
    main()
