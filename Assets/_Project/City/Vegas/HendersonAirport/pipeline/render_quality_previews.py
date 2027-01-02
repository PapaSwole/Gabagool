"""Exterior and interior previews for V10 representative buildings."""

import math
import os

import bpy

ROOT = "/agent/repos/Gabagool/Assets/_Project/City/Vegas/HendersonAirport"
TEX = os.path.join(ROOT, "Art/CC0")
OUT = "/opt/cursor/artifacts"
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(ROOT, "Docs/Previews"), exist_ok=True)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def pbr(name, diff, nor, rough, tint=(1, 1, 1, 1)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(diff)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.25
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


def glass(name, color, alpha=0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.9
    mat.blend_method = "BLEND"
    return mat


def box(loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj


def setup(hdri, strength=1.0):
    world = bpy.data.worlds.new("sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri)
    bg = world.node_tree.nodes["Background"]
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    ground = bpy.context.active_object
    mat = bpy.data.materials.new("ground")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.36, 0.28, 1)
    ground.data.materials.append(mat)


def render(path, cam, look, lens=32):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    obj = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = cam
    target = bpy.data.objects.new("look", None)
    bpy.context.scene.collection.objects.link(target)
    target.location = look
    track = obj.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    bpy.context.scene.camera = obj
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.samples = 40
    bpy.context.scene.render.resolution_x = 1600
    bpy.context.scene.render.resolution_y = 900
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    # Keep a copy beside the region docs as well.
    name = os.path.basename(path)
    bpy.data.images["Render Result"].save_render(os.path.join(ROOT, "Docs/Previews", name))


def sun():
    light = bpy.data.lights.new("sun", "SUN")
    light.energy = 4.2
    obj = bpy.data.objects.new("sun", light)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = (0.9, 0.2, 0.5)


def point(loc, energy=400, color=(1, 0.82, 0.62)):
    light = bpy.data.lights.new("pt", "POINT")
    light.energy = energy
    light.color = color
    obj = bpy.data.objects.new("pt", light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc


def mats():
    stucco = pbr("stucco", f"{TEX}/white_stucco/white_stucco_diff_2k.jpg", f"{TEX}/white_stucco/white_stucco_nor_gl_2k.jpg", f"{TEX}/white_stucco/white_stucco_rough_2k.jpg", (0.93, 0.86, 0.74, 1))
    trim = pbr("trim", f"{TEX}/marble_01/marble_01_diff_2k.jpg", f"{TEX}/marble_01/marble_01_nor_gl_2k.jpg", f"{TEX}/marble_01/marble_01_rough_2k.jpg")
    tile = pbr("tile", f"{TEX}/clay_plaster/clay_plaster_diff_2k.jpg", f"{TEX}/clay_plaster/clay_plaster_nor_gl_2k.jpg", f"{TEX}/clay_plaster/clay_plaster_rough_2k.jpg", (0.62, 0.38, 0.28, 1))
    interior = pbr("interior", f"{TEX}/marble_01/marble_01_diff_2k.jpg", f"{TEX}/marble_01/marble_01_nor_gl_2k.jpg", f"{TEX}/marble_01/marble_01_rough_2k.jpg", (0.9, 0.84, 0.74, 1))
    return stucco, trim, tile, interior


def home_exterior(stucco, trim, tile, glass_mat):
    box((0, 0, 3.1), (14, 10, 6.2), stucco)
    box((0, 0, 6.5), (14.6, 10.6, 0.45), tile)
    for x in (-4.2, 4.2):
        box((x, -5.05, 2.2), (1.5, 0.12, 1.8), trim)
        box((x, -5.16, 2.2), (1.15, 0.04, 1.45), glass_mat)
        box((x, -5.05, 4.7), (1.5, 0.12, 1.5), trim)
        box((x, -5.16, 4.7), (1.15, 0.04, 1.2), glass_mat)
    box((0, -5.1, 1.4), (2.4, 0.1, 2.8), trim)
    box((0, -6.3, 3.2), (4.8, 2.2, 0.12), trim)
    # Visible furnished room behind the glass.
    box((0, -3.6, 1.5), (12.5, 0.08, 2.8), stucco)
    box((-2.2, -4.2, 0.7), (1.6, 0.8, 0.7), trim)
    box((2.4, -4.0, 0.55), (1.2, 1.2, 0.45), tile)


def home_interior(interior, trim, tile):
    box((0, 0, 0.05), (8, 7, 0.1), tile)
    box((0, 3.4, 1.7), (8, 0.12, 3.3), interior)
    box((-3.9, 0, 1.7), (0.12, 7, 3.3), interior)
    box((3.9, 0, 1.7), (0.12, 7, 3.3), interior)
    box((0, 0, 3.35), (8, 7, 0.1), interior)
    box((0, 2.6, 0.45), (2.4, 0.9, 0.7), trim)
    box((-2.2, -1.2, 0.4), (1.4, 1.4, 0.55), tile)
    box((2.0, -1.6, 0.75), (0.7, 0.7, 1.3), trim)
    point((0, 0, 2.8), 250)


def storefront(stucco, trim, glass_mat, interior):
    box((0, 1.2, 4.2), (16, 10, 8.4), stucco)
    box((0, 1.2, 8.7), (16.4, 10.4, 0.4), stucco)
    # Open front so the lobby reads through the glass.
    box((-5.2, -3.85, 1.7), (3.2, 0.08, 2.6), glass_mat)
    box((5.2, -3.85, 1.7), (3.2, 0.08, 2.6), glass_mat)
    box((0, -3.9, 1.4), (2.4, 0.06, 2.8), glass_mat)
    for x in (-5.2, 0, 5.2):
        box((x, -3.9, 5.4), (2.2, 0.06, 1.8), glass_mat)
    box((0, -5.2, 3.3), (7.2, 2.4, 0.12), trim)
    box((0, -1.2, 0.08), (14, 7, 0.12), interior)
    box((0, 2.2, 1.7), (14, 0.1, 3.2), interior)
    box((0, -0.4, 0.7), (2.2, 0.8, 1.1), trim)
    box((-3.5, 0.6, 0.55), (1.5, 1.5, 0.8), trim)
    point((0, -1, 2.8), 350)
    point((0, -4.5, 3.0), 180, (1.0, 0.7, 0.35))


def main():
    clear()
    stucco, trim, tile, interior = mats()
    g = glass("glass", (0.55, 0.7, 0.78, 1), 0.16)
    home_exterior(stucco, trim, tile, g)
    setup(f"{TEX}/hdri/qwantani_sunset_puresky_2k.hdr", 1.05)
    sun()
    render(os.path.join(OUT, "v10_henderson_home_exterior.png"), (16, -18, 6.2), (0, -1, 3.0))

    clear()
    stucco, trim, tile, interior = mats()
    home_interior(interior, trim, tile)
    setup(f"{TEX}/hdri/qwantani_sunset_puresky_2k.hdr", 0.25)
    render(os.path.join(OUT, "v10_henderson_home_interior.png"), (0, -5.5, 1.7), (0, 1.5, 1.4), lens=28)

    clear()
    stucco, trim, tile, interior = mats()
    g = glass("glass", (0.7, 0.62, 0.4, 1), 0.2)
    storefront(stucco, trim, g, interior)
    setup(f"{TEX}/hdri/qwantani_sunset_puresky_2k.hdr", 1.0)
    sun()
    render(os.path.join(OUT, "v10_storefront_exterior.png"), (14, -16, 5.5), (0, -2, 2.6))

    clear()
    stucco, trim, tile, interior = mats()
    g = glass("glass", (0.7, 0.62, 0.4, 1), 0.12)
    storefront(stucco, trim, g, interior)
    setup(f"{TEX}/hdri/clarens_night_01_2k.hdr", 0.2)
    render(os.path.join(OUT, "v10_storefront_interior.png"), (0, -3.2, 1.7), (0, 1.2, 1.3), lens=28)


if __name__ == "__main__":
    main()
