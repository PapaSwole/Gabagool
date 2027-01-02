#!/usr/bin/env python3
"""Build South Strip layout by extending existing Ring 2 buildings with new GIS."""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, shape
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/south_strip"
sys.path.insert(0, str(ROOT / "Tools/CityPipeline/vegas"))
from projection import LocalTangentPlane  # noqa: E402

ORIGIN_LAT = 36.17005
ORIGIN_LON = -115.14155
CELL = 128.0
PLANE = LocalTangentPlane(ORIGIN_LAT, ORIGIN_LON)
MIN_AREA = 18.0

LANDMARKS = [
    {"id": "mandalay_bay", "name": "Mandala Bay", "lat": 36.0918, "lon": -115.1760, "category": "nightlife", "interior": "Nightclub"},
    {"id": "luxor", "name": "Luxar", "lat": 36.0955, "lon": -115.1761, "category": "nightlife", "interior": "Nightclub"},
    {"id": "excalibur", "name": "Excelsior", "lat": 36.0988, "lon": -115.1754, "category": "nightlife", "interior": "Nightclub"},
    {"id": "nyny", "name": "Gotham Gotham", "lat": 36.1024, "lon": -115.1745, "category": "nightlife", "interior": "Nightclub"},
    {"id": "mgm_grand", "name": "Metro Grand", "lat": 36.1024, "lon": -115.1695, "category": "nightlife", "interior": "Nightclub"},
    {"id": "tropicana", "name": "Tropicana", "lat": 36.1010, "lon": -115.1720, "category": "nightlife", "interior": "Nightclub"},
    {"id": "welcome_sign", "name": "Welcome to Fabulous Las Vegas", "lat": 36.0821, "lon": -115.1728, "category": "park", "interior": ""},
    {"id": "allegiant_stadium", "name": "Allegiant Stadium", "lat": 36.0908, "lon": -115.1833, "category": "park", "interior": ""},
    {"id": "tmobile_arena", "name": "T-Mobile Arena", "lat": 36.1027, "lon": -115.1784, "category": "nightlife", "interior": "Nightclub"},
    {"id": "toshiba_plaza", "name": "Toshiba Plaza", "lat": 36.1022, "lon": -115.1780, "category": "park", "interior": ""},
]


def to_local(lat, lon):
    return PLANE.to_local(lat, lon)


def cell_of(x, z):
    return math.floor(x / CELL), math.floor(z / CELL)


def valid_poly(geom):
    if geom is None or geom.is_empty:
        return None
    if not geom.is_valid:
        geom = make_valid(geom)
    if geom.geom_type == "MultiPolygon":
        geom = max(geom.geoms, key=lambda g: g.area)
    if geom.geom_type != "Polygon":
        return None
    return geom


def load_region():
    data = json.loads((HERE / "region.geojson").read_text())
    ring = data["features"][0]["geometry"]["coordinates"][0]
    local = [to_local(lat, lon) for lon, lat in ring]
    return valid_poly(Polygon(local))


def load_existing():
    buildings = []
    for rel in (
        "Assets/_Project/City/Data/ring02/south_layout.json",
        "Assets/_Project/City/Data/ring02/southeast_layout.json",
        "Assets/_Project/City/Data/ring02/gap_layout.json",
    ):
        path = ROOT / rel
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        for b in data.get("buildings") or []:
            rec = dict(b)
            rec["_layout"] = rel
            buildings.append(rec)
    return buildings


def existing_poly(b):
    fp = b.get("footprint") or []
    if len(fp) >= 3:
        ring = [(p["x"], p["z"]) for p in fp]
        return valid_poly(Polygon(ring))
    # fallback OBB
    yaw = math.radians(b.get("yawDeg") or 0)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    hw, hd = float(b["width"]) * 0.5, float(b["depth"]) * 0.5
    cx, cz = float(b["centerX"]), float(b["centerZ"])
    corners = []
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners.append((cx + rx * hw * su + tx * hd * sv, cz + rz * hw * su + tz * hd * sv))
    return valid_poly(Polygon(corners))


def classify(tags, name, archetype):
    blob = " ".join([
        name or "",
        tags.get("amenity") or "",
        tags.get("shop") or "",
        tags.get("tourism") or "",
        tags.get("building") or "",
        tags.get("leisure") or "",
        archetype or "",
    ]).lower()
    if any(k in blob for k in ("pawn", "syndicate")):
        return "syndicate", "SyndicateBackroom"
    if "bank" in blob:
        return "bank", "Bank"
    if any(k in blob for k in ("casino", "nightclub", "theatre", "theater", "stadium", "arena", "resort")) or archetype == "resort":
        return "nightlife", "Nightclub"
    if any(k in blob for k in ("warehouse", "industrial")):
        return "warehouse", "Warehouse"
    if any(k in blob for k in ("park", "stadium", "pitch", "plaza")):
        return "park", ""
    if archetype == "residential" or (tags.get("building") or "") in {"house", "apartments", "residential"}:
        return "home", ""
    if any(k in blob for k in ("restaurant", "cafe", "fast_food", "bar", "pub")):
        interior = "Bar" if any(k in blob for k in ("bar", "pub")) else "Restaurant"
        return "business", interior
    if archetype in {"commercial", "tower"} or tags.get("shop") or tags.get("office"):
        interior = "Office" if tags.get("office") or archetype == "tower" else "Retail"
        return "business", interior
    return "business", "Retail"


def load_osm_buildings(region):
    path = CACHE / "osm.json"
    if not path.exists():
        return []
    osm = json.loads(path.read_text())
    out = []
    for el in osm.get("elements") or []:
        tags = el.get("tags") or {}
        if "building" not in tags:
            continue
        geom = el.get("geometry") or []
        pts = [to_local(n["lat"], n["lon"]) for n in geom if "lat" in n]
        if len(pts) < 3:
            continue
        poly = valid_poly(Polygon(pts))
        if poly is None or poly.area < MIN_AREA or not region.intersects(poly):
            continue
        clipped = valid_poly(poly.intersection(region))
        if clipped is None or clipped.area < MIN_AREA:
            continue
        out.append({"id": f"osm_{el['type']}_{el['id']}", "poly": clipped, "tags": tags, "source": "osm"})
    return out


def load_roads(region):
    path = CACHE / "osm.json"
    if not path.exists():
        return []
    osm = json.loads(path.read_text())
    roads = []
    skip = {"footway", "path", "steps", "cycleway", "corridor", "proposed", "construction"}
    for el in osm.get("elements") or []:
        tags = el.get("tags") or {}
        hw = tags.get("highway")
        if not hw or hw in skip:
            continue
        pts = [to_local(n["lat"], n["lon"]) for n in (el.get("geometry") or []) if "lat" in n]
        if len(pts) < 2:
            continue
        line = LineString(pts)
        if not region.intersects(line):
            continue
        clipped = line.intersection(region)
        geoms = [clipped] if clipped.geom_type == "LineString" else list(getattr(clipped, "geoms", []))
        width = 16.0 if hw.startswith("motorway") else 12.0 if hw in {"primary", "secondary"} else 8.5
        walk = 0.0 if hw.startswith("motorway") else 3.0
        for gi, geom in enumerate(geoms):
            if geom.geom_type != "LineString" or geom.length < 1:
                continue
            roads.append({
                "id": f"way/{el['id']}" + (f"#{gi}" if gi else ""),
                "name": tags.get("name") or "",
                "highway": hw,
                "width": width,
                "sidewalkWidth": walk,
                "freewayOwned": hw in {"motorway", "motorway_link"},
                "points": [{"x": round(x, 3), "z": round(z, 3)} for x, z in geom.coords],
                "length": round(geom.length, 3),
            })
    return roads


def main():
    region = load_region()
    existing = load_existing()
    reused = []
    exist_polys = []
    for b in existing:
        poly = existing_poly(b)
        if poly is None or not region.intersects(poly.centroid):
            continue
        rec = dict(b)
        rec["reused"] = True
        rec["stableId"] = f"vegas.south_strip.{b['id']}"
        cat, interior = classify({}, b.get("name") or "", b.get("archetype") or "")
        rec["category"] = cat
        rec["interiorCategory"] = interior
        rec["ownable"] = cat != "park"
        rec["leaseOrBuy"] = cat in {"business", "nightlife", "warehouse", "bank", "home"}
        rec["rentOrBuy"] = cat == "home"
        rec["playableFloors"] = "ground_lobby" if b.get("archetype") in {"tower", "resort"} else "ground"
        reused.append(rec)
        exist_polys.append(poly)
    tree = STRtree(exist_polys) if exist_polys else None

    roads_preview = load_roads(region)
    keepout = []
    for road in roads_preview:
        pts = [(p["x"], p["z"]) for p in road["points"]]
        if len(pts) < 2:
            continue
        keepout.append(LineString(pts).buffer(float(road["width"]) * 0.5 + float(road.get("sidewalkWidth") or 0) + 0.35, cap_style=2))
    keepout_union = None
    if keepout:
        from shapely.ops import unary_union
        keepout_union = unary_union(keepout)

    added = []
    for raw in load_osm_buildings(region):
        poly = raw["poly"]
        if tree is not None:
            hit = False
            for idx in tree.query(poly):
                other = exist_polys[int(idx)]
                if poly.intersects(other) and poly.intersection(other).area > 4.0:
                    hit = True
                    break
            if hit:
                continue
        poly = raw["poly"]
        if keepout_union is not None and poly.intersects(keepout_union):
            trimmed = valid_poly(poly.difference(keepout_union))
            if trimmed is None or trimmed.area < MIN_AREA:
                continue
            raw = dict(raw)
            raw["poly"] = trimmed
            poly = trimmed
        tags = raw["tags"]
        name = tags.get("name") or ""
        cat, interior = classify(tags, name, "")
        c = poly.centroid
        cx, cz = cell_of(c.x, c.y)
        height = 8.0
        if tags.get("height"):
            try:
                height = float(str(tags["height"]).replace("m", "").strip())
            except ValueError:
                pass
        elif tags.get("building:levels"):
            try:
                height = float(str(tags["building:levels"]).split(";")[0]) * 3.4
            except ValueError:
                pass
        added.append({
            "id": raw["id"],
            "stableId": f"vegas.south_strip.{raw['id']}",
            "source": "osm",
            "name": name,
            "archetype": "resort" if cat == "nightlife" and poly.area > 2000 else ("residential" if cat == "home" else "commercial"),
            "category": cat,
            "interiorCategory": interior,
            "ownable": cat != "park",
            "leaseOrBuy": cat in {"business", "nightlife", "warehouse", "bank", "home"},
            "rentOrBuy": cat == "home",
            "centerX": round(c.x, 3),
            "centerZ": round(c.y, 3),
            "height": round(height, 2),
            "area": round(poly.area, 2),
            "enterable": cat != "park",
            "cellX": cx,
            "cellZ": cz,
            "footprint": [{"x": round(x, 3), "z": round(z, 3)} for x, z in poly.exterior.coords[:-1]],
            "reused": False,
            "playableFloors": "ground",
        })

    # Final reject of any leftover overlap or road hit.
    cleaned = []
    added_polys = []
    for rec in added:
        poly = valid_poly(Polygon([(p["x"], p["z"]) for p in rec["footprint"]]))
        if poly is None:
            continue
        bad = False
        if tree is not None:
            for idx in tree.query(poly):
                other = exist_polys[int(idx)]
                if poly.intersects(other) and poly.intersection(other).area > 0.5:
                    bad = True
                    break
        if not bad and keepout_union is not None and poly.intersects(keepout_union) and poly.intersection(keepout_union).area > 0.5:
            bad = True
        if bad:
            continue
        cleaned.append(rec)
        added_polys.append(poly)
    added = cleaned

    buildings = reused + added
    roads = load_roads(region)
    landmarks = []
    for mark in LANDMARKS:
        x, z = to_local(mark["lat"], mark["lon"])
        landmarks.append({**mark, "x": round(x, 3), "z": round(z, 3), "inRegion": region.contains(Point(x, z)) or region.distance(Point(x, z)) < 80})

    cells = {}
    for b in buildings:
        key = (int(b.get("cellX") if b.get("cellX") is not None else cell_of(b["centerX"], b["centerZ"])[0]),
               int(b.get("cellZ") if b.get("cellZ") is not None else cell_of(b["centerX"], b["centerZ"])[1]))
        cells.setdefault(key, {"x": key[0], "z": key[1], "buildingCount": 0})
        cells[key]["buildingCount"] += 1

    existing_cells = set()
    cell_dir = ROOT / "Assets/_Project/City/Vegas/Vegas_R02/Cells"
    if cell_dir.exists():
        for p in cell_dir.glob("Vegas_R02_Cell_*.unity"):
            parts = p.stem.split("_")
            existing_cells.add((int(parts[-2]), int(parts[-1])))

    cell_list = []
    for (cx, cz), info in sorted(cells.items()):
        cell_list.append({
            **info,
            "existingRing02": (cx, cz) in existing_cells,
            "sceneName": f"Vegas_SouthStrip_Cell_{cx}_{cz}",
            "scenePath": f"Assets/_Project/City/Vegas/SouthStrip/Cells/Vegas_SouthStrip_Cell_{cx}_{cz}.unity",
        })

    counts = Counter(b["category"] for b in buildings)
    layout = {
        "regionId": "south_strip",
        "displayName": "South Strip",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": CELL,
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "buildings": buildings,
        "roads": roads,
        "landmarks": landmarks,
        "cells": cell_list,
        "buildingCounts": dict(counts),
        "buildingCount": len(buildings),
        "reusedCount": len(reused),
        "addedCount": len(added),
        "roadCount": len(roads),
        "roadKm": round(sum(r["length"] for r in roads) / 1000.0, 3),
        "cellCount": len(cell_list),
        "homeCount": counts.get("home", 0),
        "ownableCount": sum(1 for b in buildings if b.get("ownable")),
        "loadContract": {"fullMapUpFront": True, "runtimeStreaming": False},
        "reuseNote": "Existing Ring 2 south/southeast/gap buildings are referenced, not regenerated.",
    }
    (HERE / "south_strip_layout.json").write_text(json.dumps(layout))
    summary = {k: layout[k] for k in (
        "buildingCount", "reusedCount", "addedCount", "buildingCounts", "roadCount",
        "roadKm", "cellCount", "homeCount", "ownableCount",
    )}
    summary["landmarks"] = landmarks
    (HERE / "south_strip_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
