#!/usr/bin/env python3
"""Blender CLI previews of transit kits using the same CC0 textures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRANSIT = HERE.parent
REPO = TRANSIT.parents[4]
MESH = TRANSIT / "Meshes"
OUT = TRANSIT / "Previews"
HDRI = REPO / "Assets/_Project/Art/CC0/PolyHaven/qwantani_sunset_puresky/qwantani_sunset_puresky_2k.hdr"

TEX = {
    "M_Transit_Concrete": REPO / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg",
    "M_Transit_Steel": REPO / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg",
    "M_Transit_PaintedSteel": REPO / "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Albedo.jpg",
    "M_Transit_Stucco": REPO / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Albedo.jpg",
    "M_Transit_Deck": REPO / "Assets/_Project/Art/CC0/PolyHaven/concrete_pavement/concrete_pavement_Albedo.jpg",
    "M_Transit_Travertine": REPO / "Assets/_Project/Art/CC0/PolyHaven/terracotta_floor_tiles/terracotta_floor_tiles_Albedo.jpg",
    "M_Transit_Glass": REPO / "Assets/_Project/Art/CC0/PolyHaven/clay_plaster/clay_plaster_Albedo.jpg",
    "M_Transit_GoldGlass": REPO / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg",
    "M_Transit_Bronze": REPO / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg",
    "M_Transit_Neon": REPO / "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Albedo.jpg",
    "M_Transit_Dark": REPO / "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Albedo.jpg",
}
NRM = {
    "M_Transit_Concrete": REPO / "Assets/_Project/Art/CC0/PolyHaven/brushed_concrete/brushed_concrete_Normal.jpg",
    "M_Transit_Steel": REPO / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Normal.jpg",
    "M_Transit_PaintedSteel": REPO / "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Normal.jpg",
    "M_Transit_Stucco": REPO / "Assets/_Project/Art/CC0/PolyHaven/white_stucco/white_stucco_Normal.jpg",
    "M_Transit_Deck": REPO / "Assets/_Project/Art/CC0/PolyHaven/concrete_pavement/concrete_pavement_Normal.jpg",
    "M_Transit_Travertine": REPO / "Assets/_Project/Art/CC0/PolyHaven/terracotta_floor_tiles/terracotta_floor_tiles_Normal.jpg",
    "M_Transit_Glass": REPO / "Assets/_Project/Art/CC0/PolyHaven/clay_plaster/clay_plaster_Normal.jpg",
    "M_Transit_GoldGlass": REPO / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Normal.jpg",
    "M_Transit_Bronze": REPO / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Normal.jpg",
    "M_Transit_Neon": REPO / "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Normal.jpg",
    "M_Transit_Dark": REPO / "Assets/_Project/Art/CC0/PolyHaven/painted_plaster_wall/painted_plaster_wall_Normal.jpg",
}

KITS = [
    ("station_LOD0", "preview_monorail_station.png", 28),
    ("bridge_LOD0", "preview_ped_bridge.png", 18),
    ("loop_LOD0", "preview_loop_portal.png", 14),
    ("deuce_LOD0", "preview_deuce_shelter.png", 8),
    ("column_LOD0", "preview_monorail_column.png", 12),
    ("train_LOD0", "preview_monorail_train.png", 22),
]


def run() -> None:
    import bpy

    OUT.mkdir(parents=True, exist_ok=True)
    for obj_name, png_name, dist in KITS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 32
        scene.cycles.use_denoising = False
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.render.filepath = str(OUT / png_name)
        scene.render.image_settings.file_format = "PNG"

        world = bpy.data.worlds.new("World")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        bg = nt.nodes.new("ShaderNodeBackground")
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        out = nt.nodes.new("ShaderNodeOutputWorld")
        if HDRI.exists():
            env.image = bpy.data.images.load(str(HDRI))
        bg.inputs["Strength"].default_value = 1.0
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

        obj_path = MESH / f"{obj_name}.obj"
        bpy.ops.wm.obj_import(filepath=str(obj_path), forward_axis="Z", up_axis="Y")
        meshes = [o for o in scene.objects if o.type == "MESH"]
        for obj in meshes:
            for slot in obj.material_slots:
                mat = slot.material
                if mat is None:
                    continue
                mat.use_nodes = True
                nodes = mat.node_tree.nodes
                links = mat.node_tree.links
                nodes.clear()
                out_n = nodes.new("ShaderNodeOutputMaterial")
                bsdf = nodes.new("ShaderNodeBsdfPrincipled")
                tex = nodes.new("ShaderNodeTexImage")
                ntex = nodes.new("ShaderNodeTexImage")
                nmap = nodes.new("ShaderNodeNormalMap")
                alb = TEX.get(mat.name)
                nrm = NRM.get(mat.name)
                if alb and alb.exists():
                    tex.image = bpy.data.images.load(str(alb))
                    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                if nrm and nrm.exists():
                    ntex.image = bpy.data.images.load(str(nrm))
                    ntex.image.colorspace_settings.name = "Non-Color"
                    links.new(ntex.outputs["Color"], nmap.inputs["Color"])
                    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
                if "Glass" in mat.name:
                    bsdf.inputs["Roughness"].default_value = 0.08
                    bsdf.inputs["Metallic"].default_value = 0.15
                    if "Transmission Weight" in bsdf.inputs:
                        bsdf.inputs["Transmission Weight"].default_value = 0.65
                elif "Steel" in mat.name or "Bronze" in mat.name or "Gold" in mat.name:
                    bsdf.inputs["Metallic"].default_value = 0.85
                    bsdf.inputs["Roughness"].default_value = 0.35
                else:
                    bsdf.inputs["Roughness"].default_value = 0.55
                links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

        # Ground plane
        bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
        ground = bpy.context.active_object
        gmat = bpy.data.materials.new("Ground")
        gmat.use_nodes = True
        ground.data.materials.append(gmat)

        cam_data = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.location = (dist * 0.85, -dist, dist * 0.45)
        cam.rotation_euler = (math.radians(68), 0, math.radians(38))

        sun = bpy.data.lights.new("Sun", "SUN")
        sun.energy = 4.0
        sun_obj = bpy.data.objects.new("Sun", sun)
        scene.collection.objects.link(sun_obj)
        sun_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(30))

        bpy.ops.render.render(write_still=True)
        print("wrote", OUT / png_name)


if __name__ == "__main__":
    run()
