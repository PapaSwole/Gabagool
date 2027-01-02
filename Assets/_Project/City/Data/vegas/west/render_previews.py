#!/usr/bin/env python3
"""Blender CLI previews of Vegas West facade kits using the same CC0 textures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[6]
OUT = ROOT / "Assets/_Project/City/Vegas/West/Previews"
TEX = {
    "stucco": ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg",
    "stucco_n": ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Normal.jpg",
    "tile": ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_roof_tiles_02/clay_roof_tiles_02_Albedo.jpg",
    "tile_n": ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_roof_tiles_02/clay_roof_tiles_02_Normal.jpg",
    "stone": ROOT / "Assets/_Project/City/Vegas/West/Textures/travertine/travertine_albedo.jpg",
    "stone_n": ROOT / "Assets/_Project/City/Vegas/West/Textures/travertine/travertine_normal.jpg",
    "concrete": ROOT / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg",
    "plaster": ROOT / "Assets/_Project/Art/CC0/PolyHaven/clay_plaster/clay_plaster_Albedo.jpg",
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("desert")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.62, 0.74, 0.92, 1)
    bg.inputs[1].default_value = 0.8
    return scene


def mat(name, albedo, normal=None, rough=0.55, metal=0.0, color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if color:
        bsdf.inputs["Base Color"].default_value = color
    if albedo and Path(albedo).exists():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(albedo))
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (2.5, 2.5, 2.5)
        coord = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    if normal and Path(normal).exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(str(normal))
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def cube(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.cube_project(cube_size=2.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def setup_camera(target, dist=28, height=8):
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = (target[0] + dist * 0.75, target[1] - dist, target[2] + height)
    direction = (target[0] - cam.location[0], target[1] - cam.location[1], target[2] - cam.location[2])
    cam.rotation_euler = (
        math.atan2(math.hypot(direction[0], direction[1]), -direction[2] + 0.001) * 0 + 1.15,
        0.0,
        math.atan2(direction[0], direction[1]) * -1 + 0.6,
    )
    # look-at
    import mathutils
    loc = mathutils.Vector(cam.location)
    tgt = mathutils.Vector(target)
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.5
    sun.angle = 0.08
    sun_obj = bpy.data.objects.new("sun", sun)
    bpy.context.scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (0.7, 0.2, 0.6)
    # ground
    ground_mat = mat("ground", TEX["concrete"], rough=0.85)
    cube("ground", (0, 0, -0.15), (40, 40, 0.15), ground_mat)


def house():
    stucco = mat("stucco", TEX["stucco"], TEX["stucco_n"], rough=0.72)
    tile = mat("tile", TEX["tile"], TEX["tile_n"], rough=0.6)
    glass = mat("glass", None, rough=0.05, metal=0.0, color=(0.35, 0.55, 0.7, 1))
    trim = mat("trim", TEX["plaster"], rough=0.5)
    cube("body", (0, 0, 3.1), (6.2, 5.0, 3.1), stucco)
    left = cube("roofL", (-1.7, 0, 7.15), (3.8, 5.6, 0.12), tile)
    left.rotation_euler[1] = 0.38
    right = cube("roofR", (1.7, 0, 7.15), (3.8, 5.6, 0.12), tile)
    right.rotation_euler[1] = -0.38
    for x in (-3.2, 3.2):
        cube("win", (x, -5.08, 3.5), (0.72, 0.08, 0.9), glass)
        cube("sill", (x, -5.18, 2.52), (0.9, 0.12, 0.07), trim)
        cube("frameL", (x - 0.78, -5.12, 3.5), (0.06, 0.08, 0.98), trim)
        cube("frameR", (x + 0.78, -5.12, 3.5), (0.06, 0.08, 0.98), trim)
    cube("door", (0, -5.12, 1.4), (1.15, 0.05, 1.38), glass)
    cube("doorJambL", (-1.28, -5.16, 1.45), (0.08, 0.08, 1.5), trim)
    cube("doorJambR", (1.28, -5.16, 1.45), (0.08, 0.08, 1.5), trim)
    cube("ac", (2.2, 1.5, 6.55), (0.8, 0.6, 0.4), trim)


def strip_mall():
    plaster = mat("plaster", TEX["plaster"], rough=0.65)
    glass = mat("glass", None, rough=0.04, color=(0.25, 0.4, 0.5, 1))
    metal = mat("metal", None, rough=0.35, metal=0.7, color=(0.45, 0.42, 0.38, 1))
    cube("mall", (0, 0, 4.2), (14, 6, 4.2), plaster)
    for x in range(-10, 11, 4):
        cube("store", (x, -6.05, 1.6), (1.5, 0.05, 1.4), glass)
    cube("awning", (0, -7.1, 3.3), (12, 1.1, 0.06), metal)
    cube("sign", (0, -6.2, 6.4), (4.5, 0.12, 0.7), metal)


def red_rock():
    stone = mat("stone", TEX["stone"], TEX["stone_n"], rough=0.4)
    glass = mat("glass", None, rough=0.06, metal=0.15, color=(0.55, 0.42, 0.22, 1))
    bronze = mat("bronze", None, rough=0.28, metal=0.85, color=(0.55, 0.36, 0.16, 1))
    cube("podium", (0, 0, 7), (46, 34, 7), stone)
    cube("tower1", (-18, -4, 30), (14, 11, 30), glass)
    cube("tower2", (20, 6, 34), (12, 10, 34), glass)
    for z in range(16, 58, 3):
        cube("band1", (-18, -15.15, z), (13.6, 0.06, 0.08), bronze)
        cube("band2", (20, -4.15, z + 4), (11.6, 0.06, 0.08), bronze)
    for x in range(-30, -6, 3):
        cube("mull1", (x, -15.2, 30), (0.06, 0.06, 28), bronze)
    cube("porte", (0, -42, 5.2), (13, 7, 0.22), stone)
    cube("colL", (-10, -42, 2.5), (0.45, 0.45, 2.5), stone)
    cube("colR", (10, -42, 2.5), (0.45, 0.45, 2.5), stone)
    cube("bronze", (0, -48.5, 5.5), (13.2, 0.12, 0.1), bronze)


def render(name, builder, target, dist):
    reset()
    setup_camera(target, dist=dist, height=target[2])
    builder()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("wrote", path, flush=True)


def main():
    render("summerlin_mediterranean", house, (0, -2, 3.5), 18)
    render("stucco_strip_mall", strip_mall, (0, -4, 3.2), 24)
    render("red_rock_hero", red_rock, (0, -10, 16), 110)


if __name__ == "__main__":
    main()
