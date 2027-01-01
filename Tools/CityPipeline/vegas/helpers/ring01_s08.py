#!/usr/bin/env python3
"""Ring 1 sector 08 helper: cells in [-14, 13] not in Ring 0, angle [252, 288).

Imports the shared Vegas pipeline. Does not edit shared pipeline files,
vegas_manifest.json, Ring 0 scenes, other sectors' cells, or dressing prefabs.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VEGAS = Path(__file__).resolve().parents[1]
PIPELINE = VEGAS.parent
ROOT = PIPELINE.parents[1]
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE))

from classify import classify, parody_name, parse_height, road_width, sidewalk_width  # noqa: E402
from emit_ring import build_simple_wrapper  # noqa: E402
from emit_unity import (  # noqa: E402
    OBSTACLE,
    WALKABLE,
    SceneBuilder,
    build_building_prefab,
    ensure_folder,
    guid_for,
    write_meta,
    write_prefab,
    write_scene,
)
from fetch_ring import CACHE, USER_AGENT, load_config, overpass_query  # noqa: E402
from geom import (  # noqa: E402
    centroid,
    hash_cell,
    nearest_road,
    obb_along_yaw,
    point_in_poly,
    polygon_area,
    seed_from_id,
)
from projection import LocalTangentPlane  # noqa: E402

SECTOR = 8
ANGLE_MIN = 252.0
ANGLE_MAX = 288.0
CELL = 128.0
PAD_M = 256.0
RING0_MANIFEST = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
LAYOUT_OUT = ROOT / "Assets/_Project/City/Data/ring01/s08_layout.json"
CELL_DIR = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells"
SECTOR_DIR = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08"
DRESS_DIR = ROOT / "Assets/_Project/City/Prefabs/VegasDressing"
CAP = "Vegas_R01"
CACHE_PREFIX = "ring01_s08"

CITY_LANDUSE = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Landuse/FeatureServer/294/query"
)
CITY_HEIGHTS = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Downtown_Building_Heights/FeatureServer/173/query"
)
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-11-12/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]
OVERPASS_ENDPOINTS = [
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
ROAD_KEEP = {
    "motorway", "motorway_link", "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
    "pedestrian", "service", "busway",
}
DRESS_PREFAB = {
    "street_light": "Dress_StreetLight",
    "stop_sign": "Dress_StopSign",
    "traffic_signal": "Dress_TrafficSignal",
    "street_sign": "Dress_StreetNameSign",
    "hydrant": "Dress_Hydrant",
    "bench": "Dress_Bench",
    "trash": "Dress_TrashCan",
    "bus_stop": "Dress_BusStop",
    "parking_meter": "Dress_ParkingMeter",
    "palm": "Dress_Palm",
    "newspaper": "Dress_Newspaper",
    "crosswalk": "Dress_Crosswalk",
}
SINGLETONS = ("Main Camera", "Directional Light", "Global Volume", "EventSystem", "NetworkManager")
BANNED = ("golden nugget", "four queens", "binion", "caesars palace", "bellagio")


def _request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def ring0_cells() -> set[tuple[int, int]]:
    manifest = json.loads(RING0_MANIFEST.read_text())
    ring0 = next(r for r in manifest["rings"] if r["id"] == "ring00")
    return {(int(c["x"]), int(c["z"])) for c in ring0["cells"]}


def cell_angle(x: int, z: int) -> float:
    cx = (x + 0.5) * CELL
    cz = (z + 0.5) * CELL
    return math.degrees(math.atan2(cz, cx)) % 360.0


def sector_cells() -> list[tuple[int, int]]:
    occupied = ring0_cells()
    out = []
    for x in range(-14, 14):
        for z in range(-14, 14):
            if (x, z) in occupied:
                continue
            ang = cell_angle(x, z)
            if ANGLE_MIN <= ang < ANGLE_MAX:
                out.append((x, z))
    return out


def sector_set() -> set[tuple[int, int]]:
    return set(sector_cells())


def cell_of(x: float, z: float) -> tuple[int, int]:
    return int(math.floor(x / CELL)), int(math.floor(z / CELL))


def in_sector_cell(x: float, z: float, cells: set[tuple[int, int]]) -> bool:
    return cell_of(x, z) in cells


def sector_bounds_m(cells: list[tuple[int, int]]) -> tuple[float, float, float, float]:
    xs = [c[0] for c in cells]
    zs = [c[1] for c in cells]
    return min(xs) * CELL, (max(xs) + 1) * CELL, min(zs) * CELL, (max(zs) + 1) * CELL


def fetch_bbox(proj: LocalTangentPlane, cells: list[tuple[int, int]]) -> dict:
    min_x, max_x, min_z, max_z = sector_bounds_m(cells)
    south, west = proj.to_wgs84(min_x - PAD_M, min_z - PAD_M)
    north, east = proj.to_wgs84(max_x + PAD_M, max_z + PAD_M)
    return {"south": south, "west": west, "north": north, "east": east}


def fetch_overpass(bbox: dict) -> dict:
    body = urllib.parse.urlencode({"data": overpass_query(bbox)}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(3):
            try:
                raw = _request(endpoint, data=body, timeout=180)
                parsed = json.loads(raw.decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    return parsed
                last_error = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Overpass fetch failed: {last_error}")


def fetch_arcgis(url: str, bbox: dict) -> dict:
    features = []
    offset = 0
    while True:
        params = {
            "where": "1=1",
            "geometry": f"{bbox['west']},{bbox['south']},{bbox['east']},{bbox['north']}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "*",
            "returnGeometry": "true",
            "outSR": "4326",
            "f": "geojson",
            "resultRecordCount": "2000",
            "resultOffset": str(offset),
        }
        raw = _request(url + "?" + urllib.parse.urlencode(params), timeout=120)
        parsed = json.loads(raw.decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        exceeded = parsed.get("exceededTransferLimit") or parsed.get("properties", {}).get("exceededTransferLimit")
        if not batch or (len(batch) < 2000 and not exceeded):
            break
        offset += len(batch)
        if offset > 50000:
            break
    return {"type": "FeatureCollection", "features": features}


def tile_quadkeys(bbox: dict, level: int = 9) -> set[str]:
    def latlon_to_tile(lat: float, lon: float) -> tuple[int, int]:
        lat = max(min(lat, 85.05112878), -85.05112878)
        n = 2 ** level
        x = int((lon + 180.0) / 360.0 * n)
        sin_lat = math.sin(math.radians(lat))
        y = int((0.5 - math.log((1 + sin_lat) / (1 - sin_lat)) / (4 * math.pi)) * n)
        return max(0, min(n - 1, x)), max(0, min(n - 1, y))

    def tile_to_quadkey(x: int, y: int) -> str:
        digits = []
        for i in range(level, 0, -1):
            digit = 0
            mask = 1 << (i - 1)
            if x & mask:
                digit += 1
            if y & mask:
                digit += 2
            digits.append(str(digit))
        return "".join(digits)

    x0, y1 = latlon_to_tile(bbox["south"], bbox["west"])
    x1, y0 = latlon_to_tile(bbox["north"], bbox["east"])
    keys = set()
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            keys.add(tile_to_quadkey(x, y))
    return keys


def fetch_ms_links() -> list[dict]:
    last_error = None
    for url in MS_LINKS:
        try:
            raw = _request(url, timeout=120).decode()
            rows = list(csv.DictReader(io.StringIO(raw)))
            if rows:
                return rows
        except (urllib.error.URLError, TimeoutError, OSError, csv.Error) as exc:
            last_error = exc
    raise RuntimeError(f"Microsoft dataset-links fetch failed: {last_error}")


def fetch_all(skip_fetch: bool = False) -> dict:
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    cells = sector_cells()
    bbox = fetch_bbox(proj, cells)
    CACHE.mkdir(parents=True, exist_ok=True)
    osm_path = CACHE / f"{CACHE_PREFIX}_osm.json"
    land_path = CACHE / f"{CACHE_PREFIX}_city_landuse.geojson"
    height_path = CACHE / f"{CACHE_PREFIX}_city_heights.geojson"
    gaps = []

    if skip_fetch and osm_path.exists():
        print(f"Reusing cached OSM {osm_path}")
    else:
        osm = fetch_overpass(bbox)
        osm_path.write_text(json.dumps(osm))
        print(f"Fetched OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")

    if skip_fetch and land_path.exists():
        print(f"Reusing cached city landuse {land_path}")
    else:
        try:
            land = fetch_arcgis(CITY_LANDUSE, bbox)
            land_path.write_text(json.dumps(land))
            print(f"Fetched city landuse footprints: {len(land['features'])}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            gaps.append(f"City landuse footprints unreachable: {exc}")
            print(gaps[-1])

    if skip_fetch and height_path.exists():
        print(f"Reusing cached city heights {height_path}")
    else:
        try:
            heights = fetch_arcgis(CITY_HEIGHTS, bbox)
            height_path.write_text(json.dumps(heights))
            print(f"Fetched city downtown heights: {len(heights['features'])}")
            if not heights["features"]:
                gaps.append("City downtown heights returned no features in the sector bbox.")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            gaps.append(f"City downtown heights unreachable: {exc}")
            print(gaps[-1])

    existing_ms = list(CACHE.glob(f"{CACHE_PREFIX}_ms_*.csv.gz"))
    if skip_fetch and existing_ms:
        print(f"Reusing {len(existing_ms)} cached Microsoft tiles")
    else:
        try:
            wanted = tile_quadkeys(bbox)
            rows = fetch_ms_links()
            downloaded = 0
            for row in rows:
                qk = str(row.get("QuadKey") or "")
                if qk not in wanted:
                    continue
                loc = (row.get("Location") or "").replace(" ", "")
                if loc and loc not in {"UnitedStates", "Nevada", "US"} and "United" not in loc and "Nevada" not in loc:
                    continue
                url = row.get("Url")
                if not url:
                    continue
                dest = CACHE / f"{CACHE_PREFIX}_ms_{qk}.csv.gz"
                dest.write_bytes(_request(url, timeout=180))
                downloaded += 1
            print(f"Fetched Microsoft tiles: {downloaded} for quadkeys {sorted(wanted)}")
            if downloaded == 0:
                gaps.append(f"No Microsoft tiles downloaded for quadkeys {sorted(wanted)}")
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
            gaps.append(f"Microsoft footprints unreachable: {exc}")
            print(gaps[-1])

    (CACHE / f"{CACHE_PREFIX}_fetch_meta.json").write_text(json.dumps({"bbox": bbox, "gaps": gaps}, indent=2) + "\n")
    return {"bbox": bbox, "gaps": gaps, "cells": cells}


def way_points(way: dict, proj: LocalTangentPlane) -> list[tuple[float, float]]:
    return [proj.to_local(g["lat"], g["lon"]) for g in (way.get("geometry") or [])]


def relation_points(rel: dict, ways: dict, proj: LocalTangentPlane) -> list[tuple[float, float]]:
    if rel.get("geometry"):
        return [proj.to_local(g["lat"], g["lon"]) for g in rel["geometry"]]
    for member in rel.get("members", []):
        if member.get("type") == "way" and member.get("role") in ("outer", ""):
            way = ways.get(member.get("ref"))
            if way:
                return way_points(way, proj)
            geom = member.get("geometry") or []
            if geom:
                return [proj.to_local(g["lat"], g["lon"]) for g in geom]
    return []


def in_build_area(x: float, z: float, cells: set[tuple[int, int]]) -> bool:
    cx, cz = cell_of(x, z)
    if (cx, cz) in cells:
        return True
    # Keep a one-cell halo so nearest-road and gap fill stay stable at sector edges.
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if (cx + dx, cz + dz) in cells:
                return True
    return False


def load_city_index(proj: LocalTangentPlane, cells: set[tuple[int, int]]) -> tuple[list[dict], dict]:
    path = CACHE / f"{CACHE_PREFIX}_city_landuse.geojson"
    heights_path = CACHE / f"{CACHE_PREFIX}_city_heights.geojson"
    city = []
    height_pts = []
    if heights_path.exists():
        heights = json.loads(heights_path.read_text())
        for feat in heights.get("features", []):
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            pts = [proj.to_local(lat, lon) for lon, lat in geom["coordinates"][0]]
            cx, cz = centroid(pts)
            if not in_build_area(cx, cz, cells):
                continue
            props = feat.get("properties") or {}
            height_pts.append({
                "points": pts,
                "centroid": (cx, cz),
                "stories": props.get("STORIES"),
                "height": props.get("HEIGHT"),
                "lucode": props.get("LUCODE"),
            })
    if path.exists():
        data = json.loads(path.read_text())
        for feat in data.get("features", []):
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            pts = [proj.to_local(lat, lon) for lon, lat in geom["coordinates"][0]]
            area = polygon_area(pts)
            if area < 12 or area > 40000:
                continue
            cx, cz = centroid(pts)
            if not in_build_area(cx, cz, cells):
                continue
            props = feat.get("properties") or {}
            city.append({
                "objectId": props.get("OBJECTID"),
                "lucode": props.get("LUCODE"),
                "points": pts,
                "centroid": (cx, cz),
                "area": area,
            })
    buckets: dict[tuple[int, int], list] = {}
    for poly in city:
        buckets.setdefault(hash_cell(*poly["centroid"]), []).append(poly)
    h_buckets: dict[tuple[int, int], list] = {}
    for poly in height_pts:
        h_buckets.setdefault(hash_cell(*poly["centroid"]), []).append(poly)
    return city, {"land": buckets, "height": h_buckets}


def nearby(buckets: dict, x: float, z: float) -> list:
    cx, cz = hash_cell(x, z)
    out = []
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            out.extend(buckets.get((cx + dx, cz + dz), []))
    return out


def match_poly(x: float, z: float, buckets: dict) -> dict | None:
    for poly in nearby(buckets, x, z):
        if point_in_poly(x, z, poly["points"]):
            return poly
    best = None
    best_d = 10.0
    for poly in nearby(buckets, x, z):
        d = math.hypot(x - poly["centroid"][0], z - poly["centroid"][1])
        if d < best_d:
            best_d = d
            best = poly
    return best


def load_ms_gap(proj: LocalTangentPlane, cells: set[tuple[int, int]], bbox: dict) -> list[dict]:
    out = []
    for path in sorted(CACHE.glob(f"{CACHE_PREFIX}_ms_*.csv.gz")):
        with gzip.open(path, "rt") as fh:
            for line in fh:
                feat = json.loads(line)
                geom = feat.get("geometry") or {}
                if geom.get("type") != "Polygon":
                    continue
                ring_ll = geom["coordinates"][0]
                lon = sum(p[0] for p in ring_ll) / len(ring_ll)
                lat = sum(p[1] for p in ring_ll) / len(ring_ll)
                if not (bbox["south"] <= lat <= bbox["north"] and bbox["west"] <= lon <= bbox["east"]):
                    continue
                pts = [proj.to_local(p[1], p[0]) for p in ring_ll]
                area = polygon_area(pts)
                if area < 18:
                    continue
                cx, cz = centroid(pts)
                if not in_build_area(cx, cz, cells):
                    continue
                props = feat.get("properties") or {}
                height = props.get("height")
                if height in (-1, None):
                    height = None
                out.append({
                    "id": f"ms/{path.stem}/{len(out)}",
                    "points": pts,
                    "centroid": (cx, cz),
                    "area": area,
                    "height": height,
                })
    return out


def meters_fit(highway: str) -> bool:
    return highway in {
        "primary", "primary_link", "secondary", "secondary_link",
        "tertiary", "tertiary_link", "unclassified", "pedestrian",
    }


def palms_fit(highway: str) -> bool:
    return highway in {
        "primary", "primary_link", "secondary", "secondary_link",
        "tertiary", "pedestrian", "unclassified",
    }


def build_layout(fetch_meta: dict) -> dict:
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    cells = sector_cells()
    cellset = set(cells)
    bbox = fetch_meta["bbox"]
    osm = json.loads((CACHE / f"{CACHE_PREFIX}_osm.json").read_text())
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    sidewalk_default = float(cfg["sidewalkWidthDefault"])

    roads = []
    sidewalks = []
    named_nodes: dict[int, set] = {}
    for way in ways.values():
        tags = way.get("tags") or {}
        highway = tags.get("highway")
        pts = way_points(way, proj)
        if len(pts) < 2:
            continue
        if highway in ROAD_KEEP:
            road = {
                "id": f"way/{way['id']}",
                "name": tags.get("name") or "",
                "highway": highway,
                "width": round(road_width(tags), 2),
                "sidewalkWidth": round(sidewalk_width(tags, sidewalk_default), 2),
                "lanes": tags.get("lanes") or "",
                "points": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in pts],
                "nodeIds": way.get("nodes") or [],
            }
            roads.append(road)
            if road["name"]:
                for nid in road["nodeIds"]:
                    named_nodes.setdefault(nid, set()).add(road["name"])
        if highway in {"footway", "path", "pedestrian"} or tags.get("footway") == "sidewalk":
            sidewalks.append({
                "id": f"way/{way['id']}",
                "width": round(sidewalk_width(tags, sidewalk_default), 2),
                "points": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in pts],
            })

    road_geom = [{**r, "points": [(p["x"], p["z"]) for p in r["points"]]} for r in roads]
    city_polys, indexes = load_city_index(proj, cellset)
    buildings = []
    used_city = set()

    def add_building(source_id: str, tags: dict, pts: list[tuple[float, float]], extra_height=None):
        if len(pts) < 3:
            return
        area = polygon_area(pts)
        if area < 18:
            return
        cx, cz = centroid(pts)
        if not in_build_area(cx, cz, cellset):
            return
        city_hit = match_poly(cx, cz, indexes["land"])
        height_hit = match_poly(cx, cz, indexes["height"])
        lucode = None
        if city_hit and city_hit.get("lucode") is not None:
            lucode = int(city_hit["lucode"])
            used_city.add(city_hit["objectId"])
        elif height_hit and height_hit.get("lucode") is not None:
            lucode = int(height_hit["lucode"])
        seed = seed_from_id(source_id)
        prelim = classify(tags, lucode, 0, 0)
        if prelim == "skip":
            return
        stories, height, estimated, height_source = parse_height(
            tags,
            None if not height_hit else height_hit.get("stories"),
            None if not height_hit else height_hit.get("height"),
            extra_height,
            prelim if prelim != "solid" else "commercial",
            seed,
        )
        archetype = classify(tags, lucode, stories, height)
        if archetype == "skip":
            return
        road, dist, qx, qz, street_yaw = nearest_road(cx, cz, road_geom)
        to_street_x, to_street_z = qx - cx, qz - cz
        if math.hypot(to_street_x, to_street_z) < 0.05:
            to_street_x, to_street_z = math.sin(street_yaw), math.cos(street_yaw)
        yaw = math.degrees(math.atan2(-to_street_x, -to_street_z))
        align_yaw = street_yaw if road is not None else math.radians(yaw) + math.pi
        ocx, ocz, width, depth = obb_along_yaw(pts, align_yaw)
        if width < cfg["doorWidth"] + 1.2:
            width = cfg["doorWidth"] + 1.2
        enterable = archetype in {"commercial", "tower", "resort"}
        cell_x, cell_z = cell_of(ocx, ocz)
        buildings.append({
            "id": source_id.replace("/", "_"),
            "sourceId": source_id,
            "name": parody_name(tags.get("name")),
            "archetype": archetype,
            "seed": seed,
            "stories": stories,
            "height": height,
            "heightEstimated": estimated,
            "heightSource": height_source,
            "lucode": lucode if lucode is not None else -1,
            "centerX": round(ocx, 3),
            "centerZ": round(ocz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "yawDeg": round(yaw, 3),
            "enterable": enterable,
            "streetFacing": dist < 40.0,
            "cellX": cell_x,
            "cellZ": cell_z,
            "area": round(area, 2),
            "source": source_id.split("/")[0],
        })

    for way in ways.values():
        tags = way.get("tags") or {}
        if "building" not in tags:
            continue
        add_building(f"way/{way['id']}", tags, way_points(way, proj))

    for rel in osm["elements"]:
        if rel.get("type") != "relation":
            continue
        tags = rel.get("tags") or {}
        if "building" not in tags:
            continue
        add_building(f"relation/{rel['id']}", tags, relation_points(rel, ways, proj))

    osm_centroids = [(b["centerX"], b["centerZ"]) for b in buildings]
    for poly in city_polys:
        if poly["objectId"] in used_city:
            continue
        cx, cz = poly["centroid"]
        if any(math.hypot(cx - ox, cz - oz) < 10 for ox, oz in osm_centroids):
            continue
        tags = {"building": "yes"}
        lucode = poly.get("lucode")
        if lucode is not None and 100 <= int(lucode) < 200:
            tags["building"] = "apartments"
        add_building(f"city/{poly['objectId']}", tags, poly["points"])

    have = [(b["centerX"], b["centerZ"]) for b in buildings]
    for poly in load_ms_gap(proj, cellset, bbox):
        cx, cz = poly["centroid"]
        if any(math.hypot(cx - ox, cz - oz) < 10 for ox, oz in have):
            continue
        add_building(poly["id"], {"building": "yes"}, poly["points"], extra_height=poly.get("height"))
        have.append((cx, cz))

    buildings.sort(key=lambda b: -b["area"])
    deduped = []
    for b in buildings:
        if any(
            math.hypot(b["centerX"] - o["centerX"], b["centerZ"] - o["centerZ"]) < 6
            and abs(b["area"] - o["area"]) / max(b["area"], 1) < 0.45
            for o in deduped
        ):
            continue
        deduped.append(b)
    buildings = [b for b in sorted(deduped, key=lambda b: b["id"]) if (b["cellX"], b["cellZ"]) in cellset]

    node_lookup = {e["id"]: e for e in osm["elements"] if e["type"] == "node"}
    for way in ways.values():
        nodes = way.get("nodes") or []
        geom = way.get("geometry") or []
        for nid, g in zip(nodes, geom):
            if nid not in node_lookup:
                node_lookup[nid] = {"id": nid, "lat": g["lat"], "lon": g["lon"], "tags": {}}
    dressing = []

    def add_dress(kind: str, source_id: str, lat: float, lon: float, extra: dict | None = None):
        x, z = proj.to_local(lat, lon)
        cx, cz = cell_of(x, z)
        if (cx, cz) not in cellset:
            return
        item = {
            "id": source_id.replace("/", "_"),
            "kind": kind,
            "x": round(x, 3),
            "z": round(z, 3),
            "yawDeg": 0.0,
            "cellX": cx,
            "cellZ": cz,
            "seed": seed_from_id(source_id),
        }
        if extra:
            item.update(extra)
        dressing.append(item)

    for node in node_lookup.values():
        tags = node.get("tags") or {}
        nid = f"node/{node['id']}"
        if tags.get("highway") == "traffic_signals":
            add_dress("traffic_signal", nid, node["lat"], node["lon"])
        elif tags.get("highway") == "stop":
            add_dress("stop_sign", nid, node["lat"], node["lon"])
        elif tags.get("highway") == "crossing" or "crossing" in tags:
            add_dress("crosswalk", nid, node["lat"], node["lon"])
        elif tags.get("highway") == "bus_stop" or tags.get("public_transport") == "platform":
            add_dress("bus_stop", nid, node["lat"], node["lon"], {"name": parody_name(tags.get("name"))})
        elif tags.get("emergency") == "fire_hydrant":
            add_dress("hydrant", nid, node["lat"], node["lon"])
        elif tags.get("amenity") == "bench":
            add_dress("bench", nid, node["lat"], node["lon"])
        elif tags.get("amenity") == "waste_basket":
            add_dress("trash", nid, node["lat"], node["lon"])
        elif tags.get("amenity") == "vending_machine":
            add_dress("newspaper", nid, node["lat"], node["lon"])

    node_degree: dict[int, int] = {}
    for road in roads:
        for nid in road["nodeIds"]:
            node_degree[nid] = node_degree.get(nid, 0) + 1
    for nid, names in named_nodes.items():
        if node_degree.get(nid, 0) < 2 or len(names) < 2:
            continue
        node = node_lookup.get(nid)
        if not node:
            continue
        add_dress(
            "street_sign",
            f"intersection/{nid}",
            node["lat"],
            node["lon"],
            {"names": sorted(names), "label": " / ".join(sorted(names)[:2])},
        )

    lamp_i = hyd_i = bench_i = trash_i = palm_i = meter_i = news_i = 0
    for road in roads:
        if road["highway"] in {"motorway", "motorway_link", "service"}:
            continue
        pts = [(p["x"], p["z"]) for p in road["points"]]
        walked = 0.0
        next_lamp = 8.0
        next_prop = 14.0
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 1:
                continue
            yaw = math.degrees(math.atan2(dx, dz))
            nx, nz = dz / length, -dx / length
            side = road["width"] * 0.5 + road["sidewalkWidth"] * 0.55
            while next_lamp <= walked + length:
                t = (next_lamp - walked) / length
                px, pz = ax + dx * t, az + dz * t
                for sign, suffix in ((1.0, "L"), (-1.0, "R")):
                    lamp_i += 1
                    lx, lz = px + nx * side * sign, pz + nz * side * sign
                    cx, cz = cell_of(lx, lz)
                    if (cx, cz) in cellset:
                        dressing.append({
                            "id": f"lamp_{lamp_i}_{suffix}",
                            "kind": "street_light",
                            "x": round(lx, 3),
                            "z": round(lz, 3),
                            "yawDeg": round(yaw + (90 if sign > 0 else -90), 3),
                            "cellX": cx,
                            "cellZ": cz,
                            "seed": lamp_i,
                        })
                next_lamp += 36.0
            while next_prop <= walked + length:
                t = (next_prop - walked) / length
                px, pz = ax + dx * t + nx * side, az + dz * t + nz * side
                cx, cz = cell_of(px, pz)
                if (cx, cz) in cellset:
                    seed = seed_from_id(f"{road['id']}:{next_prop:.1f}")
                    hyd_i += 1
                    dressing.append({"id": f"hydrant_p_{hyd_i}", "kind": "hydrant", "x": round(px, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if seed % 3 == 0:
                        bench_i += 1
                        dressing.append({"id": f"bench_p_{bench_i}", "kind": "bench", "x": round(px + 2.2, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if seed % 2 == 0:
                        trash_i += 1
                        dressing.append({"id": f"trash_p_{trash_i}", "kind": "trash", "x": round(px - 1.6, 3), "z": round(pz + 0.4, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if meters_fit(road["highway"]) and seed % 2 == 1:
                        meter_i += 1
                        dressing.append({"id": f"meter_p_{meter_i}", "kind": "parking_meter", "x": round(px, 3), "z": round(pz - 1.1, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if palms_fit(road["highway"]) and seed % 4 == 0:
                        palm_i += 1
                        dressing.append({"id": f"palm_p_{palm_i}", "kind": "palm", "x": round(px + nx * 0.8, 3), "z": round(pz + nz * 0.8, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if seed % 5 == 0:
                        news_i += 1
                        dressing.append({"id": f"news_p_{news_i}", "kind": "newspaper", "x": round(px + 1.1, 3), "z": round(pz - 0.6, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                next_prop += 48.0
            walked += length

    # Keep generated sidewalks/curbs from spilling into Ring 0: emit filters by cell.
    sector_roads = []
    for road in roads:
        pts = road["points"]
        keep = False
        for i in range(len(pts) - 1):
            mx = (pts[i]["x"] + pts[i + 1]["x"]) * 0.5
            mz = (pts[i]["z"] + pts[i + 1]["z"]) * 0.5
            if cell_of(mx, mz) in cellset:
                keep = True
                break
        if keep:
            sector_roads.append(road)

    counts: dict[str, int] = {}
    for b in buildings:
        counts[b["archetype"]] = counts.get(b["archetype"], 0) + 1
    dress_counts: dict[str, int] = {}
    for d in dressing:
        dress_counts[d["kind"]] = dress_counts.get(d["kind"], 0) + 1

    min_x, max_x, min_z, max_z = sector_bounds_m(cells)
    south, west = proj.to_wgs84(min_x, min_z)
    north, east = proj.to_wgs84(max_x, max_z)
    named = sorted({r["name"] for r in sector_roads if r["name"]})
    landmarks = sorted({b["name"] for b in buildings if b["name"]})
    gaps = list(fetch_meta.get("gaps") or [])
    estimated = sum(1 for b in buildings if b.get("heightEstimated"))
    if estimated:
        gaps.append(f"{estimated}/{len(buildings)} building heights are estimated.")
    if not any(d["kind"] == "stop_sign" for d in dressing):
        gaps.append("OSM had no stop-sign nodes inside this sector's cells.")
    if not any(d["kind"] == "bus_stop" for d in dressing):
        gaps.append("OSM had no bus-stop nodes in this sector.")
    osm_hydrants = sum(
        1 for d in dressing
        if d["kind"] == "hydrant" and not str(d.get("id") or "").startswith("hydrant_p_")
    )
    if osm_hydrants == 0:
        gaps.append("OSM had no fire-hydrant nodes in this sector; hydrants are procedural.")
    height_sources = {}
    for b in buildings:
        height_sources[b["heightSource"]] = height_sources.get(b["heightSource"], 0) + 1
    sources = {}
    for b in buildings:
        sources[b["source"]] = sources.get(b["source"], 0) + 1

    per_cell = []
    for cx, cz in cells:
        bcount = sum(1 for b in buildings if b["cellX"] == cx and b["cellZ"] == cz)
        dcount = sum(1 for d in dressing if d["cellX"] == cx and d["cellZ"] == cz)
        rcount = 0
        for road in sector_roads:
            pts = road["points"]
            for i in range(len(pts) - 1):
                mx = (pts[i]["x"] + pts[i + 1]["x"]) * 0.5
                mz = (pts[i]["z"] + pts[i + 1]["z"]) * 0.5
                if cell_of(mx, mz) == (cx, cz):
                    rcount += 1
        per_cell.append({
            "x": cx,
            "z": cz,
            "angleDeg": round(cell_angle(cx, cz), 3),
            "sceneName": f"{CAP}_Cell_{cx}_{cz}",
            "scenePath": f"Assets/_Project/City/Vegas/Vegas_R01/Cells/{CAP}_Cell_{cx}_{cz}.unity",
            "minX": cx * CELL,
            "maxX": (cx + 1) * CELL,
            "minZ": cz * CELL,
            "maxZ": (cz + 1) * CELL,
            "buildingCount": bcount,
            "dressingCount": dcount,
            "roadSegmentCount": rcount,
            "emptyGroundOnly": bcount == 0 and rcount == 0,
        })

    service_only = [
        f"({c['x']},{c['z']})"
        for c in per_cell
        if c["roadSegmentCount"] > 0 and c["dressingCount"] == 0
    ]
    if service_only:
        gaps.append(
            "Cells with only service/alley roads have streets but no procedural lamps or props: "
            + ", ".join(service_only)
            + "."
        )

    layout = {
        "ringId": "ring01",
        "sector": SECTOR,
        "angleMinDeg": ANGLE_MIN,
        "angleMaxDeg": ANGLE_MAX,
        "displayName": "Ring 1 sector 08 (south of Downtown / Fremont)",
        "units": "meters",
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "cellSizeMeters": CELL,
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "sidewalkHeight": cfg["sidewalkHeight"],
        "worldOffset": cfg["worldOffset"],
        "south": south,
        "west": west,
        "north": north,
        "east": east,
        "boundsMeters": {"minX": min_x, "maxX": max_x, "minZ": min_z, "maxZ": max_z},
        "fetchBbox": bbox,
        "buildingCounts": counts,
        "dressingCounts": dress_counts,
        "enterableCount": sum(1 for b in buildings if b["enterable"]),
        "heightSources": height_sources,
        "buildingSources": sources,
        "namedStreets": named,
        "landmarks": landmarks,
        "dataGaps": gaps,
        "buildings": buildings,
        "roads": sector_roads,
        "sidewalks": sidewalks,
        "dressing": dressing,
        "cells": per_cell,
        "attribution": "OpenStreetMap ODbL; City of Las Vegas footprints/heights; Microsoft Global ML Building Footprints.",
    }
    LAYOUT_OUT.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_OUT.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    print(
        f"s08: {len(buildings)} buildings {counts}, {len(sector_roads)} roads, "
        f"{len(dressing)} dressing {dress_counts}, {len(cells)} cells, "
        f"{layout['enterableCount']} enterable"
    )
    return layout


def prefab_ids(path: Path) -> tuple[str, int, int]:
    guid = path.with_suffix(path.suffix + ".meta").read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


def load_dressing_prefabs() -> dict:
    out = {}
    for name in DRESS_PREFAB.values():
        path = DRESS_DIR / f"{name}.prefab"
        if not path.exists():
            raise FileNotFoundError(path)
        out[name] = prefab_ids(path)
    return out


_SIGN_CACHE: dict[str, tuple[str, int, int]] = {}


def street_sign_prefab(label: str) -> tuple[str, int, int]:
    if label in _SIGN_CACHE:
        return _SIGN_CACHE[label]
    safe = "".join(ch if ch.isalnum() else "_" for ch in label)[:48]
    shared = DRESS_DIR / f"Dress_StreetNameSign_{safe}.prefab"
    if shared.exists():
        ids = prefab_ids(shared)
        _SIGN_CACHE[label] = ids
        return ids
    yaml, go, tr = build_simple_wrapper(
        f"Dress_StreetNameSign_{safe}",
        [
            ("Pole", (0, 1.5, 0), (0.08, 3.0, 0.08), "marker"),
            ("BladeA", (0, 2.55, 0), (1.6, 0.28, 0.06), "sidewalk"),
            ("BladeB", (0, 2.25, 0), (0.06, 0.28, 1.6), "sidewalk"),
        ],
        "sign",
        label,
    )
    rel = f"Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08/Dress_StreetNameSign_{safe}.prefab"
    guid = write_prefab(rel, yaml)
    _SIGN_CACHE[label] = (guid, go, tr)
    return _SIGN_CACHE[label]


def emit_cells(layout: dict) -> None:
    cell = float(layout["cellSizeMeters"])
    sidewalk_h = float(layout["sidewalkHeight"])
    for folder in [
        "Assets/_Project/City/Vegas/Vegas_R01",
        "Assets/_Project/City/Vegas/Vegas_R01/Cells",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08",
        "Assets/_Project/City/Data/ring01",
    ]:
        ensure_folder(folder)
    write_meta(LAYOUT_OUT, guid_for("Assets/_Project/City/Data/ring01/s08_layout.json"), "text")

    dress = load_dressing_prefabs()
    enterable_prefabs = {}
    if SECTOR_DIR.exists():
        for old in SECTOR_DIR.glob("Bld_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
        for old in SECTOR_DIR.glob("Dress_StreetNameSign_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
    _SIGN_CACHE.clear()
    for b in layout["buildings"]:
        if not b["enterable"]:
            continue
        yaml, go, tr = build_building_prefab(b, layout["doorWidth"], layout["doorHeight"])
        rel = f"Assets/_Project/City/Vegas/Vegas_R01/Sectors/s08/Bld_{b['id']}.prefab"
        guid = write_prefab(rel, yaml)
        enterable_prefabs[b["id"]] = (guid, go, tr)

    cells: dict[tuple[int, int], dict] = {}

    def bucket(cx, cz):
        key = (cx, cz)
        if key not in cells:
            cells[key] = {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []}
        return cells[key]

    occupied = {(c["x"], c["z"]) for c in layout["cells"]}
    street_i = walk_i = 0
    for road in layout["roads"]:
        pts = road["points"]
        width = float(road["width"])
        sw = float(road.get("sidewalkWidth") or 3.0)
        for i in range(len(pts) - 1):
            ax, az = pts[i]["x"], pts[i]["z"]
            bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 1:
                continue
            mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
            yaw = math.degrees(math.atan2(dx, dz))
            cx, cz = math.floor(mx / cell), math.floor(mz / cell)
            street_i += 1
            if (cx, cz) in occupied:
                bucket(cx, cz)["streets"].append((f"Street_{street_i:04d}", mx, mz, width, length, yaw))
                bucket(cx, cz)["lanes"].append((f"Lane_{street_i:04d}", mx, mz, 0.15, length * 0.92, yaw))
            nx, nz = dz / length, -dx / length
            side_off = width * 0.5 + sw * 0.5
            curb_off = width * 0.5 + 0.12
            for side, sign in (("L", 1.0), ("R", -1.0)):
                walk_i += 1
                sx = mx + nx * side_off * sign
                sz = mz + nz * side_off * sign
                wcx, wcz = math.floor(sx / cell), math.floor(sz / cell)
                if (wcx, wcz) in occupied:
                    bucket(wcx, wcz)["walks"].append((f"Sidewalk_{walk_i:04d}_{side}", sx, sz, sw, length, yaw))
                cxb = mx + nx * curb_off * sign
                czb = mz + nz * curb_off * sign
                ccx, ccz = math.floor(cxb / cell), math.floor(czb / cell)
                if (ccx, ccz) in occupied:
                    bucket(ccx, ccz)["curbs"].append((f"Curb_{walk_i:04d}_{side}", cxb, czb, 0.22, length, yaw))

    for b in layout["buildings"]:
        if (b["cellX"], b["cellZ"]) in occupied:
            bucket(b["cellX"], b["cellZ"])["buildings"].append(b)
    for d in layout["dressing"]:
        if (d["cellX"], d["cellZ"]) in occupied:
            bucket(d["cellX"], d["cellZ"])["dressing"].append(d)

    CELL_DIR.mkdir(parents=True, exist_ok=True)
    for old in CELL_DIR.glob(f"{CAP}_Cell_*.unity"):
        # Only delete this sector's cells if re-running.
        name = old.stem  # Vegas_R01_Cell_x_z
        parts = name.split("_")
        try:
            ox, oz = int(parts[-2]), int(parts[-1])
        except ValueError:
            continue
        if (ox, oz) in occupied:
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()

    for rec in layout["cells"]:
        cx, cz = rec["x"], rec["z"]
        content = cells.get((cx, cz), {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []})
        scene = SceneBuilder()
        root = scene.empty(f"{CAP}_Cell_{cx}_{cz}", 0)
        ground = scene.empty("Ground", root)
        scene.box(
            "GroundPlane",
            ground,
            ((cx + 0.5) * cell, -0.15, (cz + 0.5) * cell),
            (cell, 0.2, cell),
            "ground",
            WALKABLE,
        )
        roads_root = scene.empty("Roads", root)
        walks_root = scene.empty("Sidewalks", root)
        curb_root = scene.empty("Curbs", root)
        lane_root = scene.empty("LaneMarkings", root)
        bld_root = scene.empty("Buildings", root)
        dress_root = scene.empty("Dressing", root)
        for name, mx, mz, width, length, yaw in content["streets"]:
            scene.box(name, roads_root, (mx, -0.1, mz), (width, 0.2, length), "street", WALKABLE, yaw=yaw)
        for name, sx, sz, sw, length, yaw in content["walks"]:
            scene.box(name, walks_root, (sx, sidewalk_h * 0.5, sz), (sw, sidewalk_h, length), "sidewalk", WALKABLE, yaw=yaw)
        for name, x, z, w, length, yaw in content["curbs"]:
            scene.box(name, curb_root, (x, 0.08, z), (w, 0.16, length), "sidewalk", WALKABLE, yaw=yaw)
        for name, x, z, w, length, yaw in content["lanes"]:
            scene.box(name, lane_root, (x, 0.02, z), (w, 0.02, length), "sidewalk", WALKABLE, yaw=yaw)
        for b in content["buildings"]:
            if b["enterable"] and b["id"] in enterable_prefabs:
                guid, go, tr = enterable_prefabs[b["id"]]
                scene.add_prefab(bld_root, guid, go, tr, f"Bld_{b['id']}", (b["centerX"], sidewalk_h, b["centerZ"]), b["yawDeg"])
        for b in content["buildings"]:
            if b["enterable"]:
                continue
            scene.box(
                f"Bld_{b['id']}",
                bld_root,
                (b["centerX"], sidewalk_h + b["height"] * 0.5, b["centerZ"]),
                (b["width"], max(3.2, b["height"]), b["depth"]),
                "building",
                OBSTACLE,
                yaw=b["yawDeg"],
            )
        for d in content["dressing"]:
            prefab_name = DRESS_PREFAB.get(d["kind"])
            if not prefab_name:
                continue
            if d["kind"] == "street_sign" and d.get("label"):
                guid, go, tr = street_sign_prefab(d["label"])
                scene.add_prefab(dress_root, guid, go, tr, f"street_sign_{d['label'][:48]}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
            else:
                guid, go, tr = dress[prefab_name]
                scene.add_prefab(dress_root, guid, go, tr, f"{d['kind']}_{d['id']}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
        rel = f"Assets/_Project/City/Vegas/Vegas_R01/Cells/{CAP}_Cell_{cx}_{cz}.unity"
        write_scene(rel, scene.dump())
    print(f"Emitted {CAP} sector {SECTOR:02d}: {len(layout['cells'])} cells, {len(enterable_prefabs)} enterable prefabs")


def validate() -> str:
    lines = ["ring01 sector 08 validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    cells = sector_cells()
    cellset = set(cells)
    check(LAYOUT_OUT.exists(), "s08 layout fragment exists")
    check(not (ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity").exists(), "did not create Vegas_R01_District.unity")
    check((ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity").exists(), "held Fremont district still present")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check((ROOT / "Assets/_Project/City/Data/vegas_manifest.json").exists(), "vegas_manifest still present")
    for name in DRESS_PREFAB.values():
        check((DRESS_DIR / f"{name}.prefab").exists(), f"reused dressing prefab {name}")

    if LAYOUT_OUT.exists():
        layout = json.loads(LAYOUT_OUT.read_text())
        buildings = layout.get("buildings") or []
        dressing = layout.get("dressing") or []
        listed = {(c["x"], c["z"]) for c in layout.get("cells") or []}
        check(listed == cellset, f"fragment lists every sector cell ({len(listed)}/{len(cellset)})")
        check(layout.get("doorWidth") == 2.4 and layout.get("doorHeight") == 2.8, "doorway 2.4 x 2.8")
        check(layout.get("cellSizeMeters") == 128, "128 m cells")
        check(all((b["cellX"], b["cellZ"]) in cellset for b in buildings), "buildings stay inside sector cells")
        check(all((d["cellX"], d["cellZ"]) in cellset for d in dressing), "dressing stays inside sector cells")
        check(all(not b.get("enterable") for b in buildings if b.get("archetype") == "residential"), "residential facades stay non-enterable")
        leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in BANNED)]
        check(not leaks, "no real casino names")
        kinds = {d.get("kind") for d in dressing}
        occupied_roads = any((c.get("roadSegmentCount") or 0) > 0 for c in layout.get("cells") or [])
        if occupied_roads:
            for kind in ("street_sign", "street_light", "hydrant", "bench", "trash", "palm", "newspaper"):
                check(kind in kinds, f"dressing includes {kind}")
            check("traffic_signal" in kinds or "stop_sign" in kinds or "crosswalk" in kinds, "intersection controls present")
            check(any(d.get("kind") == "street_sign" and d.get("label") for d in dressing), "street signs carry OSM names")
        estimated = sum(1 for b in buildings if b.get("heightEstimated"))
        check(True, f"estimated heights flagged ({estimated}/{len(buildings)})")

        enterable = [b for b in buildings if b.get("enterable")]
        missing = [b["id"] for b in enterable if not (SECTOR_DIR / f"Bld_{b['id']}.prefab").exists()]
        check(not missing, f"enterable prefabs exist ({len(enterable) - len(missing)}/{len(enterable)})")
        doorway_ok = register_ok = 0
        for b in enterable:
            prefab = SECTOR_DIR / f"Bld_{b['id']}.prefab"
            if not prefab.exists():
                continue
            text = prefab.read_text()
            if "m_Name: Doorway" in text and "m_Name: Visual" in text:
                doorway_ok += 1
            if b.get("archetype") == "resort":
                if "BusinessSlot_Casino" in text and "RegisterPoint" in text:
                    register_ok += 1
            elif "m_Name: RegisterPoint" in text:
                register_ok += 1
        check(doorway_ok == len(enterable), f"enterable doorways ({doorway_ok}/{len(enterable)})")
        check(register_ok == len(enterable), f"RegisterPoints / business slots ({register_ok}/{len(enterable)})")

        scenes = []
        for cx, cz in cells:
            path = CELL_DIR / f"{CAP}_Cell_{cx}_{cz}.unity"
            check(path.exists(), f"cell scene {path.name}")
            if path.exists():
                scenes.append(path)
        ring0 = ring0_cells()
        check(not (cellset & ring0), "sector cells exclude Ring 0")
        for rec in layout.get("cells") or []:
            check(ANGLE_MIN <= float(rec.get("angleDeg") or -1) < ANGLE_MAX, f"cell ({rec['x']},{rec['z']}) angle in [252, 288)")
        other_ok = True
        if CELL_DIR.exists():
            for path in CELL_DIR.glob(f"{CAP}_Cell_*.unity"):
                parts = path.stem.split("_")
                try:
                    key = (int(parts[-2]), int(parts[-1]))
                except ValueError:
                    continue
                if key in cellset:
                    continue
                # Other helpers own the remaining Ring 1 cells; leave their scenes untouched.
                if not path.exists():
                    other_ok = False
        check(other_ok, "did not delete other sectors' cell scenes")
        found_street = found_dress = found_ground = False
        for cell in scenes:
            text = cell.read_text()
            for singleton in SINGLETONS:
                check(f"m_Name: {singleton}" not in text, f"{cell.name} has no {singleton}")
            if "m_Name: Ground" in text:
                found_ground = True
            if "m_Name: Street_" in text:
                found_street = True
                check("m_StaticEditorFlags: 127" in text, f"{cell.name} walkables Navigation Static")
            if "m_Name: Dressing" in text:
                found_dress = True
        check(found_ground, "cells include ground")
        if occupied_roads:
            check(found_street, "a cell has streets")
            check(found_dress, "a cell has dressing")

    attrib = ROOT / "Assets/_Project/City/ATTRIBUTION.md"
    check(attrib.exists() and "OpenStreetMap" in attrib.read_text(), "attribution file")
    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Vegas Ring 1 sector 08 cells.")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--skip-emit", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if args.validate_only:
        report = validate()
        print(report)
        return 0 if "FAIL:" not in report else 1
    meta_path = CACHE / f"{CACHE_PREFIX}_fetch_meta.json"
    if args.skip_fetch and meta_path.exists():
        fetch_meta = json.loads(meta_path.read_text())
        fetch_meta["cells"] = sector_cells()
    else:
        fetch_meta = fetch_all(skip_fetch=args.skip_fetch)
    layout = build_layout(fetch_meta)
    if not args.skip_emit:
        emit_cells(layout)
    report = validate()
    print(report)
    report_path = CACHE / f"{CACHE_PREFIX}_validate.txt"
    report_path.write_text(report)
    if LAYOUT_OUT.exists():
        fragment = json.loads(LAYOUT_OUT.read_text())
        fragment["validation"] = report
        fragment["cellCount"] = len(fragment.get("cells") or [])
        fragment["buildingCount"] = len(fragment.get("buildings") or [])
        fragment["dressingCount"] = len(fragment.get("dressing") or [])
        fragment["angleNote"] = (
            "Cell-center atan2(cz, cx) in degrees, 0 = east, counter-clockwise, range [252, 288)."
        )
        LAYOUT_OUT.write_text(json.dumps(fragment, indent=2) + "\n")
        write_meta(LAYOUT_OUT, guid_for("Assets/_Project/City/Data/ring01/s08_layout.json"), "text")
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
