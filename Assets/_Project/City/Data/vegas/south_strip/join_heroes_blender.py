#!/usr/bin/env python3
"""Join each South Strip hero OBJ into one Unity mesh and drop the preview ground."""

from __future__ import annotations

import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[6]
HERO = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Heroes"
NAMES = [
    "luxor",
    "mandalay_bay",
    "excalibur",
    "nyny",
    "mgm_grand",
    "tropicana",
    "welcome_sign",
    "allegiant_stadium",
    "tmobile_arena",
]


def join_one(name: str) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = HERO / f"{name}.obj"
    bpy.ops.wm.obj_import(filepath=str(src))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj.name != "Ground"]
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and obj.name == "Ground":
            bpy.data.objects.remove(obj, do_unlink=True)
    if not meshes:
        raise RuntimeError(f"no mesh in {src}")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    bpy.ops.wm.obj_export(filepath=str(src), export_materials=True, export_selected_objects=True)
    if hasattr(bpy.ops.export_scene, "gltf"):
        bpy.ops.export_scene.gltf(
            filepath=str(HERO / f"{name}.glb"),
            export_format="GLB",
            use_selection=True,
        )
    print("joined", name, "verts", len(joined.data.vertices), flush=True)


def main() -> None:
    only = None
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            only = args[0]
    for name in ([only] if only else NAMES):
        join_one(name)


if __name__ == "__main__":
    main()
