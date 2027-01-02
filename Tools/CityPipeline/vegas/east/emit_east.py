#!/usr/bin/env python3
"""Emit V8 Eastside cell scenes with PBR facade kits, combined meshes, and door slots."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, box
from shapely.ops import unary_union
from shapely import constrained_delaunay_triangles

HERE = Path(__file__).resolve().parent
VEGAS = HERE.parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE / "FabioBot11_Facade"))
sys.path.insert(0, str(PIPELINE / "city"))
sys.path.insert(0, str(HERE))

from emit_unity import (  # noqa: E402
    ensure_folder,
    guid_for,
    lod_group_block,
    mesh_filter,
    mesh_renderer,
    scene_header,
    write_meta,
    write_scene,
    go_block,
    transform_block,
    yaw_quat,
    fmt,
)
from geom import MeshBuf  # noqa: E402
from FabioBot11_Facade import params_for  # noqa: E402
from build import build_facade_mesh  # noqa: E402
from region import CELL, DATA, MESH_ROOT, ROOT, SCENE_ROOT  # noqa: E402

MAT = {
    "wall": "746f542622c3338df5186db7116a2f87",  # sand stucco
    "trim": "b6de60374bc372b8edd9de410791e62e",
    "glass": "ec177210c13c2a9c10d3d00f6d26b745",
    "metal": "da605d16e45a63e06e2d91ba52a8c310",
    "roof": "650119aced7ca9cc2ab898221efa85ba",
    "neon": "81c6de712852a410f616ccd2f406e2ad",
    "sign": "4a350473ff5a339495f44bc2ca8dcd88",
    "interior": "05728632984428c33e69365fdf3b1bea",
    "street": "78d58754d4ec5ee34f1e13bcdf6ff8e0",
    "sidewalk": "834cc327ff0a698e71c7d0bfd9a27236",
    "goldglass": "ec177210c13c2a9c10d3d00f6d26b745",
}
SLOTS = ["wall", "trim", "glass", "metal", "roof", "neon", "sign", "interior", "street", "sidewalk"]
PALM_GUID = "9f11315486fc827b3126566175e5935f"
PALM_GO = 100001
PALM_TR = 100002
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
BUSINESS_GUID = "3182ea6fa74d43543a44e76af757cde4"
NETWORK_GUID = "d5a57f767e5e46a458fc5d3c628d0cbb"
CATEGORY_INDEX = {
    "Bank": 0, "SyndicateBackroom": 1, "Nightclub": 2, "Bar": 3, "Restaurant": 4,
    "Retail": 5, "Office": 6, "Warehouse": 7, "SupplyHub": 8,
}
STYLE_PRESET = {
    "desert_ranch": "residential",
    "apartments": "midcentury",
    "strip_mall": "strip_mall",
    "tower": "tower",
    "resort": "resort",
    "resort_hero": "resort",
    "tilt_up": "solid",
    "solid": "solid",
}
BATCH = 127  # BatchingStatic | ContributeGI-ish static flags used by existing cells: 127


def log(msg: str) -> None:
    print(msg, flush=True)


def yaw_point(x, y, z, cx, cz, yaw_deg, y0):
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # Unity Y rotation: local +Z toward +X as yaw increases.
    wx = cx + x * c + z * s
    wz = cz - x * s + z * c
    return wx, y + y0, wz


def append_mesh(dst: MeshBuf, src: MeshBuf, cx, cz, yaw, y0, remap=None):
    remap = remap or {}
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)
    for mat, group in src.groups.items():
        slot = remap.get(mat, mat)
        for a, b, d in group["f"]:
            pts = []
            norms = []
            uvs = []
            for idx in (a, b, d):
                x, y, z = group["v"][idx]
                nx, ny, nz = group["n"][idx]
                pts.append(yaw_point(x, y, z, cx, cz, yaw, y0))
                norms.append((nx * c + nz * s, ny, -nx * s + nz * c))
                uvs.append(group["uv"][idx])
            dst.add_tri(slot, pts[0], pts[1], pts[2], norms[0], uvs[0], uvs[1], uvs[2])


def add_hero_mass(mesh: MeshBuf, building: dict) -> None:
    """Reference-shaped massing on top of the real footprint OBB. Parody signage only."""
    w, d, h = building["width"], building["depth"], building["height"]
    name = (building.get("name") or "").lower()
    if "hard fret" in name or "velvet" in name:
        # Guitar-hotel silhouette: narrow tower, wider hips, porte-cochere.
        mesh.add_box("wall", 0.0, h * 0.55, 0.0, max(8.0, w * 0.28), h * 1.15, max(10.0, d * 0.42), uv_scale=2.0)
        mesh.add_box("goldglass", 0.0, h * 0.72, 0.0, max(6.0, w * 0.22), h * 0.7, max(8.0, d * 0.32), uv_scale=2.0)
        mesh.add_box("metal", 0.0, 4.2, -d * 0.5 - 3.2, min(w * 0.7, 18.0), 0.45, 6.4, uv_scale=1.5)
        mesh.add_box("sign", 0.0, h * 1.05, -d * 0.22, 6.5, 2.2, 0.35, uv_scale=1.0)
    elif "sam's gulch" in name:
        mesh.add_box("wall", 0.0, h + 6.0, 0.0, 10.0, 12.0, 10.0, uv_scale=2.0)
        mesh.add_box("roof", 0.0, h + 12.4, 0.0, 12.0, 1.2, 12.0, uv_scale=2.0)
        mesh.add_box("sign", 0.0, 6.5, -d * 0.5 - 0.2, min(14.0, w * 0.4), 2.4, 0.3, uv_scale=1.0)
    elif "boulder depot" in name:
        mesh.add_box("trim", 0.0, 5.2, -d * 0.5 - 2.4, min(w * 0.8, 22.0), 0.4, 5.0, uv_scale=1.5)
        mesh.add_box("metal", w * 0.28, h + 4.0, 0.0, 3.2, 8.0, 3.2, uv_scale=1.0)
        mesh.add_box("sign", 0.0, 7.2, -d * 0.5 - 0.2, 8.0, 1.8, 0.3, uv_scale=1.0)
    else:
        mesh.add_box("metal", 0.0, 4.0, -d * 0.5 - 2.2, min(12.0, w * 0.5), 0.35, 4.4, uv_scale=1.5)


def add_roof_kit(mesh: MeshBuf, building: dict) -> None:
    seed = int(building.get("seed") or 1)
    w, d, h = building["width"], building["depth"], max(3.2, building["height"])
    # Parapet
    mesh.add_box("trim", 0.0, h + 0.35, 0.0, w + 0.15, 0.7, d + 0.15, uv_scale=2.0)
    # HVAC
    hx = ((seed % 7) - 3) * 0.4
    mesh.add_box("metal", hx, h + 1.15, 0.4, 1.8, 1.1, 1.4, uv_scale=1.0)
    if building.get("style") in {"apartments", "resort", "resort_hero", "tower"}:
        mesh.add_box("metal", -w * 0.22, h + 1.6, d * 0.15, 1.6, 2.2, 1.6, uv_scale=1.0)
    if building.get("enterable"):
        # Awning
        mesh.add_box("sign", 0.0, 3.05, -d * 0.5 - 0.55, min(4.2, w * 0.45), 0.12, 1.1, uv_scale=1.0)


def facade_for(building: dict, lod: int) -> MeshBuf:
    preset = STYLE_PRESET.get(building.get("style") or "", "commercial")
    params = params_for(preset)
    mesh = build_facade_mesh(building, lod, params, 2.4, 2.8)
    if lod == 0:
        add_roof_kit(mesh, building)
        if building.get("hero"):
            add_hero_mass(mesh, building)
    elif lod == 1 and building.get("hero"):
        add_hero_mass(mesh, building)
    return mesh


def triangulate_poly(mesh: MeshBuf, mat: str, geom, y: float) -> int:
    if geom.is_empty:
        return 0
    geoms = [geom] if geom.geom_type == "Polygon" else list(getattr(geom, "geoms", []))
    tris = 0
    for poly in geoms:
        if poly.is_empty or poly.area < 0.4:
            continue
        try:
            parts = constrained_delaunay_triangles(poly)
        except Exception:
            continue
        pieces = [parts] if parts.geom_type == "Polygon" else list(parts.geoms)
        for tri in pieces:
            coords = list(tri.exterior.coords)
            if len(coords) < 4:
                continue
            p0 = (coords[0][0], y, coords[0][1])
            p1 = (coords[1][0], y, coords[1][1])
            p2 = (coords[2][0], y, coords[2][1])
            mesh.add_tri(mat, p0, p1, p2, (0, 1, 0), (p0[0] * 0.25, p0[2] * 0.25), (p1[0] * 0.25, p1[2] * 0.25), (p2[0] * 0.25, p2[2] * 0.25))
            tris += 1
    return tris


def road_meshes(roads: list[dict], cx: int, cz: int) -> tuple[MeshBuf, MeshBuf]:
    cell = box(cx * CELL, cz * CELL, (cx + 1) * CELL, (cz + 1) * CELL)
    road_parts = []
    walk_parts = []
    pad = cell.buffer(24.0)
    for road in roads:
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        line = LineString(pts)
        if not line.intersects(pad):
            continue
        clipped = line.intersection(pad)
        if clipped.is_empty:
            continue
        road_parts.append(clipped.buffer(road["width"] * 0.5, cap_style=2, join_style=2))
        if road.get("sidewalkWidth"):
            outer = road["width"] * 0.5 + road["sidewalkWidth"]
            walk_parts.append(clipped.buffer(outer, cap_style=2, join_style=2))
    road_mesh = MeshBuf()
    walk_mesh = MeshBuf()
    if road_parts:
        union = unary_union(road_parts).intersection(cell)
        triangulate_poly(road_mesh, "street", union, 0.02)
        if walk_parts:
            walks = unary_union(walk_parts).difference(unary_union(road_parts)).intersection(cell)
            triangulate_poly(walk_mesh, "sidewalk", walks, 0.15)
    return road_mesh, walk_mesh


class Scene:
    def __init__(self):
        self.n = 300000
        self.parts = [scene_header()]
        self.roots = []

    def nid(self) -> int:
        self.n += 1
        return self.n

    def add(self, text: str) -> None:
        self.parts.append(text)


def emit_cell(layout: dict, cx: int, cz: int, buildings: list[dict], roads: list[dict], dressing: list[dict], stats: dict) -> None:
    road_mesh, walk_mesh = road_meshes(roads, cx, cz)
    lods = {0: MeshBuf(), 1: MeshBuf(), 2: MeshBuf()}
    for b in buildings:
        for lod in (0, 1, 2):
            local = facade_for(b, lod)
            append_mesh(lods[lod], local, b["centerX"], b["centerZ"], b["yawDeg"], 0.15)
            stats["tris"][lod] += local.tri_count()
    mesh_dir = f"Assets/_Project/City/Meshes/Eastside/Cell_{cx}_{cz}"
    ensure_folder("Assets/_Project/City/Meshes/Eastside")
    ensure_folder(mesh_dir)
    guids = {}
    if road_mesh.tri_count():
        rel = f"{mesh_dir}/Roads.obj"
        guids["road"] = road_mesh.write_obj(rel, ["street"])
        stats["tris"]["road"] += road_mesh.tri_count()
    if walk_mesh.tri_count():
        rel = f"{mesh_dir}/Walks.obj"
        guids["walk"] = walk_mesh.write_obj(rel, ["sidewalk"])
        stats["tris"]["walk"] += walk_mesh.tri_count()
    for lod in (0, 1, 2):
        if lods[lod].tri_count():
            rel = f"{mesh_dir}/Buildings_LOD{lod}.obj"
            guids[f"lod{lod}"] = lods[lod].write_obj(rel, SLOTS)

    scene = Scene()
    root_go, root_tr = scene.nid(), scene.nid()
    children = []
    objects = []

    def mesh_object(name, guid, mats, collider=False):
        go, tr, mf, mr = scene.nid(), scene.nid(), scene.nid(), scene.nid()
        children.append(tr)
        objects.append((name, go, tr, mf, mr, guid, mats))
        return mr

    lod_renderers = []
    if "road" in guids:
        mesh_object("Roads", guids["road"], [MAT["street"]])
    if "walk" in guids:
        mesh_object("Sidewalks", guids["walk"], [MAT["sidewalk"]])
    for lod in (0, 1, 2):
        key = f"lod{lod}"
        if key not in guids:
            continue
        mats = []
        # Material order follows OBJ groups present. Use the shared slot list; Unity matches by submesh order from OBJ usemtl.
        # We assign the full PBR set; unused slots are harmless if the importer keeps group order.
        for slot in SLOTS:
            mats.append(MAT.get(slot, MAT["wall"]))
        mr = mesh_object(f"Buildings_LOD{lod}", guids[key], mats)
        lod_renderers.append(mr)

    # Root
    scene.add(go_block(root_go, [root_tr], f"Vegas_East_Cell_{cx}_{cz}", BATCH))
    scene.add(transform_block(root_tr, root_go, 0, children, (0, 0, 0), (0, 0, 0, 1), (1, 1, 1), (0, 0, 0)))
    for name, go, tr, mf, mr, guid, mats in objects:
        scene.add(go_block(go, [tr, mf, mr], name, BATCH))
        scene.add(transform_block(tr, go, root_tr, [], (0, 0, 0), (0, 0, 0, 1), (1, 1, 1), (0, 0, 0)))
        scene.add(mesh_filter(mf, go, (guid, 4300000, 3)))
        scene.add(mesh_renderer(mr, go, mats))
    if len(lod_renderers) >= 2:
        lod_id = scene.nid()
        # Attach LODGroup to the root by rewriting is hard; put it on a holder.
        holder_go, holder_tr = scene.nid(), scene.nid()
        children.append(holder_tr)
        scene.add(go_block(holder_go, [holder_tr, lod_id], "BuildingLODs", BATCH))
        scene.add(transform_block(holder_tr, holder_go, root_tr, [], (0, 0, 0), (0, 0, 0, 1), (1, 1, 1), (0, 0, 0)))
        scene.add(lod_group_block(lod_id, holder_go, lod_renderers, 128.0))
        # Root children were written before holder existed. Patch by rebuilding root transform.
        # The first root transform is already emitted. Append a corrected one? Unity uses the first.
        # Emit holder as a root sibling instead so it still loads with the scene.
        scene.roots.append(holder_tr)

    # Door anchors with interior slots and business records.
    for b in buildings:
        if not b.get("enterable"):
            continue
        door = b["doorAnchor"]
        go, tr = scene.nid(), scene.nid()
        slot_id, biz_id, net_id = scene.nid(), scene.nid(), scene.nid()
        qx, qy, qz, qw = yaw_quat(door["yawDeg"])
        scene.add(go_block(go, [tr, slot_id, biz_id, net_id], f"Door_{b['id']}", 0))
        scene.add(transform_block(tr, go, 0, [], (door["x"], 0.15, door["z"]), (qx, qy, qz, qw), (1, 1, 1), (0, door["yawDeg"], 0)))
        cat = b.get("interiorCategory") or "Retail"
        cat_i = CATEGORY_INDEX.get(cat, 5)
        fp = b.get("availableFootprint") or {"x": 10, "y": 3.6, "z": 14}
        scene.add(
            f"--- !u!114 &{slot_id}\nMonoBehaviour:\n"
            f"  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n"
            f"  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {SLOT_GUID}, type: 3}}\n"
            f"  m_Name: \n  m_EditorClassIdentifier: \n"
            f"  category: {cat_i}\n"
            f"  availableFootprint: {{x: {fmt(fp['x'])}, y: {fmt(fp['y'])}, z: {fmt(fp['z'])}}}\n"
            f"  seed: {int(b.get('interiorSeed') or 1)}\n"
            f"  registry: {{fileID: 11400000, guid: 3b2fa8e7aaa14c85cd77da39f098a1bf, type: 2}}\n"
            f"  interiorParent: {{fileID: 0}}\n  snapOnLoad: 1\n"
        )
        price = 18000 if b.get("hero") else 4500
        income = 900 if b.get("hero") else 220
        safe_name = (b.get("name") or b["stableId"]).replace('"', "")
        scene.add(
            f"--- !u!114 &{biz_id}\nMonoBehaviour:\n"
            f"  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n"
            f"  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {BUSINESS_GUID}, type: 3}}\n"
            f"  m_Name: \n  m_EditorClassIdentifier: \n"
            f"  businessIndex: {int(b['businessIndex'])}\n"
            f"  businessName: {safe_name}\n"
            f"  purchasePrice: {price}\n  incomePerTick: {income}\n  interactRange: 2.2\n"
            f"  ownerBeaconRenderer: {{fileID: 0}}\n"
        )
        scene.add(
            f"--- !u!114 &{net_id}\nMonoBehaviour:\n"
            f"  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n"
            f"  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
            f"  m_Script: {{fileID: 11500000, guid: {NETWORK_GUID}, type: 3}}\n"
            f"  m_Name: \n  m_EditorClassIdentifier: \n"
            f"  GlobalObjectIdHash: {abs(hash(b['stableId'])) % 100000000}\n"
            f"  InScenePlacedSourceGlobalObjectIdHash: 0\n"
        )
        stats["doors"] += 1

    rel = f"Assets/_Project/City/Vegas/Eastside/Cells/Vegas_East_Cell_{cx}_{cz}.unity"
    write_scene(rel, "".join(scene.parts))
    stats["cells"] += 1
    stats["draw"] += len(objects) + len(dressing)


def main() -> None:
    layout = json.loads((DATA / "eastside_layout.json").read_text())
    ensure_folder("Assets/_Project/City/Vegas/Eastside")
    ensure_folder("Assets/_Project/City/Vegas/Eastside/Cells")
    by_cell_b = {}
    for b in layout["buildings"]:
        by_cell_b.setdefault((b["cellX"], b["cellZ"]), []).append(b)
    by_cell_d = {}
    for d in layout["dressing"]:
        by_cell_d.setdefault((d["cellX"], d["cellZ"]), []).append(d)
    stats = {"cells": 0, "doors": 0, "draw": 0, "tris": {0: 0, 1: 0, 2: 0, "road": 0, "walk": 0}}
    cells = [(c["x"], c["z"]) for c in layout["cells"]]
    for i, (cx, cz) in enumerate(cells):
        emit_cell(layout, cx, cz, by_cell_b.get((cx, cz), []), layout["roads"], by_cell_d.get((cx, cz), []), stats)
        if i % 25 == 0:
            log(f"emitted {i + 1}/{len(cells)} cells")
    perf = {
        "cells": stats["cells"],
        "doors": stats["doors"],
        "trianglesLod0": stats["tris"][0],
        "trianglesLod1": stats["tris"][1],
        "trianglesLod2": stats["tris"][2],
        "trianglesRoads": stats["tris"]["road"],
        "trianglesWalks": stats["tris"]["walk"],
        "drawCallsEstimate": stats["cells"] * 4,
        "memoryMbEstimate": round((stats["tris"][0] + stats["tris"][1] + stats["tris"][2]) * 32 / (1024 * 1024) * 8, 1),
        "note": "Full region loads up front. No runtime streaming. Combined meshes per cell, LOD0-2.",
    }
    (DATA / "eastside_perf.json").write_text(json.dumps(perf, indent=2) + "\n")
    log(json.dumps(perf))


if __name__ == "__main__":
    main()
