#!/usr/bin/env python3
"""Emit Vegas West combined cell meshes, door anchors, and interior slots."""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
PIPE = ROOT / "Tools/CityPipeline"
sys.path.insert(0, str(PIPE))

from emit_unity import (  # noqa: E402
    MAT,
    OBSTACLE_BATCHED,
    WALKABLE,
    SceneBuilder,
    ensure_folder,
    guid_for,
    load_city_materials,
    lod_group_block,
    write_meta,
    write_scene,
)
from geom import MeshBuf, write_model_meta  # noqa: E402

sys.path.insert(0, str(HERE))
from facade_kit import SLOTS, build_building, build_impostor, build_red_rock  # noqa: E402

CELL = 128.0
LAYOUT = HERE / "west_layout.json"
MESH_DIR = "Assets/_Project/City/Vegas/West/Meshes"
CELL_DIR = "Assets/_Project/City/Vegas/West/Cells"
SHELL = "Assets/_Project/City/Vegas/West/Vegas_West_District.unity"
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
REGISTRY_GUID = None

CATEGORY_ENUM = {
    "Bank": 0,
    "SyndicateBackroom": 1,
    "Nightclub": 2,
    "Bar": 3,
    "Restaurant": 4,
    "Retail": 5,
    "Office": 6,
    "Warehouse": 7,
    "SupplyHub": 8,
}


def add_extrusion(buf, footprint, height, wall, origin):
    ox, oz = origin
    ring = [(p[0] - ox, p[1] - oz) for p in footprint]
    if len(ring) < 3:
        return
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    for i in range(len(ring) - 1):
        x0, z0 = ring[i]
        x1, z1 = ring[i + 1]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz) or 1.0
        nx, nz = dz / length, -dx / length
        buf.add_quad(wall, (x0, 0, z0), (x1, 0, z1), (x1, height, z1), (x0, height, z0), (nx, 0, nz))
    pts = ring[:-1]
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        buf.add_tri("roof", (cx, height, cz), (x0, height, z0), (x1, height, z1), (0, 1, 0), (0.5, 0.5), (0, 0), (1, 0))


def add_road(buf, road, origin, y, extra, mat):
    ox, oz = origin
    pts = [(p["x"] - ox, p["z"] - oz) for p in road["points"]]
    half = road["width"] * 0.5 + extra
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz)
        if length < 0.2:
            continue
        nx, nz = -dz / length * half, dx / length * half
        buf.add_quad(mat, (x0 + nx, y, z0 + nz), (x1 + nx, y, z1 + nz), (x1 - nx, y, z1 - nz), (x0 - nx, y, z0 - nz), (0, 1, 0))


def write_mesh(buf, rel):
    buf.write_obj_compact(rel, SLOTS)
    return write_model_meta(rel)


def present_slots(buf):
    order = [s for s in SLOTS if s in buf.groups and buf.groups[s]["f"]]
    for extra in buf.groups:
        if extra not in order and buf.groups[extra]["f"]:
            order.append(extra)
    return order


def slot_yaml(fid, go, category, footprint, seed, registry_guid):
    cat = CATEGORY_ENUM.get(category or "Retail", 5)
    fx, fy, fz = footprint
    return (
        f"--- !u!114 &{fid}\n"
        "MonoBehaviour:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n"
        "  m_Enabled: 1\n"
        "  m_EditorHideFlags: 0\n"
        f"  m_Script: {{fileID: 11500000, guid: {SLOT_GUID}, type: 3}}\n"
        "  m_Name: \n"
        "  m_EditorClassIdentifier: \n"
        f"  category: {cat}\n"
        f"  availableFootprint: {{x: {fx:.2f}, y: {fy:.2f}, z: {fz:.2f}}}\n"
        f"  seed: {seed}\n"
        f"  registry: {{fileID: 11400000, guid: {registry_guid}, type: 2}}\n"
        "  interiorParent: {fileID: 0}\n"
        "  snapOnLoad: 1\n"
    )


def emit():
    load_city_materials()
    west_guids = json.loads((ROOT / "Assets/_Project/City/Vegas/West/Materials/west_material_guids.json").read_text())
    MAT.update(west_guids)
    registry_meta = ROOT / "Assets/_Project/Interiors/LA/Core/Resources/LAInteriorRegistry.asset.meta"
    registry_guid = registry_meta.read_text().split("guid: ")[1].splitlines()[0].strip()
    layout = json.loads(LAYOUT.read_text())
    ensure_folder("Assets/_Project/City/Vegas/West")
    ensure_folder(MESH_DIR)
    ensure_folder(CELL_DIR)

    by_cell = defaultdict(list)
    for b in layout["buildings"]:
        by_cell[(b["cell"][0], b["cell"][1])].append(b)
    roads_by_cell = defaultdict(list)
    for road in layout["roads"]:
        if not road.get("surface"):
            continue
        cells = {(math.floor(p["x"] / CELL), math.floor(p["z"] / CELL)) for p in road["points"]}
        for c in cells:
            roads_by_cell[c].append(road)

    occupied = sorted(set(by_cell) | set(roads_by_cell))
    stats = {"cells": 0, "tris": 0, "doors": 0, "meshBytes": 0, "drawCalls": 0}
    mats = lambda slots: [MAT.get(s, MAT.get("stucco")) for s in slots]
    MAT.setdefault("travertine", MAT.get("concrete"))
    MAT.setdefault("tile", MAT.get("roof"))
    MAT.setdefault("stucco", MAT.get("stucco"))
    slots_order = ["stucco", "plaster", "brick", "concrete", "travertine", "glass", "roof", "tile", "street", "sidewalk", "ground", "foliage", "trim", "metal"]
    MAT.setdefault("trim", MAT.get("trim") or MAT.get("concrete"))
    MAT.setdefault("metal", MAT.get("metal") or MAT.get("concrete"))

    for cx, cz in occupied:
        origin = (cx * CELL, cz * CELL)
        buildings = MeshBuf()
        lod1 = MeshBuf()
        lod2 = MeshBuf()
        impostor = MeshBuf()
        roads = MeshBuf()
        walks = MeshBuf()
        palms = MeshBuf()
        ground = MeshBuf()
        ground.add_quad("ground", (0, -0.05, 0), (CELL, -0.05, 0), (CELL, -0.05, CELL), (0, -0.05, CELL), (0, 1, 0))
        for b in by_cell.get((cx, cz), []):
            if b.get("hero") == "red_rock":
                local = (b["centerX"] - origin[0], b["centerZ"] - origin[1])
                build_red_rock(buildings, local, 0)
                build_red_rock(lod1, local, 1)
                build_red_rock(lod2, local, 2)
                build_red_rock(impostor, local, 2)
            else:
                build_building(buildings, b, origin, 0)
                build_building(lod1, b, origin, 1)
                build_building(lod2, b, origin, 2)
                build_impostor(impostor, b, origin)
        palm_i = 0
        for road in roads_by_cell.get((cx, cz), []):
            add_road(roads, road, origin, 0.0, 0.0, "street")
            if road.get("sidewalk"):
                add_road(walks, road, origin, 0.15, road["sidewalk"], "sidewalk")
            if road.get("highway") in {"primary", "secondary", "tertiary"}:
                pts = road["points"]
                for i in range(0, len(pts) - 1, 2):
                    x = pts[i]["x"] - origin[0]
                    z = pts[i]["z"] - origin[1]
                    if 4 < x < CELL - 4 and 4 < z < CELL - 4:
                        palms.add_cylinder("foliage", x + 6.5, 0.15, z, 0.22, 7.5, segments=6)
                        palm_i += 1
        guids = {}
        if buildings.tri_count():
            rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_lod0.obj"
            guids["bld"] = (write_mesh(buildings, rel), present_slots(buildings))
            stats["tris"] += buildings.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if lod1.tri_count():
            rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_lod1.obj"
            guids["lod1"] = (write_mesh(lod1, rel), present_slots(lod1))
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if lod2.tri_count():
            rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_lod2.obj"
            guids["lod2"] = (write_mesh(lod2, rel), present_slots(lod2))
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if impostor.tri_count():
            rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_imp.obj"
            guids["imp"] = (write_mesh(impostor, rel), present_slots(impostor))
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if roads.tri_count():
            rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_road.obj"
            guids["road"] = (write_mesh(roads, rel), present_slots(roads))
            stats["tris"] += roads.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if walks.tri_count():
            rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_walk.obj"
            guids["walk"] = (write_mesh(walks, rel), present_slots(walks))
            stats["tris"] += walks.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if palms.tri_count():
            rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_palm.obj"
            guids["palm"] = (write_mesh(palms, rel), present_slots(palms))
            stats["tris"] += palms.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        rel = f"{MESH_DIR}/west_cell_{cx}_{cz}_ground.obj"
        guids["ground"] = (write_mesh(ground, rel), ["ground"])
        stats["meshBytes"] += (ROOT / rel).stat().st_size

        scene = SceneBuilder()
        root = scene.empty(f"Vegas_West_Cell_{cx}_{cz}", 0)
        lod_trs = []
        if "bld" in guids:
            guid, sl = guids["bld"]
            lod_trs.append(scene.mesh_node("Buildings_LOD0", root, (origin[0], 0, origin[1]), guid, mats(sl), OBSTACLE_BATCHED, collider=False))
            stats["drawCalls"] += 1
        if "lod1" in guids:
            guid, sl = guids["lod1"]
            lod_trs.append(scene.mesh_node("Buildings_LOD1", root, (origin[0], 0, origin[1]), guid, mats(sl), OBSTACLE_BATCHED, collider=False))
        if "lod2" in guids:
            guid, sl = guids["lod2"]
            lod_trs.append(scene.mesh_node("Buildings_LOD2", root, (origin[0], 0, origin[1]), guid, mats(sl), OBSTACLE_BATCHED, collider=False))
        if "imp" in guids:
            guid, sl = guids["imp"]
            lod_trs.append(scene.mesh_node("Buildings_Impostor", root, (origin[0], 0, origin[1]), guid, mats(sl), OBSTACLE_BATCHED, collider=False))
        if "road" in guids:
            guid, sl = guids["road"]
            scene.mesh_node("Roads", root, (origin[0], 0, origin[1]), guid, mats(sl), WALKABLE, collider=True, collider_size=(CELL, 0.2, CELL), collider_center=(CELL * 0.5, 0, CELL * 0.5))
            stats["drawCalls"] += 1
        if "walk" in guids:
            guid, sl = guids["walk"]
            scene.mesh_node("Sidewalks", root, (origin[0], 0, origin[1]), guid, mats(sl), WALKABLE, collider=True, collider_size=(CELL, 0.2, CELL), collider_center=(CELL * 0.5, 0.15, CELL * 0.5))
            stats["drawCalls"] += 1
        if "palm" in guids:
            guid, sl = guids["palm"]
            scene.mesh_node("Palms", root, (origin[0], 0, origin[1]), guid, mats(sl), OBSTACLE_BATCHED, collider=False)
            stats["drawCalls"] += 1
        guid, sl = guids["ground"]
        scene.mesh_node("Ground", root, (origin[0], 0, origin[1]), guid, mats(sl), WALKABLE, collider=True, collider_size=(CELL, 0.1, CELL), collider_center=(CELL * 0.5, -0.05, CELL * 0.5))
        stats["drawCalls"] += 1
        probe = scene.empty("GlassProbe", root, pos=(origin[0] + CELL * 0.5, 8.0, origin[1] + CELL * 0.5))
        probe_id = scene.ids.next()
        scene.nodes[probe]["comps"] = [probe, probe_id]
        scene.nodes[probe]["probe"] = True
        scene.nodes[probe]["probe_id"] = probe_id
        scene.nodes[probe]["probe_size"] = (CELL, 28.0, CELL)

        doors = scene.empty("DoorAnchors", root)
        extra = []
        for b in by_cell.get((cx, cz), []):
            if b["category"] == "home" or not b.get("interiorCategory"):
                continue
            yaw = math.radians(b["yawDeg"])
            # Door sits on the facade; +Z of the anchor points into the building, so yaw is opposite the outward normal.
            tx, tz = math.sin(yaw), math.cos(yaw)
            door_x = b["centerX"] + tx * (b["depth"] * 0.5)
            door_z = b["centerZ"] + tz * (b["depth"] * 0.5)
            inward_yaw = (b["yawDeg"] + 180.0) % 360.0
            tr = scene.empty(f"Door_{b['id']}", doors, pos=(door_x, 0.0, door_z), yaw=inward_yaw)
            go = scene.nodes[tr]["go"]
            fid = scene.ids.next()
            scene.nodes[tr]["comps"].append(fid)
            extra.append(slot_yaml(
                fid, go, b["interiorCategory"],
                (max(6.0, b["width"] * 0.8), 3.6, max(8.0, b["depth"] * 0.7)),
                int(hashlib.md5(b["id"].encode()).hexdigest()[:8], 16) % 100000,
                registry_guid,
            ))
            stats["doors"] += 1
        yaml = scene.dump()
        if extra:
            yaml = yaml.replace("--- !u!1660057539", "".join(extra) + "--- !u!1660057539")
            # Attach mono ids onto door GameObjects.
            for block in extra:
                fid = block.split("&", 1)[1].splitlines()[0]
                go = block.split("m_GameObject: {fileID: ", 1)[1].split("}", 1)[0]
                needle = f"--- !u!1 &{go}\nGameObject:\n"
                # component list is rewritten below if the simple insert fails
                yaml = yaml.replace(
                    f"  m_GameObject: {{fileID: {go}}}\n  serializedVersion: 2\n",
                    f"  m_GameObject: {{fileID: {go}}}\n  serializedVersion: 2\n",
                )
        rel_scene = f"{CELL_DIR}/Vegas_West_Cell_{cx}_{cz}.unity"
        write_scene(rel_scene, yaml)
        lod_renderers = [scene.nodes[tr]["mesh"]["mr"] for tr in lod_trs if scene.nodes[tr].get("mesh")]
        if lod_renderers:
            lod_id = scene.ids.next()
            root_go = scene.nodes[root]["go"]
            text = (ROOT / rel_scene).read_text()
            block = lod_group_block(lod_id, root_go, lod_renderers, 90.0)
            marker = f"--- !u!1 &{root_go}\nGameObject:\n"
            idx = text.find(marker)
            comp = text.find("  m_Component:\n", idx)
            end = text.find("  m_Layer:", comp)
            text = text[:end] + f"  - component: {{fileID: {lod_id}}}\n" + text[end:]
            text = text.replace("--- !u!1660057539", block + "--- !u!1660057539")
            (ROOT / rel_scene).write_text(text)
        # Patch GameObject component lists so the slot is actually referenced.
        if extra:
            text = (ROOT / rel_scene).read_text()
            for block in extra:
                fid = block.split("&", 1)[1].splitlines()[0]
                go = block.split("m_GameObject: {fileID: ", 1)[1].split("}", 1)[0]
                marker = f"--- !u!1 &{go}\nGameObject:\n"
                idx = text.find(marker)
                if idx < 0:
                    continue
                comp = text.find("  m_Component:\n", idx)
                end = text.find("  m_Layer:", comp)
                listing = text[comp:end]
                if f"fileID: {fid}" not in listing:
                    text = text[:end] + f"  - component: {{fileID: {fid}}}\n" + text[end:]
            (ROOT / rel_scene).write_text(text)
        stats["cells"] += 1
        if stats["cells"] % 100 == 0:
            print(f"emitted {stats['cells']}/{len(occupied)}", flush=True)

    shell = SceneBuilder()
    shell.empty("Vegas_West_District", 0)
    write_scene(SHELL, shell.dump())

    ownable = [b for b in layout["buildings"] if (b.get("ownership") or {}).get("ownable")]
    catalog = {
        "regionId": "vegas_west",
        "count": len(ownable),
        "entries": [
            {
                "id": b["id"],
                "businessIndex": b.get("businessIndex"),
                "category": b["category"],
                "interiorCategory": b.get("interiorCategory"),
                "name": b.get("name") or "",
                "x": b["centerX"],
                "z": b["centerZ"],
                "ownership": b["ownership"],
            }
            for b in ownable
        ],
    }
    (HERE / "west_ownable.json").write_text(json.dumps(catalog))
    write_meta(HERE / "west_ownable.json", guid_for("Assets/_Project/City/Data/vegas/west/west_ownable.json"), "text")
    perf = {
        "regionId": "vegas_west",
        "cells": stats["cells"],
        "triangles": stats["tris"],
        "drawCalls": stats["drawCalls"],
        "doorSlots": stats["doors"],
        "meshSourceMB": round(stats["meshBytes"] / (1024 * 1024), 1),
        "fullMapLoad": True,
        "runtimeStreaming": False,
    }
    (HERE / "west_performance.json").write_text(json.dumps(perf, indent=2))
    write_meta(HERE / "west_performance.json", guid_for("Assets/_Project/City/Data/vegas/west/west_performance.json"), "text")
    print(json.dumps(perf, indent=2), flush=True)


if __name__ == "__main__":
    emit()
