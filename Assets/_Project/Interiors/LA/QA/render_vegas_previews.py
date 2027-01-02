#!/usr/bin/env python3
"""Headless Blender previews for Vegas interior lighting categories.

Renders one EEVEE still per kit category using CC0 ambientCG / Poly Haven maps
already in the repo. Output JPGs land in Assets/_Project/Interiors/LA/Docs/Renders/.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[5]
CC0 = ROOT / "Assets/_Project/Art/CC0"
OUT = ROOT / "Assets/_Project/Interiors/LA/Docs/Renders"

CATEGORIES = {
    "Bank": dict(wall="plaster", floor="marble", accent=(0.72, 0.58, 0.28), kelvin=4200, neon=False),
    "SyndicateBackroom": dict(wall="plaster_warm", floor="wood", accent=(0.45, 0.22, 0.12), kelvin=2700, neon=False),
    "Bar": dict(wall="brick", floor="wood", accent=(0.85, 0.55, 0.18), kelvin=2800, neon=True),
    "Restaurant": dict(wall="plaster_warm", floor="tile", accent=(0.55, 0.18, 0.12), kelvin=3000, neon=False),
    "Retail": dict(wall="plaster", floor="tile", accent=(0.25, 0.28, 0.32), kelvin=4000, neon=False),
    "Casino": dict(wall="plaster_warm", floor="carpet", accent=(0.78, 0.62, 0.22), kelvin=2900, neon=True),
    "Showroom": dict(wall="plaster", floor="wood", accent=(0.15, 0.12, 0.18), kelvin=3200, neon=True),
    "Buffet": dict(wall="plaster_warm", floor="tile", accent=(0.62, 0.38, 0.16), kelvin=3100, neon=False),
    "WeddingChapel": dict(wall="plaster", floor="wood", accent=(0.82, 0.74, 0.62), kelvin=3400, neon=False),
    "PawnShop": dict(wall="plaster_warm", floor="concrete", accent=(0.35, 0.32, 0.28), kelvin=3500, neon=True),
}

MAPS = {
    "plaster": CC0 / "PolyHaven/painted_plaster_wall",
    "plaster_warm": CC0 / "PolyHaven/clay_plaster",
    "brick": CC0 / "PolyHaven/brick_wall_001",
    "tile": CC0 / "PolyHaven/terracotta_floor_tiles",
    "concrete": CC0 / "PolyHaven/brushed_concrete",
    "marble": CC0 / "ambientCG/Plaster007",
    "wood": CC0 / "ambientCG/Plaster001",
    "carpet": CC0 / "ambientCG/Concrete034",
    "metal": CC0 / "ambientCG/Metal009",
}


def kelvin_rgb(kelvin: float) -> tuple[float, float, float]:
    t = kelvin / 100.0
    if t <= 66:
        r = 1.0
        g = max(0.0, min(1.0, 0.3900815787690196 * math.log(t) - 0.6318414437886275))
    else:
        r = max(0.0, min(1.0, 1.292936186062745 * ((t - 60) ** -0.1332047592)))
        g = max(0.0, min(1.0, 1.129890860895294 * ((t - 60) ** -0.0755148492)))
    if t >= 66:
        b = 1.0
    elif t <= 19:
        b = 0.0
    else:
        b = max(0.0, min(1.0, 0.543206789110196 * math.log(t - 10) - 1.19625408914))
    return (r, g, b)


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 82
    scene.render.film_transparent = False
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = True
        if hasattr(scene.eevee, "bloom_intensity"):
            scene.eevee.bloom_intensity = 0.18
    world = bpy.data.worlds.new("InteriorWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.08, 0.06, 0.045, 1)
    bg.inputs[1].default_value = 0.55
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.35


def find_map(folder: Path, token: str) -> Path | None:
    if not folder.exists():
        return None
    hits = sorted(folder.glob(f"*{token}*"))
    return hits[0] if hits else None


def load_image(path: Path | None):
    if path is None or not path.exists() or path.stat().st_size < 200:
        return None
    return bpy.data.images.load(str(path))


def pbr_material(name: str, folder: Path, tint=(1, 1, 1), metallic=0.0, emit=0.0, emit_color=(1, 0.85, 0.55)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    texcoord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (2.4, 2.4, 2.4)
    links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])

    albedo = load_image(find_map(folder, "Albedo") or find_map(folder, "Color"))
    normal = load_image(find_map(folder, "Normal"))
    rough = load_image(find_map(folder, "Roughness"))
    ao = load_image(find_map(folder, "AO"))

    color_out = None
    if albedo:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = albedo
        links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*tint, 1)
        links.new(tex.outputs["Color"], mix.inputs["A"])
        color_out = mix.outputs["Result"]
        if ao:
            ao_tex = nodes.new("ShaderNodeTexImage")
            ao_tex.image = ao
            links.new(mapping.outputs["Vector"], ao_tex.inputs["Vector"])
            ao_mix = nodes.new("ShaderNodeMix")
            ao_mix.data_type = "RGBA"
            ao_mix.blend_type = "MULTIPLY"
            ao_mix.inputs["Factor"].default_value = 0.65
            links.new(color_out, ao_mix.inputs["A"])
            links.new(ao_tex.outputs["Color"], ao_mix.inputs["B"])
            color_out = ao_mix.outputs["Result"]
        links.new(color_out, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*tint, 1)

    if rough:
        rtex = nodes.new("ShaderNodeTexImage")
        rtex.image = rough
        rtex.image.colorspace_settings.name = "Non-Color"
        links.new(mapping.outputs["Vector"], rtex.inputs["Vector"])
        links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.48

    if normal:
        ntex = nodes.new("ShaderNodeTexImage")
        ntex.image = normal
        ntex.image.colorspace_settings.name = "Non-Color"
        links.new(mapping.outputs["Vector"], ntex.inputs["Vector"])
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.85
        links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = metallic
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit_color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    elif "Emission" in bsdf.inputs:
        bsdf.inputs["Emission"].default_value = (*emit_color, 1)

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_cube(name, loc, scale, mat, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    obj.data.materials.append(mat)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def add_light(name, loc, kelvin, energy, size=0.35):
    light = bpy.data.lights.new(name, "AREA")
    light.energy = energy
    light.size = size
    light.color = kelvin_rgb(kelvin)
    obj = bpy.data.objects.new(name, light)
    obj.location = loc
    obj.rotation_euler = (0, 0, 0)
    bpy.context.collection.objects.link(obj)
    return obj


def build_room(category: str, spec: dict) -> None:
    wall = pbr_material(f"{category}_Wall", MAPS[spec["wall"]], tint=(0.96, 0.93, 0.88))
    floor = pbr_material(f"{category}_Floor", MAPS[spec["floor"]], tint=(0.92, 0.88, 0.82))
    trim = pbr_material(f"{category}_Trim", MAPS["wood"], tint=spec["accent"], metallic=0.15)
    metal = pbr_material(f"{category}_Metal", MAPS["metal"], tint=(0.85, 0.82, 0.75), metallic=0.9)
    emit = pbr_material(
        f"{category}_Emit",
        MAPS["plaster"],
        tint=(1, 0.92, 0.75),
        emit=2.4 if spec["neon"] else 1.2,
        emit_color=kelvin_rgb(spec["kelvin"]),
    )

    # Room shell with real thickness.
    add_cube("Floor", (0, 0, -0.06), (4.2, 5.4, 0.06), floor, 0.01)
    add_cube("Ceiling", (0, 0, 3.28), (4.2, 5.4, 0.08), wall, 0.01)
    add_cube("Wall_L", (-4.15, 0, 1.6), (0.08, 5.4, 1.68), wall, 0.012)
    add_cube("Wall_R", (4.15, 0, 1.6), (0.08, 5.4, 1.68), wall, 0.012)
    add_cube("Wall_Back", (0, 5.32, 1.6), (4.2, 0.08, 1.68), wall, 0.012)
    add_cube("Wall_FrontL", (-2.55, -5.32, 1.6), (1.55, 0.08, 1.68), wall, 0.012)
    add_cube("Wall_FrontR", (2.55, -5.32, 1.6), (1.55, 0.08, 1.68), wall, 0.012)
    add_cube("DoorHeader", (0, -5.32, 2.95), (1.25, 0.1, 0.28), trim, 0.02)

    # Baseboards, crown, coffers.
    add_cube("Base_L", (-4.02, 0, 0.08), (0.04, 5.3, 0.08), trim, 0.012)
    add_cube("Base_R", (4.02, 0, 0.08), (0.04, 5.3, 0.08), trim, 0.012)
    add_cube("Crown_L", (-4.02, 0, 3.12), (0.05, 5.3, 0.07), trim, 0.015)
    add_cube("Crown_R", (4.02, 0, 3.12), (0.05, 5.3, 0.07), trim, 0.015)
    for i, y in enumerate((-3.2, -1.0, 1.2, 3.4)):
        add_cube(f"CofferX_{i}", (0, y, 3.16), (3.9, 0.06, 0.05), trim, 0.01)
    for i, x in enumerate((-2.4, 0.0, 2.4)):
        add_cube(f"CofferY_{i}", (x, 0, 3.16), (0.06, 5.1, 0.05), trim, 0.01)
        add_cube(f"Soffit_{i}", (x, 0.2, 3.08), (0.18, 4.6, 0.03), emit, 0.005)

    # Thick counter with edge profile.
    add_cube("Counter", (0, 2.4, 0.52), (1.7, 0.42, 0.52), trim, 0.03)
    add_cube("CounterTop", (0, 2.4, 1.06), (1.78, 0.48, 0.04), metal, 0.012)

    if category == "Casino":
        for i, x in enumerate((-2.6, -1.7, 1.7, 2.6)):
            add_cube(f"Slot_{i}", (x, 0.4, 0.85), (0.32, 0.28, 0.85), metal, 0.02)
            add_cube(f"SlotScreen_{i}", (x, 0.14, 1.15), (0.24, 0.03, 0.28), emit, 0.004)
        add_cube("FeltTable", (0, -0.6, 0.46), (1.3, 0.7, 0.08), pbr_material("Felt", MAPS["carpet"], tint=(0.08, 0.28, 0.14)), 0.02)
    elif category == "Showroom":
        add_cube("Stage", (0, 3.6, 0.22), (2.6, 1.1, 0.22), trim, 0.02)
        add_cube("StageWash", (0, 3.4, 2.9), (1.8, 0.08, 0.04), emit, 0.004)
    elif category == "PawnShop":
        add_cube("Case", (0, 1.2, 0.7), (1.5, 0.35, 0.7), metal, 0.015)
        add_cube("Glass", (0, 1.2, 1.15), (1.48, 0.32, 0.02), pbr_material("Glass", MAPS["plaster"], tint=(0.7, 0.8, 0.85)), 0.004)
    elif category == "WeddingChapel":
        for i, y in enumerate((-1.6, -0.4, 0.8)):
            add_cube(f"PewL_{i}", (-1.5, y, 0.28), (0.9, 0.22, 0.28), trim, 0.02)
            add_cube(f"PewR_{i}", (1.5, y, 0.28), (0.9, 0.22, 0.28), trim, 0.02)
    elif category == "Bank":
        add_cube("TellerGlass", (0, 2.05, 1.45), (1.6, 0.03, 0.4), metal, 0.004)
    elif category == "Buffet":
        add_cube("HeatLamp", (0, 2.4, 1.7), (1.4, 0.08, 0.04), emit, 0.004)

    # Lighting: warm pools, no flat ambient wash.
    add_light("Key", (0.0, -0.4, 2.95), spec["kelvin"], 900, 1.8)
    add_light("CounterPool", (0.0, 2.3, 2.55), spec["kelvin"] - 200, 520, 0.9)
    add_light("DoorFill", (0.0, -3.6, 2.4), spec["kelvin"] + 200, 340, 1.1)
    add_light("WallWashL", (-3.2, 0.4, 2.3), spec["kelvin"], 220, 0.8)
    add_light("WallWashR", (3.2, 0.4, 2.3), spec["kelvin"], 220, 0.8)
    if spec["neon"]:
        add_light("Neon", (2.8, 1.6, 2.2), 2400, 180, 0.45)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 24
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    cam.location = (1.55, -4.15, 1.72)
    direction = Vector((0.0, 1.4, 1.15)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam


def render_category(category: str, spec: dict) -> Path:
    reset_scene()
    build_room(category, spec)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"LV_Preview_{category}.jpg"
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for category, spec in CATEGORIES.items():
        path = render_category(category, spec)
        print(f"RENDERED {path} {path.stat().st_size}")


if __name__ == "__main__":
    main()
