"""Blender previews of Henderson stucco and gold-glass resort massing."""

import math
import os

import bpy

ROOT = "/agent/repos/Gabagool/Assets/_Project/City/Vegas/HendersonAirport"
TEX = os.path.join(ROOT, "Art/CC0")
GLASS = "/agent/repos/Gabagool/Assets/_Project/Art/FabioPbrWeathered/Textures/GlassCurtain_Albedo.jpg"
OUT = os.path.join(ROOT, "Docs/Previews")
os.makedirs(OUT, exist_ok=True)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def pbr(name, diff, nor, rough, tint=(1, 1, 1, 1), metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metal
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(diff)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.35
    mix.inputs["B"].default_value = tint
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    ntex = nt.nodes.new("ShaderNodeTexImage")
    ntex.image = bpy.data.images.load(nor)
    ntex.image.colorspace_settings.name = "Non-Color"
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    rtex = nt.nodes.new("ShaderNodeTexImage")
    rtex.image = bpy.data.images.load(rough)
    rtex.image.colorspace_settings.name = "Non-Color"
    nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def glass_mat(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.04
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.85
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = 0.85
    bsdf.inputs["IOR"].default_value = 1.45
    return mat


def box(loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj


def window(x, y, z, glass, trim):
    box((x, y, z), (1.35, 0.16, 1.7), trim)
    box((x, y - 0.08, z), (1.05, 0.05, 1.4), glass)
    box((x, y - 0.12, z - 0.9), (1.5, 0.22, 0.08), trim)


def build_house(stucco, trim, glass, door, roof):
    box((0, 0, 3.3), (12, 9, 6.6), stucco)
    for x in (-3.6, 3.6):
        window(x, -4.55, 2.3, glass, trim)
        window(x, -4.55, 5.0, glass, trim)
    box((0, -4.6, 1.4), (2.4, 0.12, 2.8), door)
    box((0, -5.6, 3.15), (5.4, 2.0, 0.12), trim)
    box((-2.4, -5.6, 1.6), (0.16, 0.16, 3.1), trim)
    box((2.4, -5.6, 1.6), (0.16, 0.16, 3.1), trim)
    box((0, 0, 6.85), (12.4, 9.4, 0.4), stucco)
    box((0, 0, 6.55), (11.6, 8.6, 0.12), roof)
    box((2.6, 1.6, 7.4), (1.8, 1.2, 1.0), trim)
    box((-8.5, -6.5, 2.4), (0.28, 0.28, 4.8), trim)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.6, location=(-8.5, -6.5, 5.2))
    bpy.context.active_object.data.materials.append(stucco)


def build_resort(glass, bronze, stone):
    box((0, 0, 5), (36, 22, 10), stone)
    box((0, 2, 32), (18, 14, 44), glass)
    for z in range(12, 52, 3):
        box((0, -5.1, z), (17.4, 0.12, 0.1), bronze)
        box((0, 9.1, z), (17.4, 0.12, 0.1), bronze)
    box((0, -14, 5.4), (16, 8, 0.3), bronze)
    box((-6, -14, 2.7), (0.35, 0.35, 5.2), bronze)
    box((6, -14, 2.7), (0.35, 0.35, 5.2), bronze)
    box((0, -11.2, 11.2), (10, 0.25, 1.6), bronze)
    for x in (-8, -4, 0, 4, 8):
        box((x, -11.1, 3.2), (2.2, 0.08, 3.4), glass)


def setup(hdri, strength):
    world = bpy.data.worlds.new("sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri)
    bg = world.node_tree.nodes["Background"]
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
    ground = bpy.context.active_object
    mat = bpy.data.materials.new("ground")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.38, 0.28, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    ground.data.materials.append(mat)


def render(path, cam_loc, look):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 35
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = cam_loc
    target = bpy.data.objects.new("look", None)
    bpy.context.scene.collection.objects.link(target)
    target.location = look
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.samples = 48
    bpy.context.scene.render.resolution_x = 1600
    bpy.context.scene.render.resolution_y = 900
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    clear()
    stucco = pbr("stucco", f"{TEX}/white_stucco/white_stucco_diff_2k.jpg", f"{TEX}/white_stucco/white_stucco_nor_gl_2k.jpg", f"{TEX}/white_stucco/white_stucco_rough_2k.jpg", (0.93, 0.86, 0.74, 1))
    trim = pbr("trim", f"{TEX}/marble_01/marble_01_diff_2k.jpg", f"{TEX}/marble_01/marble_01_nor_gl_2k.jpg", f"{TEX}/marble_01/marble_01_rough_2k.jpg")
    roof = pbr("roof", f"{TEX}/clay_plaster/clay_plaster_diff_2k.jpg", f"{TEX}/clay_plaster/clay_plaster_nor_gl_2k.jpg", f"{TEX}/clay_plaster/clay_plaster_rough_2k.jpg")
    door = pbr("door", f"{TEX}/metal_plate/metal_plate_diff_2k.jpg", f"{TEX}/metal_plate/metal_plate_nor_gl_2k.jpg", f"{TEX}/metal_plate/metal_plate_rough_2k.jpg", (0.25, 0.16, 0.1, 1), 0.4)
    glass = glass_mat("glass", (0.15, 0.22, 0.28, 1))
    build_house(stucco, trim, glass, door, roof)
    setup(f"{TEX}/hdri/qwantani_sunset_puresky_2k.hdr", 1.0)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 4.0
    sun.angle = 0.02
    obj = bpy.data.objects.new("sun", sun)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = (0.85, 0.15, 0.6)
    render(os.path.join(OUT, "henderson_stucco_day.png"), (16, -18, 6.5), (0, -1, 3.2))

    clear()
    glass = glass_mat("goldglass", (0.72, 0.55, 0.22, 1))
    bronze = pbr("bronze", f"{TEX}/metal_plate/metal_plate_diff_2k.jpg", f"{TEX}/metal_plate/metal_plate_nor_gl_2k.jpg", f"{TEX}/metal_plate/metal_plate_rough_2k.jpg", (0.42, 0.28, 0.16, 1), 0.85)
    stone = pbr("stone", f"{TEX}/marble_01/marble_01_diff_2k.jpg", f"{TEX}/marble_01/marble_01_nor_gl_2k.jpg", f"{TEX}/marble_01/marble_01_rough_2k.jpg", (0.82, 0.76, 0.66, 1))
    build_resort(glass, bronze, stone)
    setup(f"{TEX}/hdri/clarens_night_01_2k.hdr", 0.45)
    # Warm entrance lights.
    for x in (-4, 0, 4):
        light = bpy.data.lights.new("lamp", "POINT")
        light.energy = 800
        light.color = (1.0, 0.72, 0.4)
        lamp = bpy.data.objects.new("lamp", light)
        bpy.context.scene.collection.objects.link(lamp)
        lamp.location = (x, -13, 4.6)
    render(os.path.join(OUT, "resort_gold_glass_night.png"), (42, -48, 14), (0, 0, 16))


if __name__ == "__main__":
    main()
