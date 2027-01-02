#!/usr/bin/env python3
"""Build the V11 North Las Vegas layout from real footprints, clipped to the coordinator polygon."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
CFG = json.loads((ROOT / "config/cities/vegas.json").read_text())
REGIONS = json.loads((ROOT / CFG["regionsFile"]).read_text())
OLD = ROOT / "Tools/CityPipeline/.cache/vegas/north"
NEW = ROOT / "Tools/CityPipeline/.cache/vegas/v11"

ORIGIN_LAT = float(CFG["originLat"])
ORIGIN_LON = float(CFG["originLon"])
CELL = float(CFG["cellSizeMeters"])
M_LAT = 111132.92 - 559.82 * math.cos(2 * math.radians(ORIGIN_LAT)) + 1.175 * math.cos(4 * math.radians(ORIGIN_LAT))
M_LON = 111412.84 * math.cos(math.radians(ORIGIN_LAT)) - 93.5 * math.cos(3 * math.radians(ORIGIN_LAT))

HOME_TAGS = {"house", "residential", "detached", "bungalow", "apartments", "terrace", "semidetached_house"}
BIZ_TAGS = {"commercial", "retail", "office", "supermarket", "hotel", "warehouse", "industrial", "casino"}
SURFACE = {
    "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential", "living_street", "service",
}
WIDTH = {
    "trunk": 22.0, "primary": 18.0, "secondary": 14.0, "tertiary": 12.0,
    "unclassified": 10.0, "residential": 9.0, "service": 5.5,
}


def to_local(lat: float, lon: float) -> tuple[float, float]:
    return (lon - ORIGIN_LON) * M_LON, (lat - ORIGIN_LAT) * M_LAT


def v11_polygon():
    for feat in REGIONS["features"]:
        if feat["properties"]["id"] == "V11":
            return shape(feat["geometry"])
    raise SystemExit("V11 polygon missing")


def load_osm() -> list[dict]:
    elements = {}
    for folder in (OLD, NEW):
        if not folder.exists():
            continue
        for path in folder.glob("osm_*.json"):
            data = json.loads(path.read_text())
            if not isinstance(data, dict):
                continue
            for el in data.get("elements") or []:
                elements[(el.get("type"), el.get("id"))] = el
    return list(elements.values())


def way_poly(el: dict):
    geom = el.get("geometry") or []
    if len(geom) < 4:
        return None
    pts = [(float(p["lon"]), float(p["lat"])) for p in geom]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.is_empty:
        return None
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly


def local_poly(poly_ll: Polygon) -> Polygon:
    pts = [to_local(lat, lon) for lon, lat in poly_ll.exterior.coords]
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly


def obb(poly: Polygon) -> dict:
    rect = poly.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)
    edges = []
    for i in range(4):
        x1, z1 = coords[i]
        x2, z2 = coords[i + 1]
        edges.append((math.hypot(x2 - x1, z2 - z1), x2 - x1, z2 - z1))
    edges.sort(key=lambda e: e[0], reverse=True)
    return {
        "centerX": round(rect.centroid.x, 3),
        "centerZ": round(rect.centroid.y, 3),
        "width": round(max(4.0, edges[2][0]), 3),
        "depth": round(max(4.0, edges[0][0]), 3),
        "yawDeg": round(math.degrees(math.atan2(edges[0][1], edges[0][2])), 3),
        "area": round(poly.area, 2),
    }


def seed_of(text: str) -> int:
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:4], "little")


def height_of(tags: dict, ms_height, area: float) -> float:
    if tags.get("height"):
        try:
            return max(3.2, min(float(str(tags["height"]).split()[0].replace("m", "")), 120.0))
        except ValueError:
            pass
    if ms_height:
        try:
            return max(3.2, min(float(ms_height), 120.0))
        except ValueError:
            pass
    if tags.get("building:levels"):
        try:
            return max(3.2, float(str(tags["building:levels"]).split(";")[0]) * 3.2)
        except ValueError:
            pass
    return 6.2 if area < 280 else 9.0


def classify(tags: dict, name: str, area: float) -> str:
    building = (tags.get("building") or "").lower()
    amenity = (tags.get("amenity") or "").lower()
    low = name.lower()
    if amenity in {"casino"} or any(k in low for k in ("casino", "cannery", "texas station", "aliante")):
        return "resort"
    if building in BIZ_TAGS or tags.get("shop") or tags.get("office") or amenity in {"bank", "restaurant", "cafe", "bar", "fuel"}:
        return "commercial"
    if building in HOME_TAGS or building in {"yes", ""}:
        # Untagged small footprints in North Las Vegas are mostly houses.
        if area <= 420 and building not in BIZ_TAGS:
            return "residential"
    if area <= 320:
        return "residential"
    return "commercial" if area > 700 else "residential"


def nellis_poly(osm: list[dict]):
    path = OLD / "nellis.geojson"
    elements = json.loads(path.read_text()).get("elements") if path.exists() else osm
    polys = []
    for el in elements or []:
        tags = el.get("tags") or {}
        name = (tags.get("name") or "").lower()
        if not (tags.get("military") or tags.get("landuse") == "military" or "nellis air force" in name):
            continue
        if el.get("type") == "way":
            poly = way_poly(el)
            if poly is not None and poly.area > 1e-5:
                polys.append(poly)
    if not polys:
        return None
    merged = unary_union(polys)
    if merged.geom_type == "MultiPolygon":
        merged = max(merged.geoms, key=lambda g: g.area)
    return merged


def main() -> None:
    region = v11_polygon()
    osm = load_osm()
    nellis = nellis_poly(osm)
    print(f"osm elements {len(osm)} nellis {nellis is not None}", flush=True)

    roads = []
    road_lines = []
    for el in osm:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if highway not in SURFACE:
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        line = LineString([(float(p["lon"]), float(p["lat"])) for p in geom])
        if not line.intersects(region):
            continue
        clipped = line.intersection(region)
        parts = [clipped] if clipped.geom_type == "LineString" else [g for g in getattr(clipped, "geoms", []) if g.geom_type == "LineString"]
        for part in parts:
            local = [to_local(lat, lon) for lon, lat in part.coords]
            if len(local) < 2:
                continue
            roads.append({
                "id": f"osm.{el['id']}.{len(roads)}",
                "name": tags.get("name") or highway,
                "highway": highway,
                "width": WIDTH.get(highway, 9.0),
                "points": [{"x": round(x, 3), "z": round(z, 3)} for x, z in local],
            })
            road_lines.append(LineString(local))
    road_tree = STRtree(road_lines) if road_lines else None
    print(f"roads {len(roads)}", flush=True)

    osm_buildings = []
    for el in osm:
        tags = el.get("tags") or {}
        if el.get("type") != "way" or not tags.get("building"):
            continue
        poly = way_poly(el)
        if poly is not None:
            osm_buildings.append((poly, tags, el["id"]))
    osm_tree = STRtree([p for p, _, _ in osm_buildings]) if osm_buildings else None

    footprints = []
    for poly, tags, oid in osm_buildings:
        footprints.append((poly, tags, None, f"osm{oid}"))
    ms_path = NEW / "ms_footprints.geojson"
    if not ms_path.exists():
        ms_path = OLD / "ms_footprints.geojson"
    ms = json.loads(ms_path.read_text()).get("features") or []
    print(f"ms features {len(ms)}", flush=True)
    for i, feat in enumerate(ms):
        geom = shape(feat["geometry"])
        if geom.geom_type != "Polygon":
            continue
        if osm_tree is not None:
            overlap = False
            for idx in osm_tree.query(geom):
                if geom.intersects(osm_buildings[int(idx)][0]):
                    overlap = True
                    break
            if overlap:
                continue
        footprints.append((geom, {}, (feat.get("properties") or {}).get("height"), f"ms{i}"))

    buildings = []
    for poly_ll, tags, ms_h, bid in footprints:
        c = poly_ll.centroid
        if not region.contains(c):
            continue
        if nellis is not None and nellis.contains(c):
            continue
        local = local_poly(poly_ll)
        if local.is_empty or local.area < 28:
            continue
        if road_tree is not None:
            hit = False
            for idx in road_tree.query(local):
                if local.intersects(road_lines[int(idx)]):
                    hit = True
                    break
            if hit:
                continue
        name = tags.get("name") or ""
        archetype = classify(tags, name, local.area)
        height = height_of(tags, ms_h, local.area)
        box = obb(local)
        style = "mid_century_ranch" if seed_of(bid) % 2 == 0 else "summerlin_tract"
        buildings.append({
            "id": bid,
            "name": name,
            "archetype": archetype,
            "category": "home" if archetype == "residential" else ("nightlife" if archetype == "resort" else "business"),
            "enterable": True,
            "height": round(height, 2),
            "stories": max(1, int(round(height / 3.2))),
            "seed": seed_of(bid),
            "homeStyle": style if archetype == "residential" else None,
            "neighborhood": "north_las_vegas",
            "priceTier": "north_las_vegas",
            "catalogRef": "Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json",
            "interiorCategory": None if archetype == "residential" else ("Nightclub" if archetype == "resort" else "Retail"),
            "footprint": [{"x": round(x, 2), "z": round(z, 2)} for x, z in list(local.exterior.coords)[:-1]],
            "cellX": math.floor(box["centerX"] / CELL),
            "cellZ": math.floor(box["centerZ"] / CELL),
            **box,
        })

    # Prefer corridor buildings for the business quota.
    def corridor_score(b):
        # Lake Mead is the south border near z of lat 36.1955; Craig is farther north.
        return abs(b["centerZ"] - to_local(36.198, -115.14)[1])

    businesses = [b for b in buildings if b["archetype"] in {"commercial", "resort", "tower"}]
    homes = [b for b in buildings if b["archetype"] == "residential"]
    if len(businesses) < 140:
        # Promote the largest non-home footprints along Lake Mead / Craig until the quota can be filled.
        candidates = sorted(homes, key=lambda b: (-b["area"], corridor_score(b)))
        for b in candidates:
            if len(businesses) >= 160:
                break
            if b["area"] < 180:
                continue
            b["archetype"] = "commercial"
            b["category"] = "business"
            b["interiorCategory"] = "Retail"
            b["homeStyle"] = None
            businesses.append(b)
        homes = [b for b in buildings if b["archetype"] == "residential"]

    stats = {
        "buildings": len(buildings),
        "businessStock": len([b for b in buildings if b["archetype"] in {"commercial", "resort", "tower"}]),
        "homeStock": len([b for b in buildings if b["archetype"] == "residential"]),
        "roads": len(roads),
        "quotaBusinesses": 140,
        "quotaHomes": 800,
    }
    layout = {
        "city": "vegas",
        "region": "V11",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": CELL,
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "buildings": buildings,
        "roads": roads,
        "stats": stats,
        "load": "up-front",
    }
    HERE.mkdir(parents=True, exist_ok=True)
    (HERE / "layout.json").write_text(json.dumps(layout))
    (HERE / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
