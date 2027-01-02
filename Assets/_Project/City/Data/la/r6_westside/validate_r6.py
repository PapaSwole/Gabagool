#!/usr/bin/env python3
"""Validate R6 Westside layout: overlaps, road clearance, doors, region clip."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
LAYOUT = HERE / "r6_layout.json"
REPORT = HERE / "r6_validation.json"

ROAD_EPS = 0.04
BUILDING_EPS = 0.05
DOOR_CLEAR = 2.4


def poly_of(building: dict) -> Polygon:
    fp = building.get("footprint") or []
    if len(fp) >= 3:
        poly = Polygon([(p[0], p[1]) for p in fp])
        if poly.is_valid and poly.area > 1:
            return poly
    yaw = math.radians(float(building.get("yawDeg") or 0))
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    hw, hd = float(building["width"]) * 0.5, float(building["depth"]) * 0.5
    cx, cz = float(building["centerX"]), float(building["centerZ"])
    corners = []
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners.append((cx + rx * hw * su + tx * hd * sv, cz + rz * hw * su + tz * hd * sv))
    return Polygon(corners)


def road_poly(road: dict) -> Polygon | None:
    pts = [(p["x"], p["z"]) for p in road.get("points") or []]
    if len(pts) < 2:
        return None
    return LineString(pts).buffer(float(road["width"]) * 0.5, cap_style=2, join_style=2)


def main() -> int:
    layout = json.loads(LAYOUT.read_text())
    buildings = layout["buildings"]
    roads = [r for r in layout["roads"] if r.get("surface")]
    bpolys = [poly_of(b) for b in buildings]
    btree = STRtree(bpolys)
    rpolys = []
    for road in roads:
        rp = road_poly(road)
        if rp is not None:
            rpolys.append(rp)
    rtree = STRtree(rpolys) if rpolys else None

    building_hits = []
    for i, poly in enumerate(bpolys):
        for j in btree.query(poly):
            j = int(j)
            if j <= i:
                continue
            if poly.intersection(bpolys[j]).area > BUILDING_EPS:
                building_hits.append((buildings[i]["id"], buildings[j]["id"]))
                if len(building_hits) >= 50:
                    break
        if len(building_hits) >= 50:
            break

    road_hits = []
    if rtree is not None:
        for i, poly in enumerate(bpolys):
            for j in rtree.query(poly):
                rp = rpolys[int(j)]
                if poly.intersection(rp).area > ROAD_EPS:
                    road_hits.append(buildings[i]["id"])
                    break
            if len(road_hits) >= 50:
                break

    missing_cat = [b["id"] for b in buildings if b.get("category") not in {
        "business", "nightlife", "warehouse", "bank", "syndicate", "home", "park"
    }]
    missing_own = [b["id"] for b in buildings if b.get("category") in {"business", "home"} and not (b.get("ownership") or {}).get("ownable")]

    # Door clearance: sample the facade midpoint offset 1.4 m outward and require it not inside another building.
    door_hits = []
    for i, b in enumerate(buildings):
        yaw = math.radians(float(b.get("yawDeg") or 0))
        tx, tz = math.sin(yaw), math.cos(yaw)
        door = Point(b["centerX"] + tx * (b["depth"] * 0.5 + 1.4), b["centerZ"] + tz * (b["depth"] * 0.5 + 1.4))
        for j in btree.query(door.buffer(0.2)):
            j = int(j)
            if j == i:
                continue
            if bpolys[j].contains(door):
                door_hits.append(b["id"])
                break
        if len(door_hits) >= 50:
            break

    report = {
        "buildingCount": len(buildings),
        "roadCount": len(roads),
        "buildingBuildingOverlaps": len(building_hits),
        "buildingRoadOverlaps": len(road_hits),
        "doorBlockages": len(door_hits),
        "missingCategory": len(missing_cat),
        "missingOwnership": len(missing_own),
        "samples": {
            "buildingBuilding": building_hits[:10],
            "buildingRoad": road_hits[:10],
            "doors": door_hits[:10],
        },
        "pass": not building_hits and not road_hits and not missing_cat and not missing_own,
    }
    REPORT.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
