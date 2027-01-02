#!/usr/bin/env python3
"""Validate R3 layout: building overlaps, road clearance, doorway size, clip."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(ROOT / "Tools/CityPipeline/vegas"))

from overlap import BUILDING_GAP, ROAD_CLEARANCE, building_polygon, source_polygon  # noqa: E402

LAYOUT = HERE / "r3_layout.json"


def poly_of(building: dict) -> Polygon:
    poly = source_polygon(building)
    if not poly.is_valid:
        poly = make_valid(poly)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly


def main() -> int:
    layout = json.loads(LAYOUT.read_text())
    buildings = []
    for rel in layout.get("buildingChunks") or []:
        buildings.extend(json.loads((HERE / rel).read_text()))
    if not buildings:
        buildings = layout.get("buildings") or []
    roads = json.loads((HERE / "r3_roads.json").read_text()) if (HERE / "r3_roads.json").exists() else (layout.get("roads") or [])
    errors = []

    if layout.get("doorWidth") != 2.4 or layout.get("doorHeight") != 2.8:
        errors.append("door size must stay 2.4 x 2.8 m")

    polys = []
    for b in buildings:
        try:
            polys.append(poly_of(b))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"bad footprint {b.get('id')}: {exc}")
            polys.append(Polygon())
        if b.get("category") not in {"business", "nightlife", "warehouse", "bank", "syndicate", "home", "park"}:
            errors.append(f"untagged building {b.get('id')}")
        if b.get("category") == "home" and b.get("tenure") != "buy_or_rent":
            errors.append(f"home tenure {b.get('id')}")
        if b.get("category") in {"business", "nightlife", "warehouse", "bank", "syndicate"} and b.get("tenure") != "lease_or_buy":
            errors.append(f"storefront tenure {b.get('id')}")

    tree = STRtree(polys) if polys else None
    overlap_pairs = 0
    if tree is not None:
        for i, poly in enumerate(polys):
            if poly.is_empty:
                continue
            for j in tree.query(poly.buffer(BUILDING_GAP)):
                j = int(j)
                if j <= i:
                    continue
                other = polys[j]
                if poly.buffer(BUILDING_GAP * 0.5).intersects(other) and poly.intersection(other).area > 0.05:
                    overlap_pairs += 1
                    if overlap_pairs <= 12:
                        errors.append(f"building overlap {buildings[i]['id']} x {buildings[j]['id']}")
    if overlap_pairs:
        errors.append(f"building overlap pairs: {overlap_pairs}")

    road_polys = []
    for road in roads:
        pts = [(p["x"], p["z"]) for p in road.get("points") or []]
        if len(pts) < 2:
            continue
        half = 0.5 * float(road.get("width") or 10.0) + ROAD_CLEARANCE
        road_polys.append(LineString(pts).buffer(half, cap_style=2, join_style=2))
    road_hits = 0
    if road_polys:
        rtree = STRtree(road_polys)
        for i, poly in enumerate(polys):
            if poly.is_empty:
                continue
            for idx in rtree.query(poly):
                if poly.intersection(road_polys[int(idx)]).area > 0.4:
                    road_hits += 1
                    if road_hits <= 12:
                        errors.append(f"building in lane {buildings[i]['id']} road {roads[int(idx)]['id']}")
                    break
    if road_hits:
        errors.append(f"buildings intersecting carriageways: {road_hits}")

    # Cell assignment sanity.
    for b in buildings:
        cx = int(math.floor(float(b["centerX"]) / 128.0))
        cz = int(math.floor(float(b["centerZ"]) / 128.0))
        if cx != int(b["cellX"]) or cz != int(b["cellZ"]):
            errors.append(f"cell mismatch {b['id']}")
            break

    report = {
        "ok": not errors,
        "buildingCount": len(buildings),
        "roadCount": len(roads),
        "overlapPairs": overlap_pairs,
        "roadHits": road_hits,
        "errors": errors[:40],
        "errorCount": len(errors),
    }
    (HERE / "r3_validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
