#!/usr/bin/env python3
"""Headless Blender previews for each Vegas signature kit category."""

from __future__ import annotations

import math
import os
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[6]
TEX = ROOT / "Assets/_Project/Interiors/LA/Vegas/Textures"
OUT = ROOT / "Assets/_Project/Interiors/LA/Docs/Renders"
ART = Path("/opt/cursor/artifacts")

SCENES = {
    "casino": {
        "floor": TEX / "Marble012" / "Marble012_Albedo.jpg",
        "wall": TEX / "PaintedPlaster017" / "PaintedPlaster017_Albedo.jpg",
        "trim": TEX / "Wood062" / "Wood062_Albedo.jpg",
        "accent": TEX / "Metal032" / "Metal032_Albedo.jpg",
        "seat": TEX / "Leather024" / "Leather024_Albedo.jpg",
        "size": (16.0, 24.0),
        "light": (1.0, 0.78, 0.48),
    },
    "showroom": {
        "floor": TEX / "Carpet016" / "Carpet016_Albedo.jpg",
        "wall": TEX / "PaintedPlaster017" / "PaintedPlaster017_Albedo.jpg",
        "trim": TEX / "Wood062" / "Wood062_Albedo.jpg",
        "accent": TEX / "Leather024" / "Leather024_Albedo.jpg",
        "seat": TEX / "Leather024" / "Leather024_Albedo.jpg",
        "size": (10.0, 14.0),
        "light": (1.0, 0.62, 0.38),
    },
    "buffet": {
        "floor": TEX / "Tiles074" / "Tiles074_Albedo.jpg",
        "wall": TEX / "PaintedPlaster017" / "PaintedPlaster017_Albedo.jpg",
        "trim": TEX / "Wood062" / "Wood062_Albedo.jpg",
        "accent": TEX / "Metal032" / "Metal032_Albedo.jpg",
        "seat": TEX / "Leather024" / "Leather024_Albedo.jpg",
        "size": (10.0, 14.0),
        "light": (1.0, 0.84, 0.58),
    },
    "chapel": {
        "floor": TEX / "Marble012" / "Marble012_Albedo.jpg",
        "wall": TEX / "PaintedPlaster017" / "PaintedPlaster017_Albedo.jpg",
        "trim": TEX / "Wood062" / "Wood062_Albedo.jpg",
        "accent": TEX / "WoodFloor051" / "WoodFloor051_Albedo.jpg",
        "seat": TEX / "Wood062" / "Wood062_Albedo.jpg",
        "size": (10.0, 14.0),
        "light": (1.0, 0.88, 0.7),
    },
    "pawn": {
        "floor": TEX / "WoodFloor051" / "WoodFloor051_Albedo.jpg",
        "wall": TEX / "PaintedPlaster017" / "PaintedPlaster017_Albedo.jpg",
        "trim": TEX / "Wood062" / "Wood062_Albedo.jpg",
        "accent": TEX / "Metal032" / "Metal032_Albedo.jpg",
        "seat": TEX / "Leather024" / "Leather024_Albedo.jpg",
        "size": (10.0, 14.0),
        "light": (1.0, 0.74, 0.46),
    },
    "fremont_bar": {
        "floor": TEX / "WoodFloor051" / "WoodFloor051_Albedo.jpg",
        "wall": TEX / "PaintedPlaster017" / "PaintedPlaster017_Albedo.jpg",
        "trim": TEX / "Wood062" / "Wood062_Albedo.jpg",
        "accent": TEX / "Leather024" / "Leather024_Albedo.jpg",
        "seat": TEX / "Leather024" / "Leather024_Albedo.jpg",
        "size": (10.0, 14.0),
        "light": (1.0, 0.55, 0.28),
    },
}


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, path, rough=0.45, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path))
    tex.interpolation = "Smart"
    mapping = nt.nodes.new("ShaderNodeMapping")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping.inputs["Scale"].default_value = (0.45, 0.45, 0.45)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


def box(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = 0.02
    mod.segments = 2
    return obj


def build(kind, spec):
    w, d = spec["size"]
    h = 3.6
    floor = mat("floor", spec["floor"], 0.35, 0.04 if kind in ("casino", "chapel") else 0.0)
    wall = mat("wall", spec["wall"], 0.55)
    trim = mat("trim", spec["trim"], 0.4)
    accent = mat("accent", spec["accent"], 0.35, 0.6 if "Metal" in str(spec["accent"]) else 0.0)
    seat = mat("seat", spec["seat"], 0.5)
    box("Floor", (0, 0, -0.05), (w, d, 0.1), floor)
    box("Ceiling", (0, 0, h + 0.05), (w, d, 0.1), wall)
    box("WallL", (-w / 2, 0, h / 2), (0.16, d, h), wall)
    box("WallR", (w / 2, 0, h / 2), (0.16, d, h), wall)
    box("WallBack", (0, d / 2, h / 2), (w, 0.16, h), wall)
    box("BaseL", (-w / 2 + 0.08, 0, 0.09), (0.08, d - 0.2, 0.18), trim)
    box("BaseR", (w / 2 - 0.08, 0, 0.09), (0.08, d - 0.2, 0.18), trim)
    box("CrownL", (-w / 2 + 0.1, 0, h - 0.08), (0.12, d - 0.2, 0.14), trim)
    box("CrownR", (w / 2 - 0.1, 0, h - 0.08), (0.12, d - 0.2, 0.14), trim)
    for i, z in enumerate((-d * 0.25, 0.0, d * 0.25)):
        box(f"Coffer{i}", (0, z, h - 0.22), (min(2.4, w - 1.8), 1.4, 0.08), trim)
    # category dressing
    if kind == "casino":
        box("CheckIn", (-w / 2 + 1.6, -d / 2 + 3.2, 0.55), (1.8, 0.8, 1.1), trim)
        for i in range(5):
            box(f"SlotL{i}", (-w / 2 + 1.3, -d / 2 + 5.5 + i * 1.5, 0.7), (0.7, 0.8, 1.4), accent)
            box(f"SlotR{i}", (w / 2 - 1.3, -d / 2 + 5.5 + i * 1.5, 0.7), (0.7, 0.8, 1.4), accent)
        box("Table", (-2.2, 1.5, 0.4), (1.8, 1.2, 0.8), seat)
        box("Cage", (w / 2 - 1.6, 1.0, 1.1), (1.4, 1.6, 2.2), accent)
    elif kind == "showroom":
        box("BoxOffice", (-w / 2 + 1.4, -d / 2 + 3.0, 0.55), (1.5, 0.8, 1.1), trim)
        box("StageL", (-2.2, d / 2 - 2.4, 0.35), (2.0, 2.0, 0.7), accent)
        box("StageR", (2.2, d / 2 - 2.4, 0.35), (2.0, 2.0, 0.7), accent)
        for i in range(3):
            box(f"SeatL{i}", (-w / 2 + 1.4, -1.5 + i * 1.5, 0.35 + i * 0.12), (1.4, 1.0, 0.5), seat)
            box(f"SeatR{i}", (w / 2 - 1.4, -1.5 + i * 1.5, 0.35 + i * 0.12), (1.4, 1.0, 0.5), seat)
    elif kind == "buffet":
        for i in range(3):
            box(f"StationL{i}", (-w / 2 + 1.4, -2 + i * 2.0, 0.5), (1.3, 1.4, 1.0), accent)
            box(f"StationR{i}", (w / 2 - 1.4, -2 + i * 2.0, 0.5), (1.3, 1.4, 1.0), accent)
        box("Host", (-w / 2 + 1.3, -d / 2 + 3.0, 0.55), (1.2, 0.7, 1.1), trim)
    elif kind == "chapel":
        for i in range(4):
            box(f"PewL{i}", (-w / 2 + 1.4, -2.5 + i * 1.3, 0.35), (1.5, 0.55, 0.7), seat)
            box(f"PewR{i}", (w / 2 - 1.4, -2.5 + i * 1.3, 0.35), (1.5, 0.55, 0.7), seat)
        box("Altar", (-1.6, d / 2 - 2.2, 0.5), (1.6, 0.8, 1.0), trim)
    elif kind == "pawn":
        box("Counter", (-w / 2 + 1.4, 0.2, 0.55), (1.5, 0.8, 1.1), trim)
        for i in range(3):
            box(f"RackL{i}", (-w / 2 + 0.4, -2 + i * 1.4, 1.2), (0.3, 1.1, 2.4), accent)
            box(f"RackR{i}", (w / 2 - 0.4, -2 + i * 1.4, 1.2), (0.3, 1.1, 2.4), accent)
        box("BackTable", (-w / 2 + 1.5, d / 2 - 1.4, 0.4), (1.4, 0.8, 0.8), trim)
    else:
        box("Bar", (-w / 2 + 1.3, 0.2, 0.55), (0.9, 4.6, 1.1), trim)
        box("Booth", (w / 2 - 1.5, 0.0, 0.45), (1.3, 1.8, 0.9), seat)
        canopy = bpy.data.materials.new("Canopy")
        canopy.use_nodes = True
        bsdf = canopy.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.05, 0.08, 0.12, 1)
        bsdf.inputs["Emission Color"].default_value = (0.15, 0.55, 0.85, 1)
        bsdf.inputs["Emission Strength"].default_value = 4.0
        box("Canopy", (0, 0, 3.32), (w - 0.6, d - 0.8, 0.06), canopy)

    # warm casino lighting
    for i, z in enumerate((-d * 0.25, 0.0, d * 0.25)):
        light_data = bpy.data.lights.new(f"Fill{i}", "AREA")
        light_data.energy = 450
        light_data.color = spec["light"]
        light_data.size = 1.6
        light = bpy.data.objects.new(f"Fill{i}", light_data)
        light.location = (0, z, h - 0.35)
        light.rotation_euler = (0, 0, 0)
        bpy.context.collection.objects.link(light)
    key = bpy.data.lights.new("Key", "AREA")
    key.energy = 700
    key.color = spec["light"]
    key.size = 2.4
    key_obj = bpy.data.objects.new("Key", key)
    key_obj.location = (0, -d / 2 + 2.5, h - 0.3)
    bpy.context.collection.objects.link(key_obj)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 28
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = (0.0, -d / 2 + 1.3, 1.7)
    target = (0.0, 0.6, 1.05)
    direction = (target[0] - cam.location[0], target[1] - cam.location[1], target[2] - cam.location[2])
    cam.rotation_euler = (
        math.pi / 2 - math.atan2(direction[2], math.hypot(direction[0], direction[1])),
        0.0,
        math.atan2(-direction[0], direction[1]),
    )
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.04, 0.025, 0.015, 1)
    bg.inputs[1].default_value = 0.4
    bpy.context.scene.world = world


def render(kind):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 82
    OUT.mkdir(parents=True, exist_ok=True)
    ART.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"vegas_{kind}.jpg"
    scene.render.filepath = str(dest)
    bpy.ops.render.render(write_still=True)
    print("rendered", kind, dest)


def main():
    only = None
    for kind, spec in SCENES.items():
        if only and kind != only:
            continue
        clear()
        build(kind, spec)
        render(kind)


if __name__ == "__main__":
    main()
