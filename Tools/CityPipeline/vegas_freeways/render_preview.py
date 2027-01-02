#!/usr/bin/env python3
"""Blender CLI preview of a freeway deck kit with the same CC0 textures."""

from __future__ import annotations

import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Assets/_Project/City/Vegas/Freeways/Previews"
ASPHALT = ROOT / "Assets/_Project/Art/CC0/PolyHaven/worn_asphalt/worn_asphalt_Albedo.jpg"
CONCRETE = ROOT / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg"
NORMAL_A = ROOT / "Assets/_Project/Art/CC0/PolyHaven/worn_asphalt/worn_asphalt_Normal.jpg"
NORMAL_C = ROOT / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Normal.jpg"


def clear() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def image_mat(name: str, albedo: Path, normal: Path | None, rough: float):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(albedo))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if normal and normal.exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(str(normal))
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def unwrap(obj) -> None:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=2.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def add_jersey(mat, y: float) -> None:
    # Battered Jersey profile extruded along X.
    profile = [(-0.30, 0.0), (0.30, 0.0), (0.22, 0.28), (0.12, 0.95), (-0.12, 0.95), (-0.22, 0.28)]
    mesh = bpy.data.meshes.new("jersey")
    verts = []
    faces = []
    length = 28.0
    for x in (-length, length):
        for py, pz in profile:
            verts.append((x, y + py, 7.15 + pz))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    faces.append(tuple(range(n)))
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("jersey", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    unwrap(obj)


def add_deck() -> None:
    asphalt = image_mat("asphalt", ASPHALT, NORMAL_A, 0.72)
    concrete = image_mat("concrete", CONCRETE, NORMAL_C, 0.64)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 7.0))
    deck = bpy.context.active_object
    deck.scale = (28, 8, 0.28)
    deck.data.materials.append(asphalt)
    unwrap(deck)
    # soffit
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 6.55))
    soffit = bpy.context.active_object
    soffit.scale = (28, 8.1, 0.18)
    soffit.data.materials.append(concrete)
    unwrap(soffit)
    add_jersey(concrete, -7.7)
    add_jersey(concrete, 7.7)
    # pier with cap
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 3.15))
    pier = bpy.context.active_object
    pier.scale = (1.15, 1.15, 3.3)
    pier.data.materials.append(concrete)
    unwrap(pier)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 6.35))
    cap = bpy.context.active_object
    cap.scale = (2.4, 1.6, 0.22)
    cap.data.materials.append(concrete)
    unwrap(cap)
    # lane paint
    paint = bpy.data.materials.new("paint")
    paint.use_nodes = True
    paint.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.86, 0.84, 0.76, 1)
    paint.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45
    for x in range(-12, 13, 4):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 7.16))
        dash = bpy.context.active_object
        dash.scale = (1.4, 0.08, 0.01)
        dash.data.materials.append(paint)
    # desert ground with slight variation
    bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 0, 0))
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("desert")
    gmat.use_nodes = True
    bsdf = gmat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.42, 0.33, 0.22, 1)
    bsdf.inputs["Roughness"].default_value = 0.92
    ground.data.materials.append(gmat)


def setup_world(night: bool) -> None:
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    if night:
        bg.inputs["Color"].default_value = (0.04, 0.05, 0.09, 1)
        bg.inputs["Strength"].default_value = 0.8
    else:
        bg.inputs["Color"].default_value = (0.55, 0.62, 0.78, 1)
        bg.inputs["Strength"].default_value = 1.0
    light_data = bpy.data.lights.new("sun", "SUN")
    light_data.energy = 4.5 if night else 6.5
    light_data.color = (0.55, 0.65, 1.0) if night else (1.0, 0.93, 0.82)
    light = bpy.data.objects.new("sun", light_data)
    bpy.context.collection.objects.link(light)
    light.rotation_euler = (math.radians(48), 0, math.radians(35))


def render(path: Path, night: bool) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = str(path)
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (24, -26, 16)
    direction = (-cam.location[0], -cam.location[1], 6.5 - cam.location[2])
    cam.rotation_euler = (
        math.radians(62),
        0.0,
        math.atan2(direction[0], -direction[1]) * 0 + math.radians(42),
    )
    # Aim the camera at the deck center.
    import mathutils
    look = mathutils.Vector((0.0, 0.0, 7.0)) - cam.location
    cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for night, name in ((False, "freeway_deck_day.png"), (True, "freeway_deck_night.png")):
        clear()
        add_deck()
        setup_world(night)
        render(OUT / name, night)
        print("wrote", OUT / name)


if __name__ == "__main__":
    main()
