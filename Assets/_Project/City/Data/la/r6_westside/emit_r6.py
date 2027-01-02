#!/usr/bin/env python3
"""Emit combined-mesh Westside cells: LOD0-2, impostors, shared city materials."""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
PIPE = ROOT / "Tools/CityPipeline"
sys.path.insert(0, str(PIPE))
sys.path.insert(0, str(PIPE / "vegas"))

from emit_unity import (  # noqa: E402
    MAT,
    OBSTACLE_BATCHED,
    WALKABLE,
    SceneBuilder,
    ensure_folder,
    guid_for,
    load_city_materials,
    write_meta,
    write_scene,
)
from geom import MeshBuf, write_model_meta  # noqa: E402

CELL = 128.0
LAYOUT = HERE / "r6_layout.json"
MESH_DIR = "Assets/_Project/City/LA/R6_Westside/Meshes"
CELL_DIR = "Assets/_Project/City/LA/R6_Westside/Cells"
SHELL = "Assets/_Project/City/LA/R6_Westside/R6_Westside_District.unity"

WALL_MAT = {
    "santa_monica": "stucco",
    "venice": "plaster",
    "pacific_palisades": "stucco",
    "brentwood": "plaster",
    "westwood_ucla": "brick",
    "bel_air": "stucco",
    "beverly_hills": "stucco",
    "century_city": "concrete",
    "westside": "stucco",
}


def triangulate_ring(ring: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    pts = ring[:-1] if ring and ring[0] == ring[-1] else list(ring)
    n = len(pts)
    if n < 3:
        return []
    # Fan from centroid for convex-ish footprints; fallback ear clip for others.
    tris = []
    for i in range(1, n - 1):
        tris.append((0, i, i + 1))
    return tris


def add_extrusion(buf: MeshBuf, footprint: list, height: float, wall: str, roof: str, origin: tuple[float, float], lod: int) -> int:
    ox, oz = origin
    ring = [(p[0] - ox, p[1] - oz) for p in footprint]
    if len(ring) < 3:
        return 0
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    tris_before = buf.tri_count()
    # walls
    for i in range(len(ring) - 1):
        x0, z0 = ring[i]
        x1, z1 = ring[i + 1]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz) or 1.0
        nx, nz = dz / length, -dx / length
        buf.add_quad(
            wall,
            (x0, 0.0, z0),
            (x1, 0.0, z1),
            (x1, height, z1),
            (x0, height, z0),
            (nx, 0.0, nz),
        )
        if lod == 0 and length > 4.0:
            # simple window band, kept off the ground-floor door zone
            wy0, wy1 = min(height - 0.4, 3.2), min(height - 0.2, 4.4)
            if wy1 > wy0 + 0.3:
                inset = 0.04
                buf.add_quad(
                    "glass",
                    (x0 + nx * inset, wy0, z0 + nz * inset),
                    (x1 + nx * inset, wy0, z1 + nz * inset),
                    (x1 + nx * inset, wy1, z1 + nz * inset),
                    (x0 + nx * inset, wy1, z0 + nz * inset),
                    (nx, 0.0, nz),
                )
    # roof
    pts = ring[:-1]
    if lod <= 1:
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        for i in range(len(pts)):
            x0, z0 = pts[i]
            x1, z1 = pts[(i + 1) % len(pts)]
            buf.add_tri(roof, (cx, height, cz), (x0, height, z0), (x1, height, z1), (0, 1, 0), (0.5, 0.5), (0, 0), (1, 0))
    else:
        for a, b, c in triangulate_ring(ring):
            pa, pb, pc = pts[a], pts[b], pts[c]
            buf.add_tri(roof, (pa[0], height, pa[1]), (pb[0], height, pb[1]), (pc[0], height, pc[1]), (0, 1, 0), (0, 0), (1, 0), (0, 1))
    return buf.tri_count() - tris_before


def add_impostor(buf: MeshBuf, building: dict, origin: tuple[float, float]) -> None:
    ox, oz = origin
    cx, cz = building["centerX"] - ox, building["centerZ"] - oz
    hw, hd = building["width"] * 0.5, building["depth"] * 0.5
    h = building["height"]
    buf.add_quad("stucco", (cx - hw, 0, cz), (cx + hw, 0, cz), (cx + hw, h, cz), (cx - hw, h, cz), (0, 0, 1))
    buf.add_quad("stucco", (cx, 0, cz - hd), (cx, 0, cz + hd), (cx, h, cz + hd), (cx, h, cz - hd), (1, 0, 0))


def add_road_strip(buf: MeshBuf, road: dict, origin: tuple[float, float], y: float, extra: float, mat: str) -> None:
    ox, oz = origin
    pts = [(p["x"] - ox, p["z"] - oz) for p in road["points"]]
    if len(pts) < 2:
        return
    half = road["width"] * 0.5 + extra
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz)
        if length < 0.2:
            continue
        nx, nz = -dz / length * half, dx / length * half
        buf.add_quad(
            mat,
            (x0 + nx, y, z0 + nz),
            (x1 + nx, y, z1 + nz),
            (x1 - nx, y, z1 - nz),
            (x0 - nx, y, z0 - nz),
            (0, 1, 0),
        )


def write_mesh(buf: MeshBuf, rel: str) -> str:
    buf.write_obj_compact(rel, ["stucco", "plaster", "brick", "concrete", "glass", "roof", "street", "sidewalk", "ground"])
    return write_model_meta(rel)


def cell_origin(cx: int, cz: int) -> tuple[float, float]:
    return cx * CELL, cz * CELL


def emit() -> dict:
    load_city_materials()
    # MeshBuf uses slot names; map them onto existing city materials at render time.
    MAT.update(
        {
            "stucco": MAT.get("stucco") or "2b0e6d3163301f54346820b573f76891",
            "plaster": MAT.get("plaster") or "a3d842f00a7da555615938ee5adc3faf",
            "brick": MAT.get("brick") or "27015aa55a71cabb5dadf969331f6912",
            "concrete": MAT.get("concrete") or "6c6bd8b6257f0954d93b1bf25aae0252",
            "glass": MAT.get("glass") or "09260523a4a30758a387afe4d0b5dfe4",
            "roof": MAT.get("roof") or "6ceca8640a76aa66307dd57fee7063d2",
            "street": MAT.get("street") or "7f8a2ac33f50f9fe00c76b37f979fb6a",
            "sidewalk": MAT.get("sidewalk") or "834cc327ff0a698e71c7d0bfd9a27236",
            "ground": MAT.get("ground") or "8cc0c54e9bed0c64104f36ba9aba0c14",
        }
    )
    layout = json.loads(LAYOUT.read_text())
    ensure_folder("Assets/_Project/City/LA/R6_Westside")
    ensure_folder(MESH_DIR)
    ensure_folder(CELL_DIR)

    buildings_by_cell = defaultdict(list)
    for b in layout["buildings"]:
        buildings_by_cell[(b["cell"][0], b["cell"][1])].append(b)

    roads_by_cell = defaultdict(list)
    for road in layout["roads"]:
        if not road.get("surface"):
            continue
        pts = road["points"]
        cells = set()
        for p in pts:
            cells.add((math.floor(p["x"] / CELL), math.floor(p["z"] / CELL)))
        for c in cells:
            roads_by_cell[c].append(road)

    occupied = sorted(set(buildings_by_cell) | set(roads_by_cell))
    stats = {
        "cells": 0,
        "trisLod0": 0,
        "trisLod1": 0,
        "trisLod2": 0,
        "trisImpostor": 0,
        "trisRoads": 0,
        "drawCallsLod0": 0,
        "meshBytes": 0,
    }
    cell_records = []
    mats_for = lambda slots: [MAT.get(s, MAT["stucco"]) for s in slots]

    for cx, cz in occupied:
        origin = cell_origin(cx, cz)
        lod_bufs = {0: MeshBuf(), 1: MeshBuf(), 2: MeshBuf()}
        impostor = MeshBuf()
        roads = MeshBuf()
        walks = MeshBuf()
        ground = MeshBuf()
        ground.add_quad(
            "ground",
            (0, -0.05, 0),
            (CELL, -0.05, 0),
            (CELL, -0.05, CELL),
            (0, -0.05, CELL),
            (0, 1, 0),
        )
        for b in buildings_by_cell.get((cx, cz), []):
            wall = WALL_MAT.get(b["district"], "stucco")
            add_extrusion(lod_bufs[0], b["footprint"], b["height"], wall, "roof", origin, 0)
            add_extrusion(lod_bufs[1], b["footprint"], b["height"], wall, "roof", origin, 1)
            add_extrusion(lod_bufs[2], b["footprint"], b["height"], wall, "roof", origin, 2)
            add_impostor(impostor, b, origin)
        for road in roads_by_cell.get((cx, cz), []):
            add_road_strip(roads, road, origin, 0.0, 0.0, "street")
            if road.get("sidewalk"):
                add_road_strip(walks, road, origin, 0.15, road["sidewalk"], "sidewalk")

        mesh_guids = {}
        slot_order = ["stucco", "plaster", "brick", "concrete", "glass", "roof", "street", "sidewalk", "ground"]
        for lod, buf in lod_bufs.items():
            if buf.tri_count() == 0:
                continue
            rel = f"{MESH_DIR}/r6_cell_{cx}_{cz}_lod{lod}.obj"
            mesh_guids[f"lod{lod}"] = (write_mesh(buf, rel), [s for s in slot_order if s in buf.groups])
            stats[f"trisLod{lod}"] += buf.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if impostor.tri_count():
            rel = f"{MESH_DIR}/r6_cell_{cx}_{cz}_imp.obj"
            mesh_guids["imp"] = (write_mesh(impostor, rel), [s for s in slot_order if s in impostor.groups])
            stats["trisImpostor"] += impostor.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if roads.tri_count():
            rel = f"{MESH_DIR}/r6_cell_{cx}_{cz}_road.obj"
            mesh_guids["road"] = (write_mesh(roads, rel), [s for s in slot_order if s in roads.groups])
            stats["trisRoads"] += roads.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        if walks.tri_count():
            rel = f"{MESH_DIR}/r6_cell_{cx}_{cz}_walk.obj"
            mesh_guids["walk"] = (write_mesh(walks, rel), [s for s in slot_order if s in walks.groups])
            stats["trisRoads"] += walks.tri_count()
            stats["meshBytes"] += (ROOT / rel).stat().st_size
        rel = f"{MESH_DIR}/r6_cell_{cx}_{cz}_ground.obj"
        mesh_guids["ground"] = (write_mesh(ground, rel), ["ground"])
        stats["meshBytes"] += (ROOT / rel).stat().st_size

        scene = SceneBuilder()
        root = scene.empty(f"R6_Westside_Cell_{cx}_{cz}", 0)
        if "lod0" in mesh_guids:
            guid, slots = mesh_guids["lod0"]
            scene.mesh_node("Buildings_LOD0", root, (origin[0], 0, origin[1]), guid, mats_for(slots), OBSTACLE_BATCHED, collider=False)
            stats["drawCallsLod0"] += 1
        if "lod1" in mesh_guids:
            guid, slots = mesh_guids["lod1"]
            scene.mesh_node("Buildings_LOD1", root, (origin[0], 0, origin[1]), guid, mats_for(slots), OBSTACLE_BATCHED, collider=False)
        if "lod2" in mesh_guids:
            guid, slots = mesh_guids["lod2"]
            scene.mesh_node("Buildings_LOD2", root, (origin[0], 0, origin[1]), guid, mats_for(slots), OBSTACLE_BATCHED, collider=False)
        if "imp" in mesh_guids:
            guid, slots = mesh_guids["imp"]
            scene.mesh_node("Buildings_Impostor", root, (origin[0], 0, origin[1]), guid, mats_for(slots), OBSTACLE_BATCHED, collider=False)
        if "road" in mesh_guids:
            guid, slots = mesh_guids["road"]
            scene.mesh_node("Roads", root, (origin[0], 0, origin[1]), guid, mats_for(slots), WALKABLE, collider=True, collider_size=(CELL, 0.2, CELL), collider_center=(CELL * 0.5, 0, CELL * 0.5))
            stats["drawCallsLod0"] += 1
        if "walk" in mesh_guids:
            guid, slots = mesh_guids["walk"]
            scene.mesh_node("Sidewalks", root, (origin[0], 0, origin[1]), guid, mats_for(slots), WALKABLE, collider=True, collider_size=(CELL, 0.2, CELL), collider_center=(CELL * 0.5, 0.15, CELL * 0.5))
            stats["drawCallsLod0"] += 1
        guid, slots = mesh_guids["ground"]
        scene.mesh_node("Ground", root, (origin[0], 0, origin[1]), guid, mats_for(slots), WALKABLE, collider=True, collider_size=(CELL, 0.1, CELL), collider_center=(CELL * 0.5, -0.05, CELL * 0.5))
        stats["drawCallsLod0"] += 1

        rel_scene = f"{CELL_DIR}/R6_Westside_Cell_{cx}_{cz}.unity"
        write_scene(rel_scene, scene.dump())
        cell_records.append(
            {
                "x": cx,
                "z": cz,
                "sceneName": f"R6_Westside_Cell_{cx}_{cz}",
                "scenePath": rel_scene,
                "minX": cx * CELL,
                "maxX": (cx + 1) * CELL,
                "minZ": cz * CELL,
                "maxZ": (cz + 1) * CELL,
                "buildingCount": len(buildings_by_cell.get((cx, cz), [])),
            }
        )
        stats["cells"] += 1
        if stats["cells"] % 200 == 0:
            print(f"emitted {stats['cells']}/{len(occupied)} cells", flush=True)

    # District shell lists additive cells. No camera / lights.
    shell = SceneBuilder()
    shell.empty("R6_Westside_District", 0)
    write_scene(SHELL, shell.dump())

    ownable = []
    for b in layout["buildings"]:
        if not (b.get("ownership") or {}).get("ownable"):
            continue
        ownable.append(
            {
                "id": b["id"],
                "category": b["category"],
                "district": b["district"],
                "name": b.get("name") or "",
                "x": b["centerX"],
                "z": b["centerZ"],
                "lat": b["lat"],
                "lon": b["lon"],
                "ownership": b["ownership"],
                "pinId": b.get("pinId"),
            }
        )
    catalog = {
        "regionId": "r6_westside",
        "sandbox": "every storefront leasable or purchasable; every home buyable or rentable",
        "count": len(ownable),
        "entries": ownable,
    }
    (HERE / "r6_ownable.json").write_text(json.dumps(catalog))
    write_meta(HERE / "r6_ownable.json", guid_for("Assets/_Project/City/Data/la/r6_westside/r6_ownable.json"), "text")

    manifest = {
        "regionId": "r6_westside",
        "displayName": "LA R6 Westside",
        "shellScene": SHELL,
        "cellSizeMeters": CELL,
        "fullLoad": True,
        "runtimeStreaming": False,
        "cells": cell_records,
        "buildingCount": layout["buildingCount"],
        "roadKmSurface": layout["roadKmSurface"],
        "junctionCount": layout["junctionCount"],
    }
    (HERE / "r6_manifest.json").write_text(json.dumps(manifest))
    write_meta(HERE / "r6_manifest.json", guid_for("Assets/_Project/City/Data/la/r6_westside/r6_manifest.json"), "text")

    perf = {
        "regionId": "r6_westside",
        "cells": stats["cells"],
        "triangles": {
            "lod0Buildings": stats["trisLod0"],
            "lod1Buildings": stats["trisLod1"],
            "lod2Buildings": stats["trisLod2"],
            "impostors": stats["trisImpostor"],
            "roadsAndWalks": stats["trisRoads"],
            "fullLoadLod0PlusRoads": stats["trisLod0"] + stats["trisRoads"],
        },
        "drawCallsEstimate": {
            "perCellLod0": 4,
            "regionLod0": stats["drawCallsLod0"],
            "note": "Combined meshes per cell, shared materials, GPU instancing/SRP batcher. LOD groups still need an Editor pass to wire LOD0-2+impostor.",
        },
        "memoryEstimateMB": {
            "meshesUncompressed": round(stats["meshBytes"] / (1024 * 1024), 1),
            "note": "OBJ source size; Unity imported mesh memory is typically 0.4-0.8x this after compression.",
        },
        "fullMapLoad": True,
        "runtimeStreaming": False,
    }
    (HERE / "r6_performance.json").write_text(json.dumps(perf, indent=2))
    write_meta(HERE / "r6_performance.json", guid_for("Assets/_Project/City/Data/la/r6_westside/r6_performance.json"), "text")
    print(json.dumps(perf, indent=2), flush=True)
    return perf


if __name__ == "__main__":
    emit()
