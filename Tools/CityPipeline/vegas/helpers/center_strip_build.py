#!/usr/bin/env python3
"""Build the Las Vegas Center Strip as a detail region on the existing Vegas origin.

Extends Rings 0-2. Does not rewrite Ring cell scenes. Center Strip cells are
emitted under Assets/_Project/City/Vegas/CenterStrip so Kota can load them
instead of the overlapping Ring 2 cells.

Origin matches main: 36.17005, -115.14155, +X east, +Z north, 1 unit = 1 m.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union
from shapely.strtree import STRtree

HELPERS = Path(__file__).resolve().parent
VEGAS = HELPERS.parent
PIPELINE = VEGAS.parent
ROOT = PIPELINE.parents[1]
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(PIPELINE / "FabioBot11_Facade"))

from emit_unity import (  # noqa: E402
    MAT,
    OBSTACLE,
    OBSTACLE_BATCHED,
    WALKABLE,
    PrefabBuilder,
    SceneBuilder,
    ensure_folder,
    guid_for,
    load_city_materials,
    write_prefab,
    write_scene,
)
from geom import MeshBuf, write_model_meta  # noqa: E402
from overlap import obb_polygon  # noqa: E402
from projection import LocalTangentPlane  # noqa: E402
from build import build_facade_lods  # noqa: E402
from params import params_for  # noqa: E402

CACHE = PIPELINE / ".cache" / "vegas" / "center_strip"
DATA = ROOT / "Assets/_Project/City/Data/vegas/centerstrip"
SCENE_ROOT = "Assets/_Project/City/Vegas/CenterStrip"
CELL = 128.0
ORIGIN = (36.17005, -115.14155)
DOOR_W = 2.4
DOOR_H = 2.8
ROAD_CLEAR = 0.35
BUILDING_GAP = 0.45
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
PALM_GUID = "9f11315486fc827b3126566175e5935f"
PALM_GO = 100001
PALM_TR = 100002

PBR = {
    "stucco_sand": "746f542622c3338df5186db7116a2f87",
    "stucco_cream": "da9b72f71c1187b58190a1bebca5c463",
    "stucco_peach": "bb3c9d32f8f9f4079815bdabed125039",
    "stucco_white": "4f10be5d4c7899fc012f29c8a5361840",
    "stucco_rose": "0c5e873b955053a48a50276537de9fb9",
    "concrete": "d6aca95499b87df9fc4f09ea1faa517e",
    "aluminum": "da605d16e45a63e06e2d91ba52a8c310",
    "glass": "ec177210c13c2a9c10d3d00f6d26b745",
    "roof": "650119aced7ca9cc2ab898221efa85ba",
    "asphalt": "78d58754d4ec5ee34f1e13bcdf6ff8e0",
    "sidewalk": "8ca0981ca70545dca7a9291b74c1e24d",
        "goldglass": "650d0bd23eb1a969bae50198eb8183ed",
    "bronze": "8e6a7b8d1f9b25d0a89267b3b1e6eb68",
    "neon": "81c6de712852a410f616ccd2f406e2ad",
    "sign": "4a350473ff5a339495f44bc2ca8dcd88",
    "interior": "05728632984428c33e69365fdf3b1bea",
    "interiormap": "3a72e6cf86ba16f32d78271aae6a753d",
    "lobbyglass": "33450df3a9c8c0499bafa786fb8222e1",
    "marble": "b4eaee4374729bdf44e932fd7ee9fb47",
}

REGISTRY_GUID = "3b2fa8e7aaa14c85cd77da39f098a1bf"
HOME_PREFABS = [
    ("Home_Ranch_A", "8844bc1a4eca5a088a4efeeae88fa03d", 100001, 100002),
    ("Home_Ranch_B", "4b52aef1979e5616a3112a14194f5bb7", 100001, 100002),
    ("Home_Summerlin_A", "c5839327483d594a8e6f5286cba97351", 100001, 100002),
    ("Home_Summerlin_B", "a5e7867ce3c35069bd65e9689bcfa5c6", 100001, 100002),
    ("Home_Summerlin_C", "d396f95a714f501e9a7693e722f294b3", 100001, 100002),
    ("Home_Henderson_A", "43dfbcb905aa59b6b65ae4df718f1328", 100001, 100002),
    ("Home_Henderson_B", "bf9759113ce150289720b1f956c5acf7", 100001, 100002),
]

# Public architectural heights used when OSM tags are missing or clearly wrong.
HEROES = {
    "bellagio": {"height": 120.0, "style": "bellagio", "key": "N", "interior": "Nightclub"},
    "bellagio las vegas": {"height": 120.0, "style": "bellagio", "key": "N", "interior": "Nightclub"},
    "bellagio spa tower": {"height": 100.0, "style": "bellagio", "key": "H", "interior": "Office"},
    "aria resort & casino": {"height": 183.0, "style": "aria", "key": "N", "interior": "Nightclub"},
    "the cosmopolitan of las vegas": {"height": 184.0, "style": "cosmo", "key": "N", "interior": "Nightclub"},
    "the cosmopolitan chelsea tower": {"height": 184.0, "style": "cosmo", "key": "H", "interior": "Office"},
    "the cosmopolitan boulevard tower": {"height": 120.0, "style": "cosmo", "key": "H", "interior": "Office"},
    "park mgm": {"height": 110.0, "style": "parkmgm", "key": "N", "interior": "Nightclub"},
    "planet hollywood las vegas resort & casino": {"height": 122.0, "style": "planet", "key": "N", "interior": "Nightclub"},
    "paris las vegas": {"height": 100.0, "style": "paris", "key": "N", "interior": "Nightclub"},
    "le boulevard at paris": {"height": 112.0, "style": "paris", "key": "H", "interior": "Office"},
    "eiffel tower": {"height": 165.0, "style": "eiffel", "key": "P", "interior": "Retail"},
    "caesars palace hotel and casino": {"height": 110.0, "style": "caesars", "key": "N", "interior": "Nightclub"},
    "the forum shops at caesars": {"height": 18.0, "style": "forum", "key": "B", "interior": "Retail"},
    "flamingo las vegas": {"height": 72.0, "style": "flamingo", "key": "N", "interior": "Nightclub"},
    "the linq hotel & casino - a caesars rewards destination": {"height": 110.0, "style": "linq", "key": "N", "interior": "Nightclub"},
    "the linq hotel + experience": {"height": 28.0, "style": "linq", "key": "N", "interior": "Bar"},
    "harrah's las vegas": {"height": 80.0, "style": "harrahs", "key": "N", "interior": "Nightclub"},
    "harrah's & the linq": {"height": 24.0, "style": "harrahs", "key": "N", "interior": "Nightclub"},
    "hard rock las vegas": {"height": 90.0, "style": "hardrock", "key": "N", "interior": "Nightclub"},
    "hard rock las vegas guitar tower": {"height": 180.0, "style": "guitar", "key": "N", "interior": "Nightclub"},
    "high roller": {"height": 167.0, "style": "wheel", "key": "P", "interior": "Retail"},
    "sphere": {"height": 112.0, "style": "sphere", "key": "P", "interior": "Nightclub"},
    "the shops at crystals": {"height": 30.0, "style": "crystals", "key": "B", "interior": "Retail"},
    "veer towers east": {"height": 132.0, "style": "veer", "key": "H", "interior": "Office"},
    "veer towers west": {"height": 132.0, "style": "veer", "key": "H", "interior": "Office"},
    "waldorf astoria las vegas": {"height": 164.3, "style": "waldorf", "key": "H", "interior": "Office"},
    "horseshoe las vegas hotel & casino - a caesars rewards destination": {"height": 100.0, "style": "horseshoe", "key": "N", "interior": "Nightclub"},
    "best western plus casino royale-center strip": {"height": 28.0, "style": "royale", "key": "N", "interior": "Nightclub"},
}

BORDER_NAMES = {
    "south": ("West Tropicana Avenue", "East Tropicana Avenue", "Tropicana Avenue"),
    "north_west": ("Spring Mountain Road",),
    "north_east": ("Sands Avenue",),
    "west": ("Las Vegas Freeway",),
    "east_south": ("Koval Lane",),
    "east_north": ("Paradise Road",),
    "split": ("West Flamingo Road", "East Flamingo Road", "Flamingo Road"),
}

HIGHWAY_WIDTH = {
    "motorway": 0.0,
    "motorway_link": 0.0,
    "trunk": 16.0,
    "primary": 18.0,
    "secondary": 14.0,
    "tertiary": 12.0,
    "residential": 9.0,
    "unclassified": 9.0,
    "service": 6.0,
    "living_street": 7.0,
}


def log(msg: str) -> None:
    print(msg, flush=True)


def parse_height(raw) -> float | None:
    if raw is None:
        return None
    text = str(raw).strip().lower().replace("meters", "").replace("meter", "").replace("m", "").strip()
    try:
        value = float(text)
    except ValueError:
        return None
    if value <= 0:
        return None
    # OSM sometimes stores feet without a unit on Strip towers.
    if value > 250:
        value *= 0.3048
    return value


def hero_for(name: str) -> dict | None:
    if not name:
        return None
    return HEROES.get(name.strip().lower())


def classify(tags: dict, name: str, height: float) -> tuple[str, str, str, bool]:
    hero = hero_for(name)
    building = (tags.get("building") or "yes").lower()
    amenity = (tags.get("amenity") or "").lower()
    tourism = (tags.get("tourism") or "").lower()
    shop = (tags.get("shop") or "").lower()
    leisure = (tags.get("leisure") or "").lower()
    if hero:
        key = hero["key"]
        interior = hero["interior"]
        if interior == "Nightclub" and key == "N":
            interior = "Casino"
        arch = "resort" if key == "N" else ("tower" if height >= 40 else "commercial")
        return arch, key, interior, True
    if amenity == "bank" or "bank" in name.lower():
        return "commercial", "$", "Bank", True
    if amenity in ("nightclub", "casino") or tourism in ("casino",):
        return "resort" if height >= 24 else "commercial", "N", "Casino", True
    if amenity in ("bar", "pub", "biergarten"):
        return "commercial", "N", "Bar", True
    if amenity in ("restaurant", "cafe", "fast_food", "food_court"):
        return "commercial", "B", "Restaurant", True
    if shop:
        return "commercial", "B", "Retail", True
    if building in ("warehouse", "industrial") or amenity == "warehouse":
        return "solid", "W", "Warehouse", True
    if building in ("apartments", "residential", "house", "detached", "semidetached_house", "terrace", "dormitory", "bungalow") or tourism == "apartment":
        # emit_ownables counts archetype "residential" as a buy/rent home, including apartment towers.
        return "residential", "H", "Office", True
    if building in ("hotel",) or tourism in ("hotel", "motel"):
        return "tower" if height >= 36 else "resort", "N", "Casino", True
    if leisure in ("park", "stadium", "sports_centre") or tourism in ("attraction", "theme_park", "museum"):
        return "commercial", "P", "Retail", True
    if building in ("commercial", "retail", "office", "yes") or height >= 12:
        arch = "tower" if height >= 40 else "commercial"
        return arch, "B", "Office" if building == "office" else "Retail", True
    if building in ("house", "detached", "semidetached_house"):
        return "residential", "H", "Office", True
    return "solid", "B", "Retail", False


def fetch_clark_stories() -> list[dict]:
    path = CACHE / "clark_stories.geojson"
    if path.exists() and path.stat().st_size > 100:
        return json.loads(path.read_text()).get("features") or []
    url = "https://maps.clarkcountynv.gov/arcgis/rest/services/OpenDoor/AORes_Comm/FeatureServer/1/query"
    bbox = json.loads((CACHE / "bbox.json").read_text())
    features = []
    offset = 0
    while True:
        params = {
            "where": "1=1",
            "geometry": f"{bbox['west']},{bbox['south']},{bbox['east']},{bbox['north']}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "STORIES,YRBLT,occupancystyle,PARCEL",
            "returnGeometry": "true",
            "outSR": "4326",
            "f": "geojson",
            "resultRecordCount": "1000",
            "resultOffset": str(offset),
        }
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "GabagoolCityPipeline/1.0"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            parsed = json.loads(resp.read().decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        log(f"Clark County stories offset {offset} +{len(batch)}")
        if len(batch) < 1000:
            break
        offset += len(batch)
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    return features


def load_ms_footprints(bbox: dict) -> list[dict]:
    out = []
    for path in sorted(CACHE.glob("ms_*.csv.gz")):
        with gzip.open(path, "rt") as fh:
            for line in fh:
                feat = json.loads(line)
                ring = feat["geometry"]["coordinates"][0]
                lon = sum(c[0] for c in ring) / len(ring)
                lat = sum(c[1] for c in ring) / len(ring)
                if bbox["south"] <= lat <= bbox["north"] and bbox["west"] <= lon <= bbox["east"]:
                    out.append(feat)
    return out


def way_line(el: dict, plane: LocalTangentPlane) -> LineString | None:
    geom = el.get("geometry") or []
    if len(geom) < 2:
        return None
    pts = [plane.to_local(p["lat"], p["lon"]) for p in geom]
    line = LineString(pts)
    return line if line.length > 1.0 else None


def named_lines(osm: dict, plane: LocalTangentPlane, names: tuple[str, ...]) -> list[LineString]:
    wanted = {n.lower() for n in names}
    lines = []
    for el in osm["elements"]:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        if (tags.get("name") or "").lower() not in wanted:
            continue
        if "highway" not in tags:
            continue
        line = way_line(el, plane)
        if line is not None:
            lines.append(line)
    return lines


def build_region_polygon(osm: dict, plane: LocalTangentPlane) -> tuple[Polygon, dict]:
    south = named_lines(osm, plane, BORDER_NAMES["south"])
    north_w = named_lines(osm, plane, BORDER_NAMES["north_west"])
    north_e = named_lines(osm, plane, BORDER_NAMES["north_east"])
    west = named_lines(osm, plane, BORDER_NAMES["west"])
    east_s = named_lines(osm, plane, BORDER_NAMES["east_south"])
    east_n = named_lines(osm, plane, BORDER_NAMES["east_north"])
    flamingo = named_lines(osm, plane, BORDER_NAMES["split"])
    if not (south and west and (north_w or north_e) and (east_s or east_n)):
        raise RuntimeError("Missing Center Strip border streets in OSM cache")

    def merged(lines: list[LineString]):
        return linemerge(unary_union(lines)) if lines else None

    south_m = merged(south)
    west_m = merged(west)
    north_m = merged(north_w + north_e)
    # East edge: Koval south of Flamingo, Paradise north of Flamingo.
    flam = merged(flamingo)
    east_parts = []
    if flam is not None and east_s:
        south_of = flam.centroid.y
        for line in east_s:
            if line.centroid.y <= south_of + 40:
                east_parts.append(line)
    else:
        east_parts.extend(east_s)
    if flam is not None and east_n:
        north_of = flam.centroid.y
        for line in east_n:
            if line.centroid.y >= north_of - 40:
                east_parts.append(line)
    else:
        east_parts.extend(east_n)
    east_m = merged(east_parts) if east_parts else merged(east_s or east_n)

    # Close the ring by sampling each border and connecting endpoints.
    def coords_of(geom):
        if geom is None:
            return []
        if geom.geom_type == "LineString":
            return list(geom.coords)
        if geom.geom_type == "MultiLineString":
            longest = max(geom.geoms, key=lambda g: g.length)
            return list(longest.coords)
        return []

    ring = []
    for geom, reverse_hint in (
        (south_m, False),
        (east_m, False),
        (north_m, True),
        (west_m, True),
    ):
        pts = coords_of(geom)
        if len(pts) < 2:
            continue
        if ring:
            # Orient so the next border starts near the current end.
            if Point(pts[0]).distance(Point(ring[-1])) > Point(pts[-1]).distance(Point(ring[-1])):
                pts = list(reversed(pts))
        elif reverse_hint:
            pts = list(reversed(pts))
        if ring and Point(pts[0]).distance(Point(ring[-1])) < 1.0:
            pts = pts[1:]
        ring.extend(pts)
    if ring and Point(ring[0]).distance(Point(ring[-1])) > 1.0:
        ring.append(ring[0])
    poly = Polygon(ring)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    # Keep the polygon only if it contains the Bellagio centroid area; otherwise
    # fall back to a street-median box that still follows the named borders.
    bellagio = Point(plane.to_local(36.1129, -115.1765))
    if poly.area < 500_000 or not poly.contains(bellagio):
        def median_axis(lines, axis):
            vals = []
            for line in lines:
                for x, z in line.coords:
                    vals.append(x if axis == "x" else z)
            vals.sort()
            return vals[len(vals) // 2]

        south_z = median_axis(south, "z")
        north_z = median_axis(north_w + north_e, "z")
        west_x = median_axis(west, "x")
        east_x = median_axis(east_parts or east_s or east_n, "x")
        poly = box(min(west_x, east_x), min(south_z, north_z), max(west_x, east_x), max(south_z, north_z))
    report = {
        "areaM2": poly.area,
        "bounds": list(poly.bounds),
        "containsBellagio": bool(poly.contains(bellagio)),
        "borderCounts": {
            "south": len(south),
            "northWest": len(north_w),
            "northEast": len(north_e),
            "west": len(west),
            "eastSouth": len(east_s),
            "eastNorth": len(east_n),
        },
    }
    return poly, report


def footprint_local(geom_pts, plane: LocalTangentPlane) -> list[tuple[float, float]]:
    return [plane.to_local(p["lat"], p["lon"]) for p in geom_pts]


def osm_buildings(osm: dict, plane: LocalTangentPlane) -> list[dict]:
    nodes = {el["id"]: el for el in osm["elements"] if el.get("type") == "node"}
    ways = {el["id"]: el for el in osm["elements"] if el.get("type") == "way"}
    out = []
    for el in osm["elements"]:
        tags = el.get("tags") or {}
        if "building" not in tags and "building:part" not in tags:
            continue
        rings = []
        if el.get("type") == "way" and el.get("geometry"):
            rings.append(el["geometry"])
        elif el.get("type") == "relation":
            for member in el.get("members") or []:
                if member.get("role") not in ("outer", ""):
                    continue
                way = ways.get(member.get("ref"))
                if way and way.get("geometry"):
                    rings.append(way["geometry"])
                elif member.get("geometry"):
                    rings.append(member["geometry"])
        for i, ring in enumerate(rings):
            if len(ring) < 4:
                continue
            pts = footprint_local(ring, plane)
            poly = Polygon(pts)
            if not poly.is_valid:
                poly = poly.buffer(0)
            if poly.is_empty or poly.area < 18:
                continue
            if poly.geom_type == "MultiPolygon":
                poly = max(poly.geoms, key=lambda g: g.area)
            out.append(
                {
                    "source": "osm",
                    "sourceId": f"{el['type']}_{el['id']}" + (f"_{i}" if i else ""),
                    "name": tags.get("name") or "",
                    "tags": tags,
                    "poly": poly,
                }
            )
    return out


def ms_buildings(features: list[dict], plane: LocalTangentPlane) -> list[dict]:
    out = []
    for i, feat in enumerate(features):
        ring = feat["geometry"]["coordinates"][0]
        pts = [plane.to_local(lat, lon) for lon, lat in ring]
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty or poly.area < 18:
            continue
        height = float((feat.get("properties") or {}).get("height") or 0.0)
        out.append(
            {
                "source": "ms",
                "sourceId": f"ms_{i}",
                "name": "",
                "tags": {},
                "poly": poly,
                "msHeight": height if 2.5 <= height <= 40 else None,
            }
        )
    return out


def clark_index(features: list[dict], plane: LocalTangentPlane):
    polys = []
    stories = []
    for feat in features:
        geom = feat.get("geometry") or {}
        if geom.get("type") != "Polygon":
            continue
        ring = geom["coordinates"][0]
        pts = [plane.to_local(lat, lon) for lon, lat in ring]
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty:
            continue
        st = (feat.get("properties") or {}).get("STORIES")
        try:
            st = int(st)
        except (TypeError, ValueError):
            continue
        if st <= 0:
            continue
        polys.append(poly)
        stories.append(st)
    tree = STRtree(polys) if polys else None
    return tree, polys, stories


def lookup_stories(poly: Polygon, tree, polys, stories) -> int | None:
    if tree is None:
        return None
    hits = tree.query(poly)
    best = None
    best_area = 0.0
    for idx in hits:
        other = polys[int(idx)]
        inter = poly.intersection(other).area
        if inter > best_area:
            best_area = inter
            best = stories[int(idx)]
    if best is None or best_area < poly.area * 0.2:
        return None
    return best


def road_records(osm: dict, plane: LocalTangentPlane, region: Polygon) -> list[dict]:
    roads = []
    for el in osm["elements"]:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if not highway or highway in ("footway", "path", "steps", "cycleway", "pedestrian", "corridor", "proposed", "construction"):
            continue
        width = HIGHWAY_WIDTH.get(highway)
        if width is None:
            width = 8.0 if highway.endswith("_link") else 0.0
        if width <= 0:
            continue
        line = way_line(el, plane)
        if line is None or not line.intersects(region):
            continue
        clipped = line.intersection(region)
        parts = []
        if clipped.geom_type == "LineString":
            parts = [clipped]
        elif clipped.geom_type == "MultiLineString":
            parts = list(clipped.geoms)
        lanes = tags.get("lanes")
        try:
            lanes_n = int(str(lanes).split(";")[0])
            width = max(width, lanes_n * 3.3)
        except (TypeError, ValueError):
            pass
        for part in parts:
            if part.length < 4:
                continue
            roads.append(
                {
                    "id": f"way_{el['id']}",
                    "name": tags.get("name") or "",
                    "highway": highway,
                    "width": width,
                    "coords": list(part.coords),
                    "length": part.length,
                }
            )
    return roads


def road_union(roads: list[dict]):
    buffers = []
    for road in roads:
        line = LineString(road["coords"])
        buffers.append(line.buffer(road["width"] * 0.5 + ROAD_CLEAR, cap_style=2, join_style=2))
    if not buffers:
        return None
    return unary_union(buffers)


def largest_clear_box(poly: Polygon, roads_geom, yaw: float):
    """Find a road-clear oriented box inside a concave resort footprint."""
    minx, minz, maxx, maxz = poly.bounds
    best = None
    step = 10.0
    x = minx + 4.0
    while x <= maxx - 4.0:
        z = minz + 4.0
        while z <= maxz - 4.0:
            if poly.contains(Point(x, z)):
                for width in (80.0, 56.0, 40.0, 28.0, 18.0, 12.0):
                    for depth in (64.0, 44.0, 32.0, 22.0, 14.0, 10.0):
                        obb = obb_polygon(x, z, width, depth, yaw)
                        if not poly.buffer(1.0).contains(obb.centroid):
                            continue
                        if obb.difference(poly.buffer(2.5)).area > obb.area * 0.35:
                            continue
                        if roads_geom is not None and obb.intersects(roads_geom):
                            continue
                        area = width * depth
                        if best is None or area > best[0]:
                            best = (area, x, z, width, depth, yaw)
                        break
            z += step
        x += step
    if best is None:
        return None
    return best[1], best[2], best[3], best[4], best[5]


def fit_building(src: dict, region: Polygon, roads_geom, clark) -> dict | None:
    poly = src["poly"].intersection(region)
    if poly.is_empty:
        return None
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.area < 18:
        return None
    if roads_geom is not None and poly.intersects(roads_geom):
        poly = poly.difference(roads_geom)
        if poly.is_empty:
            return None
        if poly.geom_type == "MultiPolygon":
            poly = max(poly.geoms, key=lambda g: g.area)
        if poly.area < 18:
            return None
    # Oriented box from minimum rotated rectangle, then inset if it still hits a road.
    rect = poly.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)
    edge_a = math.hypot(coords[1][0] - coords[0][0], coords[1][1] - coords[0][1])
    edge_b = math.hypot(coords[2][0] - coords[1][0], coords[2][1] - coords[1][1])
    if edge_a >= edge_b:
        yaw = math.degrees(math.atan2(coords[1][1] - coords[0][1], coords[1][0] - coords[0][0]))
        width, depth = edge_a, edge_b
    else:
        yaw = math.degrees(math.atan2(coords[2][1] - coords[1][1], coords[2][0] - coords[1][0]))
        width, depth = edge_b, edge_a
    width = max(3.6, width - 0.2)
    depth = max(3.6, depth - 0.2)
    cx, cz = poly.centroid.x, poly.centroid.y
    obb = obb_polygon(cx, cz, width, depth, yaw)
    if roads_geom is not None and obb.intersects(roads_geom):
        # Resort campuses are concave. The rotated rectangle covers driveways
        # even after the footprint itself was clipped off the lane. Shrink
        # toward the cleared footprint centroid until the lane is open.
        placed = False
        for scale in (0.92, 0.84, 0.76, 0.68, 0.58, 0.48, 0.38):
            cand_w, cand_d = width * scale, depth * scale
            if cand_w < 3.6 or cand_d < 3.6:
                continue
            obb = obb_polygon(cx, cz, cand_w, cand_d, yaw)
            if not obb.intersects(roads_geom) and obb.area >= 18:
                width, depth = cand_w, cand_d
                placed = True
                break
        if not placed:
            recovered = largest_clear_box(poly, roads_geom, yaw)
            if recovered is None:
                return None
            cx, cz, width, depth, yaw = recovered
    if roads_geom is not None:
        yaw_r = math.radians(yaw)
        fx, fz = math.sin(yaw_r), -math.cos(yaw_r)
        door = Point(cx + fx * depth * 0.5, cz + fz * depth * 0.5)
        if roads_geom.contains(door):
            return None
    tags = src.get("tags") or {}
    name = src.get("name") or ""
    hero = hero_for(name)
    height = None
    height_source = "default"
    if hero:
        height = hero["height"]
        height_source = "hero"
    if height is None:
        height = parse_height(tags.get("height"))
        if height:
            height_source = "osm_height"
    stories = None
    if tags.get("building:levels"):
        try:
            stories = int(float(str(tags["building:levels"]).split(";")[0]))
        except ValueError:
            stories = None
    if stories is None:
        stories = lookup_stories(poly, *clark)
    if height is None and stories:
        height = max(3.4, stories * 3.45)
        height_source = "stories"
    if height is None and src.get("msHeight"):
        height = float(src["msHeight"])
        height_source = "microsoft"
    if height is None:
        height = 8.0 if poly.area < 400 else 14.0
        height_source = "default"
    height = max(3.2, min(height, 220.0))
    arch, key, interior, enterable = classify(tags, name, height)
    if hero and hero["style"] in ("eiffel", "sphere", "guitar"):
        enterable = True
    seed = int(hashlib.md5(src["sourceId"].encode()).hexdigest()[:8], 16) % 100000
    return {
        "id": src["sourceId"],
        "stableId": f"vegas.center_strip.{src['sourceId']}",
        "sourceId": src["sourceId"],
        "name": name or src["sourceId"],
        "archetype": arch,
        "seed": seed,
        "stories": stories or max(1, int(round(height / 3.45))),
        "height": round(height, 2),
        "heightSource": height_source,
        "centerX": round(cx, 3),
        "centerZ": round(cz, 3),
        "width": round(width, 3),
        "depth": round(depth, 3),
        "yawDeg": round(yaw, 3),
        "enterable": enterable,
        "category": {"B": "business", "N": "nightlife", "W": "warehouse", "$": "bank", "!": "syndicate", "H": "home", "P": "park"}[key],
        "mapKey": key,
        "interiorCategory": interior,
        "heroStyle": hero["style"] if hero else "",
        "cellX": int(math.floor(cx / CELL)),
        "cellZ": int(math.floor(cz / CELL)),
        "area": round(poly.area, 2),
        "source": src["source"],
        "footprint": [{"x": round(x, 3), "z": round(z, 3)} for x, z in list(poly.exterior.coords)[:-1]],
        "leasable": True,
        "purchasable": True,
    }


def dedup_buildings(buildings: list[dict]) -> list[dict]:
    def rank(b):
        name = (b["name"] or "").lower()
        named = 1 if b["name"] and not b["name"].startswith(("way_", "relation_", "ms_")) else 0
        parking = 1 if ("parking" in name or "garage" in name) else 0
        hero = 1 if b.get("heroStyle") else 0
        return (-hero, parking, -named, -b["area"])

    buildings = sorted(buildings, key=rank)
    kept = []
    polys = []
    tree = None
    for b in buildings:
        poly = obb_polygon(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"])
        if tree is not None:
            hit = False
            for idx in tree.query(poly):
                other = polys[int(idx)]
                if poly.intersection(other).area > 0.05:
                    hit = True
                    break
            if hit:
                continue
        kept.append(b)
        polys.append(poly)
        tree = STRtree(polys)
    return kept


def load_surveyed_region(plane: LocalTangentPlane) -> Polygon | None:
    regions_path = ROOT / "Assets/_Project/City/Data/vegas/vegas_regions.geojson"
    if regions_path.exists():
        data = json.loads(regions_path.read_text())
        feature = next((f for f in data["features"] if f.get("properties", {}).get("id") == "V5"), None)
        if feature:
            geom = feature["geometry"]
            rings = geom["coordinates"] if geom["type"] == "Polygon" else geom["coordinates"][0]
            ring = rings[0]
            pts = [plane.to_local(lat, lon) for lon, lat in ring]
            poly = Polygon(pts)
            if not poly.is_valid:
                poly = poly.buffer(0)
            if poly.geom_type == "MultiPolygon":
                poly = max(poly.geoms, key=lambda g: g.area)
            if poly.area > 500_000:
                return poly
    path = Path("/tmp/vegas_cs/center_strip_region.geojson")
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    ring = data["features"][0]["geometry"]["coordinates"][0]
    pts = [plane.to_local(lat, lon) for lon, lat in ring]
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    return poly if poly.area > 500_000 else None


def residential_landuse(osm: dict, plane: LocalTangentPlane):
    polys = []
    for el in osm["elements"]:
        tags = el.get("tags") or {}
        if tags.get("landuse") != "residential":
            continue
        geom = el.get("geometry") or []
        if len(geom) < 4:
            continue
        pts = footprint_local(geom, plane)
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if not poly.is_empty and poly.area > 40:
            polys.append(poly)
    return polys


def add_hero_detail(mesh: MeshBuf, building: dict) -> None:
    style = building.get("heroStyle") or ""
    w, d, h = building["width"], building["depth"], building["height"]
    if style == "sphere":
        radius = min(w, d) * 0.48
        # Faceted sphere sitting on a podium. Real Sphere diameter is about 157 m;
        # keep the OSM footprint and raise the crown to the tagged height.
        stacks, slices = 10, 20
        cy = max(18.0, h * 0.55)
        for i in range(stacks):
            v0 = math.pi * i / stacks
            v1 = math.pi * (i + 1) / stacks
            for j in range(slices):
                u0 = math.tau * j / slices
                u1 = math.tau * (j + 1) / slices

                def sph(v, u):
                    return (
                        math.sin(v) * math.cos(u) * radius,
                        cy + math.cos(v) * radius,
                        math.sin(v) * math.sin(u) * radius,
                    )

                p00, p01, p10, p11 = sph(v0, u0), sph(v0, u1), sph(v1, u0), sph(v1, u1)
                mesh.add_quad("glass", p00, p01, p11, p10, (0, 1, 0), 4.0)
        mesh.add_cylinder("bronze", 0, 0, 0, radius * 0.72, 8.0, 20, 2.0)
    elif style == "eiffel":
        # Lattice tower: four battered legs plus platforms. No trademark lettering.
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            mesh.add_box("bronze", sx * w * 0.28, h * 0.28, sz * d * 0.28, 1.4, h * 0.56, 1.4, 1.0)
            mesh.add_box("bronze", sx * w * 0.12, h * 0.72, sz * d * 0.12, 0.8, h * 0.42, 0.8, 1.0)
        for y, scale in ((h * 0.28, 0.55), (h * 0.55, 0.32), (h * 0.78, 0.16)):
            mesh.add_box("bronze", 0, y, 0, w * scale, 1.1, d * scale, 1.0)
        mesh.add_box("metal", 0, h * 0.96, 0, 1.2, h * 0.08, 1.2, 1.0)
    elif style == "bellagio":
        mesh.add_box("marble", 0, 1.2, -d * 0.5 - 8.0, min(w, 80), 0.4, 16.0, 2.0)
        mesh.add_cylinder("marble", 0, 0.2, -d * 0.5 - 18.0, 10.0, 0.5, 16, 2.0)
    elif style in ("caesars", "forum", "paris"):
        # Entrance colonnade and canopy, kept behind the door clear zone.
        for i in range(-3, 4):
            mesh.add_cylinder("marble", i * 3.2, 0, -d * 0.5 - 3.4, 0.38, 7.2, 10, 1.0)
        mesh.add_box("marble", 0, 7.4, -d * 0.5 - 3.4, 24.0, 0.45, 4.2, 2.0)
    elif style == "wheel":
        radius = min(83.0, max(w, d) * 0.48)
        hub_y = radius + 6.0
        segs = 28
        for i in range(segs):
            a0 = math.tau * i / segs
            a1 = math.tau * (i + 1) / segs
            x0, y0 = math.cos(a0) * radius, hub_y + math.sin(a0) * radius
            x1, y1 = math.cos(a1) * radius, hub_y + math.sin(a1) * radius
            mesh.add_box("bronze", (x0 + x1) * 0.5, (y0 + y1) * 0.5, 0.0, 1.1, 1.1, 1.4, 1.0)
            mesh.add_box("glass", math.cos(a0) * (radius - 3.2), hub_y + math.sin(a0) * (radius - 3.2), 0.0, 2.4, 2.2, 2.0, 1.0)
        mesh.add_cylinder("bronze", 0, hub_y - 1.2, 0, 2.2, 2.4, 12, 1.0)
        mesh.add_box("concrete", 0, 3.0, 0, 8.0, 6.0, 8.0, 2.0)
    elif style == "hardrock" or style == "guitar":
        mesh.add_box("goldglass", 0, h * 0.55, 0, max(8.0, w * 0.35), h * 0.7, 2.2, 2.0)
    # Rooftop mechanicals for every hero and any tall mass.
    if h >= 24:
        mesh.add_box("metal", w * 0.18, h + 1.3, d * 0.12, 4.2, 2.2, 3.2, 1.0)
        mesh.add_box("metal", -w * 0.16, h + 1.1, -d * 0.1, 3.4, 1.8, 2.6, 1.0)
        mesh.add_cylinder("metal", 0.0, h + 0.2, d * 0.2, 1.3, 2.4, 10, 1.0)


def furnish_lobby(mesh: MeshBuf, building: dict) -> None:
    """Ground-floor lobby visible through the glass. Not a black void."""
    if not building.get("enterable"):
        return
    w, d = building["width"], building["depth"]
    lobby_d = min(d * 0.72, 16.0)
    lobby_w = max(4.0, w - 1.2)
    # Floor, ceiling, back wall, side walls.
    mesh.add_box("interior", 0.0, 0.04, -d * 0.5 + lobby_d * 0.5, lobby_w, 0.08, lobby_d, 1.6)
    mesh.add_box("interior", 0.0, 3.55, -d * 0.5 + lobby_d * 0.5, lobby_w, 0.08, lobby_d, 2.0)
    mesh.add_box("wall", 0.0, 1.8, -d * 0.5 + lobby_d, lobby_w, 3.5, 0.12, 2.0)
    mesh.add_box("wall", -lobby_w * 0.5, 1.8, -d * 0.5 + lobby_d * 0.5, 0.12, 3.5, lobby_d, 2.0)
    mesh.add_box("wall", lobby_w * 0.5, 1.8, -d * 0.5 + lobby_d * 0.5, 0.12, 3.5, lobby_d, 2.0)
    # Reception desk and two columns, kept clear of the 2.4 m door.
    mesh.add_box("trim", 0.0, 0.55, -d * 0.5 + 3.4, min(3.2, lobby_w * 0.4), 1.1, 0.7, 1.0)
    for sx in (-lobby_w * 0.28, lobby_w * 0.28):
        mesh.add_cylinder("trim", sx, 0.0, -d * 0.5 + lobby_d * 0.55, 0.28, 3.4, 10, 1.0)
    # Warm ceiling panels so the lobby reads lit from the street.
    mesh.add_box("neon", 0.0, 3.42, -d * 0.5 + lobby_d * 0.45, min(2.4, lobby_w * 0.3), 0.06, 0.4, 1.0)
    if building.get("interiorCategory") == "Casino":
        for i, sx in enumerate((-2.4, 0.0, 2.4)):
            if abs(sx) < lobby_w * 0.4:
                mesh.add_cylinder("trim", sx, 0.0, -d * 0.5 + 6.2, 0.7, 0.78, 12, 1.0)


def split_lobby_glass(mesh: MeshBuf, lobby_top: float = 4.2) -> None:
    """Ground-floor glass stays transparent. Upper windows use interior mapping."""
    glass = mesh.groups.get("glass")
    if not glass:
        return
    lobby = mesh._g("lobbyglass")
    keep_f = []
    for a, b, c in glass["f"]:
        ys = (glass["v"][a][1], glass["v"][b][1], glass["v"][c][1])
        target = lobby if (sum(ys) / 3.0) <= lobby_top else None
        if target is None:
            keep_f.append((a, b, c))
            continue
        base = len(target["v"])
        for idx in (a, b, c):
            target["v"].append(glass["v"][idx])
            target["n"].append(glass["n"][idx])
            target["uv"].append(glass["uv"][idx])
        target["f"].append((base, base + 1, base + 2))
    # Compact the remaining upper-floor glass.
    used = sorted({i for face in keep_f for i in face})
    remap = {old: new for new, old in enumerate(used)}
    glass["v"] = [glass["v"][i] for i in used]
    glass["n"] = [glass["n"][i] for i in used]
    glass["uv"] = [glass["uv"][i] for i in used]
    glass["f"] = [(remap[a], remap[b], remap[c]) for a, b, c in keep_f]


def facade_params(building: dict):
    style = building.get("heroStyle") or ""
    arch = building["archetype"]
    if style in ("aria", "cosmo", "veer", "waldorf", "sphere"):
        params = params_for("downtown_glass_tower")
    elif arch == "resort":
        params = params_for("resort")
    elif arch == "tower":
        params = params_for("tower")
    elif arch == "residential":
        params = params_for("residential")
    else:
        params = params_for("commercial")
    # Seed variation so neighboring buildings do not share one window rhythm.
    seed = building["seed"]
    params = params.__class__(
        **{
            **params.to_dict(),
            "window_width": params.window_width + ((seed % 5) - 2) * 0.04,
            "window_gap": params.window_gap + ((seed % 7) - 3) * 0.03,
            "recess_depth": params.recess_depth + (seed % 3) * 0.02,
            "parapet_height": params.parapet_height + (seed % 4) * 0.05,
        }
    )
    return params


def material_list(building: dict, slots: list[str]) -> list[str]:
    seed = building["seed"]
    style = building.get("heroStyle") or ""
    stuccos = [PBR["stucco_sand"], PBR["stucco_cream"], PBR["stucco_peach"], PBR["stucco_white"], PBR["stucco_rose"]]
    wall = stuccos[seed % len(stuccos)]
    glass = PBR["glass"]
    trim = PBR["aluminum"]
    if style in ("bellagio", "paris", "caesars", "forum"):
        wall = PBR["marble"]
        trim = PBR["bronze"]
    if style in ("aria", "cosmo", "waldorf"):
        glass = PBR["goldglass"] if style == "waldorf" else PBR["glass"]
        wall = PBR["concrete"]
    if style == "flamingo":
        wall = PBR["stucco_rose"]
    mapping = {
        "wall": wall,
        "trim": trim,
        "glass": PBR["interiormap"],
        "lobbyglass": PBR["lobbyglass"],
        "metal": PBR["aluminum"],
        "roof": PBR["roof"],
        "neon": PBR["neon"],
        "sign": PBR["sign"],
        "interior": PBR["marble"],
        "marble": PBR["marble"],
    }
    return [mapping.get(slot, wall) for slot in slots]


def append_interior_slot(yaml: str, building: dict) -> str:
    # Attach LAStorefrontInteriorSlot to the Doorway object. Forward stays +Z into the building.
    marker = "  m_Name: Doorway\n"
    idx = yaml.find(marker)
    if idx < 0:
        return yaml
    go_line = yaml.rfind("--- !u!1 &", 0, idx)
    go_id = yaml[go_line + len("--- !u!1 &") :].splitlines()[0].strip()
    comp_token = f"--- !u!1 &{go_id}\nGameObject:"
    start = yaml.find(comp_token)
    comp_at = yaml.find("  m_Component:\n", start)
    insert_at = yaml.find("  m_Layer:", comp_at)
    slot_id = 900000 + (building["seed"] % 50000)
    yaml = yaml[:insert_at] + f"  - component: {{fileID: {slot_id}}}\n" + yaml[insert_at:]
    fw = 6.0 if building["width"] < 12 else (10.0 if building["width"] < 20 else 16.0)
    fd = 8.0 if building["depth"] < 14 else (14.0 if building["depth"] < 28 else 24.0)
    category = {
        "Bank": 0,
        "SyndicateBackroom": 1,
        "Nightclub": 2,
        "Bar": 3,
        "Restaurant": 4,
        "Retail": 5,
        "Office": 6,
        "Warehouse": 7,
        "SupplyHub": 8,
        "Casino": 9,
        "Showroom": 10,
        "Buffet": 11,
        "WeddingChapel": 12,
        "PawnShop": 13,
    }.get(building["interiorCategory"], 5)
    yaml += (
        f"--- !u!114 &{slot_id}\n"
        "MonoBehaviour:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go_id}}}\n"
        "  m_Enabled: 1\n"
        "  m_EditorHideFlags: 0\n"
        f"  m_Script: {{fileID: 11500000, guid: {SLOT_GUID}, type: 3}}\n"
        "  m_Name: \n"
        "  m_EditorClassIdentifier: Gabagool.Interiors.LA::Gabagool.Interiors.LA.LAStorefrontInteriorSlot\n"
        f"  category: {category}\n"
        f"  availableFootprint: {{x: {fw}, y: 3.6, z: {fd}}}\n"
        f"  seed: {building['seed']}\n"
        f"  registry: {{fileID: 11400000, guid: {REGISTRY_GUID}, type: 2}}\n"
        "  interiorParent: {fileID: 0}\n"
        "  snapOnLoad: 1\n"
    )
    return yaml


def emit_building(building: dict) -> tuple[str, int, int, dict]:
    params = facade_params(building)
    lods = build_facade_lods(building, params, DOOR_W, DOOR_H)
    add_hero_detail(lods[0], building)
    furnish_lobby(lods[0], building)
    for lod in (0, 1, 2):
        split_lobby_glass(lods[lod])
    # LOD2 stays a readable shell; add a simple impostor mass so distant towers keep their silhouette.
    lods[2].add_box("wall", 0, building["height"] * 0.5, 0, building["width"], building["height"], building["depth"], 4.0)
    mesh_info = {}
    folder = f"{SCENE_ROOT}/Meshes"
    slots_order = ["wall", "trim", "glass", "lobbyglass", "metal", "roof", "neon", "sign", "interior", "marble"]
    for lod, mesh in lods.items():
        rel = f"{folder}/Bld_{building['id']}_LOD{lod}.obj"
        guid = mesh.write_obj(rel, slots_order)
        write_model_meta(rel)
        mesh_info[lod] = {
            "guid": guid,
            "tris": mesh.tri_count(),
            "slots": [s for s in slots_order if s in mesh.groups and mesh.groups[s]["f"]],
        }
    pb = PrefabBuilder(f"Bld_{building['id']}")
    root = pb.empty(f"Bld_{building['id']}", 0, static=OBSTACLE_BATCHED)
    visual = pb.empty("Visual", root)
    pb.empty("ArtSwapPoint", root)
    # Collision shell with a clear 2.4 x 2.8 door. Visual LODs carry the facade depth.
    w, d, h = building["width"], building["depth"], building["height"]
    if building["enterable"]:
        pb.box("Floor", root, (0, -0.08, 0), (w, 0.16, d), "interior", WALKABLE)
        side = max(0.2, w * 0.5 - DOOR_W * 0.5)
        pb.box("Wall_Front_Left", root, (-w * 0.5 + side * 0.5, DOOR_H * 0.5, -d * 0.5 + 0.12), (side, DOOR_H, 0.24), "stucco", OBSTACLE)
        pb.box("Wall_Front_Right", root, (w * 0.5 - side * 0.5, DOOR_H * 0.5, -d * 0.5 + 0.12), (side, DOOR_H, 0.24), "stucco", OBSTACLE)
        pb.empty("Doorway", root, (0, DOOR_H * 0.5, -d * 0.5))
        if building["archetype"] == "resort" or building["mapKey"] == "N":
            for slot_name, sx in (("BusinessSlot_Casino", -w * 0.22), ("BusinessSlot_HotelDesk", w * 0.22)):
                pb.empty(slot_name, root, (sx, 0.0, d * 0.15))
        pb.empty("RegisterPoint", root, (0.0, 1.05, -d * 0.5 + 2.2), yaw=180.0)
    else:
        pb.box("Body", root, (0, h * 0.5, 0), (w, h, d), "stucco", OBSTACLE)
    renderers = []
    for lod in (0, 1, 2):
        info = mesh_info[lod]
        mats = material_list(building, info["slots"] or slots_order)
        tr = pb.mesh_node(f"LOD{lod}", visual, info["guid"], mats, OBSTACLE)
        renderers.append(pb.nodes[tr]["mesh"]["mr"])
    pb.add_lod_group(visual, renderers, max(w, d, h))
    yaml, go, tr = pb.emit()
    if building["enterable"]:
        yaml = append_interior_slot(yaml, building)
    rel = f"{SCENE_ROOT}/Prefabs/Bld_{building['id']}.prefab"
    guid = write_prefab(rel, yaml)
    return guid, go, tr, mesh_info


def emit_road_mesh(roads: list[dict], cell_x: int, cell_z: int) -> tuple[str, int] | None:
    mesh = MeshBuf()
    min_x, max_x = cell_x * CELL, (cell_x + 1) * CELL
    min_z, max_z = cell_z * CELL, (cell_z + 1) * CELL
    cell_box = box(min_x, min_z, max_x, max_z)
    tris_before = 0
    for road in roads:
        line = LineString(road["coords"])
        if not line.intersects(cell_box):
            continue
        clipped = line.intersection(cell_box)
        parts = [clipped] if clipped.geom_type == "LineString" else list(getattr(clipped, "geoms", []))
        half = road["width"] * 0.5
        walk = 3.0
        for part in parts:
            coords = list(part.coords)
            for (x0, z0), (x1, z1) in zip(coords, coords[1:]):
                dx, dz = x1 - x0, z1 - z0
                length = math.hypot(dx, dz)
                if length < 0.4:
                    continue
                nx, nz = -dz / length, dx / length
                # Road surface.
                mesh.add_quad(
                    "asphalt",
                    (x0 + nx * half, 0.02, z0 + nz * half),
                    (x1 + nx * half, 0.02, z1 + nz * half),
                    (x1 - nx * half, 0.02, z1 - nz * half),
                    (x0 - nx * half, 0.02, z0 - nz * half),
                    (0, 1, 0),
                    2.0,
                )
                # Sidewalks, raised, outside the lane.
                for sign in (-1.0, 1.0):
                    inner = half + 0.15
                    outer = half + walk
                    mesh.add_quad(
                        "sidewalk",
                        (x0 + nx * sign * inner, 0.15, z0 + nz * sign * inner),
                        (x1 + nx * sign * inner, 0.15, z1 + nz * sign * inner),
                        (x1 + nx * sign * outer, 0.15, z1 + nz * sign * outer),
                        (x0 + nx * sign * outer, 0.15, z0 + nz * sign * outer),
                        (0, 1, 0),
                        2.0,
                    )
    if mesh.tri_count() == 0:
        return None
    rel = f"{SCENE_ROOT}/Meshes/Road_{cell_x}_{cell_z}.obj"
    guid = mesh.write_obj(rel, ["asphalt", "sidewalk"])
    write_model_meta(rel)
    return guid, mesh.tri_count()


def palm_spots(roads: list[dict], region: Polygon, buildings: list[dict]) -> list[tuple[float, float, float]]:
    bpolys = [obb_polygon(b["centerX"], b["centerZ"], b["width"] + 1.2, b["depth"] + 1.2, b["yawDeg"]) for b in buildings]
    tree = STRtree(bpolys) if bpolys else None
    spots = []
    for road in roads:
        name = road["name"].lower()
        if "las vegas" not in name and "flamingo" not in name and "tropicana" not in name and "harmon" not in name:
            continue
        line = LineString(road["coords"])
        dist = 8.0
        while dist < line.length - 4.0:
            pt = line.interpolate(dist)
            # Offset to both sidewalks, outside the lane and the walk path center.
            coords = list(line.coords)
            # local tangent
            a = line.interpolate(max(0.0, dist - 1.0))
            b = line.interpolate(min(line.length, dist + 1.0))
            dx, dz = b.x - a.x, b.y - a.y
            length = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / length, dx / length
            offset = road["width"] * 0.5 + 1.7
            for sign in (-1.0, 1.0):
                x = pt.x + nx * sign * offset
                z = pt.y + nz * sign * offset
                p = Point(x, z)
                if not region.contains(p):
                    continue
                blocked = False
                if tree is not None:
                    for idx in tree.query(p.buffer(0.8)):
                        if bpolys[int(idx)].distance(p) < 0.8:
                            blocked = True
                            break
                if not blocked:
                    spots.append((x, z, (dist * 13) % 360))
            dist += 16.0
    return spots


def validate(buildings: list[dict], roads: list[dict], region: Polygon) -> dict:
    bpolys = [obb_polygon(b["centerX"], b["centerZ"], b["width"], b["depth"], b["yawDeg"]) for b in buildings]
    tree = STRtree(bpolys) if bpolys else None
    bb = 0
    for i, poly in enumerate(bpolys):
        if tree is None:
            break
        for idx in tree.query(poly):
            j = int(idx)
            if j <= i:
                continue
            if poly.intersection(bpolys[j]).area > 0.05:
                bb += 1
    road_hits = 0
    road_geom = road_union(roads)
    outside = 0
    door_blocked = 0
    for b, poly in zip(buildings, bpolys):
        if not region.buffer(0.5).contains(Point(b["centerX"], b["centerZ"])):
            outside += 1
        if road_geom is not None and poly.intersects(road_geom):
            # Allow a graze under 0.05 m2 after clearance buffer already applied.
            if poly.intersection(road_geom).area > 0.05:
                road_hits += 1
        if b["enterable"]:
            # Door clear zone: 2.4 x 1.5 m in front of the local -Z face, and 1.5 m inside.
            yaw = math.radians(b["yawDeg"])
            fx, fz = math.sin(yaw), -math.cos(yaw)
            door = Point(b["centerX"] + fx * b["depth"] * 0.5, b["centerZ"] + fz * b["depth"] * 0.5)
            if road_geom is not None and road_geom.contains(door):
                door_blocked += 1
    return {
        "buildingBuildingOverlaps": bb,
        "roadBuildingOverlaps": road_hits,
        "buildingsOutsideRegion": outside,
        "doorsInRoad": door_blocked,
        "pass": bb == 0 and road_hits == 0 and outside == 0 and door_blocked == 0,
    }


def main() -> None:
    load_city_materials()
    # Point generic slots at PBR so collision boxes are not flat colors if they render.
    MAT["stucco"] = PBR["stucco_sand"]
    MAT["glass"] = PBR["glass"]
    MAT["street"] = PBR["asphalt"]
    MAT["sidewalk"] = PBR["sidewalk"]
    MAT["interior"] = PBR["interior"]
    plane = LocalTangentPlane(*ORIGIN)
    bbox = json.loads((CACHE / "bbox.json").read_text())
    osm = json.loads((CACHE / "osm.json").read_text())
    log("Building region polygon")
    surveyed = load_surveyed_region(plane)
    if surveyed is not None:
        region = surveyed
        region_report = {
            "areaM2": region.area,
            "bounds": list(region.bounds),
            "containsBellagio": bool(region.contains(Point(plane.to_local(36.1129, -115.1765)))),
            "source": "street-centerline survey",
        }
    else:
        region, region_report = build_region_polygon(osm, plane)
    clark_feats = fetch_clark_stories()
    clark = clark_index(clark_feats, plane)
    ms = load_ms_footprints(bbox)
    log(f"OSM buildings parse, Microsoft footprints {len(ms)}, Clark stories {len(clark_feats)}")
    sources = osm_buildings(osm, plane)
    for el in osm["elements"]:
        tags = el.get("tags") or {}
        if (tags.get("name") or "").strip().lower() != "high roller":
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        pts = footprint_local(geom, plane)
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        poly = Polygon(pts)
        if not poly.is_valid or poly.area < 18:
            line = LineString(pts)
            poly = line.buffer(18.0)
        sources.append({"source": "osm", "sourceId": f"way_{el['id']}", "name": "High Roller", "tags": tags, "poly": poly})
    osm_polys = [s["poly"] for s in sources]
    osm_tree = STRtree(osm_polys) if osm_polys else None
    for src in ms_buildings(ms, plane):
        if osm_tree is not None:
            covered = False
            for idx in osm_tree.query(src["poly"]):
                if src["poly"].intersection(osm_polys[int(idx)]).area > src["poly"].area * 0.3:
                    covered = True
                    break
            if covered:
                continue
        sources.append(src)
    home_zones = residential_landuse(osm, plane)
    if home_zones:
        zone_tree = STRtree(home_zones)
        for src in sources:
            if src.get("tags", {}).get("building") in ("apartments", "residential", "house"):
                continue
            if src["source"] != "ms" and (src.get("tags") or {}).get("building") not in (None, "", "yes"):
                continue
            centroid = src["poly"].centroid
            for idx in zone_tree.query(centroid):
                if home_zones[int(idx)].contains(centroid):
                    src.setdefault("tags", {})["building"] = "residential"
                    break
    roads = road_records(osm, plane, region)
    roads_geom = road_union(roads)
    fitted = []
    for src in sources:
        if not src["poly"].intersects(region):
            continue
        item = fit_building(src, region, roads_geom, clark)
        if item:
            fitted.append(item)
    buildings = dedup_buildings(fitted)
    # Stable business indices in 400.., never Block01 0-3. Cap note: rival pack is 10 bits.
    businesses = []
    next_index = 400
    for b in buildings:
        if b["mapKey"] in ("B", "N", "W", "$", "!") or b["enterable"]:
            b["businessIndex"] = next_index
            businesses.append(
                {
                    "stableId": b["stableId"],
                    "businessIndex": next_index,
                    "name": b["name"],
                    "mapKey": b["mapKey"],
                    "category": b["category"],
                    "interiorCategory": b["interiorCategory"],
                    "leasable": True,
                    "purchasable": True,
                    "centerX": b["centerX"],
                    "centerZ": b["centerZ"],
                }
            )
            next_index += 1
        else:
            b["businessIndex"] = None
    homes = [b for b in buildings if b["mapKey"] == "H"]
    for b in homes:
        b["homeTenure"] = ["buy", "rent"]

    cells = sorted({(b["cellX"], b["cellZ"]) for b in buildings} | {
        (int(math.floor(x / CELL)), int(math.floor(z / CELL)))
        for road in roads
        for x, z in road["coords"]
    })
    # Keep only cells whose center is inside or touches the region.
    kept_cells = []
    for cx, cz in cells:
        cell_poly = box(cx * CELL, cz * CELL, (cx + 1) * CELL, (cz + 1) * CELL)
        if cell_poly.intersects(region):
            kept_cells.append((cx, cz))

    for folder in (
        "Assets/_Project/City/Vegas",
        SCENE_ROOT,
        f"{SCENE_ROOT}/Cells",
        f"{SCENE_ROOT}/Prefabs",
        f"{SCENE_ROOT}/Meshes",
        "Assets/_Project/City/Data/vegas",
        "Assets/_Project/City/Data/vegas/centerstrip",
    ):
        ensure_folder(folder)

    log(f"Emitting {len(buildings)} buildings")
    prefabs = {}
    tri_lod0 = tri_lod1 = tri_lod2 = 0
    for i, b in enumerate(buildings):
        if b["archetype"] == "residential" and b["height"] <= 9.5 and b["width"] >= 8 and b["depth"] >= 8:
            home = HOME_PREFABS[b["seed"] % len(HOME_PREFABS)]
            b["homePrefab"] = home[0]
            prefabs[b["id"]] = (home[1], home[2], home[3])
            guid, go, tr, info = home[1], home[2], home[3], {0: {"tris": 258}, 1: {"tris": 138}, 2: {"tris": 24}}
        else:
            guid, go, tr, info = emit_building(b)
            prefabs[b["id"]] = (guid, go, tr)
        tri_lod0 += info[0]["tris"]
        tri_lod1 += info[1]["tris"]
        tri_lod2 += info[2]["tris"]
        if i % 50 == 0:
            log(f"  building {i}/{len(buildings)}")

    palms = palm_spots(roads, region, buildings)
    road_tris = 0
    cell_records = []
    for cx, cz in kept_cells:
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_CenterStrip_Cell_{cx}_{cz}", 0)
        roads_tr = scene.empty("Roads", root)
        buildings_tr = scene.empty("Buildings", root)
        dressing = scene.empty("Dressing", root)
        road_mesh = emit_road_mesh(roads, cx, cz)
        if road_mesh:
            guid, tris = road_mesh
            road_tris += tris
            scene.mesh_node(
                f"RoadMesh_{cx}_{cz}",
                roads_tr,
                (0, 0, 0),
                guid,
                [PBR["asphalt"], PBR["sidewalk"]],
                WALKABLE,
                collider=False,
            )
        bcount = 0
        for b in buildings:
            if b["cellX"] != cx or b["cellZ"] != cz:
                continue
            guid, go, tr = prefabs[b["id"]]
            scene.add_prefab(buildings_tr, guid, go, tr, b["name"][:60], (b["centerX"], 0.0, b["centerZ"]), b["yawDeg"])
            bcount += 1
        pcount = 0
        for x, z, yaw in palms:
            if int(math.floor(x / CELL)) == cx and int(math.floor(z / CELL)) == cz:
                scene.add_prefab(dressing, PALM_GUID, PALM_GO, PALM_TR, "Palm", (x, 0.0, z), yaw)
                pcount += 1
        # One reflection probe per occupied cell so glass can pick up the street.
        scene.empty("ReflectionProbe", root, (cx * CELL + 64.0, 6.0, cz * CELL + 64.0))
        rel = f"{SCENE_ROOT}/Cells/Vegas_CenterStrip_Cell_{cx}_{cz}.unity"
        write_scene(rel, scene.dump())
        cell_records.append({"x": cx, "z": cz, "scene": rel, "buildings": bcount, "palms": pcount})

    report = validate(buildings, roads, region)
    road_km = sum(r["length"] for r in roads) / 1000.0
    junctions = 0
    # Junction estimate: endpoints closer than 2 m.
    ends = []
    for road in roads:
        ends.append(road["coords"][0])
        ends.append(road["coords"][-1])
    for i, a in enumerate(ends):
        for b in ends[i + 1 :]:
            if math.hypot(a[0] - b[0], a[1] - b[1]) < 2.0:
                junctions += 1
                break

    layout = {
        "regionId": "center_strip",
        "displayName": "Center Strip",
        "originLat": ORIGIN[0],
        "originLon": ORIGIN[1],
        "cellSizeMeters": CELL,
        "doorWidth": DOOR_W,
        "doorHeight": DOOR_H,
        "load": {"upFront": True, "runtimeCellStreaming": False},
        "region": region_report,
        "buildings": buildings,
        "roads": [{"id": r["id"], "name": r["name"], "highway": r["highway"], "width": r["width"], "length": r["length"]} for r in roads],
        "cells": cell_records,
        "businesses": businesses,
        "counts": {
            "cells": len(cell_records),
            "buildings": len(buildings),
            "businesses": len(businesses),
            "homes": len(homes),
            "nightlife": sum(1 for b in buildings if b["mapKey"] == "N"),
            "banks": sum(1 for b in buildings if b["mapKey"] == "$"),
            "warehouses": sum(1 for b in buildings if b["mapKey"] == "W"),
            "parks": sum(1 for b in buildings if b["mapKey"] == "P"),
            "roadKm": round(road_km, 3),
            "junctionEstimate": junctions,
            "palms": len(palms),
            "heroes": sum(1 for b in buildings if b["heroStyle"]),
        },
        "performance": {
            "lod0Triangles": tri_lod0,
            "lod1Triangles": tri_lod1,
            "lod2Triangles": tri_lod2,
            "roadTriangles": road_tris,
            "estimatedDrawCallsLod0": len(buildings) * 3 + len(cell_records) + len(palms),
            "estimatedMemoryMB": round((tri_lod0 + tri_lod1 + tri_lod2 + road_tris) * 32 / (1024 * 1024) + len(buildings) * 0.02, 1),
        },
        "validation": report,
        "ring2Note": "Ring 2 cell scenes are unchanged. Load Center Strip cells and skip Ring 2 cells whose centers fall inside this polygon.",
    }
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "center_strip_layout.json").write_text(json.dumps(layout) + "\n")
    geo = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "id": "center_strip",
                    "owner": "Ricky-bot-5",
                    "displayName": "Center Strip",
                    "borders": ["Tropicana Avenue", "Spring Mountain Road", "Sands Avenue", "I-15", "Koval Lane", "Paradise Road"],
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[list(plane.to_wgs84(x, z))[::-1] for x, z in region.exterior.coords]],
                },
            }
        ],
    }
    # GeoJSON wants lon, lat. to_wgs84 returns lat, lon, so reverse.
    (DATA / "center_strip_region.geojson").write_text(json.dumps(geo) + "\n")
    (DATA / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    log(json.dumps({"counts": layout["counts"], "validation": report, "performance": layout["performance"]}, indent=2))
    if not report["pass"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
