#!/usr/bin/env python3
"""Validate Henderson layout: ids, doors, interiors, building and road overlaps."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[6]
LAYOUT = ROOT / "Assets/_Project/City/Data/vegas/henderson_airport/layout.json"
EPS = 0.04


def main() -> int:
    layout = json.loads(LAYOUT.read_text())
    buildings = layout["buildings"]
    errors = []
    ids = [b["id"] for b in buildings]
    if len(ids) != len(set(ids)):
        errors.append("duplicate building ids")
    indices = [b["businessIndex"] for b in buildings if "businessIndex" in b]
    if len(indices) != len(set(indices)):
        errors.append("duplicate businessIndex")
    if indices and min(indices) < 4:
        errors.append("businessIndex overlaps Block01 0-3")

    polys = []
    for b in buildings:
        poly = Polygon(b["footprint"])
        if not poly.is_valid:
            poly = poly.buffer(0)
        polys.append(poly)
        door = b.get("door")
        if b.get("ownable"):
            if not door:
                errors.append(f"{b['id']} missing door")
            else:
                if abs(door["width"] - 2.4) > 1e-3 or abs(door["height"] - 2.8) > 1e-3:
                    errors.append(f"{b['id']} door size")
                interior = b.get("interior") or {}
                if interior.get("component") != "LAStorefrontInteriorSlot":
                    errors.append(f"{b['id']} missing interior slot")
                # Forward must point toward the centroid.
                fx, fz = door["forwardX"], door["forwardZ"]
                tx, tz = b["centerX"] - door["x"], b["centerZ"] - door["z"]
                if fx * tx + fz * tz <= 0:
                    errors.append(f"{b['id']} door forward does not enter building")

    tree = STRtree(polys)
    bb = 0
    for i, poly in enumerate(polys):
        for hi in tree.query(poly):
            j = int(hi)
            if j <= i:
                continue
            if poly.intersection(polys[j]).area > EPS:
                bb += 1
                if bb <= 8:
                    errors.append(f"building overlap {buildings[i]['id']} {buildings[j]['id']}")
    road_hits = 0
    corridors = []
    for road in layout["roads"]:
        line = LineString([(p["x"], p["z"]) for p in road["points"]])
        corridors.append(line.buffer(road["width"] * 0.5, cap_style=2))
    ctree = STRtree(corridors)
    for i, poly in enumerate(polys):
        for hi in ctree.query(poly):
            if poly.intersection(corridors[int(hi)]).area > 0.5:
                road_hits += 1
                if road_hits <= 8:
                    errors.append(f"road overlap {buildings[i]['id']}")
                break

    # Ring cells must stay empty of this region's buildings.
    occupied = set()
    vegas = ROOT / "Assets/_Project/City/Vegas"
    for folder in ("Vegas_R00", "Vegas_R01", "Vegas_R02"):
        for path in (vegas / folder / "Cells").glob("*.unity"):
            parts = path.stem.split("_")
            occupied.add((int(parts[-2]), int(parts[-1])))
    ring_hits = sum(1 for b in buildings if (b["cellX"], b["cellZ"]) in occupied)

    report = {
        "buildings": len(buildings),
        "buildingOverlaps": bb,
        "roadOverlaps": road_hits,
        "ringCellHits": ring_hits,
        "businessIndexMax": max(indices) if indices else None,
        "businessIndexOver1023": bool(indices and max(indices) > 1023),
        "errors": errors[:40],
        "errorCount": len(errors),
    }
    out = ROOT / "Assets/_Project/City/Data/vegas/henderson_airport/validation.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 1 if bb or road_hits or ring_hits or errors else 0


if __name__ == "__main__":
    sys.exit(main())
