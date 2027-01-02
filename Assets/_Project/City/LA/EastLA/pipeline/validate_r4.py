#!/usr/bin/env python3
"""Validate R4 East LA layout: overlaps, road clearance, tags, region clip."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import Polygon, box
from shapely.strtree import STRtree
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[5]
DATA = ROOT / "Assets/_Project/City/Data/la/r4_eastla"
LAYOUT = DATA / "r4_layout.json"


def poly_of(rec) -> Polygon:
    ring = rec.get("ring") or []
    if len(ring) < 3:
        return Polygon()
    p = Polygon([(x, z) for x, z in ring])
    return make_valid(p)


def main() -> int:
    if not LAYOUT.exists():
        print("FAIL: missing r4_layout.json")
        return 1
    layout = json.loads(LAYOUT.read_text())
    buildings = layout.get("buildings") or []
    fails = []
    warns = []
    if not buildings:
        fails.append("no buildings")
    cats = {"business", "nightlife", "warehouse", "bank", "syndicate", "home", "park"}
    missing_cat = [b["id"] for b in buildings if b.get("category") not in cats]
    if missing_cat:
        fails.append(f"untagged buildings: {len(missing_cat)}")
    not_ownable = [b["id"] for b in buildings if b.get("category") != "park" and not b.get("ownable")]
    if not_ownable:
        fails.append(f"sandbox ownable missing: {len(not_ownable)}")

    geoms = []
    ids = []
    for b in buildings:
        p = poly_of(b)
        if p.is_empty or p.area < 8:
            fails.append(f"degenerate {b['id']}")
            continue
        geoms.append(p)
        ids.append(b["id"])
    overlap_pairs = 0
    if geoms:
        tree = STRtree(geoms)
        for i, g in enumerate(geoms):
            for j in tree.query(g):
                j = int(j)
                if j <= i:
                    continue
                if g.intersection(geoms[j]).area > 0.05:
                    overlap_pairs += 1
                    if overlap_pairs <= 8:
                        fails.append(f"overlap {ids[i]} x {ids[j]}")
    if overlap_pairs:
        fails.append(f"building overlaps: {overlap_pairs}")

    # Road clearance using cached OSM if present
    cache = Path("/tmp/r4_cache")
    roads_path = cache / "r4_osm_roads.json"
    road_hits = 0
    if roads_path.exists() and geoms:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from rebuild_r4 import load_region_local, load_roads, road_polygons
        region, _, _ = load_region_local()
        roads, _, _, _ = load_roads(cache, region)
        lane_u, sidewalk_u, walk_u = road_polygons(roads)
        if not lane_u.is_empty:
            tree = STRtree(geoms)
            for idx in tree.query(lane_u):
                g = geoms[int(idx)]
                if g.intersection(lane_u).area > 0.35:
                    road_hits += 1
                    if road_hits <= 8:
                        fails.append(f"road-building {ids[int(idx)]}")
        if road_hits:
            fails.append(f"road-building hits: {road_hits}")
        sidewalk_hits = 0
        if not sidewalk_u.is_empty:
            tree = STRtree(geoms)
            for idx in tree.query(sidewalk_u):
                g = geoms[int(idx)]
                if g.intersection(sidewalk_u).area > 0.5:
                    sidewalk_hits += 1
            if sidewalk_hits:
                fails.append(f"sidewalk-building hits: {sidewalk_hits}")

    cells = layout.get("cells") or []
    missing_scenes = []
    for cell in cells:
        scene = ROOT / f"Assets/_Project/City/LA/EastLA/Cells/EastLA_Cell_{cell['x']}_{cell['z']}.unity"
        if not scene.exists():
            missing_scenes.append(scene.name)
    if missing_scenes:
        fails.append(f"missing cell scenes: {len(missing_scenes)}")

    pois = json.loads((DATA / "r4_map_pois.json").read_text())
    pin_names = {p["name"] for p in pois.get("pins") or []}
    for required in ["BOYLE HEIGHTS", "EAST LA", "EASTSIDE AUTO SHOP", "INDUSTRIAL CORRIDOR"]:
        if required not in pin_names:
            fails.append(f"missing map pin {required}")

    report = {
        "buildings": len(buildings),
        "cells": len(cells),
        "overlapPairs": overlap_pairs,
        "roadHits": road_hits,
        "fails": fails,
        "warns": warns,
        "status": "PASS" if not fails else "FAIL",
    }
    (DATA / "r4_validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
