#!/usr/bin/env python3
"""Validate R8 Valley layout: building overlaps, road clearance, cell seams."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Polygon, box
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
LAYOUT = json.loads((HERE / "r8_layout.json").read_text())
CELL = float(LAYOUT["cellSizeMeters"])


def yaw_axes(yaw_deg: float):
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    return rx, rz, tx, tz


def obb_corners(b):
    rx, rz, tx, tz = yaw_axes(float(b["yawDeg"]))
    hw, hd = float(b["width"]) * 0.5, float(b["depth"]) * 0.5
    cx, cz = float(b["centerX"]), float(b["centerZ"])
    return [
        (cx + rx * hw * su + tx * hd * sv, cz + rz * hw * su + tz * hd * sv)
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def axes(corners):
    out = []
    for i in range(len(corners)):
        x1, z1 = corners[i]
        x2, z2 = corners[(i + 1) % len(corners)]
        ex, ez = x2 - x1, z2 - z1
        length = math.hypot(ex, ez) or 1.0
        out.append((-ez / length, ex / length))
    return out


def sat_overlap(a, b, eps=0.04) -> bool:
    for ax, az in axes(a) + axes(b):
        pa = [x * ax + z * az for x, z in a]
        pb = [x * ax + z * az for x, z in b]
        if max(pa) < min(pb) + eps or max(pb) < min(pa) + eps:
            return False
    return True


def main() -> None:
    buildings = LAYOUT["buildings"]
    roads = LAYOUT["roads"]
    report = {
        "buildingOverlaps": 0,
        "roadBuildingHits": 0,
        "doorBlocked": 0,
        "seamFailures": 0,
        "missingCategory": 0,
        "samples": [],
    }

    polys = [Polygon(obb_corners(b)) for b in buildings]
    tree = STRtree(polys) if polys else None
    if tree is not None:
        for i, poly in enumerate(polys):
            for idx in tree.query(poly):
                j = int(idx)
                if j <= i:
                    continue
                if sat_overlap(obb_corners(buildings[i]), obb_corners(buildings[j])):
                    if poly.intersection(polys[j]).area > 0.4:
                        report["buildingOverlaps"] += 1
                        if len(report["samples"]) < 12:
                            report["samples"].append({"type": "building", "a": buildings[i]["id"], "b": buildings[j]["id"]})

    road_polys = []
    road_meta = []
    for road in roads:
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        poly = LineString(pts).buffer(float(road["width"]) * 0.5, cap_style=2, join_style=2)
        road_polys.append(poly)
        road_meta.append(road)
    road_tree = STRtree(road_polys) if road_polys else None
    if road_tree is not None:
        for b, poly in zip(buildings, polys):
            for idx in road_tree.query(poly):
                hit = poly.intersection(road_polys[int(idx)]).area
                if hit > 0.35:
                    report["roadBuildingHits"] += 1
                    if len(report["samples"]) < 12:
                        report["samples"].append({"type": "road", "building": b["id"], "road": road_meta[int(idx)]["id"]})
                    break
            if b.get("enterable"):
                # Door sits on the street-facing long edge; keep a 2.4 x 1.2 m apron clear of other buildings.
                yaw = math.radians(float(b["yawDeg"]))
                fx, fz = math.sin(yaw), math.cos(yaw)
                door = Polygon([
                    (b["centerX"] + fx * (b["depth"] * 0.5) - 1.2, b["centerZ"] + fz * (b["depth"] * 0.5) - 1.2),
                    (b["centerX"] + fx * (b["depth"] * 0.5) + 1.2, b["centerZ"] + fz * (b["depth"] * 0.5) + 1.2),
                    (b["centerX"] + fx * (b["depth"] * 0.5 + 1.2) + 1.2, b["centerZ"] + fz * (b["depth"] * 0.5 + 1.2) + 1.2),
                    (b["centerX"] + fx * (b["depth"] * 0.5 + 1.2) - 1.2, b["centerZ"] + fz * (b["depth"] * 0.5 + 1.2) - 1.2),
                ])
                if tree is not None:
                    for idx in tree.query(door):
                        other = buildings[int(idx)]
                        if other["id"] == b["id"]:
                            continue
                        if door.intersection(polys[int(idx)]).area > 0.5:
                            report["doorBlocked"] += 1
                            break
            if b.get("category") not in {"business", "nightlife", "warehouse", "bank", "syndicate", "home", "park"}:
                report["missingCategory"] += 1

    # Cell-edge seam check: road polygons clipped to neighboring cells must share the cut.
    by_cell = defaultdict(list)
    for poly in road_polys:
        minx, minz, maxx, maxz = poly.bounds
        for cx in range(math.floor(minx / CELL), math.floor(maxx / CELL) + 1):
            for cz in range(math.floor(minz / CELL), math.floor(maxz / CELL) + 1):
                clip = poly.intersection(box(cx * CELL, cz * CELL, (cx + 1) * CELL, (cz + 1) * CELL))
                if not clip.is_empty:
                    by_cell[(cx, cz)].append(clip)
    for (cx, cz), clips in by_cell.items():
        east = by_cell.get((cx + 1, cz))
        if not east:
            continue
        edge = LineString([((cx + 1) * CELL, cz * CELL), ((cx + 1) * CELL, (cz + 1) * CELL)])
        left = sum(c.intersection(edge).length for c in clips)
        right = sum(c.intersection(edge).length for c in east)
        if abs(left - right) > 1.5:
            report["seamFailures"] += 1

    report["ok"] = (
        report["buildingOverlaps"] == 0
        and report["roadBuildingHits"] == 0
        and report["doorBlocked"] == 0
        and report["seamFailures"] == 0
        and report["missingCategory"] == 0
    )
    report["counts"] = LAYOUT.get("stats")
    (HERE / "r8_validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
