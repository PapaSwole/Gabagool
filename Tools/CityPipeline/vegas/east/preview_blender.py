#!/usr/bin/env python3
"""Render Eastside facade kits from the same LOD0 meshes the city emit uses."""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parents[1]
ROOT = HERE.parents[3]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(PIPELINE / "FabioBot11_Facade"))

OUT = ROOT / "Assets/_Project/City/Vegas/Eastside/Previews"
MESH_DIR = Path("/tmp/vegas_east/preview_meshes")
TEX = {
    "wall": ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg",
    "wall_n": ROOT / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Normal.jpg",
    "street": ROOT / "Assets/_Project/Art/CC0/PolyHaven/worn_asphalt/worn_asphalt_Albedo.jpg",
}


def export_kits() -> list[tuple[str, Path, tuple[float, float, float]]]:
    from geom import MeshBuf
    from FabioBot11_Facade import params_for
    from build import build_facade_mesh

    MESH_DIR.mkdir(parents=True, exist_ok=True)
    kits = [
        ("ranch", "residential", 11.0, 8.5, 4.6, False),
        ("strip_mall", "strip_mall", 18.0, 10.0, 6.8, True),
        ("apartments", "midcentury", 14.0, 11.0, 13.5, False),
        ("resort", "resort", 22.0, 16.0, 18.0, True),
    ]
    written = []
    x = -28.0
    for name, preset, w, d, h, enterable in kits:
        building = {
            "id": name,
            "width": w,
            "depth": d,
            "height": h,
            "stories": max(1, int(round(h / 3.3))),
            "enterable": enterable,
            "archetype": "commercial" if enterable else "residential",
            "seed": 17,
        }
        mesh = build_facade_mesh(building, 0, params_for(preset), 2.4, 2.8)
        # Parapet and HVAC so the preview matches the emit roof kit.
        mesh.add_box("trim", 0.0, h + 0.35, 0.0, w + 0.15, 0.7, d + 0.15, uv_scale=2.0)
        mesh.add_box("metal", 0.6, h + 1.15, 0.3, 1.8, 1.1, 1.4, uv_scale=1.0)
        if name == "resort":
            mesh.add_box("glass", 0.0, h * 0.7, 0.0, 6.0, h * 0.85, 7.0, uv_scale=2.0)
            mesh.add_box("metal", 0.0, 4.2, -d * 0.5 - 3.0, 14.0, 0.4, 6.0, uv_scale=1.5)
        rel = MESH_DIR / f"{name}.obj"
        # MeshBuf.write_obj writes under repo ROOT. Write a local OBJ instead.
        write_local_obj(mesh, rel)
        written.append((name, rel, (x, 0.0, 0.0)))
        x += w + 8.0
    return written


def write_local_obj(mesh, path: Path) -> None:
    lines = ["# preview\n"]
    v_off = 1
    for mat, group in mesh.groups.items():
        if not group["f"]:
            continue
        lines.append(f"g {mat}\nusemtl {mat}\n")
        for vx, vy, vz in group["v"]:
            lines.append(f"v {vx:.4f} {vy:.4f} {vz:.4f}\n")
        for a, b, c in group["f"]:
            lines.append(f"f {a + v_off} {b + v_off} {c + v_off}\n")
        v_off += len(group["v"])
    path.write_text("".join(lines))


def render(kits) -> None:
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    OUT.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(OUT / "eastside_facade_kits.png")
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("DesertSky")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.62, 0.74, 0.90, 1)
    bg.inputs[1].default_value = 1.1

    def principled(name, color, rough, metal=0.0, tex=None):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if tex and Path(tex).exists() and Path(tex).stat().st_size > 200:
            img = bpy.data.images.load(str(tex))
            node = mat.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = img
            mat.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
        return mat

    mats = {
        "wall": principled("Stucco", (0.78, 0.68, 0.52), 0.62, tex=TEX["wall"]),
        "trim": principled("Trim", (0.55, 0.48, 0.40), 0.5),
        "glass": principled("Glass", (0.25, 0.38, 0.46), 0.06, 0.2),
        "metal": principled("Metal", (0.45, 0.45, 0.46), 0.35, 0.8),
        "roof": principled("Roof", (0.28, 0.24, 0.22), 0.8),
        "interior": principled("Interior", (0.15, 0.12, 0.1), 0.7),
        "street": principled("Asphalt", (0.1, 0.1, 0.1), 0.85, tex=TEX["street"]),
    }

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.scale = (90, 40, 1)
    ground.data.materials.append(mats["street"])

    for name, path, loc in kits:
        bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Z", up_axis="Y")
        obj = bpy.context.selected_objects[0]
        obj.location = loc
        for slot in obj.material_slots:
            key = (slot.material.name if slot.material else "wall").split(".")[0]
            slot.material = mats.get(key, mats["wall"])
        if not obj.material_slots:
            obj.data.materials.append(mats["wall"])

    bpy.ops.object.light_add(type="SUN", location=(10, -20, 30))
    sun = bpy.context.active_object
    sun.data.energy = 5.0
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    bpy.ops.object.camera_add(location=(4, -42, 14), rotation=(math.radians(74), 0, 0))
    scene.camera = bpy.context.active_object
    bpy.ops.render.render(write_still=True)
    print(f"wrote {scene.render.filepath}")


if __name__ == "__main__":
    kits = export_kits()
    render(kits)
