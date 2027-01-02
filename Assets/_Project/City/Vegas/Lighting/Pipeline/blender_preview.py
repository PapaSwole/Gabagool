#!/usr/bin/env python3
"""Blender CLI previews of the Vegas day and night lighting look."""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
# blender_preview.py -> Pipeline, Lighting, Vegas, City, _Project, Assets, Gabagool
ROOT = Path(__file__).resolve().parents[6]
LIGHTING = ROOT / "Assets/_Project/City/Vegas/Lighting"
PREVIEW = LIGHTING / "Previews"
HDRI = LIGHTING / "Hdri"
STUCCO = LIGHTING / "Previews/textures/white_stucco_Albedo.jpg"
METAL = LIGHTING / "Previews/textures/Metal009_Albedo.jpg"
CONCRETE = LIGHTING / "Previews/textures/brushed_concrete_Albedo.jpg"


def main() -> None:
    import bpy

    PREVIEW.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"

    build_street()
    cam = add_camera()
    scene.camera = cam

    renders = [
        ("day", HDRI / "syferfontein_1d_clear_puresky_2k.hdr", 1.25, (1.0, 0.96, 0.88), 5.0, False),
        ("golden", HDRI / "qwantani_sunset_puresky_2k.hdr", 1.15, (1.0, 0.86, 0.68), 2.8, False),
        ("night", HDRI / "qwantani_night_puresky_2k.hdr", 0.22, (0.35, 0.42, 0.85), 0.08, True),
    ]
    for name, hdri, strength, tint, sun_energy, neon in renders:
        clear_lights()
        setup_world(hdri, strength, tint)
        setup_sun(sun_energy, night=neon)
        set_neon(neon)
        scene.render.filepath = str(PREVIEW / f"vegas_lighting_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("wrote", scene.render.filepath)


def build_street() -> None:
    import bpy

    bpy.ops.mesh.primitive_plane_add(size=180, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = "StripRoad"
    assign_tex(ground, CONCRETE if CONCRETE.exists() else STUCCO, scale=18.0, roughness=0.72)

    specs = [
        (-22, 18, 16, 14, 48, STUCCO, False),
        (22, 20, 18, 16, 64, METAL, True),
        (-24, 42, 20, 16, 78, STUCCO, False),
        (24, 46, 22, 18, 96, METAL, True),
        (-20, 70, 14, 14, 42, STUCCO, False),
        (26, 74, 24, 18, 110, METAL, True),
        (0, 108, 32, 12, 28, STUCCO, False),
        (-28, 96, 16, 14, 54, STUCCO, False),
        (28, 100, 18, 16, 72, METAL, True),
    ]
    for i, (x, y, sx, sy, h, tex, gold) in enumerate(specs):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h * 0.5))
        obj = bpy.context.object
        obj.name = f"Tower_{i}"
        obj.scale = (sx, sy, h)
        assign_tex(obj, tex if tex.exists() else STUCCO, scale=6.0, roughness=0.18 if gold else 0.55, metallic=0.85 if gold else 0.04)
        add_windows(obj, gold)
        add_neon(obj, i)


def add_windows(tower, gold: bool) -> None:
    import bpy

    bpy.ops.mesh.primitive_cube_add(size=1, location=tower.location)
    glass = bpy.context.object
    glass.name = tower.name + "_Glass"
    glass.scale = (tower.scale[0] * 1.01, tower.scale[1] * 1.01, tower.scale[2] * 0.92)
    mat = bpy.data.materials.new(glass.name + "_Mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    if gold:
        bsdf.inputs["Base Color"].default_value = (0.72, 0.55, 0.22, 1)
        bsdf.inputs["Metallic"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.08
    else:
        bsdf.inputs["Base Color"].default_value = (0.18, 0.28, 0.38, 1)
        bsdf.inputs["Metallic"].default_value = 0.15
        bsdf.inputs["Roughness"].default_value = 0.06
        bsdf.inputs["Transmission Weight"].default_value = 0.35
    glass.data.materials.append(mat)


def add_neon(tower, index: int) -> None:
    import bpy

    bpy.ops.mesh.primitive_cube_add(size=1, location=(tower.location.x, tower.location.y - tower.scale[1] * 0.52, 8.0))
    neon = bpy.context.object
    neon.name = f"Neon_{index}"
    neon.scale = (tower.scale[0] * 0.7, 0.18, 1.4)
    mat = bpy.data.materials.new(neon.name + "_Mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    colors = [(1.0, 0.15, 0.45, 1), (0.15, 0.85, 1.0, 1), (1.0, 0.82, 0.2, 1), (0.55, 0.2, 1.0, 1)]
    color = colors[index % len(colors)]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = 0.0
    neon.data.materials.append(mat)


def set_neon(enabled: bool) -> None:
    import bpy

    for mat in bpy.data.materials:
        if not mat.name.endswith("_Mat") or "Neon_" not in mat.name:
            continue
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Emission Strength"].default_value = 28.0 if enabled else 0.15


def assign_tex(obj, path: Path, scale: float, roughness: float, metallic: float = 0.0) -> None:
    import bpy

    mat = bpy.data.materials.new(obj.name + "_PBR")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if path.exists():
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(path))
        mapping = nodes.new("ShaderNodeMapping")
        coord = nodes.new("ShaderNodeTexCoord")
        mapping.inputs["Scale"].default_value = (scale, scale, scale)
        links.new(coord.outputs["UV"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    obj.data.materials.append(mat)


def setup_world(hdri: Path, strength: float, tint) -> None:
    import bpy

    world = bpy.data.worlds.new("VegasWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    env = nodes.new("ShaderNodeTexEnvironment")
    if hdri.exists():
        env.image = bpy.data.images.load(str(hdri))
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    bg.inputs["Color"].default_value = (tint[0], tint[1], tint[2], 1)
    out = nodes.new("ShaderNodeOutputWorld")
    if hdri.exists():
        links.new(env.outputs["Color"], bg.inputs["Color"])
    links.new(bg.outputs["Background"], out.inputs["Surface"])


def clear_lights() -> None:
    import bpy

    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)


def setup_sun(energy: float, night: bool) -> None:
    import bpy

    light_data = bpy.data.lights.new("Sun", "SUN")
    light_data.energy = energy
    light_data.angle = math.radians(1.2)
    light_data.color = (0.55, 0.62, 1.0) if night else (1.0, 0.95, 0.86)
    light = bpy.data.objects.new("Sun", light_data)
    bpy.context.collection.objects.link(light)
    light.rotation_euler = (math.radians(18 if night else 48), math.radians(20), math.radians(-30))


def add_camera():
    import bpy

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 28
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (0.0, -62.0, 16.0)
    cam.rotation_euler = (math.radians(88.0), 0.0, 0.0)
    cam.data.lens = 24
    return cam


if __name__ == "__main__":
    # When launched with blender --python, bpy is already imported by Blender.
    if "bpy" in sys.modules or True:
        try:
            import bpy  # noqa: F401
        except ImportError:
            print("Run with: blender -b -P blender_preview.py")
            raise SystemExit(1)
        main()
