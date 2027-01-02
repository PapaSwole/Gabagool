#!/usr/bin/env python3
"""Validate Vegas West: building overlaps, road clearance, door width, stable ids."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
LAYOUT = HERE / "west_layout.json"
REPORT = HERE / "west_validation.json"


def poly_of(b):
    fp = b.get("footprint") or []
    if len(fp) >= 3:
        poly = Polygon([(p[0], p[1]) for p in fp])
        if poly.is_valid and poly.area > 1:
            return poly
    yaw = math.radians(float(b.get("yawDeg") or 0))
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    hw, hd = b["width"] * 0.5, b["depth"] * 0.5
    corners = []
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners.append((b["centerX"] + rx * hw * su + tx * hd * sv, b["centerZ"] + rz * hw * su + tz * hd * sv))
    return Polygon(corners)


def main() -> int:
    layout = json.loads(LAYOUT.read_text())
    buildings = layout["buildings"]
    roads = [r for r in layout["roads"] if r.get("surface")]
    bpolys = [poly_of(b) for b in buildings]
    btree = STRtree(bpolys)
    rpolys = []
    for road in roads:
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) >= 2:
            rpolys.append(LineString(pts).buffer(road["width"] * 0.5, cap_style=2, join_style=2))
    rtree = STRtree(rpolys) if rpolys else None

    bb = []
    for i, poly in enumerate(bpolys):
        for j in btree.query(poly):
            j = int(j)
            if j <= i:
                continue
            if poly.intersection(bpolys[j]).area > 0.05:
                bb.append((buildings[i]["id"], buildings[j]["id"]))
                break
        if len(bb) >= 40:
            break

    br = []
    if rtree is not None:
        for i, poly in enumerate(bpolys):
            for j in rtree.query(poly):
                if poly.intersection(rpolys[int(j)]).area > 0.04:
                    br.append(buildings[i]["id"])
                    break
            if len(br) >= 40:
                break

    ids = [b["id"] for b in buildings]
    dup = len(ids) - len(set(ids))
    bad_door = [b["id"] for b in buildings if (b.get("door") or {}).get("width") != 2.4 or (b.get("door") or {}).get("height") != 2.8]
    missing_slot = [
        b["id"] for b in buildings
        if b["category"] in {"business", "nightlife", "warehouse", "bank", "syndicate"} and not b.get("interiorCategory")
    ]
    report = {
        "buildingCount": len(buildings),
        "buildingBuildingOverlaps": len(bb),
        "buildingRoadOverlaps": len(br),
        "duplicateIds": dup,
        "badDoors": len(bad_door),
        "missingInteriorSlots": len(missing_slot),
        "pass": not bb and not br and dup == 0 and not bad_door and not missing_slot,
        "samples": {"bb": bb[:8], "br": br[:8]},
    }
    REPORT.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
