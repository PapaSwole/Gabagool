#!/usr/bin/env python3
"""Validate Vegas parking clearance against OSM buildings and roads."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from build_layout import (
    as_polygon,
    index_nodes,
    load_osm,
    relation_polygon,
    road_width,
    way_coords,
)
from georef import ROOT, resolve

DATA = ROOT / "Assets/_Project/City/Data/vegas/parking"


def main() -> int:
    layout = json.loads((DATA / "parking_layout.json").read_text())
    frame = resolve()
    buildings_osm = load_osm("buildings")
    roads_osm = load_osm("roads")
    b_nodes = index_nodes(buildings_osm)
    b_ways = {el["id"]: el for el in buildings_osm["elements"] if el["type"] == "way"}
    r_nodes = index_nodes(roads_osm)

    building_polys = []
    for way in b_ways.values():
        tags = way.get("tags") or {}
        if tags.get("building") == "parking":
            continue
        poly = as_polygon(way_coords(way, b_nodes, frame))
        if poly:
            building_polys.append(poly)
    buildings = unary_union(building_polys) if building_polys else None

    road_polys = []
    for way in roads_osm["elements"]:
        if way["type"] != "way":
            continue
        tags = way.get("tags") or {}
        pts = way_coords(way, r_nodes, frame)
        if len(pts) < 2:
            continue
        road_polys.append(LineString(pts).buffer(road_width(tags) * 0.5, cap_style=2))
    roads = unary_union(road_polys) if road_polys else None

    building_hits = []
    road_hits = []
    for lot in layout["lots"]:
        poly = Polygon(lot["polygon"])
        if buildings and lot["kind"] != "garage" and poly.intersection(buildings).area > 1.0:
            building_hits.append(lot["id"])
        if roads and poly.intersection(roads).area > 2.0:
            road_hits.append(lot["id"])
    for arr in layout["arrivals"]:
        pt = Point(arr["x"], arr["z"])
        if roads and roads.contains(pt):
            road_hits.append(arr["id"])
        if buildings and arr["kind"] != "porte_cochere" and buildings.contains(pt):
            building_hits.append(arr["id"])

    report = {
        "lots": len(layout["lots"]),
        "arrivals": len(layout["arrivals"]),
        "building_overlaps": building_hits,
        "road_blockages": road_hits,
        "ok": not building_hits and not road_hits,
    }

    # Existing city validators. They inspect committed ring scenes, not this layer.
    extra = {}
    for script in (
        "Tools/CityPipeline/vegas/validate_overlaps.py",
        "Tools/CityPipeline/vegas/validate_road_buildings.py",
    ):
        path = ROOT / script
        if not path.exists():
            extra[script] = "missing"
            continue
        proc = subprocess.run(
            [sys.executable, str(path)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        extra[script] = {
            "exit": proc.returncode,
            "tail": (proc.stdout + proc.stderr)[-1500:],
        }
    report["existing_validators"] = extra
    (DATA / "validation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in ("lots", "arrivals", "ok")}, indent=2))
    print("building_overlaps", len(building_hits), "road_blockages", len(road_hits))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
