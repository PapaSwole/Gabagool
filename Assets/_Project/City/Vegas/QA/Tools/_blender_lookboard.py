"""Blender scene: six PBR swatches for the Vegas QA look-board."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy


def argv_after_dash():
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1 :]
    return []


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_image(path: Path):
    if not path.exists():
        return None
    return bpy.data.images.load(str(path))


def make_mat(name: str, albedo: Path, normal: Path | None, rough: Path | None, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    out.location = (480, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    img = load_image(albedo)
    if img:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (-280, 120)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal and normal.exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = load_image(normal)
        ntex.image.colorspace_settings.name = "Non-Color"
        ntex.location = (-280, -80)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-40, -80)
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if rough and rough.exists():
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.image = load_image(rough)
        rtex.image.colorspace_settings.name = "Non-Color"
        rtex.location = (-280, -280)
        nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def add_plane(name, loc, mat, size=1.6):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size, size, 0.08)
    obj.data.materials.append(mat)
    return obj


def main():
    args = argv_after_dash()
    root = Path(args[0])
    out = Path(args[1])
    reset()

    swatches = [
        (
            "StuccoSand",
            root / "Assets/_Project/Art/FabioPbrWeathered/Textures/StuccoSand_Albedo.jpg",
            root / "Assets/_Project/Art/FabioPbrWeathered/Textures/StuccoSand_Normal.jpg",
            None,
            0.0,
        ),
        (
            "WhiteStucco",
            root / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg",
            root / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Normal.jpg",
            root / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Roughness.jpg",
            0.0,
        ),
        (
            "Concrete",
            root / "Assets/_Project/Art/CC0/ambientCG/Concrete034/Concrete034_Albedo.jpg",
            root / "Assets/_Project/Art/CC0/ambientCG/Concrete034/Concrete034_Normal.jpg",
            root / "Assets/_Project/Art/CC0/ambientCG/Concrete034/Concrete034_Roughness.jpg",
            0.0,
        ),
        (
            "Plaster",
            root / "Assets/_Project/Art/CC0/ambientCG/Plaster001/Plaster001_Albedo.jpg",
            root / "Assets/_Project/Art/CC0/ambientCG/Plaster001/Plaster001_Normal.jpg",
            root / "Assets/_Project/Art/CC0/ambientCG/Plaster001/Plaster001_Roughness.jpg",
            0.0,
        ),
        (
            "Metal",
            root / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg",
            root / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Normal.jpg",
            root / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Roughness.jpg",
            0.85,
        ),
        (
            "GlassCurtain",
            root / "Assets/_Project/Art/FabioPbrWeathered/Textures/GlassCurtain_Albedo.jpg",
            root / "Assets/_Project/Art/FabioPbrWeathered/Textures/GlassCurtain_Normal.jpg",
            None,
            0.15,
        ),
    ]

    # Fall back to any existing albedo if a Poly Haven path differs.
    resolved = []
    for name, albedo, normal, rough, metal in swatches:
        if not albedo.exists():
            matches = list((root / "Assets/_Project/Art").rglob(albedo.name))
            if matches:
                albedo = matches[0]
                if normal:
                    nmatch = list(albedo.parent.glob("*Normal*"))
                    normal = nmatch[0] if nmatch else normal
        resolved.append((name, albedo, normal, rough, metal))

    for i, (name, albedo, normal, rough, metal) in enumerate(resolved):
        col = i % 3
        row = i // 3
        mat = make_mat(name, albedo, normal, rough, metal)
        add_plane(name, ((col - 1) * 2.0, (0.5 - row) * 2.0, 0.0), mat)

    # Ground
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.12))
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("DesertGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.36, 0.24, 1)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    ground.data.materials.append(gmat)

    # Sun + fill, desert dusk
    bpy.ops.object.light_add(type="SUN", location=(4, -6, 8))
    sun = bpy.context.active_object
    sun.data.energy = 4.5
    sun.data.angle = math.radians(3.5)
    sun.rotation_euler = (math.radians(48), math.radians(15), math.radians(35))
    bpy.ops.object.light_add(type="AREA", location=(-4, 3, 5))
    fill = bpy.context.active_object
    fill.data.energy = 250
    fill.data.size = 6

    world = bpy.data.worlds.new("VegasWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.55, 0.62, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.6

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (0.0, -7.4, 4.6)
    cam.rotation_euler = (math.radians(62), 0, 0)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.filepath = str(out)
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
