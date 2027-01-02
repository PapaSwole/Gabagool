#!/usr/bin/env python3
"""Emit South Strip gap cells, landmark dressing, and interior slot records.

Existing Ring 2 cell scenes stay in place. This pass only writes new South Strip
additive scenes for gap cells and a detail overlay.
"""

from __future__ import annotations

import json
import math
import sys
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
CELL = 128.0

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
        # Record for YAML patch / runtime; SceneBuilder has no MonoBehaviour helper.
        fp_w = max(6.0, min(16.0, float(b.get("width") or 10.0) * 0.6))
        fp_d = max(8.0, min(24.0, float(b.get("depth") or 14.0) * 0.6))
        slots.append({
            "stableId": b.get("stableId") or f"vegas.south_strip.{b['id']}",
            "buildingId": b["id"],
            "category": b["interiorCategory"],
            "categoryEnum": CATEGORY_ENUM.get(b["interiorCategory"], 5),
            "availableFootprint": {"x": round(fp_w, 2), "y": 3.6, "z": round(fp_d, 2)},
            "seed": int(b.get("seed") or abs(hash(b["id"])) % 100000),
            "door": {"x": round(x, 3), "y": 0.0, "z": round(z, 3), "yawDeg": round(yaw, 3)},
            "forwardIntoBuilding": True,
            "scriptGuid": SLOT_GUID,
            "reused": bool(b.get("reused")),
        })
    write_scene("Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Slots.unity", scene.dump())
    (HERE / "interior_slots.json").write_text(json.dumps({"slots": slots, "count": len(slots)}, indent=2) + "\n")
    return slots


def emit_landmarks(layout: dict) -> None:
    scene = SceneBuilder()
    root = scene.empty("Vegas_SouthStrip_Landmarks", 0)
    for mark in layout.get("landmarks") or []:
        node = scene.empty(mark["id"], root, pos=(mark["x"], 0.0, mark["z"]))
        if mark["id"] == "welcome_sign":
            scene.box("SignFace", node, (0, 4.2, 0), (8.5, 3.2, 0.35), "sign", OBSTACLE_BATCHED)
            scene.box("SignBase", node, (0, 1.1, 0), (1.2, 2.2, 1.2), "concrete", OBSTACLE_BATCHED)
        elif mark["id"] == "luxor":
            # Sphinx proxy east of the pyramid, kept off the roadway.
            sphinx = scene.empty("LuxorSphinx", root, pos=(mark["x"] + 55.0, 0.0, mark["z"] - 10.0))
            scene.box("SphinxBody", sphinx, (0, 6.0, 0), (28.0, 12.0, 12.0), "stucco", OBSTACLE_BATCHED)
        elif mark["id"] == "allegiant_stadium":
            scene.box("StadiumBowl", node, (0, 18.0, 0), (220.0, 36.0, 180.0), "concrete", OBSTACLE_BATCHED)
        elif mark["id"] == "tmobile_arena":
            scene.box("ArenaBowl", node, (0, 16.0, 0), (140.0, 32.0, 120.0), "metal", OBSTACLE_BATCHED)
        elif mark["id"] == "toshiba_plaza":
            scene.box("PlazaDeck", node, (0, 0.08, 0), (70.0, 0.16, 55.0), "sidewalk", WALKABLE)
    write_scene("Assets/_Project/City/Vegas/SouthStrip/Vegas_SouthStrip_Landmarks.unity", scene.dump())


def kit_for(building: dict) -> str:
    seed = abs(hash(building["id"])) 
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
    for b in layout["buildings"]:
        if b.get("reused"):
            continue
        by_cell[(int(b["cellX"]), int(b["cellZ"]))].append(b)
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
            rel = kit_for(b)
            guid = kit_guid(rel)
            yaw = float(b.get("yawDeg") or 0.0)
            scene.mesh_node(
                f"Bld_{b['id']}",
                bld_root,
                (b["centerX"], 0.0, b["centerZ"]),
                guid,
                [MAT["stucco"], MAT["glass"], MAT["roof"], MAT["trim"], MAT["metal"]],
                OBSTACLE_BATCHED,
                yaw=yaw,
                collider=False,
            )
            totals["tris"] += int(catalog.get(rel) or 8000)
        write_scene(f"{CELL_ROOT}/Vegas_SouthStrip_Cell_{cx}_{cz}.unity", scene.dump())
        totals["gapCells"] += 1
        totals["newBuildings"] += len(blds)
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
                scene.empty(f"Palm_{count}", root, pos=(px, 0.0, pz))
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
    shell = SceneBuilder()
    shell.empty("Vegas_SouthStrip", 0)
    write_scene(SHELL, shell.dump())
    slots = emit_slot_overlay(layout)
    emit_landmarks(layout)
    palms = emit_palms(layout)
    totals = emit_gap_cells(layout)
    totals["slots"] = len(slots)
    totals["palms"] = palms
    (HERE / "emit_summary.json").write_text(json.dumps(totals, indent=2) + "\n")
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
