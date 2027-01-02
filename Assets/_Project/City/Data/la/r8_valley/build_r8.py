#!/usr/bin/env python3
"""Build the R8 San Fernando Valley layout from cached GIS.

Projection uses the Downtown LA anchor until the coordinator publishes la.json.
The region is clipped to la_regions.geojson when that file exists; otherwise the
provisional bbox in r8_config.json is used.
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r8_valley"
CONFIG = json.loads((HERE / "r8_config.json").read_text())
TRANSCRIPT = json.loads((HERE / "map_transcription.json").read_text())

ORIGIN_LAT = float(CONFIG["originLat"])
ORIGIN_LON = float(CONFIG["originLon"])
CELL = float(CONFIG["cellSizeMeters"])
M_LAT = 111132.92 - 559.82 * math.cos(2 * math.radians(ORIGIN_LAT)) + 1.175 * math.cos(4 * math.radians(ORIGIN_LAT))
M_LON = 111412.84 * math.cos(math.radians(ORIGIN_LAT)) - 93.5 * math.cos(3 * math.radians(ORIGIN_LAT))

ROAD_WIDTH = {
    "trunk": 22.0,
    "trunk_link": 10.0,
    "primary": 18.0,
    "primary_link": 9.0,
    "secondary": 14.0,
    "secondary_link": 8.0,
    "tertiary": 12.0,
    "tertiary_link": 7.5,
    "unclassified": 10.0,
    "residential": 9.0,
    "living_street": 7.0,
    "service": 5.5,
    "pedestrian": 6.0,
}

SKIP_BUILDING = {"roof", "bridge", "carport", "ruins", "construction", "no"}
HOME_BUILDING = {
    "apartments", "residential", "house", "detached", "semidetached_house",
    "terrace", "dormitory", "bungalow", "yes",
}
WAREHOUSE_BUILDING = {"warehouse", "industrial", "hangar"}
NIGHTLIFE_AMENITY = {"bar", "nightclub", "pub", "theatre", "cinema", "arts_centre", "casino"}
BANK_AMENITY = {"bank"}
PARK_LEISURE = {"park", "garden", "pitch", "playground", "stadium", "sports_centre"}


def to_local(lat: float, lon: float) -> tuple[float, float]:
    return (lon - ORIGIN_LON) * M_LON, (lat - ORIGIN_LAT) * M_LAT


def load_region_polygon():
    regions = ROOT / "Assets/_Project/City/Data/la/la_regions.geojson"
    bbox = CONFIG["provisionalBbox"]
    fallback = box(bbox["west"], bbox["south"], bbox["east"], bbox["north"])
    if not regions.exists():
        return fallback, "provisional_bbox"
    data = json.loads(regions.read_text())
    for feat in data.get("features") or []:
        props = feat.get("properties") or {}
        rid = str(props.get("id") or props.get("regionId") or props.get("name") or "").lower()
        if "r8" in rid or "valley" in rid or "san fernando" in rid:
            geom = shape(feat["geometry"])
            return geom, "coordinator_polygon"
    return fallback, "provisional_bbox"


def load_osm() -> list[dict]:
    elements = {}
    for path in sorted(CACHE.glob("osm_r*.json")):
        data = json.loads(path.read_text())
        for el in data.get("elements") or []:
            elements[(el.get("type"), el.get("id"))] = el
    return list(elements.values())


def ring_from_geom(geom_pts: list[dict]) -> list[tuple[float, float]]:
    pts = []
    for p in geom_pts:
        x, z = to_local(float(p["lat"]), float(p["lon"]))
        pts.append((x, z))
    if len(pts) >= 3 and pts[0] != pts[-1]:
        pts.append(pts[0])
    return pts


def polygon_from_way(el: dict) -> Polygon | None:
    geom = el.get("geometry") or []
    if len(geom) < 3:
        return None
    pts = ring_from_geom(geom)
    if len(pts) < 4:
        return None
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.is_empty or poly.area < 8:
        return None
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly


def obb_from_polygon(poly: Polygon) -> dict:
    rect = poly.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)
    edges = []
    for i in range(4):
        x1, z1 = coords[i]
        x2, z2 = coords[i + 1]
        edges.append((math.hypot(x2 - x1, z2 - z1), x2 - x1, z2 - z1))
    edges.sort(key=lambda e: e[0], reverse=True)
    length, dx, dz = edges[0]
    width = edges[2][0]
    yaw = math.degrees(math.atan2(dx, dz))
    cx, cz = rect.centroid.x, rect.centroid.y
    return {
        "centerX": cx,
        "centerZ": cz,
        "width": max(3.0, width),
        "depth": max(3.0, length),
        "yawDeg": yaw,
        "area": poly.area,
    }


def classify(tags: dict, district: str) -> tuple[str, str, bool]:
    amenity = (tags.get("amenity") or "").lower()
    building = (tags.get("building") or "yes").lower()
    shop = (tags.get("shop") or "").lower()
    office = (tags.get("office") or "").lower()
    leisure = (tags.get("leisure") or "").lower()
    landuse = (tags.get("landuse") or "").lower()
    name = (tags.get("name") or "").lower()

    if amenity in BANK_AMENITY or "bank" in name:
        return "bank", "commercial", True
    if amenity in NIGHTLIFE_AMENITY or building in {"theatre", "cinema"}:
        return "nightlife", "commercial", True
    if building in WAREHOUSE_BUILDING or landuse in {"industrial", "warehouse"}:
        return "warehouse", "solid", True
    if leisure in PARK_LEISURE or landuse in {"recreation_ground", "village_green"}:
        return "park", "solid", False
    if shop or office or amenity in {"restaurant", "cafe", "fast_food", "marketplace", "studio"}:
        return "business", "commercial", True
    if building in {"commercial", "retail", "office", "supermarket", "kiosk", "hotel"}:
        return "business", "commercial", True
    if district in {"ventura_blvd", "burbank_studios"} and building in {"yes", "commercial"}:
        return "business", "commercial", True
    if district == "universal_city":
        return "nightlife", "commercial", True
    return "home", "residential", True


def district_for(lat: float, lon: float) -> str:
    if 34.136 <= lat <= 34.152 and -118.46 <= lon <= -118.36:
        return "ventura_blvd"
    if 34.145 <= lat <= 34.175 and -118.34 <= lon <= -118.29:
        return "burbank_studios"
    if 34.132 <= lat <= 34.148 and -118.37 <= lon <= -118.34:
        return "universal_city"
    if 34.165 <= lat <= 34.185 and -118.40 <= lon <= -118.36:
        return "north_hollywood"
    if lon <= -118.43:
        return "sherman_oaks"
    if -118.43 < lon <= -118.37:
        return "studio_city"
    return "valley"


def height_meters(raw, building: str, area: float) -> float:
    if raw is None:
        if building in WAREHOUSE_BUILDING:
            return 9.0
        if area > 2500:
            return 18.0
        if building in HOME_BUILDING:
            return 6.4
        return 8.5
    value = float(raw)
    # LARIAC HEIGHT is stored in feet.
    if value > 4.0:
        value *= 0.3048
    return max(3.2, min(value, 180.0))


def nearest_road_yaw(cx: float, cz: float, roads: list[dict]) -> float:
    best = None
    best_d = 1e18
    for road in roads:
        pts = road["points"]
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            length2 = dx * dx + dz * dz
            if length2 < 1:
                continue
            t = max(0.0, min(1.0, ((cx - ax) * dx + (cz - az) * dz) / length2))
            px, pz = ax + t * dx, az + t * dz
            d = (cx - px) ** 2 + (cz - pz) ** 2
            if d < best_d:
                best_d = d
                best = math.degrees(math.atan2(dx, dz))
    return 0.0 if best is None else best


def yaw_axes(yaw_deg: float):
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    return rx, rz, tx, tz


def obb_poly(b: dict) -> Polygon:
    rx, rz, tx, tz = yaw_axes(b["yawDeg"])
    hw, hd = b["width"] * 0.5, b["depth"] * 0.5
    corners = [
        (b["centerX"] + rx * hw * su + tx * hd * sv, b["centerZ"] + rz * hw * su + tz * hd * sv)
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    return Polygon(corners)


def push_off_roads(building: dict, road_union, sidewalk: float) -> dict | None:
    poly = obb_poly(building)
    if road_union is None or road_union.is_empty:
        return building
    if not poly.intersects(road_union):
        return building
    # Shrink toward the lot interior until the footprint clears the carriageway.
    for scale in (0.92, 0.84, 0.76, 0.68, 0.60):
        trial = dict(building)
        trial["width"] = building["width"] * scale
        trial["depth"] = building["depth"] * scale
        if trial["width"] < 4.0 or trial["depth"] < 4.0:
            break
        if not obb_poly(trial).intersects(road_union):
            trial["enterable"] = building["enterable"] and trial["width"] >= 6.0
            return trial
    return None


def resolve_overlaps(buildings: list[dict]) -> list[dict]:
    kept = []
    tree_geoms = []
    for b in sorted(buildings, key=lambda item: item["area"], reverse=True):
        poly = obb_poly(b)
        conflict = False
        if tree_geoms:
            tree = STRtree(tree_geoms)
            for idx in tree.query(poly):
                other = tree_geoms[int(idx)]
                if poly.intersects(other) and poly.intersection(other).area > 0.4:
                    conflict = True
                    break
        if conflict:
            shrunk = dict(b)
            shrunk["width"] *= 0.86
            shrunk["depth"] *= 0.86
            if shrunk["width"] < 4.0 or shrunk["depth"] < 4.0:
                continue
            poly = obb_poly(shrunk)
            conflict = False
            if tree_geoms:
                tree = STRtree(tree_geoms)
                for idx in tree.query(poly):
                    other = tree_geoms[int(idx)]
                    if poly.intersects(other) and poly.intersection(other).area > 0.4:
                        conflict = True
                        break
            if conflict:
                continue
            b = shrunk
        kept.append(b)
        tree_geoms.append(poly)
    return kept


def main() -> None:
    if not CACHE.exists():
        raise SystemExit(f"missing cache {CACHE}")
    region, region_source = load_region_polygon()
    osm = load_osm()
    surface = set(CONFIG["surfaceHighways"])
    freeway = set(CONFIG["freewayHighways"])

    roads = []
    road_lines = []
    junctions = defaultdict(int)
    road_km = 0.0
    freeway_ramps = []
    for el in osm:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if not highway:
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        pts_ll = [(float(p["lat"]), float(p["lon"])) for p in geom]
        line_ll = LineString([(lon, lat) for lat, lon in pts_ll])
        if not line_ll.intersects(region):
            continue
        clipped = line_ll.intersection(region)
        if clipped.is_empty:
            continue
        parts = []
        if clipped.geom_type == "LineString":
            parts = [clipped]
        elif clipped.geom_type == "MultiLineString":
            parts = list(clipped.geoms)
        else:
            continue
        for part in parts:
            local = [to_local(lat, lon) for lon, lat in part.coords]
            if len(local) < 2:
                continue
            length = LineString(local).length
            if highway in freeway:
                freeway_ramps.append({
                    "id": f"fw_{el['id']}",
                    "highway": highway,
                    "name": tags.get("name") or highway,
                    "points": [{"x": x, "z": z} for x, z in local],
                    "length": length,
                })
                continue
            if highway not in surface:
                continue
            width = ROAD_WIDTH.get(highway, 9.0)
            if tags.get("lanes"):
                try:
                    width = max(width, float(tags["lanes"]) * 3.3)
                except ValueError:
                    pass
            roads.append({
                "id": f"r_{el['id']}_{len(roads)}",
                "osmId": el["id"],
                "name": tags.get("name") or highway,
                "highway": highway,
                "width": width,
                "sidewalkWidth": 3.0 if highway not in {"service", "pedestrian"} else 2.0,
                "points": [{"x": x, "z": z} for x, z in local],
                "length": length,
            })
            road_lines.append(LineString(local).buffer(width * 0.5, cap_style=2, join_style=2))
            road_km += length / 1000.0
            for x, z in (local[0], local[-1]):
                junctions[(round(x, 1), round(z, 1))] += 1

    road_union = unary_union(road_lines) if road_lines else None
    carriageway = road_union.buffer(0.35) if road_union is not None else None

    osm_buildings = []
    landuse = []
    pois = []
    for el in osm:
        tags = el.get("tags") or {}
        if el.get("type") == "node" and (tags.get("amenity") or tags.get("shop") or tags.get("tourism") or tags.get("leisure")):
            lat, lon = float(el["lat"]), float(el["lon"])
            if region.contains(Point(lon, lat)):
                x, z = to_local(lat, lon)
                pois.append({
                    "id": f"poi_{el['id']}",
                    "name": tags.get("name") or tags.get("amenity") or tags.get("shop"),
                    "tags": {k: tags[k] for k in tags if k in {"amenity", "shop", "tourism", "leisure", "name"}},
                    "x": x,
                    "z": z,
                    "lat": lat,
                    "lon": lon,
                })
        if el.get("type") != "way":
            continue
        if tags.get("landuse") or tags.get("leisure"):
            poly = polygon_from_way(el)
            if poly is not None:
                landuse.append({"tags": tags, "poly": poly})
        if tags.get("building") and tags.get("building") not in SKIP_BUILDING:
            poly = polygon_from_way(el)
            if poly is not None:
                osm_buildings.append({"tags": tags, "poly": poly, "osmId": el["id"]})

    osm_tree = STRtree([b["poly"] for b in osm_buildings]) if osm_buildings else None

    buildings = []
    lariac_path = CACHE / "lariac_buildings.geojson"
    source_name = "lariac"
    features = []
    if lariac_path.exists():
        features = json.loads(lariac_path.read_text()).get("features") or []
    if not features:
        source_name = "microsoft"
        features = json.loads((CACHE / "ms_footprints.geojson").read_text()).get("features") or []

    region_local = Polygon([to_local(lat, lon) for lon, lat in (
        region.exterior.coords if region.geom_type == "Polygon" else box(*region.bounds).exterior.coords
    )])

    for i, feat in enumerate(features):
        geom = feat.get("geometry")
        if not geom:
            continue
        shp = shape(geom)
        if shp.is_empty:
            continue
        if shp.geom_type == "MultiPolygon":
            shp = max(shp.geoms, key=lambda g: g.area)
        if shp.geom_type != "Polygon":
            continue
        c = shp.centroid
        if not region.contains(Point(c.x, c.y)):
            continue
        local_pts = [to_local(lat, lon) for lon, lat in shp.exterior.coords]
        poly = Polygon(local_pts)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty or poly.area < 18:
            continue
        if poly.geom_type == "MultiPolygon":
            poly = max(poly.geoms, key=lambda g: g.area)
        tags = {}
        if osm_tree is not None:
            hits = osm_tree.query(poly)
            best = None
            best_a = 0.0
            for idx in hits:
                other = osm_buildings[int(idx)]
                if poly.intersects(other["poly"]):
                    area = poly.intersection(other["poly"]).area
                    if area > best_a:
                        best_a = area
                        best = other
            if best is not None and best_a > 8:
                tags = best["tags"]
        lat = ORIGIN_LAT + poly.centroid.y / M_LAT
        lon = ORIGIN_LON + poly.centroid.x / M_LON
        district = district_for(lat, lon)
        category, kind, enterable = classify(tags, district)
        props = feat.get("properties") or {}
        height = height_meters(props.get("HEIGHT") or props.get("height") or tags.get("height"), tags.get("building") or "yes", poly.area)
        obb = obb_from_polygon(poly)
        if roads:
            obb["yawDeg"] = nearest_road_yaw(obb["centerX"], obb["centerZ"], roads)
            # Keep the long axis, but face the street: swap if needed after yaw snap.
        rec = {
            "id": f"r8_{i:06d}",
            "source": source_name,
            "osmName": tags.get("name") or "",
            "district": district,
            "category": category,
            "kind": kind,
            "ownable": category in {"business", "nightlife", "warehouse", "bank", "syndicate", "home"},
            "leaseOrBuy": category in {"business", "nightlife", "warehouse", "bank", "syndicate"},
            "buyOrRent": category == "home",
            "enterable": enterable and category != "park",
            "height": height,
            "footprint": [[round(x, 2), round(z, 2)] for x, z in list(poly.exterior.coords)[:-1]],
            **obb,
        }
        rec["cellX"] = math.floor(rec["centerX"] / CELL)
        rec["cellZ"] = math.floor(rec["centerZ"] / CELL)
        cleared = push_off_roads(rec, carriageway, 3.0)
        if cleared is None:
            continue
        buildings.append(cleared)

    buildings = resolve_overlaps(buildings)

    # Design-map pins become named ownable anchors inside the region.
    pin_anchors = []
    pin_ll = {
        "studio_city_valley": (34.1486, -118.3965),
        "glendale_burbank": (34.1808, -118.3090),
    }
    for pin in TRANSCRIPT["pins"]:
        if pin.get("inRegionLikely") is not True:
            continue
        lat, lon = pin_ll.get(pin["id"], (None, None))
        if lat is None:
            continue
        x, z = to_local(lat, lon)
        pin_anchors.append({**pin, "x": x, "z": z, "lat": lat, "lon": lon})
        # Tag the nearest building with the pin category.
        nearest = None
        best = 1e18
        for b in buildings:
            d = (b["centerX"] - x) ** 2 + (b["centerZ"] - z) ** 2
            if d < best:
                best = d
                nearest = b
        if nearest is not None and best < 180 ** 2:
            nearest["category"] = pin["category"]
            nearest["mapPin"] = pin["id"]
            nearest["ownable"] = pin["category"] != "park"
            nearest["enterable"] = pin["category"] != "park"

    # Guarantee at least one First LA Bank and one syndicate backroom in the Valley.
    banks = [b for b in buildings if b["category"] == "bank"]
    if not banks and buildings:
        ventura = [b for b in buildings if b["district"] == "ventura_blvd"] or buildings
        pick = max(ventura, key=lambda b: b["area"])
        pick["category"] = "bank"
        pick["kind"] = "commercial"
        pick["enterable"] = True
        pick["mapPin"] = "first_la_bank_valley"
    syndicates = [b for b in buildings if b["category"] == "syndicate"]
    if not syndicates and buildings:
        noho = [b for b in buildings if b["district"] == "north_hollywood"] or buildings
        pick = max(noho, key=lambda b: b["area"])
        pick["category"] = "syndicate"
        pick["kind"] = "commercial"
        pick["enterable"] = True
        pick["mapPin"] = "valley_syndicate_backroom"

    cells = sorted({(b["cellX"], b["cellZ"]) for b in buildings} | {
        (math.floor(p["x"] / CELL), math.floor(p["z"] / CELL))
        for road in roads for p in road["points"]
    })

    junction_count = sum(1 for _, n in junctions.items() if n >= 3)
    counts = defaultdict(int)
    for b in buildings:
        counts[b["category"]] += 1

    layout = {
        "regionId": "r8_valley",
        "regionSource": region_source,
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": CELL,
        "doorWidth": CONFIG["doorWidth"],
        "doorHeight": CONFIG["doorHeight"],
        "sidewalkHeight": CONFIG["sidewalkHeight"],
        "loadMode": "full_map_up_front",
        "runtimeStreaming": False,
        "roads": roads,
        "freewayConnections": freeway_ramps,
        "buildings": buildings,
        "pois": pois,
        "mapPins": pin_anchors,
        "cells": [{"x": x, "z": z} for x, z in cells],
        "stats": {
            "cells": len(cells),
            "buildings": len(buildings),
            "roads": len(roads),
            "roadKm": round(road_km, 3),
            "junctions": junction_count,
            "freewayPieces": len(freeway_ramps),
            "categories": dict(counts),
            "homes": counts["home"],
            "ownableBusinesses": sum(counts[k] for k in ("business", "nightlife", "warehouse", "bank", "syndicate")),
        },
    }
    out = HERE / "r8_layout.json"
    out.write_text(json.dumps(layout) + "\n")
    (HERE / "r8_stats.json").write_text(json.dumps(layout["stats"], indent=2) + "\n")
    print(json.dumps(layout["stats"], indent=2))


if __name__ == "__main__":
    main()
