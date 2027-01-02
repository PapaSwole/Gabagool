#!/usr/bin/env python3
"""Validate V10 layout overlaps and ownable quota."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[6]
LAYOUT = ROOT / "Assets/_Project/City/Data/vegas/henderson/layout.json"
REGISTRY = ROOT / "Assets/_Project/City/Data/vegas/vegas_ownable_registry.json"


def main() -> int:
    layout = json.loads(LAYOUT.read_text())
    registry = json.loads(REGISTRY.read_text())
    buildings = layout["buildings"]
    polys = []
    ids = set()
    dup = 0
    for b in buildings:
        if b["id"] in ids:
            dup += 1
        ids.add(b["id"])
        poly = Polygon(b["footprint"])
        if not poly.is_valid:
            poly = poly.buffer(0)
        polys.append(poly)
    tree = STRtree(polys)
    overlaps = 0
    for i, poly in enumerate(polys):
        for hi in tree.query(poly):
            j = int(hi)
            if j <= i:
                continue
            if poly.intersection(polys[j]).area > 0.04:
                overlaps += 1
    corridors = []
    for road in layout["roads"]:
        if len(road["points"]) < 2:
            continue
        line = LineString([(p["x"], p["z"]) for p in road["points"]])
        corridors.append(line.buffer(float(road["width"]) * 0.5, cap_style=2))
    ctree = STRtree(corridors) if corridors else None
    road_hits = 0
    if ctree is not None:
        for poly in polys:
            for hi in ctree.query(poly):
                if poly.intersection(corridors[int(hi)]).area > 1.0:
                    road_hits += 1
                    break
    v10 = [r for r in registry["records"] if r["region"] == "V10"]
    businesses = sum(1 for r in v10 if r["kind"] == "business")
    homes = sum(1 for r in v10 if r["kind"] == "home")
    report = {
        "buildings": len(buildings),
        "duplicateIds": dup,
        "buildingOverlaps": overlaps,
        "roadOverlaps": road_hits,
        "v10Businesses": businesses,
        "v10Homes": homes,
        "quotaBusinesses": 220,
        "quotaHomes": 1600,
    }
    out = LAYOUT.parent / "validation.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    ok = dup == 0 and overlaps == 0 and businesses >= 220 and homes >= 1600
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
