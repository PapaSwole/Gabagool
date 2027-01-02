#!/usr/bin/env python3
"""Offline Blender previews for office, warehouse, and supply-hub kits. Blender is Z-up."""
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
TEX = os.path.join(ROOT, "Assets", "_Project", "Interiors", "LA", "Textures")
OUT = os.path.join(ROOT, "Assets", "_Project", "Interiors", "LA", "Docs", "Renders")


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, folder, scale=2.0, tint=(1, 1, 1, 1), metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(uv.outputs["UV"], mapping.inputs["Vector"])

    def img(suffix, noncolor=False):
        path = os.path.join(TEX, folder, f"{folder}_{suffix}")
        image = bpy.data.images.load(path)
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = image
        if noncolor:
            image.colorspace_settings.name = "Non-Color"
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    alb = img("Albedo.jpg")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.25 if tint[:3] != (1, 1, 1) else 0.0
    mix.inputs["A"].default_value = tint
    nt.links.new(alb.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nrm = img("Normal.jpg", True)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    rough = img("Roughness.jpg", True)
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metallic
    return m


def box(name, loc, size, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    ob.data.materials.append(material)
    return ob


def setup_world():
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.18, 0.15, 0.12, 1)
    bg.inputs["Strength"].default_value = 0.25


def light(loc, energy, color, size=1.6):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.active_object
    lamp.data.energy = energy
    lamp.data.color = color
    lamp.data.size = size
    lamp.rotation_euler = (0, 0, 0)


def camera(loc, look):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    direction = Vector(look) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 28
    bpy.context.scene.camera = cam


def render(path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = -1.1
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "JPEG"
    scene.render.filepath = path
    quality = 78
    scene.render.image_settings.quality = quality
    bpy.ops.render.render(write_still=True)
    while os.path.getsize(path) > 390_000 and quality > 40:
        quality -= 8
        scene.render.image_settings.quality = quality
        bpy.ops.render.render(write_still=True)


def room(width, depth, height, floor, wall):
    box("Floor", (0, depth * 0.5, -0.04), (width, depth, 0.08), floor)
    box("WallL", (-width * 0.5, depth * 0.5, height * 0.5), (0.12, depth, height), wall)
    box("WallR", (width * 0.5, depth * 0.5, height * 0.5), (0.12, depth, height), wall)
    box("WallB", (0, depth, height * 0.5), (width, 0.12, height), wall)
    box("Ceil", (0, depth * 0.5, height), (width, depth, 0.08), wall)


def office():
    clear()
    setup_world()
    plaster = mat("plaster", "painted_plaster_wall", 2.0, (0.78, 0.62, 0.55, 1))
    carpet = mat("carpet", "dirty_carpet", 4.0, (0.55, 0.16, 0.14, 1))
    wood = mat("wood", "wood_table", 1.6)
    marble = mat("marble", "marble_01", 1.2)
    velvet = mat("velvet", "velour_velvet", 2.0, (0.38, 0.07, 0.09, 1))
    room(6, 8, 3.6, carpet, plaster)
    box("Crown", (0, 4.0, 3.42), (5.6, 7.6, 0.12), wood)
    box("Desk", (-1.4, 3.3, 0.52), (2.2, 0.8, 1.04), wood)
    box("Counter", (-1.4, 3.3, 1.1), (2.35, 0.9, 0.1), marble)
    box("Sofa", (1.7, 2.5, 0.38), (1.5, 0.75, 0.72), velvet)
    box("Count", (1.5, 5.6, 0.78), (1.5, 1.7, 0.08), velvet)
    box("Safe", (2.1, 6.8, 0.7), (0.8, 0.7, 1.4), wood)
    light((0, 3.0, 3.25), 180, (1.0, 0.84, 0.64), 1.8)
    light((-1.4, 5.4, 3.2), 120, (1.0, 0.8, 0.6), 1.3)
    camera((0.15, 0.85, 1.55), (-0.2, 4.4, 1.15))
    render(os.path.join(OUT, "office_count_room.jpg"))


def warehouse():
    clear()
    setup_world()
    concrete = mat("concrete", "brushed_concrete", 3.0)
    metal = mat("metal", "Metal009", 1.5, metallic=0.85)
    plaster = mat("wall", "painted_plaster_wall", 2.2, (0.5, 0.5, 0.48, 1))
    room(10, 14, 4.8, concrete, plaster)
    for y in (4.5, 7.5, 10.5):
        box(f"RackL{y}", (-3.6, y, 1.9), (1.1, 1.0, 3.8), metal)
        box(f"RackR{y}", (3.6, y, 1.9), (1.1, 1.0, 3.8), metal)
        box(f"SlotL{y}", (-3.6, y, 1.0), (0.7, 0.8, 1.8), metal)
    box("LaneL", (-1.5, 7.0, 0.02), (0.08, 10, 0.02), metal)
    box("LaneR", (1.5, 7.0, 0.02), (0.08, 10, 0.02), metal)
    light((0, 5.0, 4.4), 220, (0.86, 0.9, 1.0), 2.4)
    light((0, 10.0, 4.4), 180, (0.9, 0.92, 1.0), 2.2)
    camera((0.0, 1.1, 1.7), (0.0, 8.0, 1.5))
    render(os.path.join(OUT, "warehouse_slots.jpg"))


def supply():
    clear()
    setup_world()
    concrete = mat("concrete", "brushed_concrete", 3.0)
    linen = mat("linen", "rough_linen", 2.2)
    card = mat("card", "Cardboard001", 1.4)
    metal = mat("metal", "Metal009", 1.4, metallic=0.7)
    plaster = mat("wall", "painted_plaster_wall", 2.0, (0.68, 0.64, 0.56, 1))
    room(10, 14, 4.8, concrete, plaster)
    box("Table", (3.1, 6.0, 0.9), (2.0, 0.9, 0.9), metal)
    box("Crate", (-3.3, 4.2, 0.4), (0.9, 0.9, 0.8), card)
    box("Linen", (-3.3, 6.0, 0.65), (0.9, 1.1, 1.2), linen)
    box("Conveyor", (2.0, 9.0, 0.75), (0.7, 4.0, 0.7), metal)
    box("Van", (3.3, 11.0, 1.0), (1.9, 3.2, 1.9), metal)
    light((0, 5.0, 4.4), 200, (1.0, 0.9, 0.74), 2.2)
    light((0, 10.0, 4.4), 160, (1.0, 0.88, 0.7), 2.0)
    camera((0.0, 1.15, 1.7), (0.2, 8.2, 1.4))
    render(os.path.join(OUT, "supply_resort.jpg"))


def glass_pane():
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.82, 0.88, 1)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Transmission Weight"].default_value = 0.92
    bsdf.inputs["Alpha"].default_value = 0.18
    m.blend_method = "BLEND"
    return m


def street_shot(builder, path):
    builder()
    glass = glass_pane()
    # Storefront glass sits on the door plane; camera stands on the sidewalk.
    box("StorefrontGlassL", (-1.7, -0.02, 1.5), (1.0, 0.04, 2.8), glass)
    box("StorefrontGlassR", (1.7, -0.02, 1.5), (1.0, 0.04, 2.8), glass)
    box("DoorGlass", (0, -0.02, 1.4), (2.3, 0.03, 2.7), glass)
    camera((0.0, -3.2, 1.6), (0.0, 2.4, 1.3))
    render(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    office()
    warehouse()
    supply()
    street_shot(office, os.path.join(OUT, "office_street_glass.jpg"))
    street_shot(warehouse, os.path.join(OUT, "warehouse_street_glass.jpg"))
    street_shot(supply, os.path.join(OUT, "supply_street_glass.jpg"))
    for fn in sorted(os.listdir(OUT)):
        if fn.endswith(".jpg"):
            print(fn, os.path.getsize(os.path.join(OUT, fn)))


if __name__ == "__main__":
    main()
