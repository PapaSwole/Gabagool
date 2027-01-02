#!/usr/bin/env python3
"""Build the R6 Westside layout from cached OSM + LARIAC footprints.

Projection matches the LA coordinator: Downtown LA 34.0483, -118.2517,
+X east, +Z north, 1 unit = 1 m, 128 m cells. Freeway decks stay with the
FREEWAYS helper; this stage keeps motorway corridors clear and builds
surface streets only.
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r6_westside"
PIPE = ROOT / "Tools/CityPipeline"
sys.path.insert(0, str(PIPE / "vegas"))
sys.path.insert(0, str(PIPE))

from projection import LocalTangentPlane  # noqa: E402
from classify import road_width, sidewalk_width  # noqa: E402

ORIGIN_LAT = 34.0483
ORIGIN_LON = -118.2517
CELL = 128.0
MIN_AREA = 18.0
MIN_SIDE = 3.6
ROAD_CLEAR = 0.35
BUILDING_GAP = 0.5
SIDEWALK_DEFAULT = 3.0
FT_TO_M = 0.3048

SURFACE = {
    "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link",
    "unclassified", "residential", "living_street", "pedestrian", "service", "busway",
}
FREEWAY = {"motorway", "motorway_link"}
SKIP_CODE = {"courtyard", "roof", "bridge"}

DISTRICTS = [
    ("pacific_palisades", 34.048, -118.526, 2800),
    ("santa_monica", 34.019, -118.491, 2200),
    ("venice", 33.985, -118.470, 1800),
    ("brentwood", 34.052, -118.474, 2000),
    ("westwood_ucla", 34.063, -118.445, 1800),
    ("bel_air", 34.095, -118.450, 2800),
    ("beverly_hills", 34.073, -118.400, 2200),
    ("century_city", 34.057, -118.415, 900),
]


def load_json(path: Path):
    return json.loads(path.read_text())


def district_for(lat: float, lon: float) -> str:
    best = "westside"
    best_d = 1e18
    for name, dlat, dlon, radius in DISTRICTS:
        # cheap equirectangular meters
        dx = (lon - dlon) * 92000
        dz = (lat - dlat) * 111000
        d = math.hypot(dx, dz)
        if d < best_d and d <= radius * 1.35:
            best_d = d
            best = name
    return best


def poly_from_geojson(geom: dict) -> Polygon | None:
    if not geom:
        return None
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    try:
        if gtype == "Polygon":
            poly = Polygon(coords[0], coords[1:] if len(coords) > 1 else None)
        elif gtype == "MultiPolygon":
            parts = [Polygon(p[0], p[1:] if len(p) > 1 else None) for p in coords]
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
    if poly.is_empty or poly.area <= 0:
        return None
    return poly


def project_poly(poly: Polygon, proj: LocalTangentPlane) -> Polygon:
    def ring(coords):
        out = []
        for lon, lat in coords:
            x, z = proj.to_local(lat, lon)
            out.append((x, z))
        return out

    exterior = ring(poly.exterior.coords)
    holes = [ring(h.coords) for h in poly.interiors]
    out = Polygon(exterior, holes)
    if not out.is_valid:
        out = make_valid(out)
        if out.geom_type == "MultiPolygon":
            out = max(out.geoms, key=lambda p: p.area)
    return out


def yaw_of(poly: Polygon) -> float:
    mrr = poly.minimum_rotated_rectangle
    coords = list(mrr.exterior.coords)
    best = 0.0
    best_len = -1.0
    for i in range(4):
        x0, z0 = coords[i]
        x1, z1 = coords[i + 1]
        length = math.hypot(x1 - x0, z1 - z0)
        if length > best_len:
            best_len = length
            best = math.degrees(math.atan2(x1 - x0, z1 - z0))
    return best


def obb(poly: Polygon) -> tuple[float, float, float, float, float]:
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
    cx = cu * rx + cv * tx
    cz = cu * rz + cv * tz
    return cx, cz, width, depth, yaw


def category_for(district: str, tags: dict, area_m2: float, height_m: float, near_pin: str | None) -> str:
    if near_pin:
        return near_pin
    amenity = (tags.get("amenity") or "").lower()
    shop = tags.get("shop")
    office = tags.get("office")
    building = (tags.get("building") or "").lower()
    if amenity in {"bank"}:
        return "bank"
    if amenity in {"nightclub", "bar", "pub", "theatre", "cinema", "casino"}:
        return "nightlife"
    if building in {"warehouse", "industrial"} or tags.get("industrial"):
        return "warehouse"
    if amenity in {"university", "college", "school"} or building in {"university", "school"}:
        return "business"
    if shop or office or building in {"commercial", "retail", "office", "supermarket", "hotel"}:
        return "business"
    if district in {"century_city"}:
        return "business" if height_m >= 18 or area_m2 >= 400 else "home"
    if district in {"westwood_ucla", "santa_monica", "venice", "beverly_hills"} and area_m2 >= 280 and height_m >= 10:
        return "business"
    return "home"


def ownership_for(category: str) -> dict:
    if category == "home":
        return {"ownable": True, "lease": True, "buy": True, "rent": True, "deed": True}
    if category in {"business", "nightlife", "warehouse", "bank", "syndicate"}:
        return {"ownable": True, "lease": True, "buy": True, "rent": False, "deed": True}
    return {"ownable": False, "lease": False, "buy": False, "rent": False, "deed": False}


def landmark_keepouts(proj: LocalTangentPlane) -> list:
    path = ROOT / "Assets/_Project/City/Data/la/la_poi_manifest.json"
    if not path.exists():
        return []
    data = load_json(path)
    out = []
    for item in data.get("landmarkReservations") or []:
        if item.get("region") != "R6":
            continue
        x, z = proj.to_local(float(item["lat"]), float(item["lon"]))
        fp = item.get("footprintMeters") or {}
        w = float(fp.get("width") or 40) * 0.5
        d = float(fp.get("depth") or 40) * 0.5
        heading = math.radians(float(item.get("headingDeg") or 0))
        tx, tz = math.sin(heading), math.cos(heading)
        rx, rz = tz, -tx
        corners = []
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            corners.append((x + rx * w * su + tx * d * sv, z + rz * w * su + tz * d * sv))
        out.append(Polygon(corners).buffer(2.0))
    return out


def load_region_polygon(proj: LocalTangentPlane) -> Polygon:
    geo_path = ROOT / "Assets/_Project/City/Data/la/la_regions.geojson"
    if geo_path.exists():
        data = load_json(geo_path)
        for feat in data.get("features") or []:
            props = feat.get("properties") or {}
            rid = str(props.get("id") or props.get("regionId") or props.get("name") or "")
            if rid == "R6" or "westside" in rid.lower():
                poly = poly_from_geojson(feat.get("geometry") or {})
                if poly:
                    return project_poly(poly, proj)
    # Provisional bbox until coordinator polygon lands.
    region = load_json(HERE / "region.json")
    bb = region["provisionalBboxWgs84"]
    sw = proj.to_local(bb["south"], bb["west"])
    ne = proj.to_local(bb["north"], bb["east"])
    return box(min(sw[0], ne[0]), min(sw[1], ne[1]), max(sw[0], ne[0]), max(sw[1], ne[1]))


def load_osm() -> dict:
    path = CACHE / "osm_westside.json"
    if not path.exists():
        raise FileNotFoundError(path)
    return load_json(path)


def load_lariac() -> list[dict]:
    path = CACHE / "lariac_westside.geojson"
    if path.exists():
        return load_json(path).get("features") or []
    chunk_dir = CACHE / "lariac_chunks"
    feats = []
    if chunk_dir.exists():
        for chunk in sorted(chunk_dir.glob("offset_*.geojson")):
            feats.extend(load_json(chunk).get("features") or [])
    return feats


def osm_ways(osm: dict) -> tuple[list[dict], dict[int, dict]]:
    nodes = {}
    ways = []
    for el in osm.get("elements") or []:
        if el.get("type") == "node":
            nodes[el["id"]] = el
        elif el.get("type") == "way":
            ways.append(el)
    return ways, nodes


def way_points(way: dict, proj: LocalTangentPlane) -> list[tuple[float, float]]:
    geom = way.get("geometry") or []
    pts = []
    for g in geom:
        x, z = proj.to_local(g["lat"], g["lon"])
        pts.append((x, z))
    return pts


def build_roads(ways: list[dict], proj: LocalTangentPlane, region: Polygon) -> tuple[list[dict], object, object, list[dict]]:
    roads = []
    carriage = []
    walks = []
    freeway_corridors = []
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
        if clipped.is_empty:
            continue
        geoms = []
        if clipped.geom_type == "LineString":
            geoms = [clipped]
        elif clipped.geom_type == "MultiLineString":
            geoms = list(clipped.geoms)
        else:
            continue
        width = road_width(tags)
        walk_w = 0.0 if highway in FREEWAY else sidewalk_width(tags, SIDEWALK_DEFAULT)
        for gi, geom in enumerate(geoms):
            if geom.length < 1.0:
                continue
            rec = {
                "id": f"osm_{way['id']}_{gi}",
                "osmId": way["id"],
                "highway": highway,
                "name": tags.get("name") or "",
                "width": width,
                "sidewalk": walk_w,
                "length": geom.length,
                "points": [{"x": round(x, 3), "z": round(z, 3)} for x, z in geom.coords],
                "freeway": highway in FREEWAY,
                "surface": highway in SURFACE,
            }
            roads.append(rec)
            buf = geom.buffer(width * 0.5, cap_style=2, join_style=2)
            if highway in FREEWAY:
                freeway_corridors.append(geom.buffer(width * 0.5 + 4.0, cap_style=2, join_style=2))
            elif highway in SURFACE:
                carriage.append(buf)
                if walk_w > 0:
                    walks.append(geom.buffer(width * 0.5 + walk_w, cap_style=2, join_style=2))
            coords = list(geom.coords)
            junctions[(round(coords[0][0], 1), round(coords[0][1], 1))] += 1
            junctions[(round(coords[-1][0], 1), round(coords[-1][1], 1))] += 1
    road_union = unary_union(carriage) if carriage else Polygon()
    walk_union = unary_union(walks) if walks else road_union
    free_union = unary_union(freeway_corridors) if freeway_corridors else Polygon()
    keepout = walk_union.union(free_union) if not free_union.is_empty else walk_union
    junc = []
    for (x, z), deg in junctions.items():
        if deg >= 3:
            junc.append({"x": x, "z": z, "degree": deg})
    return roads, road_union, keepout, junc


def pin_index(proj: LocalTangentPlane) -> list[dict]:
    pins = load_json(HERE / "map_transcription.json")["pins"]
    out = []
    for pin in pins:
        x, z = proj.to_local(pin["lat"], pin["lon"])
        out.append({**pin, "x": x, "z": z})
    return out


def nearest_pin(x: float, z: float, pins: list[dict], radius: float = 90.0) -> dict | None:
    best = None
    best_d = radius
    for pin in pins:
        d = math.hypot(x - pin["x"], z - pin["z"])
        if d < best_d:
            best_d = d
            best = pin
    return best


def osm_building_tags(ways: list[dict], proj: LocalTangentPlane) -> STRtree | None:
    geoms = []
    payloads = []
    for way in ways:
        tags = way.get("tags") or {}
        if "building" not in tags and "amenity" not in tags and "shop" not in tags:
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
        return None, []
    tree = STRtree(geoms)
    return tree, list(zip(geoms, payloads))


def tags_at(tree_payload, x: float, z: float) -> dict:
    if not tree_payload:
        return {}
    tree, pairs = tree_payload
    pt = Point(x, z)
    try:
        idxs = tree.query(pt)
    except Exception:
        return {}
    for idx in idxs:
        geom, tags = pairs[int(idx)]
        if geom.contains(pt) or geom.distance(pt) < 1.5:
            return tags
    return {}


def largest_polygon(geom) -> Polygon | None:
    if geom.is_empty:
        return None
    if geom.geom_type == "Polygon":
        return geom
    if geom.geom_type == "MultiPolygon":
        return max(geom.geoms, key=lambda p: p.area)
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type == "Polygon"]
        return max(polys, key=lambda p: p.area) if polys else None
    return None


def build() -> dict:
    proj = LocalTangentPlane(ORIGIN_LAT, ORIGIN_LON)
    region = load_region_polygon(proj)
    osm = load_osm()
    ways, _nodes = osm_ways(osm)
    print("building roads", flush=True)
    roads, road_union, keepout, junctions = build_roads(ways, proj, region)
    for landmark in landmark_keepouts(proj):
        keepout = landmark if keepout.is_empty else keepout.union(landmark)
    print(f"roads {len(roads)} junctions {len(junctions)}", flush=True)
    pins = pin_index(proj)
    tag_index = osm_building_tags(ways, proj)
    lariac = load_lariac()
    print(f"lariac raw {len(lariac)}", flush=True)

    buildings = []
    dropped_road = 0
    dropped_small = 0
    for feat in lariac:
        props = feat.get("properties") or {}
        code = str(props.get("CODE") or "Building").lower()
        if code in SKIP_CODE:
            continue
        wgs = poly_from_geojson(feat.get("geometry") or {})
        if wgs is None:
            continue
        poly = project_poly(wgs, proj)
        if poly.is_empty or not poly.intersects(region):
            continue
        poly = largest_polygon(poly.intersection(region))
        if poly is None or poly.area < MIN_AREA:
            dropped_small += 1
            continue
        if not keepout.is_empty and poly.intersects(keepout):
            poly = largest_polygon(poly.difference(keepout.buffer(ROAD_CLEAR)))
            if poly is None or poly.area < MIN_AREA:
                dropped_road += 1
                continue
        buildings.append((poly, props))

    print(f"buildings after clip {len(buildings)} dropped_road {dropped_road} dropped_small {dropped_small}", flush=True)

    # Resolve building-building overlaps: keep larger footprint.
    geoms = [b[0] for b in buildings]
    tree = STRtree(geoms)
    drop = set()
    for i, poly in enumerate(geoms):
        if i in drop:
            continue
        for j in tree.query(poly):
            j = int(j)
            if j <= i or j in drop:
                continue
            other = geoms[j]
            if not poly.intersects(other):
                continue
            inter = poly.intersection(other).area
            if inter <= 0.05:
                continue
            if poly.area >= other.area:
                drop.add(j)
            else:
                drop.add(i)
                break
    kept = [buildings[i] for i in range(len(buildings)) if i not in drop]
    print(f"buildings after overlap {len(kept)} dropped {len(drop)}", flush=True)

    # Assign dedicated pin buildings (bank / nightlife / syndicate / named B/H).
    pin_claimed = {}
    records = []
    for poly, props in kept:
        cx, cz = poly.centroid.x, poly.centroid.y
        lat, lon = proj.to_wgs84(cx, cz)
        district = district_for(lat, lon)
        height_ft = props.get("HEIGHT")
        try:
            height_m = max(3.2, float(height_ft) * FT_TO_M) if height_ft not in (None, "") else 6.4
        except (TypeError, ValueError):
            height_m = 6.4
        tags = tags_at(tag_index, cx, cz)
        pin = nearest_pin(cx, cz, pins, 70.0)
        near_cat = pin["category"] if pin else None
        # Only force bank/nightlife/syndicate onto the closest footprint.
        if pin and pin["category"] in {"bank", "nightlife", "syndicate", "park"}:
            prev = pin_claimed.get(pin["id"])
            dist = math.hypot(cx - pin["x"], cz - pin["z"])
            if prev is None or dist < prev[0]:
                pin_claimed[pin["id"]] = (dist, len(records))
            near_cat = None
        cat = category_for(district, tags, poly.area, height_m, near_cat if near_cat in {"business", "home"} else None)
        cx, cz, width, depth, yaw = obb(poly)
        cell_x = math.floor(cx / CELL)
        cell_z = math.floor(cz / CELL)
        rec = {
            "id": f"r6_{props.get('BLD_ID') or props.get('OBJECTID')}",
            "source": "lariac",
            "district": district,
            "category": cat,
            "ownership": ownership_for(cat),
            "centerX": round(cx, 3),
            "centerZ": round(cz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "yawDeg": round(yaw, 3),
            "height": round(height_m, 3),
            "area": round(poly.area, 2),
            "cell": [cell_x, cell_z],
            "lat": round(lat, 7),
            "lon": round(lon, 7),
            "footprint": [[round(x, 3), round(z, 3)] for x, z in poly.exterior.coords],
            "name": tags.get("name") or "",
            "osmBuilding": tags.get("building") or "",
        }
        records.append(rec)

    for pin in pins:
        claimed = pin_claimed.get(pin["id"])
        if not claimed:
            continue
        rec = records[claimed[1]]
        rec["category"] = pin["category"]
        rec["ownership"] = ownership_for(pin["category"])
        rec["pinId"] = pin["id"]
        rec["name"] = pin["label"]

    cells = sorted({(r["cell"][0], r["cell"][1]) for r in records})
    road_km = sum(r["length"] for r in roads if r.get("surface")) / 1000.0
    counts = defaultdict(int)
    ownable = defaultdict(int)
    homes = 0
    for rec in records:
        counts[rec["category"]] += 1
        if rec["ownership"]["ownable"]:
            ownable[rec["category"]] += 1
        if rec["category"] == "home":
            homes += 1

    layout = {
        "regionId": "r6_westside",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": CELL,
        "buildingCount": len(records),
        "roadCount": len(roads),
        "junctionCount": len(junctions),
        "cellCount": len(cells),
        "roadKmSurface": round(road_km, 3),
        "categoryCounts": dict(counts),
        "ownableCounts": dict(ownable),
        "homeCount": homes,
        "droppedRoad": dropped_road,
        "droppedSmall": dropped_small,
        "droppedOverlap": len(drop),
        "cells": [{"x": x, "z": z} for x, z in cells],
        "pins": pins,
        "junctions": junctions,
        "roads": roads,
        "buildings": records,
    }
    out = HERE / "r6_layout.json"
    out.write_text(json.dumps(layout))
    summary = {k: layout[k] for k in layout if k not in {"buildings", "roads", "junctions", "cells", "pins"}}
    (HERE / "r6_layout_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2), flush=True)
    return layout


if __name__ == "__main__":
    build()
