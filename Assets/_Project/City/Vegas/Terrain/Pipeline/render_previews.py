#!/usr/bin/env python3
"""Blender CLI previews of the Vegas terrain, mountains, and PBR ground."""

from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
TERRAIN = ROOT / "Assets/_Project/City/Vegas/Terrain"
PREVIEW = TERRAIN / "Previews"
MESH = TERRAIN / "Meshes"
TEX = TERRAIN / "Textures"


def main() -> None:
    import bpy

    PREVIEW.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Filmic"

    world = bpy.data.worlds.new("VegasWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    hdri = TEX / "syferfontein_1d_clear_puresky_2k.hdr"
    if hdri.exists():
        env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri))
        world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
    else:
        bg.inputs["Color"].default_value = (0.55, 0.68, 0.92, 1)

    def import_obj(path: Path, material) -> None:
        if not path.exists():
            return
        bpy.ops.wm.obj_import(filepath=str(path))
        obj = bpy.context.selected_objects[0]
        if obj.data.materials:
            obj.data.materials[0] = material
        else:
            obj.data.materials.append(material)

    def pbr(name: str, stem: str):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        albedo = TEX / f"{stem}_Albedo.jpg"
        normal = TEX / f"{stem}_Normal.jpg"
        rough = TEX / f"{stem}_Mask.png"
        if albedo.exists():
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(str(albedo))
            tex.image.colorspace_settings.name = "sRGB"
            mapping = nt.nodes.new("ShaderNodeMapping")
            coord = nt.nodes.new("ShaderNodeTexCoord")
            mapping.inputs["Scale"].default_value = (1, 1, 1)
            nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
            nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if normal.exists():
            ntex = nt.nodes.new("ShaderNodeTexImage")
            ntex.image = bpy.data.images.load(str(normal))
            ntex.image.colorspace_settings.name = "Non-Color"
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Roughness"].default_value = 0.82
        return mat

    desert = pbr("Desert", "Desert")
    redrock = pbr("RedRock", "RedRock")
    mountain = pbr("Mountain", "Mountain")

    tiles = sorted((MESH / "Tiles").glob("*_LOD2.obj"))
    for path in tiles:
        import_obj(path, desert)
    for name, mat in (
        ("red_rock_LOD0.obj", redrock),
        ("spring_mountains_LOD0.obj", mountain),
        ("sunrise_mountain_LOD0.obj", mountain),
        ("frenchman_mountain_LOD0.obj", mountain),
    ):
        import_obj(MESH / "Backdrop" / name, mat)

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 2.4
    sun.angle = math.radians(2.5)
    sun_obj = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(35))

    target = bpy.data.objects.new("LookTarget", None)
    scene.collection.objects.link(target)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.lens = 32
    cam_data.clip_end = 120000
    track = cam.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Blender OBJ import converts Unity Y-up to Z-up. Origin stays near (0,0,0).
    shots = [
        ("preview_valley_day.png", (400, -7000, 2400), (-18000, 2000, 700), 28),
        ("preview_ground_close.png", (18, -22, 2.4), (0, 6, 0.2), 45),
        ("preview_red_rock.png", (-14000, -9000, 2400), (-25000, 2000, 900), 32),
        ("preview_spring_mountains.png", (-22000, -14000, 2200), (-45000, -8000, 1800), 28),
        ("preview_east_ranges.png", (3500, -2500, 1100), (14000, -1500, 180), 32),
    ]
    for filename, loc, look, lens in shots:
        cam.location = loc
        target.location = look
        cam_data.lens = lens
        scene.render.filepath = str(PREVIEW / filename)
        bpy.ops.render.render(write_still=True)
        print("wrote", filename)

    night = TEX / "qwantani_night_puresky_2k.hdr"
    if night.exists():
        env.image = bpy.data.images.load(str(night))
        bg.inputs["Strength"].default_value = 0.55
    sun.energy = 0.15
    cam.location = (160, -1900, 340)
    target.location = (0, 300, 30)
    cam_data.lens = 32
    scene.render.filepath = str(PREVIEW / "preview_valley_night.png")
    bpy.ops.render.render(write_still=True)
    print("wrote preview_valley_night.png")


if __name__ == "__main__":
    main()
