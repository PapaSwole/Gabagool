"""Blender Cycles/EEVEE preview of ambience dressing per kit category."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy

CATEGORIES = [
    ("Bank", (0.72, 0.62, 0.42), True, False),
    ("SyndicateBackroom", (0.45, 0.12, 0.10), True, False),
    ("Nightclub", (0.85, 0.15, 0.65), True, True),
    ("Bar", (0.95, 0.45, 0.12), True, True),
    ("Restaurant", (0.85, 0.28, 0.16), True, True),
    ("Retail", (0.15, 0.70, 0.85), True, True),
    ("Office", (0.70, 0.68, 0.55), True, False),
    ("Warehouse", (0.55, 0.52, 0.40), True, False),
    ("SupplyHub", (0.40, 0.55, 0.50), True, False),
    ("Casino", (0.95, 0.78, 0.22), True, True),
    ("Showroom", (0.90, 0.25, 0.55), True, True),
    ("Buffet", (0.95, 0.55, 0.18), True, True),
    ("WeddingChapel", (0.92, 0.86, 0.74), True, False),
    ("PawnShop", (0.85, 0.68, 0.22), True, True),
]


def argv_after_dash():
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1 :]
    return []


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_image(path: Path):
    if not path.exists():
        return None
    return bpy.data.images.load(str(path))


def pbr_material(name, albedo, normal, roughness, metallic=0.0, emit=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    out.location = (280, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    texcoord = nodes.new("ShaderNodeTexCoord")
    texcoord.location = (-820, 40)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-620, 40)
    mapping.inputs["Scale"].default_value = (3.5, 3.5, 3.5)
    links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])
    if albedo is not None:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = albedo
        tex.location = (-420, 120)
        links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal is not None:
        ntex = nodes.new("ShaderNodeTexImage")
        ntex.image = normal
        ntex.image.colorspace_settings.name = "Non-Color"
        ntex.location = (-420, -80)
        links.new(mapping.outputs["Vector"], ntex.inputs["Vector"])
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.location = (-180, -80)
        links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if roughness is not None:
        rtex = nodes.new("ShaderNodeTexImage")
        rtex.image = roughness
        rtex.image.colorspace_settings.name = "Non-Color"
        rtex.location = (-420, -280)
        links.new(mapping.outputs["Vector"], rtex.inputs["Vector"])
        links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metallic
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 8.0
    return mat


def add_cube(name, loc, scale, mat):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat is not None:
        obj.data.materials.append(mat)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()
    bevel = obj.modifiers.new("Bevel", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 2
    return obj


def add_cylinder(name, loc, scale, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat is not None:
        obj.data.materials.append(mat)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()
    return obj


def build_room(root: Path, category: str, neon_color, fan: bool, neon: bool):
    plaster_a = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Plaster007/Plaster007_Albedo.jpg")
    plaster_n = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Plaster007/Plaster007_Normal.jpg")
    plaster_r = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Plaster007/Plaster007_Roughness.jpg")
    brick_a = load_image(root / "Assets/_Project/Art/CC0/PolyHaven/brick_wall_001/brick_wall_001_Albedo.jpg")
    brick_n = load_image(root / "Assets/_Project/Art/CC0/PolyHaven/brick_wall_001/brick_wall_001_Normal.jpg")
    brick_r = load_image(root / "Assets/_Project/Art/CC0/PolyHaven/brick_wall_001/brick_wall_001_Roughness.jpg")
    conc_a = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Concrete034/Concrete034_Albedo.jpg")
    conc_n = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Concrete034/Concrete034_Normal.jpg")
    conc_r = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Concrete034/Concrete034_Roughness.jpg")
    metal_a = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Albedo.jpg")
    metal_n = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Normal.jpg")
    metal_r = load_image(root / "Assets/_Project/Art/CC0/ambientCG/Metal009/Metal009_Roughness.jpg")

    wall = pbr_material("Wall", brick_a or plaster_a, brick_n or plaster_n, brick_r or plaster_r)
    floor = pbr_material("Floor", brick_a or conc_a, brick_n or conc_n, brick_r or conc_r)
    ceil = pbr_material("Ceiling", plaster_a, plaster_n, plaster_r)
    metal = pbr_material("Metal", metal_a, metal_n, metal_r, metallic=0.92)
    neon_mat = pbr_material("Neon", None, None, None, emit=neon_color)
    cloth = pbr_material("Cloth", plaster_a, plaster_n, plaster_r)

    add_cube("Floor", (0, 0, 0), (5.0, 7.0, 0.06), floor)
    add_cube("Ceiling", (0, 0, 3.6), (5.0, 7.0, 0.05), ceil)
    add_cube("WallBack", (0, 7.0, 1.8), (5.0, 0.08, 1.8), wall)
    add_cube("WallL", (-5.0, 3.5, 1.8), (0.08, 3.5, 1.8), wall)
    add_cube("WallR", (5.0, 3.5, 1.8), (0.08, 3.5, 1.8), wall)
    add_cube("BaseL", (-4.88, 3.5, 0.08), (0.04, 3.5, 0.08), metal)
    add_cube("BaseR", (4.88, 3.5, 0.08), (0.04, 3.5, 0.08), metal)
    add_cube("Crown", (0, 6.88, 3.48), (4.9, 0.06, 0.08), ceil)
    add_cube("Counter", (0.0, 5.6, 0.52), (1.8, 0.38, 0.52), metal)
    add_cube("CounterTop", (0.0, 5.6, 1.06), (1.9, 0.42, 0.04), metal)

    if fan:
        add_cylinder("FanHub", (0, 3.4, 3.38), (0.12, 0.12, 0.04), metal)
        for i in range(4):
            ang = i * math.pi * 0.5
            add_cube(
                f"Blade{i}",
                (math.cos(ang) * 0.55, 3.4 + math.sin(ang) * 0.55, 3.36),
                (0.42, 0.07, 0.012),
                metal,
            )

    if neon:
        tube = add_cylinder("Neon", (3.6, 3.2, 2.35), (0.04, 0.04, 0.85), neon_mat, rot=(0, math.pi * 0.5, 0))
        add_cube("NeonHousing", (3.68, 3.2, 2.35), (0.05, 0.9, 0.08), metal)

    add_cube("Register", (1.15, 5.45, 1.18), (0.23, 0.18, 0.12), metal)

    # Staff / patron stand-ins with plaster cloth so the preview is not untextured.
    for i, (x, y) in enumerate(((-1.4, 5.9), (1.5, 5.9), (-1.6, 3.4), (1.7, 3.2), (-2.2, 2.2))):
        add_cylinder(f"Body{i}", (x, y, 0.9), (0.18, 0.18, 0.9), cloth)
        bpy.ops.mesh.primitive_uv_sphere_add(location=(x, y, 1.85))
        head = bpy.context.active_object
        head.scale = (0.12, 0.12, 0.14)
        head.data.materials.append(cloth)

    # Warm casino-grade lighting.
    bpy.ops.object.light_add(type="AREA", location=(0, 3.2, 3.35))
    key = bpy.context.active_object
    key.data.energy = 450
    key.data.color = (1.0, 0.82, 0.62)
    key.data.size = 2.4
    bpy.ops.object.light_add(type="POINT", location=(0, 5.4, 2.2))
    fill = bpy.context.active_object
    fill.data.energy = 80
    fill.data.color = (1.0, 0.74, 0.48)
    if neon:
        bpy.ops.object.light_add(type="POINT", location=(3.4, 3.2, 2.35))
        nlight = bpy.context.active_object
        nlight.data.energy = 40
        nlight.data.color = neon_color

    bpy.ops.object.camera_add(location=(0.1, 0.35, 1.55), rotation=(math.radians(78), 0.0, math.radians(1)))
    cam = bpy.context.active_object
    cam.data.lens = 28
    bpy.context.scene.camera = cam

    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.04, 0.03, 0.025, 1)
    bg.inputs[1].default_value = 0.4


def render_category(root: Path, out_dir: Path, category: str, neon_color, fan: bool, neon: bool):
    clear_scene()
    build_room(root, category, neon_color, fan, neon)
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 16
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 82
    scene.render.filepath = str(out_dir / f"ambience_{category}.jpg")
    bpy.ops.render.render(write_still=True)


def main():
    args = argv_after_dash()
    root = Path(args[0]) if args else Path.cwd()
    out_dir = Path(args[1]) if len(args) > 1 else root / "Assets/_Project/Interiors/LA/Docs/Renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    for category, color, fan, neon in CATEGORIES:
        print("Rendering", category)
        render_category(root, out_dir, category, color, fan, neon)


if __name__ == "__main__":
    main()
