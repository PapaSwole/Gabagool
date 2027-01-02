"""Blender previews of a V11 ranch home and a storefront lobby.

blender -b -P Assets/_Project/City/Data/vegas/northlasvegas/preview_v11.py
"""

import math
import os

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/_Project/City/Vegas/NorthLasVegas/Previews")
HOME = os.path.join(ROOT, "Assets/_Project/Homes/Vegas/SetA/Meshes/Home_Ranch_A_LOD0.obj")
HOME_IN = os.path.join(ROOT, "Assets/_Project/Homes/Vegas/SetA/Meshes/Home_Ranch_A_Interior.obj")
STUCCO = os.path.join(ROOT, "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg")
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.62, 0.74, 0.88, 1)
    bg.inputs[1].default_value = 0.8
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.0
    sun_obj = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(30))
    return scene


def look_at(obj, target):
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def import_obj(path):
    if hasattr(bpy.ops.wm, "obj_import"):
        bpy.ops.wm.obj_import(filepath=path)
    else:
        bpy.ops.import_scene.obj(filepath=path)


def render(name):
    bpy.context.scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


def apply_stucco():
    mat = bpy.data.materials.new("HomeStucco")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(STUCCO)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name != "Plane":
            obj.data.materials.clear()
            obj.data.materials.append(mat)


def frame_camera(cam, interior=False):
    from mathutils import Vector
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    corners = []
    for obj in meshes:
        for corner in obj.bound_box:
            corners.append(obj.matrix_world @ Vector(corner))
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    center = Vector(((min(xs)+max(xs))*0.5, (min(ys)+max(ys))*0.5, (min(zs)+max(zs))*0.5))
    if interior:
        cam.location = center + Vector((0.0, -1.5, 0.2))
        look_at(cam, center + Vector((0.0, 3.0, 0.0)))
    else:
        span = max(max(xs)-min(xs), max(ys)-min(ys), 8.0)
        cam.location = center + Vector((span * 0.9, -span * 1.15, span * 0.45))
        look_at(cam, center)


def home_preview():
    scene = reset()
    import_obj(HOME)
    import_obj(HOME_IN)
    apply_stucco()
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    from mathutils import Vector
    cam.location = Vector((16.0, -20.0, 6.5))
    look_at(cam, Vector((0.0, 0.0, 1.6)))
    render("home_ranch_exterior.png")
    fill = bpy.data.lights.new("Fill", "AREA")
    fill.energy = 250
    fill.size = 3
    fill_obj = bpy.data.objects.new("Fill", fill)
    scene.collection.objects.link(fill_obj)
    fill_obj.location = Vector((0.0, 0.0, 2.4))
    cam.location = Vector((0.0, -3.2, 1.55))
    look_at(cam, Vector((0.2, 2.5, 1.2)))
    render("home_ranch_interior.png")


def storefront_preview():
    scene = reset()
    # Ground, stucco shell, recessed glass, and a lit lobby visible through the opening.
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    # Hollow shell: four walls and a roof, so the lobby stays visible through the glass.
    walls = [
        ((0, 6, 2.1), (8, 0.15, 2.1)),
        ((-8, 0, 2.1), (0.15, 6, 2.1)),
        ((8, 0, 2.1), (0.15, 6, 2.1)),
        ((0, 0, 4.2), (8, 6, 0.12)),
        ((-5.2, -6, 2.1), (2.6, 0.15, 2.1)),
        ((5.2, -6, 2.1), (2.6, 0.15, 2.1)),
        ((0, -6, 3.5), (2.4, 0.15, 0.7)),
    ]
    shell = None
    for loc, scale in walls:
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        piece = bpy.context.object
        piece.scale = scale
        if shell is None:
            shell = piece
    mat = bpy.data.materials.new("Stucco")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(STUCCO)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name.startswith("Cube"):
            obj.data.materials.append(mat)
    # Lobby floor and back wall, warm and visible.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -1.2, 1.5))
    lobby = bpy.context.object
    lobby.scale = (6.4, 3.6, 1.4)
    lobby_mat = bpy.data.materials.new("Lobby")
    lobby_mat.use_nodes = True
    lobby_bsdf = lobby_mat.node_tree.nodes["Principled BSDF"]
    lobby_bsdf.inputs["Base Color"].default_value = (0.72, 0.55, 0.38, 1)
    lobby_bsdf.inputs["Emission Color"].default_value = (1.0, 0.82, 0.55, 1)
    lobby_bsdf.inputs["Emission Strength"].default_value = 1.4
    lobby.data.materials.append(lobby_mat)
    # Glass panes
    glass = bpy.data.materials.new("Glass")
    glass.use_nodes = True
    gbsdf = glass.node_tree.nodes["Principled BSDF"]
    gbsdf.inputs["Base Color"].default_value = (0.55, 0.68, 0.75, 1)
    gbsdf.inputs["Transmission Weight"].default_value = 0.85
    gbsdf.inputs["Roughness"].default_value = 0.05
    for x in (-2.2, 0.0, 2.2):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -6.05, 1.7))
        pane = bpy.context.object
        pane.scale = (0.9, 0.04, 1.3)
        pane.data.materials.append(glass)
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    from mathutils import Vector
    from mathutils import Vector
    cam.location = Vector((7.5, -14.0, 3.4))
    look_at(cam, Vector((0.0, -5.5, 1.8)))
    render("storefront_exterior.png")
    cam.location = Vector((0.0, -4.6, 1.55))
    look_at(cam, Vector((0.0, 1.2, 1.35)))
    render("storefront_lobby.png")


if __name__ == "__main__":
    home_preview()
    storefront_preview()
    print("wrote", OUT)
