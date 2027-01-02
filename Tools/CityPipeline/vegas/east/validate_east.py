#!/usr/bin/env python3
"""Validate V8 Eastside layout: region clip, overlaps, road clearance, doors, ids."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_east import obb_poly  # noqa: E402
from region import DATA, Region  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]


def main() -> int:
    layout = json.loads((DATA / "eastside_layout.json").read_text())
    region = Region()
    errors = []
    buildings = layout["buildings"]
    ids = [b["stableId"] for b in buildings]
    if len(ids) != len(set(ids)):
        errors.append("duplicate stable ids")
    indices = [b["businessIndex"] for b in buildings if "businessIndex" in b]
    if len(indices) != len(set(indices)):
        errors.append("duplicate businessIndex")
    if any(i < 10 for i in indices):
        errors.append("businessIndex collides with Block01 or Pelican")

    outside = 0
    for b in buildings:
        if not region.contains_xz(b["centerX"], b["centerZ"]):
            outside += 1
        if (b["cellX"], b["cellZ"]) in region.skip_cells:
            errors.append(f"{b['id']} sits in an existing Ring 0-2 cell")
            break
    if outside:
        errors.append(f"{outside} buildings outside V8")

    polys = [obb_poly(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"]) for b in buildings]
    tree = STRtree(polys) if polys else None
    overlaps = 0
    if tree is not None:
        for i, poly in enumerate(polys):
            for idx in tree.query(poly):
                j = int(idx)
                if j <= i:
                    continue
                if poly.intersection(polys[j]).area > 0.08:
                    overlaps += 1
                    if overlaps > 25:
                        break
            if overlaps > 25:
                break
    if overlaps:
        errors.append(f"building overlaps {overlaps}")

    buffers = []
    for road in layout["roads"]:
        if road["highway"] == "motorway_link":
            continue
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        buffers.append(LineString(pts).buffer(road["width"] * 0.5 + 0.4, cap_style=2, join_style=2))
    road_hits = 0
    if buffers and polys:
        rtree = STRtree(buffers)
        for poly in polys:
            for idx in rtree.query(poly):
                if poly.intersection(buffers[int(idx)]).area > 0.4:
                    road_hits += 1
                    break
    if road_hits:
        errors.append(f"buildings in roadway {road_hits}")

    door_bad = 0
    for b in buildings:
        if not b.get("enterable"):
            continue
        door = b.get("doorAnchor") or {}
        if door.get("doorWidth") != 2.4 or door.get("doorHeight") != 2.8:
            door_bad += 1
        if door.get("forward") != "intoBuilding":
            door_bad += 1
        if b.get("interiorCategory") not in {
            "Bank", "SyndicateBackroom", "Nightclub", "Bar", "Restaurant", "Retail", "Office", "Warehouse", "SupplyHub"
        }:
            door_bad += 1
    if door_bad:
        errors.append(f"door or interior slot problems {door_bad}")

    # Palms must stay off the carriageway.
    palm_hits = 0
    if buffers:
        rtree = STRtree(buffers)
        for d in layout["dressing"]:
            pt = Polygon([(d["x"] - 0.3, d["z"] - 0.3), (d["x"] + 0.3, d["z"] - 0.3), (d["x"] + 0.3, d["z"] + 0.3), (d["x"] - 0.3, d["z"] + 0.3)])
            for idx in rtree.query(pt):
                if pt.intersects(buffers[int(idx)]):
                    palm_hits += 1
                    break
    if palm_hits:
        errors.append(f"palms in roadway {palm_hits}")

    scenes = list((ROOT / "Assets/_Project/City/Vegas/Eastside/Cells").glob("Vegas_East_Cell_*.unity"))
    report = {
        "ok": not errors,
        "errors": errors,
        "buildings": len(buildings),
        "scenes": len(scenes),
        "businessIndexMax": max(indices) if indices else None,
        "overlaps": overlaps,
        "roadHits": road_hits,
        "palmHits": palm_hits,
    }
    (DATA / "eastside_validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
