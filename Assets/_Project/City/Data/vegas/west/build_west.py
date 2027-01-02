#!/usr/bin/env python3
"""Build Vegas West layout from cached OSM + city footprints.

Origin matches existing Rings 0-2: 36.17005, -115.14155. Cells already
generated in those rings are skipped. Freeway decks stay with the freeway
stage; this builder emits surface streets and keeps motorway corridors clear.
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/west"
PIPE = ROOT / "Tools/CityPipeline"
sys.path.insert(0, str(PIPE / "vegas"))
sys.path.insert(0, str(PIPE))

from projection import LocalTangentPlane  # noqa: E402
from classify import road_width, sidewalk_width  # noqa: E402

ORIGIN_LAT = 36.17005
ORIGIN_LON = -115.14155
CELL = 128.0
MIN_AREA = 18.0
MIN_SIDE = 3.6
ROAD_CLEAR = 0.35
SIDEWALK_DEFAULT = 3.0

SURFACE = {
    "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link",
    "unclassified", "residential", "living_street", "pedestrian", "service", "busway",
}
FREEWAY = {"motorway", "motorway_link"}

# LUCODE groups from City of Las Vegas footprints. 110-199 residential-ish.
COMMERCIAL_LU = set(range(200, 400)) | {400, 410, 420}
INDUSTRIAL_LU = set(range(500, 600))


def load_json(path: Path):
    return json.loads(path.read_text())


def existing_cells() -> set[tuple[int, int]]:
    cells = set()
    root = ROOT / "Assets/_Project/City/Vegas"
    for ring in ("Vegas_R00", "Vegas_R01", "Vegas_R02"):
        folder = root / ring / "Cells"
        if not folder.exists():
            continue
        for path in folder.glob(f"{ring}_Cell_*.unity"):
            m = re.search(r"Cell_(-?\d+)_(-?\d+)", path.name)
            if m:
                cells.add((int(m.group(1)), int(m.group(2))))
    return cells


def poly_from_geojson(geom: dict) -> Polygon | None:
    if not geom:
        return None
    try:
        if geom.get("type") == "Polygon":
            coords = geom["coordinates"]
            poly = Polygon(coords[0], coords[1:] if len(coords) > 1 else None)
        elif geom.get("type") == "MultiPolygon":
            parts = [Polygon(p[0], p[1:] if len(p) > 1 else None) for p in geom["coordinates"]]
            poly = max(parts, key=lambda p: p.area)
        else:
            return None
    except Exception:
        return None
    if not poly.is_valid:
        poly = make_valid(poly)
        if poly.geom_type == "MultiPolygon":
            poly = max(poly.geoms, key=lambda p: p.area)
        elif poly.geom_type != "Polygon":
            return None
    return None if poly.is_empty else poly


def project_poly(poly: Polygon, proj: LocalTangentPlane) -> Polygon:
    def ring(coords):
        return [proj.to_local(lat, lon) for lon, lat in coords]

    out = Polygon(ring(poly.exterior.coords), [ring(h.coords) for h in poly.interiors])
    if not out.is_valid:
        out = make_valid(out)
        if out.geom_type == "MultiPolygon":
            out = max(out.geoms, key=lambda p: p.area)
    return out


def largest(geom):
    if geom is None or geom.is_empty:
        return None
    if geom.geom_type == "Polygon":
        return geom
    if geom.geom_type == "MultiPolygon":
        return max(geom.geoms, key=lambda p: p.area)
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type == "Polygon"]
        return max(polys, key=lambda p: p.area) if polys else None
    return None


def yaw_of(poly: Polygon) -> float:
    coords = list(poly.minimum_rotated_rectangle.exterior.coords)
    best, best_len = 0.0, -1.0
    for i in range(4):
        x0, z0 = coords[i]
        x1, z1 = coords[i + 1]
        length = math.hypot(x1 - x0, z1 - z0)
        if length > best_len:
            best_len = length
            best = math.degrees(math.atan2(x1 - x0, z1 - z0))
    return best


def obb(poly: Polygon):
    yaw = yaw_of(poly)
    rad = math.radians(yaw)
    tx, tz = math.sin(rad), math.cos(rad)
    rx, rz = tz, -tx
    us, vs = [], []
    for x, z in poly.exterior.coords:
        us.append(x * rx + z * rz)
        vs.append(x * tx + z * tz)
    width = max(MIN_SIDE, max(us) - min(us))
    depth = max(MIN_SIDE, max(vs) - min(vs))
    cu = 0.5 * (min(us) + max(us))
    cv = 0.5 * (min(vs) + max(vs))
    return cu * rx + cv * tx, cu * rz + cv * tz, width, depth, yaw


def region_polygon(proj: LocalTangentPlane) -> Polygon:
    region = load_json(HERE / "region.json")
    bb = region["bboxWgs84"]
    sw = proj.to_local(bb["south"], bb["west"])
    ne = proj.to_local(bb["north"], bb["east"])
    return box(min(sw[0], ne[0]), min(sw[1], ne[1]), max(sw[0], ne[0]), max(sw[1], ne[1]))


def way_points(way, proj):
    return [proj.to_local(g["lat"], g["lon"]) for g in (way.get("geometry") or [])]


def build_roads(ways, proj, region):
    roads, carriage, walks, free = [], [], [], []
    junctions = defaultdict(int)
    for way in ways:
        tags = way.get("tags") or {}
        highway = tags.get("highway")
        if not highway:
            continue
        pts = way_points(way, proj)
        if len(pts) < 2:
            continue
        line = LineString(pts)
        if not line.intersects(region):
            continue
        clipped = line.intersection(region)
        geoms = [clipped] if clipped.geom_type == "LineString" else list(getattr(clipped, "geoms", []))
        width = road_width(tags)
        walk_w = 0.0 if highway in FREEWAY else sidewalk_width(tags, SIDEWALK_DEFAULT)
        for gi, geom in enumerate(geoms):
            if geom.geom_type != "LineString" or geom.length < 1:
                continue
            roads.append({
                "id": f"osm_{way['id']}_{gi}",
                "highway": highway,
                "name": tags.get("name") or "",
                "width": width,
                "sidewalk": walk_w,
                "length": geom.length,
                "points": [{"x": round(x, 3), "z": round(z, 3)} for x, z in geom.coords],
                "freeway": highway in FREEWAY,
                "surface": highway in SURFACE,
            })
            if highway in FREEWAY:
                free.append(geom.buffer(width * 0.5 + 4.0, cap_style=2, join_style=2))
            elif highway in SURFACE:
                carriage.append(geom.buffer(width * 0.5, cap_style=2, join_style=2))
                if walk_w:
                    walks.append(geom.buffer(width * 0.5 + walk_w, cap_style=2, join_style=2))
            coords = list(geom.coords)
            junctions[(round(coords[0][0], 1), round(coords[0][1], 1))] += 1
            junctions[(round(coords[-1][0], 1), round(coords[-1][1], 1))] += 1
    walk_union = unary_union(walks) if walks else (unary_union(carriage) if carriage else Polygon())
    free_union = unary_union(free) if free else Polygon()
    keepout = walk_union if free_union.is_empty else walk_union.union(free_union)
    junc = [{"x": x, "z": z, "degree": d} for (x, z), d in junctions.items() if d >= 3]
    return roads, keepout, junc


def osm_index(ways, proj):
    geoms, payloads = [], []
    for way in ways:
        tags = way.get("tags") or {}
        if not any(k in tags for k in ("building", "amenity", "shop", "tourism", "leisure")):
            continue
        pts = way_points(way, proj)
        if len(pts) < 3:
            continue
        try:
            poly = Polygon(pts)
        except Exception:
            continue
        if not poly.is_valid:
            poly = make_valid(poly)
        if poly.is_empty:
            continue
        geoms.append(poly)
        payloads.append(tags)
    if not geoms:
        return None
    return STRtree(geoms), list(zip(geoms, payloads))


def tags_at(index, x, z):
    if not index:
        return {}
    tree, pairs = index
    pt = Point(x, z)
    for idx in tree.query(pt):
        geom, tags = pairs[int(idx)]
        if geom.contains(pt) or geom.distance(pt) < 2.0:
            return tags
    return {}


def category_for(tags, lucode, area, height):
    amenity = (tags.get("amenity") or "").lower()
    building = (tags.get("building") or "").lower()
    tourism = (tags.get("tourism") or "").lower()
    leisure = (tags.get("leisure") or "").lower()
    if amenity == "bank":
        return "bank"
    if amenity in {"nightclub", "bar", "pub", "casino", "theatre", "cinema"} or tourism in {"hotel", "motel"} or building in {"hotel"}:
        return "nightlife"
    if building in {"warehouse", "industrial"} or (isinstance(lucode, int) and lucode in INDUSTRIAL_LU):
        return "warehouse"
    if leisure in {"park", "stadium", "sports_centre", "golf_course"} or tags.get("shop") or tags.get("office"):
        return "park" if leisure in {"park", "stadium", "sports_centre", "golf_course"} else "business"
    if building in {"commercial", "retail", "office", "supermarket"} or amenity in {"restaurant", "cafe", "fast_food", "marketplace"}:
        return "business"
    if isinstance(lucode, int) and lucode in COMMERCIAL_LU:
        return "business"
    if height >= 16 and area >= 400:
        return "business"
    return "home"


def interior_for(category, tags):
    amenity = (tags.get("amenity") or "").lower()
    if category == "bank":
        return "Bank"
    if category == "syndicate":
        return "SyndicateBackroom"
    if category == "warehouse":
        return "Warehouse"
    if category == "nightlife":
        return "Bar" if amenity in {"bar", "pub"} else "Nightclub"
    if amenity in {"restaurant", "cafe", "fast_food"}:
        return "Restaurant"
    if tags.get("office") or (tags.get("building") == "office"):
        return "Office"
    return "Retail"


def ownership(category):
    if category == "home":
        return {"ownable": True, "buy": True, "rent": True, "lease": True, "deed": True}
    if category in {"business", "nightlife", "warehouse", "bank", "syndicate"}:
        return {"ownable": True, "buy": True, "rent": False, "lease": True, "deed": True}
    return {"ownable": False, "buy": False, "rent": False, "lease": False, "deed": False}


def height_for(tags, area, seed, lucode=None):
    if tags.get("height"):
        raw = str(tags["height"]).lower().replace("m", "").strip()
        try:
            val = float(raw.split(";")[0])
            if "ft" in str(tags["height"]).lower():
                val *= 0.3048
            if val >= 2.5:
                return val
        except ValueError:
            pass
    if tags.get("building:levels"):
        try:
            return max(3.2, float(str(tags["building:levels"]).split(";")[0]) * 3.4)
        except ValueError:
            pass
    residential = isinstance(lucode, int) and 100 <= lucode < 200
    if residential:
        return 5.6 + (seed % 4) * 0.55
    if area >= 2500:
        return 12.0 + (seed % 8)
    if area >= 800:
        return 8.0 + (seed % 5)
    return 5.4 + (seed % 3) * 0.4


def build():
    proj = LocalTangentPlane(ORIGIN_LAT, ORIGIN_LON)
    region = region_polygon(proj)
    occupied = existing_cells()
    osm = load_json(CACHE / "osm_west.json")
    ways = [el for el in osm.get("elements") or [] if el.get("type") == "way"]
    print("roads", flush=True)
    roads, keepout, junctions = build_roads(ways, proj, region)
    index = osm_index(ways, proj)
    city = load_json(CACHE / "city_west.geojson").get("features") or []
    print(f"city {len(city)} roads {len(roads)}", flush=True)

    kept = []
    dropped_road = dropped_small = dropped_existing = 0
    for feat in city:
        props = feat.get("properties") or {}
        wgs = poly_from_geojson(feat.get("geometry") or {})
        if wgs is None:
            continue
        poly = project_poly(wgs, proj)
        if poly.is_empty or not poly.intersects(region):
            continue
        poly = largest(poly.intersection(region))
        if poly is None or poly.area < MIN_AREA:
            dropped_small += 1
            continue
        cx, cz = poly.centroid.x, poly.centroid.y
        cell = (math.floor(cx / CELL), math.floor(cz / CELL))
        if cell in occupied:
            dropped_existing += 1
            continue
        if not keepout.is_empty and poly.intersects(keepout):
            poly = largest(poly.difference(keepout.buffer(ROAD_CLEAR)))
            if poly is None or poly.area < MIN_AREA:
                dropped_road += 1
                continue
        kept.append((poly, props))

    geoms = [p for p, _ in kept]
    tree = STRtree(geoms)
    drop = set()
    for i, poly in enumerate(geoms):
        if i in drop:
            continue
        for j in tree.query(poly):
            j = int(j)
            if j <= i or j in drop:
                continue
            if poly.intersection(geoms[j]).area > 0.05:
                if poly.area >= geoms[j].area:
                    drop.add(j)
                else:
                    drop.add(i)
                    break
    kept = [kept[i] for i in range(len(kept)) if i not in drop]
    print(f"kept {len(kept)} drop_overlap {len(drop)} road {dropped_road}", flush=True)

    records = []
    next_index = 5  # Block01 uses 0-3; Pelican uses 4
    for poly, props in kept:
        cx, cz, width, depth, yaw = obb(poly)
        lat, lon = proj.to_wgs84(cx, cz)
        tags = tags_at(index, cx, cz)
        lucode = props.get("LUCODE")
        try:
            lucode = int(lucode)
        except (TypeError, ValueError):
            lucode = None
        seed = int(props.get("OBJECTID") or 0)
        height = height_for(tags, poly.area, seed, lucode)
        cat = category_for(tags, lucode, poly.area, height)
        if cat == "business" and (seed % 90) == 0:
            cat = "syndicate"
        own = ownership(cat)
        stable = f"vegas.west.{props.get('OBJECTID') or seed}"
        rec = {
            "id": stable,
            "businessIndex": next_index if own["ownable"] and cat != "home" and next_index <= 1023 else None,
            "category": cat,
            "interiorCategory": interior_for(cat, tags) if cat != "home" else None,
            "ownership": own,
            "centerX": round(cx, 3),
            "centerZ": round(cz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "yawDeg": round(yaw, 3),
            "height": round(height, 3),
            "area": round(poly.area, 2),
            "cell": [math.floor(cx / CELL), math.floor(cz / CELL)],
            "lat": round(lat, 7),
            "lon": round(lon, 7),
            "footprint": [[round(x, 3), round(z, 3)] for x, z in poly.exterior.coords],
            "name": tags.get("name") or "",
            "hero": None,
            "lucode": lucode,
            "door": {
                "width": 2.4,
                "height": 2.8,
                "clearZone": 1.5,
                "forward": "into_building",
            },
        }
        if rec["businessIndex"] is not None:
            next_index += 1
            rec["rivalAddressable"] = True
        elif own["ownable"] and cat != "home":
            rec["rivalAddressable"] = False
        records.append(rec)

    # Red Rock Casino Resort Spa, 11011 W Charleston Blvd.
    hero_x, hero_z = proj.to_local(36.15635, -115.33255)
    named = [rec for rec in records if "red rock" in (rec.get("name") or "").lower()]
    nearby = [
        rec for rec in records
        if math.hypot(rec["centerX"] - hero_x, rec["centerZ"] - hero_z) < 220 and rec["area"] > 800
    ]
    hero = max(named, key=lambda r: r["area"]) if named else (max(nearby, key=lambda r: r["area"]) if nearby else None)
    if hero is not None:
        hero["hero"] = "red_rock"
        hero["name"] = hero.get("name") or "Red Rock Casino Resort Spa"
        hero["category"] = "nightlife"
        hero["interiorCategory"] = "Nightclub"
        hero["height"] = max(float(hero["height"]), 68.0)
        hero["ownership"] = ownership("nightlife")
        if hero.get("businessIndex") is None and next_index <= 1023:
            hero["businessIndex"] = next_index
            hero["rivalAddressable"] = True
            next_index += 1

    cells = sorted({(r["cell"][0], r["cell"][1]) for r in records})
    counts = defaultdict(int)
    for rec in records:
        counts[rec["category"]] += 1
    layout = {
        "regionId": "vegas_west",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": CELL,
        "buildingCount": len(records),
        "roadCount": len(roads),
        "junctionCount": len(junctions),
        "cellCount": len(cells),
        "roadKmSurface": round(sum(r["length"] for r in roads if r.get("surface")) / 1000.0, 3),
        "categoryCounts": dict(counts),
        "homeCount": counts.get("home", 0),
        "businessIndexMax": next_index - 1,
        "droppedRoad": dropped_road,
        "droppedSmall": dropped_small,
        "droppedExisting": dropped_existing,
        "droppedOverlap": len(drop),
        "cells": [{"x": x, "z": z} for x, z in cells],
        "junctions": junctions,
        "roads": roads,
        "buildings": records,
    }
    (HERE / "west_layout.json").write_text(json.dumps(layout))
    summary = {k: layout[k] for k in layout if k not in {"buildings", "roads", "junctions", "cells"}}
    (HERE / "west_layout_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2), flush=True)
    return layout


if __name__ == "__main__":
    build()
