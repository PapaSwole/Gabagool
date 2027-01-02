#!/usr/bin/env python3
"""Emit South Strip gap cells, landmark dressing, and interior slot records.

Existing Ring 2 cell scenes stay in place. This pass only writes new South Strip
additive scenes for gap cells and a detail overlay.
"""

from __future__ import annotations

import json
import math
import sys
import zlib
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
PIPELINE = ROOT / "Tools/CityPipeline"
sys.path.insert(0, str(PIPELINE))

from emit_unity import (  # noqa: E402
    MAT,
    OBSTACLE_BATCHED,
    WALKABLE,
    SceneBuilder,
    ensure_folder,
    guid_for,
    load_city_materials,
    write_prefab,
    write_scene,
)
from geom import MeshBuf, write_model_meta  # noqa: E402

LAYOUT = HERE / "south_strip_layout.json"
CELL_ROOT = "Assets/_Project/City/Vegas/SouthStrip/Cells"
MESH_ROOT = "Assets/_Project/City/Vegas/SouthStrip/Meshes"
SHELL = "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip.unity"
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
PALM_GUID = "9f11315486fc827b3126566175e5935f"
PALM_ROOT_GO = 100001
PALM_ROOT_TR = 100002
CELL = 128.0
HERO_ROOT = "Assets/_Project/City/Vegas/SouthStrip/Heroes"
LANDMARK_BUILDINGS = {
    "mandalay_bay": "way_116660358",
    "luxor": "way_27858544",
    "excalibur": "relation_8086330",
    "nyny": "way_115661793",
    "mgm_grand": "way_116770006",
    "allegiant_stadium": "way_691478555",
    "tmobile_arena": "osm_way_364489406",
}
HIDE_EXISTING = {
    "mandalay_bay": "Bld_way_116660358",
    "luxor": "Bld_way_27858544",
    "excalibur": "Bld_relation_8086330",
    "nyny": "Bld_way_115661793",
    "mgm_grand": "Bld_way_116770006",
    "allegiant_stadium": "Bld_way_691478555",
}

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


def add_building_mesh(buf: MeshBuf, building: dict) -> None:
    ring = [(p["x"], p["z"]) for p in building.get("footprint") or []]
    if len(ring) < 3:
        return
    h = float(building.get("height") or 8.0)
    n = len(ring)
    wall = "stucco" if building.get("category") != "nightlife" else "plaster"
    for i in range(n):
        x0, z0 = ring[i]
        x1, z1 = ring[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz) or 1.0
        nx, nz = dz / length, -dx / length
        buf.add_quad(wall, (x0, 0, z0), (x1, 0, z1), (x1, h, z1), (x0, h, z0), (nx, 0, nz), 2.0)
        if building.get("enterable"):
            sh = min(2.8, h * 0.4)
            buf.add_quad("glass", (x0, 0.12, z0), (x1, 0.12, z1), (x1, sh, z1), (x0, sh, z0), (nx, 0, nz), 2.0)
    # roof fan
    origin = ring[0]
    for i in range(1, n - 1):
        a, b, c = origin, ring[i], ring[i + 1]
        buf.add_tri("roof", (a[0], h, a[1]), (b[0], h, b[1]), (c[0], h, c[1]), (0, 1, 0), (0, 0), (1, 0), (0, 1))


def write_mesh(rel: str, buf: MeshBuf) -> str:
    buf.write_obj(rel)
    write_model_meta(rel)
    return guid_for(rel)


def door_pose(building: dict) -> tuple[float, float, float]:
    """Door at footprint edge facing nearest road-ish: use yaw, local -Z front."""
    yaw = math.radians(building.get("yawDeg") or 0.0)
    depth = float(building.get("depth") or 12.0)
    # Existing buildings store yaw; new ones may not. Front is local -Z.
    fx, fz = math.sin(yaw), math.cos(yaw)
    x = float(building["centerX"]) - fx * depth * 0.5
    z = float(building["centerZ"]) - fz * depth * 0.5
    # Slot +Z must point into the building, so yaw+180 from outward.
    return x, z, (building.get("yawDeg") or 0.0) + 180.0


def stable_seed(text: str) -> int:
    return zlib.crc32(text.encode("utf-8")) & 0xFFFFFFFF


def patch_slot_components(scene_path: Path, slots: list[dict]) -> None:
    text = scene_path.read_text()
    by_name = {f"Slot_{slot['buildingId']}": slot for slot in slots}
    lines = text.splitlines()
    out = []
    i = 0
    next_id = 800000
    pending = []
    while i < len(lines):
        line = lines[i]
        out.append(line)
        if line.startswith("--- !u!1 &"):
            go_id = line.split("&", 1)[1].strip()
            block = [line]
            i += 1
            name = None
            while i < len(lines) and not lines[i].startswith("--- "):
                block.append(lines[i])
                if lines[i].startswith("  m_Name: "):
                    name = lines[i].split("  m_Name: ", 1)[1]
                i += 1
            slot = by_name.get(name or "")
            if slot is not None:
                comp_id = next_id
                next_id += 1
                patched = []
                inserted = False
                for bl in block[1:]:
                    patched.append(bl)
                    if bl.startswith("  - component: {fileID:") and not inserted:
                        # keep existing components, append slot after the list starts
                        pass
                # append component after the last component line
                rebuilt = [block[0]]
                last_comp = max(idx for idx, bl in enumerate(block) if bl.startswith("  - component:"))
                for idx, bl in enumerate(block[1:], start=1):
                    rebuilt.append(bl)
                    if idx == last_comp:
                        rebuilt.append(f"  - component: {{fileID: {comp_id}}}")
                out = out[:-1] + rebuilt
                fp = slot["availableFootprint"]
                pending.append(
                    "\n".join(
                        [
                            f"--- !u!114 &{comp_id}",
                            "MonoBehaviour:",
                            "  m_ObjectHideFlags: 0",
                            "  m_CorrespondingSourceObject: {fileID: 0}",
                            "  m_PrefabInstance: {fileID: 0}",
                            "  m_PrefabAsset: {fileID: 0}",
                            f"  m_GameObject: {{fileID: {go_id}}}",
                            "  m_Enabled: 1",
                            "  m_EditorHideFlags: 0",
                            f"  m_Script: {{fileID: 11500000, guid: {SLOT_GUID}, type: 3}}",
                            "  m_Name: ",
                            "  m_EditorClassIdentifier: ",
                            f"  category: {slot['categoryEnum']}",
                            f"  availableFootprint: {{x: {fp['x']}, y: {fp['y']}, z: {fp['z']}}}",
                            f"  seed: {slot['seed']}",
                            "  registry: {fileID: 0}",
                            "  interiorParent: {fileID: 0}",
                            "  snapOnLoad: 1",
                        ]
                    )
                )
            else:
                out = out[:-1] + block
            continue
        i += 1
    # Insert MonoBehaviours before SceneRoots.
    body = "\n".join(out)
    marker = "--- !u!1660057539"
    if marker not in body:
        raise RuntimeError("slots scene missing SceneRoots")
    body = body.replace(marker, "\n".join(pending) + "\n" + marker, 1)
    scene_path.write_text(body + "\n")


def emit_slot_overlay(layout: dict) -> list[dict]:
    slots = []
    scene = SceneBuilder()
    root = scene.empty("Vegas_SouthStrip_InteriorSlots", 0)
    for b in layout["buildings"]:
        if not b.get("enterable") or not b.get("interiorCategory"):
            continue
        x, z, yaw = door_pose(b)
        marker = scene.empty(f"Slot_{b['id']}", root, pos=(x, 0.0, z), yaw=yaw)
        scene.empty("Doorway", marker, pos=(0.0, 0.0, 0.0))
        fp_w = max(6.0, min(16.0, float(b.get("width") or 10.0) * 0.6))
        fp_d = max(8.0, min(24.0, float(b.get("depth") or 14.0) * 0.6))
        slots.append({
            "stableId": b.get("stableId") or f"vegas.south_strip.{b['id']}",
            "buildingId": b["id"],
            "category": b["interiorCategory"],
            "categoryEnum": CATEGORY_ENUM.get(b["interiorCategory"], 5),
            "availableFootprint": {"x": round(fp_w, 2), "y": 3.6, "z": round(fp_d, 2)},
            "seed": int(b.get("seed") or stable_seed(b["id"]) % 100000),
            "door": {"x": round(x, 3), "y": 0.0, "z": round(z, 3), "yawDeg": round(yaw, 3)},
            "forwardIntoBuilding": True,
            "scriptGuid": SLOT_GUID,
            "reused": bool(b.get("reused")),
        })
    rel = "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Slots.unity"
    write_scene(rel, scene.dump())
    patch_slot_components(ROOT / rel, slots)
    (HERE / "interior_slots.json").write_text(json.dumps({"slots": slots, "count": len(slots)}, indent=2) + "\n")
    return slots


def building_by_id(layout: dict) -> dict:
    return {b["id"]: b for b in layout["buildings"]}


def emit_landmarks(layout: dict) -> None:
    scene = SceneBuilder()
    root = scene.empty("Vegas_SouthStrip_Landmarks", 0)
    buildings = building_by_id(layout)
    mats = [MAT["stucco"], MAT["glass"], MAT["plaster"], MAT["metal"], MAT["concrete"], MAT["neon"], MAT["roof"]]
    for mark in layout.get("landmarks") or []:
        match = buildings.get(LANDMARK_BUILDINGS.get(mark["id"], ""))
        x = float(match["centerX"]) if match else float(mark["x"])
        z = float(match["centerZ"]) if match else float(mark["z"])
        yaw = float(match.get("yawDeg") or 0.0) if match else 0.0
        if mark["id"] == "toshiba_plaza":
            scene.box("PlazaDeck", root, (x, 0.08, z), (70.0, 0.16, 55.0), "sidewalk", WALKABLE, yaw=yaw)
            continue
        rel = f"{HERO_ROOT}/{mark['id']}.obj"
        guid = kit_guid(rel)
        scene.mesh_node(
            mark["id"],
            root,
            (x, 0.0, z),
            guid,
            mats,
            OBSTACLE_BATCHED,
            yaw=yaw,
            collider=False,
        )
    write_scene("Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Landmarks.unity", scene.dump())


def kit_for(building: dict) -> str:
    seed = stable_seed(building["id"])
    variant = (11, 29, 47)[seed % 3]
    cat = building.get("category")
    height = float(building.get("height") or 8)
    if cat == "nightlife" or height >= 36:
        style = "gold_glass_tower" if seed % 2 == 0 else "strip_resort_tower"
    elif cat == "warehouse":
        style = "industrial_tiltup"
    elif cat == "business" and height < 16:
        style = "stucco_strip_mall" if seed % 2 == 0 else "midcentury_motor"
    else:
        style = "strip_resort_tower"
    return f"Assets/_Project/City/Vegas/SouthStrip/Kits/{style}_{variant}_LOD0.obj"


def kit_guid(rel: str) -> str:
    meta = ROOT / (rel + ".meta")
    if meta.exists():
        for line in meta.read_text().splitlines():
            if line.startswith("guid: "):
                return line.split("guid: ", 1)[1].strip()
    return guid_for(rel)


def emit_gap_cells(layout: dict) -> dict:
    by_cell = defaultdict(list)
    skip_ids = {LANDMARK_BUILDINGS["tmobile_arena"]}
    for b in layout["buildings"]:
        if b.get("reused") or b["id"] in skip_ids:
            continue
        by_cell[(math.floor(float(b["centerX"]) / CELL), math.floor(float(b["centerZ"]) / CELL))].append(b)
    totals = {"gapCells": 0, "tris": 0, "newBuildings": 0}
    catalog = {}
    cat_path = HERE / "facade_kit_catalog.json"
    if cat_path.exists():
        for entry in json.loads(cat_path.read_text()).get("kits") or []:
            catalog[entry["lods"]["0"]["rel"]] = entry["lods"]["0"]["tris"]
    for (cx, cz), blds in sorted(by_cell.items()):
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_SouthStrip_Cell_{cx}_{cz}", 0)
        bld_root = scene.empty("Buildings", root)
        for b in blds:
            rel = f"{MESH_ROOT}/{b['id']}_LOD0.obj"
            if not (ROOT / rel).exists():
                rel = kit_for(b)
            guid = kit_guid(rel)
            # Footprint meshes are authored in world meters. Shared kits stay local.
            world_mesh = rel.startswith(MESH_ROOT)
            yaw = 0.0 if world_mesh else float(b.get("yawDeg") or 0.0)
            pos = (0.0, 0.0, 0.0) if world_mesh else (b["centerX"], 0.0, b["centerZ"])
            scene.mesh_node(
                f"Bld_{b['id']}",
                bld_root,
                pos,
                guid,
                [MAT["stucco"], MAT["plaster"], MAT["concrete"], MAT["glass"], MAT["trim"], MAT["interior"], MAT["roof"], MAT["metal"]],
                OBSTACLE_BATCHED,
                yaw=yaw,
                collider=False,
            )
            totals["tris"] += int(catalog.get(rel) or 8000)
        write_scene(f"{CELL_ROOT}/Vegas_SouthStrip_Cell_{cx}_{cz}.unity", scene.dump())
        totals["gapCells"] += 1
        totals["newBuildings"] += len(blds)
    # Coverage gaps with no Ring 2 scene and no new building: Welcome sign plaza
    # and the Allegiant west spill.
    for cx, cz in ((-22, -77), (-31, -68), (-31, -69), (-31, -70)):
        if (cx, cz) in by_cell:
            continue
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_SouthStrip_Cell_{cx}_{cz}", 0)
        scene.box(
            "Ground",
            root,
            (cx * CELL + CELL * 0.5, -0.05, cz * CELL + CELL * 0.5),
            (CELL, 0.1, CELL),
            "ground",
            WALKABLE,
        )
        write_scene(f"{CELL_ROOT}/Vegas_SouthStrip_Cell_{cx}_{cz}.unity", scene.dump())
        totals["gapCells"] += 1
    return totals


def emit_palms(layout: dict) -> int:
    scene = SceneBuilder()
    root = scene.empty("Vegas_SouthStrip_Palms", 0)
    count = 0
    for road in layout.get("roads") or []:
        if road.get("freewayOwned"):
            continue
        name = (road.get("name") or "").lower()
        if "las vegas" not in name and "strip" not in name and "tropicana" not in name:
            continue
        pts = road["points"]
        for i in range(0, len(pts) - 1, 1):
            x0, z0 = pts[i]["x"], pts[i]["z"]
            x1, z1 = pts[i + 1]["x"], pts[i + 1]["z"]
            dx, dz = x1 - x0, z1 - z0
            length = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / length, dx / length
            offset = float(road["width"]) * 0.5 + float(road.get("sidewalkWidth") or 3.0) + 1.1
            steps = max(1, int(length // 18.0))
            for s in range(steps):
                t = (s + 0.5) / steps
                px = x0 + dx * t + nx * offset
                pz = z0 + dz * t + nz * offset
                scene.add_prefab(root, PALM_GUID, PALM_ROOT_GO, PALM_ROOT_TR, f"Palm_{count}", (px, 0.0, pz), 0.0)
                count += 1
                if count > 400:
                    break
            if count > 400:
                break
        if count > 400:
            break
    write_scene("Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Palms.unity", scene.dump())
    return count


def main() -> None:
    load_city_materials()
    layout = json.loads(LAYOUT.read_text())
    ensure_folder("Assets/_Project/City/Vegas/SouthStrip")
    ensure_folder(CELL_ROOT)
    ensure_folder(MESH_ROOT)
    ensure_folder(HERO_ROOT)
    for hero in (
        "luxor",
        "mandalay_bay",
        "excalibur",
        "nyny",
        "mgm_grand",
        "tropicana",
        "welcome_sign",
        "allegiant_stadium",
        "tmobile_arena",
    ):
        write_model_meta(f"{HERO_ROOT}/{hero}.obj")
    shell = SceneBuilder()
    shell.empty("Vegas_SouthStrip", 0)
    write_scene(SHELL, shell.dump())
    slots = emit_slot_overlay(layout)
    emit_landmarks(layout)
    palms = emit_palms(layout)
    totals = emit_gap_cells(layout)
    totals["slots"] = len(slots)
    totals["palms"] = palms
    catalog = {
        "fullMapUpFront": True,
        "runtimeStreaming": False,
        "additiveScenes": [
            SHELL,
            "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Landmarks.unity",
            "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Slots.unity",
            "Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Palms.unity",
        ]
        + sorted(
            str(p.relative_to(ROOT)).replace("\\", "/")
            for p in (ROOT / CELL_ROOT).glob("Vegas_SouthStrip_Cell_*.unity")
        ),
        "hideExistingWhenLandmarksLoad": HIDE_EXISTING,
        "For coordinator": {
            "note": "South Strip heroes replace these Ring 2 masses visually. Do not edit Ring 2 files from this branch. Hide these objects when Vegas_SouthStrip_Landmarks loads.",
            "replaceRing2Masses": [
                {"landmark": "mandalay_bay", "ring2Object": "Bld_way_116660358", "sourceId": "way/116660358", "sceneHint": "Vegas_R02_Cell_-24_-68"},
                {"landmark": "luxor", "ring2Object": "Bld_way_27858544", "sourceId": "way/27858544", "sceneHint": "Vegas_R02_Cell_-25_-65"},
                {"landmark": "excalibur", "ring2Object": "Bld_relation_8086330", "sourceId": "relation/8086330", "sceneHint": "Vegas_R02_Cell_-24_-62"},
                {"landmark": "nyny", "ring2Object": "Bld_way_115661793", "sourceId": "way/115661793", "sceneHint": "Vegas_R02_Cell north of Tropicana"},
                {"landmark": "mgm_grand", "ring2Object": "Bld_way_116770006", "sourceId": "way/116770006", "sceneHint": "Vegas_R02_Cell north of Tropicana"},
                {"landmark": "allegiant_stadium", "ring2Object": "Bld_way_691478555", "sourceId": "way/691478555", "sceneHint": "Vegas_R02_Cell_-30_-69"},
            ],
        },
    }
    (HERE / "load_catalog.json").write_text(json.dumps(catalog, indent=2) + "\n")
    (HERE / "emit_summary.json").write_text(json.dumps(totals, indent=2) + "\n")
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
