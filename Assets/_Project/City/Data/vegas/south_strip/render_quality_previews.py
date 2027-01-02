#!/usr/bin/env python3
"""Blender previews of a representative South Strip facade, exterior and interior."""

from __future__ import annotations

import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[6]
MESH_DIR = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Meshes"
PREV = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Previews"
STUCCO = ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg"
STUCCO_N = ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Normal.jpg"
CONCRETE = ROOT / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg"
HDRI = ROOT / "Assets/_Project/Art/CC0/PolyHaven/qwantani_sunset_puresky/qwantani_sunset_puresky_2k.hdr"


def pick_mesh() -> Path:
    catalog = ROOT / "Assets/_Project/City/Data/vegas/south_strip/footprint_facade_catalog.json"
    import json
    buildings = json.loads(catalog.read_text())["buildings"]
    # Prefer a low storefront so the ground-floor interior reads in the preview.
    chosen = None
    for entry in buildings:
        rel = ROOT / entry["lods"]["0"]["rel"]
        if not rel.exists():
            continue
        ys = []
        for line in rel.read_text().splitlines():
            if line.startswith("v "):
                ys.append(float(line.split()[2]))
        if ys and 7.0 <= max(ys) <= 16.0 and "interior" in rel.read_text():
            chosen = rel
            break
    if chosen is None:
        chosen = ROOT / buildings[0]["lods"]["0"]["rel"]
    return chosen


def material(name, color, albedo=None, normal=None, metal=0.0, rough=0.5, emit=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1)
        bsdf.inputs["Emission Strength"].default_value = 2.4
    if albedo and albedo.exists():
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(albedo))
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal and normal.exists():
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(normal))
        tex.image.colorspace_settings.name = "Non-Color"
        nmap = mat.node_tree.nodes.new("ShaderNodeNormalMap")
        mat.node_tree.links.new(tex.outputs["Color"], nmap.inputs["Color"])
        mat.node_tree.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh_path = pick_mesh()
    bpy.ops.wm.obj_import(filepath=str(mesh_path))
    mats = {
        "stucco": material("stucco", (0.82, 0.76, 0.66), STUCCO, STUCCO_N, rough=0.62),
        "plaster": material("plaster", (0.74, 0.66, 0.54), STUCCO, STUCCO_N, rough=0.58),
        "concrete": material("concrete", (0.5, 0.48, 0.45), CONCRETE, rough=0.7),
        "glass": material("glass", (0.35, 0.48, 0.55), metal=0.15, rough=0.04),
        "trim": material("trim", (0.28, 0.2, 0.12), metal=0.7, rough=0.32),
        "interior": material("interior", (0.72, 0.58, 0.4), emit=(0.85, 0.62, 0.38), rough=0.7),
        "roof": material("roof", (0.22, 0.2, 0.18), rough=0.8),
        "metal": material("metal", (0.3, 0.3, 0.32), metal=0.85, rough=0.28),
    }
    # Glass should stay transparent enough to see the room behind it.
    glass = mats["glass"]
    bsdf = glass.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Alpha"].default_value = 0.18
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = 0.92
    if hasattr(glass, "blend_method"):
        glass.blend_method = "BLEND"
    if hasattr(glass, "surface_render_method"):
        glass.surface_render_method = "BLENDED"

    minv = Vector((1e9, 1e9, 1e9))
    maxv = Vector((-1e9, -1e9, -1e9))
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            key = (slot.material.name if slot.material else "").split(".")[0].lower()
            if key in mats:
                slot.material = mats[key]
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            minv = Vector((min(minv.x, w.x), min(minv.y, w.y), min(minv.z, w.z)))
            maxv = Vector((max(maxv.x, w.x), max(maxv.y, w.y), max(maxv.z, w.z)))
    center = (minv + maxv) * 0.5
    height = maxv.z - minv.z

    world = bpy.data.worlds.new("W")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    if HDRI.exists():
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI))
        world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.2
    sun_obj = bpy.data.objects.new("Sun", sun)
    bpy.context.scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (0.85, 0.15, 0.6)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 32
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    PREV.mkdir(parents=True, exist_ok=True)

    depth = max(maxv.y - minv.y, 8.0)
    # Exterior, close enough that window depth and the ground-floor rooms read.
    cam.location = (center.x, minv.y - max(16.0, depth * 0.9), minv.z + 2.8)
    target = Vector((center.x, minv.y + 1.0, minv.z + min(4.2, height * 0.4)))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(PREV / "building_exterior.png")
    bpy.ops.render.render(write_still=True)

    # Interior: stand between the street glass and the lit back wall of the ground-floor room.
    cam.location = (center.x, minv.y + 1.7, minv.z + 1.55)
    look = Vector((center.x + 1.2, minv.y + 3.4, minv.z + 1.45))
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(PREV / "building_interior.png")
    bpy.ops.render.render(write_still=True)
    print("previewed", mesh_path.name)


if __name__ == "__main__":
    main()
