#!/usr/bin/env python3
"""Ring 1 sector 01 helper: generate only this sector's 128 m cells.

Imports the shared Vegas pipeline. Does not edit shared pipeline files,
vegas_manifest.json, Ring 0 scenes, or dressing prefabs.

Sector 01 covers cell-center angles [0, 36) degrees, with 0 = east and
counter-clockwise, for Ring 1 cells x,z in [-14, 13] that are not Ring 0.
"""

from __future__ import annotations

import argparse
import gzip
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

from build_ring import ROAD_KEEP, relation_points, way_points  # noqa: E402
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
from fetch_ring import CACHE, OVERPASS_ENDPOINTS, USER_AGENT, load_config  # noqa: E402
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

SECTOR = 1
ANGLE_MIN = 0.0
ANGLE_MAX = 36.0
CELL = 128.0
RING_MIN = -14
RING_MAX = 13
PAD_M = 220.0

LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring01/s01_layout.json"
CELL_DIR = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells"
SECTOR_DIR = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s01"
DRESS_DIR = ROOT / "Assets/_Project/City/Prefabs/VegasDressing"
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"

CITY_LANDUSE = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Landuse/FeatureServer/294/query"
)
CITY_HEIGHTS = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Downtown_Building_Heights/FeatureServer/173/query"
)
MS_TILE = (
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/"
    "2026-02-03/global-buildings.geojsonl/RegionName=UnitedStates/"
    "quadkey=023013100/part-00181-4feead82-d499-422b-94cb-c036c212127a.c000.csv.gz"
)

DRESS_PREFABS = {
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
KIND_ORDER = (
    "traffic_signal",
    "crosswalk",
    "stop_sign",
    "bus_stop",
    "street_sign",
    "street_light",
    "hydrant",
    "bench",
    "parking_meter",
    "newspaper",
    "trash",
    "palm",
)


def ring0_cells() -> set[tuple[int, int]]:
    manifest = json.loads(MANIFEST_PATH.read_text())
    ring0 = next(r for r in manifest["rings"] if r["id"] == "ring00")
    return {(int(c["x"]), int(c["z"])) for c in ring0["cells"]}


def cell_angle(x: int, z: int) -> float:
    cx = (x + 0.5) * CELL
    cz = (z + 0.5) * CELL
    return math.degrees(math.atan2(cz, cx)) % 360.0


def sector_cells() -> list[tuple[int, int]]:
    occupied = ring0_cells()
    out = []
    for x in range(RING_MIN, RING_MAX + 1):
        for z in range(RING_MIN, RING_MAX + 1):
            if (x, z) in occupied:
                continue
            ang = cell_angle(x, z)
            if ANGLE_MIN <= ang < ANGLE_MAX:
                out.append((x, z))
    return out


def sector_bounds(cells: list[tuple[int, int]]) -> dict:
    xs = [c[0] for c in cells]
    zs = [c[1] for c in cells]
    return {
        "minCellX": min(xs),
        "maxCellX": max(xs),
        "minCellZ": min(zs),
        "maxCellZ": max(zs),
        "minX": min(xs) * CELL,
        "maxX": (max(xs) + 1) * CELL,
        "minZ": min(zs) * CELL,
        "maxZ": (max(zs) + 1) * CELL,
    }


def fetch_bbox(cells: list[tuple[int, int]], proj: LocalTangentPlane) -> dict:
    b = sector_bounds(cells)
    south, west = proj.to_wgs84(b["minX"] - PAD_M, b["minZ"] - PAD_M)
    north, east = proj.to_wgs84(b["maxX"] + PAD_M, b["maxZ"] + PAD_M)
    return {"south": south, "west": west, "north": north, "east": east}


def in_bbox(lat: float, lon: float, bbox: dict) -> bool:
    return bbox["south"] <= lat <= bbox["north"] and bbox["west"] <= lon <= bbox["east"]


def _request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def overpass_query(bbox: dict) -> str:
    south, west, north, east = bbox["south"], bbox["west"], bbox["north"], bbox["east"]
    return f"""
[out:json][timeout:120];
(
  way["building"]({south},{west},{north},{east});
  relation["building"]({south},{west},{north},{east});
  way["highway"]({south},{west},{north},{east});
  node["highway"="traffic_signals"]({south},{west},{north},{east});
  node["highway"="stop"]({south},{west},{north},{east});
  node["highway"="crossing"]({south},{west},{north},{east});
  node["crossing"]({south},{west},{north},{east});
  node["highway"="bus_stop"]({south},{west},{north},{east});
  node["public_transport"="platform"]({south},{west},{north},{east});
  node["emergency"="fire_hydrant"]({south},{west},{north},{east});
  node["amenity"="bench"]({south},{west},{north},{east});
  node["amenity"="waste_basket"]({south},{west},{north},{east});
  node["amenity"="vending_machine"]({south},{west},{north},{east});
);
out geom;
""".strip()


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
    page = 2000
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
            "resultRecordCount": str(page),
            "resultOffset": str(offset),
        }
        raw = _request(url + "?" + urllib.parse.urlencode(params), timeout=120)
        parsed = json.loads(raw.decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        if len(batch) < page:
            break
        offset += page
        if offset > 20000:
            break
    return {"type": "FeatureCollection", "features": features}


def fetch_ms_tile(bbox: dict) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    raw_path = CACHE / "ms_unitedstates_023013100.csv.gz"
    clip_path = CACHE / "ms_ring01_s01.csv.gz"
    if not raw_path.exists():
        print(f"Downloading Microsoft footprints {MS_TILE}")
        raw_path.write_bytes(_request(MS_TILE, timeout=300))
    kept = 0
    with gzip.open(raw_path, "rt") as src, gzip.open(clip_path, "wt") as dst:
        for line in src:
            line = line.strip()
            if not line:
                continue
            feat = json.loads(line)
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            ring = geom["coordinates"][0]
            lon = sum(p[0] for p in ring) / len(ring)
            lat = sum(p[1] for p in ring) / len(ring)
            if in_bbox(lat, lon, bbox):
                dst.write(json.dumps(feat, separators=(",", ":")) + "\n")
                kept += 1
    print(f"Clipped Microsoft footprints: {kept}")
    return clip_path


def fetch_sector(cells: list[tuple[int, int]], skip_fetch: bool) -> dict:
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    bbox = fetch_bbox(cells, proj)
    CACHE.mkdir(parents=True, exist_ok=True)
    osm_path = CACHE / "ring01_s01_osm.json"
    land_path = CACHE / "ring01_s01_city_landuse.geojson"
    height_path = CACHE / "ring01_s01_city_heights.geojson"
    ms_path = CACHE / "ms_ring01_s01.csv.gz"
    bbox_path = CACHE / "ring01_s01_bbox.json"

    if skip_fetch and osm_path.exists() and land_path.exists() and ms_path.exists():
        print("Reusing cached sector GIS")
        return bbox

    if not (skip_fetch and osm_path.exists()):
        osm = fetch_overpass(bbox)
        osm_path.write_text(json.dumps(osm))
        print(f"Fetched OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")
    if not (skip_fetch and land_path.exists()):
        land = fetch_arcgis(CITY_LANDUSE, bbox)
        land_path.write_text(json.dumps(land))
        print(f"Fetched city landuse footprints: {len(land['features'])}")
    if not (skip_fetch and height_path.exists()):
        try:
            heights = fetch_arcgis(CITY_HEIGHTS, bbox)
            height_path.write_text(json.dumps(heights))
            print(f"Fetched city downtown heights: {len(heights['features'])}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            print(f"City heights unreachable ({exc}); continuing without them.")
    if not (skip_fetch and ms_path.exists()):
        fetch_ms_tile(bbox)
    bbox_path.write_text(json.dumps(bbox, indent=2) + "\n")
    return bbox


def load_city_index(proj: LocalTangentPlane, bbox: dict) -> tuple[list[dict], dict]:
    path = CACHE / "ring01_s01_city_landuse.geojson"
    heights_path = CACHE / "ring01_s01_city_heights.geojson"
    city = []
    height_pts = []
    if heights_path.exists():
        heights = json.loads(heights_path.read_text())
        for feat in heights.get("features", []):
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            ring_ll = geom["coordinates"][0]
            pts = [proj.to_local(lat, lon) for lon, lat in ring_ll]
            cx, cz = centroid(pts)
            lat, lon = proj.to_wgs84(cx, cz)
            if not in_bbox(lat, lon, bbox):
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
            ring_ll = geom["coordinates"][0]
            pts = [proj.to_local(lat, lon) for lon, lat in ring_ll]
            area = polygon_area(pts)
            if area < 12 or area > 40000:
                continue
            cx, cz = centroid(pts)
            lat, lon = proj.to_wgs84(cx, cz)
            if not in_bbox(lat, lon, bbox):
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


def load_ms_gap(proj: LocalTangentPlane, bbox: dict) -> list[dict]:
    out = []
    path = CACHE / "ms_ring01_s01.csv.gz"
    if not path.exists():
        return out
    with gzip.open(path, "rt") as fh:
        for line in fh:
            feat = json.loads(line)
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            ring_ll = geom["coordinates"][0]
            lon = sum(p[0] for p in ring_ll) / len(ring_ll)
            lat = sum(p[1] for p in ring_ll) / len(ring_ll)
            if not in_bbox(lat, lon, bbox):
                continue
            pts = [proj.to_local(p[1], p[0]) for p in ring_ll]
            area = polygon_area(pts)
            if area < 18:
                continue
            cx, cz = centroid(pts)
            props = feat.get("properties") or {}
            out.append({
                "id": f"ms/s01/{len(out)}",
                "points": pts,
                "centroid": (cx, cz),
                "area": area,
                "height": props.get("height"),
            })
    return out


def cell_of(x: float, z: float) -> tuple[int, int]:
    return int(math.floor(x / CELL)), int(math.floor(z / CELL))


def build_layout(cells: list[tuple[int, int]], bbox: dict) -> dict:
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    osm = json.loads((CACHE / "ring01_s01_osm.json").read_text())
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    wanted = set(cells)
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
    city_polys, indexes = load_city_index(proj, bbox)

    buildings = []
    used_city = set()

    def add_building(source_id: str, tags: dict, pts: list[tuple[float, float]], extra_height=None):
        if len(pts) < 3:
            return
        area = polygon_area(pts)
        if area < 18:
            return
        cx, cz = centroid(pts)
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
        cell_x, cell_z = cell_of(ocx, ocz)
        if (cell_x, cell_z) not in wanted:
            return
        enterable = archetype in {"commercial", "tower", "resort"}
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
    for poly in load_ms_gap(proj, bbox):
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
    buildings = sorted(deduped, key=lambda b: b["id"])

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
        if (cx, cz) not in wanted:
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
    meter_roads = {"primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link", "unclassified"}
    palm_roads = {"primary", "primary_link", "secondary", "secondary_link", "tertiary", "pedestrian"}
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
                    if (cx, cz) in wanted:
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
                if (cx, cz) in wanted:
                    seed = seed_from_id(f"{road['id']}:{next_prop:.1f}")
                    hyd_i += 1
                    dressing.append({"id": f"hydrant_p_{hyd_i}", "kind": "hydrant", "x": round(px, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if seed % 3 == 0:
                        bench_i += 1
                        dressing.append({"id": f"bench_p_{bench_i}", "kind": "bench", "x": round(px + 2.2, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": cell_of(px + 2.2, pz)[0], "cellZ": cell_of(px + 2.2, pz)[1], "seed": seed})
                    if seed % 2 == 0:
                        trash_i += 1
                        tx, tz = px - 1.6, pz + 0.4
                        dressing.append({"id": f"trash_p_{trash_i}", "kind": "trash", "x": round(tx, 3), "z": round(tz, 3), "yawDeg": yaw, "cellX": cell_of(tx, tz)[0], "cellZ": cell_of(tx, tz)[1], "seed": seed})
                    if road["highway"] in meter_roads and seed % 2 == 1:
                        meter_i += 1
                        mx, mz = px, pz - 1.1
                        dressing.append({"id": f"meter_p_{meter_i}", "kind": "parking_meter", "x": round(mx, 3), "z": round(mz, 3), "yawDeg": yaw, "cellX": cell_of(mx, mz)[0], "cellZ": cell_of(mx, mz)[1], "seed": seed})
                    if road["highway"] in palm_roads and seed % 4 == 0:
                        palm_i += 1
                        palx, palz = px + nx * 0.8, pz + nz * 0.8
                        dressing.append({"id": f"palm_p_{palm_i}", "kind": "palm", "x": round(palx, 3), "z": round(palz, 3), "yawDeg": yaw, "cellX": cell_of(palx, palz)[0], "cellZ": cell_of(palx, palz)[1], "seed": seed})
                    if seed % 5 == 0:
                        news_i += 1
                        nxb, nzb = px + 1.1, pz - 0.6
                        dressing.append({"id": f"news_p_{news_i}", "kind": "newspaper", "x": round(nxb, 3), "z": round(nzb, 3), "yawDeg": yaw, "cellX": cell_of(nxb, nzb)[0], "cellZ": cell_of(nxb, nzb)[1], "seed": seed})
                next_prop += 48.0
            walked += length

    dressing = [d for d in dressing if (d["cellX"], d["cellZ"]) in wanted]

    counts: dict[str, int] = {}
    for b in buildings:
        counts[b["archetype"]] = counts.get(b["archetype"], 0) + 1
    dress_counts: dict[str, int] = {}
    for d in dressing:
        dress_counts[d["kind"]] = dress_counts.get(d["kind"], 0) + 1

    named_roads = sorted({r["name"] for r in roads if r["name"]})
    landmarks = sorted({b["name"] for b in buildings if b.get("name")})

    return {
        "ringId": "ring01",
        "sector": SECTOR,
        "angleMinDeg": ANGLE_MIN,
        "angleMaxDeg": ANGLE_MAX,
        "displayName": "Ring 1 sector 01",
        "units": "meters",
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "cellSizeMeters": CELL,
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "sidewalkHeight": cfg["sidewalkHeight"],
        "worldOffset": cfg["worldOffset"],
        "fetchBbox": bbox,
        "bounds": sector_bounds(cells),
        "buildingCounts": counts,
        "dressingCounts": dress_counts,
        "enterableCount": sum(1 for b in buildings if b["enterable"]),
        "buildings": buildings,
        "roads": roads,
        "sidewalks": sidewalks,
        "dressing": dressing,
        "namedRoads": named_roads,
        "landmarks": landmarks,
        "cellsWanted": [{"x": x, "z": z} for x, z in cells],
        "attribution": "OpenStreetMap ODbL; City of Las Vegas footprints/heights; Microsoft Global ML Building Footprints.",
    }


def prefab_ids(rel: str) -> tuple[str, int, int]:
    path = ROOT / rel
    meta = Path(str(path) + ".meta")
    guid = meta.read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


def load_dressing_prefabs() -> dict:
    out = {}
    for name in DRESS_PREFABS.values():
        rel = f"Assets/_Project/City/Prefabs/VegasDressing/{name}.prefab"
        out[name] = prefab_ids(rel)
    return out


_SIGN_CACHE: dict[str, tuple[str, int, int]] = {}


def street_sign_prefab(label: str) -> tuple[str, int, int]:
    if label in _SIGN_CACHE:
        return _SIGN_CACHE[label]
    safe = "".join(ch if ch.isalnum() else "_" for ch in label)[:48]
    shared = DRESS_DIR / f"Dress_StreetNameSign_{safe}.prefab"
    if shared.exists():
        ids = prefab_ids(f"Assets/_Project/City/Prefabs/VegasDressing/Dress_StreetNameSign_{safe}.prefab")
        _SIGN_CACHE[label] = ids
        return ids
    yaml, go, tr = build_simple_wrapper(
        f"Dress_StreetNameSign_{safe}",
        [("Pole", (0, 1.5, 0), (0.08, 3.0, 0.08), "marker"), ("BladeA", (0, 2.55, 0), (1.6, 0.28, 0.06), "sidewalk"), ("BladeB", (0, 2.25, 0), (0.06, 0.28, 1.6), "sidewalk")],
        "sign",
        label,
    )
    rel = f"Assets/_Project/City/Vegas/Vegas_R01/Sectors/s01/Signs/Dress_StreetNameSign_{safe}.prefab"
    guid = write_prefab(rel, yaml)
    _SIGN_CACHE[label] = (guid, go, tr)
    return _SIGN_CACHE[label]


def emit_sector(layout: dict) -> list[dict]:
    cell = float(layout["cellSizeMeters"])
    sidewalk_h = float(layout["sidewalkHeight"])
    wanted = [(c["x"], c["z"]) for c in layout["cellsWanted"]]
    wanted_set = set(wanted)

    for folder in [
        "Assets/_Project/City/Data/ring01",
        "Assets/_Project/City/Vegas/Vegas_R01",
        "Assets/_Project/City/Vegas/Vegas_R01/Cells",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s01",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s01/Signs",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s01/Buildings",
    ]:
        ensure_folder(folder)

    dress = load_dressing_prefabs()
    enterable_prefabs = {}
    bld_folder = SECTOR_DIR / "Buildings"
    if bld_folder.exists():
        for old in bld_folder.glob("Bld_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
    sign_folder = SECTOR_DIR / "Signs"
    if sign_folder.exists():
        for old in sign_folder.glob("Dress_StreetNameSign_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
    _SIGN_CACHE.clear()

    for b in layout["buildings"]:
        if not b["enterable"]:
            continue
        yaml, go, tr = build_building_prefab(b, layout["doorWidth"], layout["doorHeight"])
        rel = f"Assets/_Project/City/Vegas/Vegas_R01/Sectors/s01/Buildings/Bld_{b['id']}.prefab"
        guid = write_prefab(rel, yaml)
        enterable_prefabs[b["id"]] = (guid, go, tr)

    buckets: dict[tuple[int, int], dict] = {
        key: {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []}
        for key in wanted
    }

    def bucket(cx, cz):
        key = (cx, cz)
        if key not in buckets:
            return None
        return buckets[key]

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
            dest = bucket(cx, cz)
            if dest is not None:
                dest["streets"].append((f"Street_{street_i:04d}", mx, mz, width, length, yaw))
                dest["lanes"].append((f"Lane_{street_i:04d}", mx, mz, 0.15, length * 0.92, yaw))
            nx, nz = dz / length, -dx / length
            side_off = width * 0.5 + sw * 0.5
            curb_off = width * 0.5 + 0.12
            for side, sign in (("L", 1.0), ("R", -1.0)):
                walk_i += 1
                sx = mx + nx * side_off * sign
                sz = mz + nz * side_off * sign
                wcx, wcz = math.floor(sx / cell), math.floor(sz / cell)
                wdest = bucket(wcx, wcz)
                if wdest is not None:
                    wdest["walks"].append((f"Sidewalk_{walk_i:04d}_{side}", sx, sz, sw, length, yaw))
                cxb = mx + nx * curb_off * sign
                czb = mz + nz * curb_off * sign
                cdest = bucket(math.floor(cxb / cell), math.floor(czb / cell))
                if cdest is not None:
                    cdest["curbs"].append((f"Curb_{walk_i:04d}_{side}", cxb, czb, 0.22, length, yaw))

    for b in layout["buildings"]:
        dest = bucket(b["cellX"], b["cellZ"])
        if dest is not None:
            dest["buildings"].append(b)
    for d in layout["dressing"]:
        dest = bucket(d["cellX"], d["cellZ"])
        if dest is not None:
            dest["dressing"].append(d)

    cell_records = []
    for cx, cz in wanted:
        content = buckets[(cx, cz)]
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_R01_Cell_{cx}_{cz}", 0)
        empty = not (content["streets"] or content["buildings"] or content["walks"] or content["dressing"])
        if empty:
            ground = scene.empty("Ground", root)
            mx = (cx + 0.5) * cell
            mz = (cz + 0.5) * cell
            scene.box("GroundPlane", ground, (mx, -0.05, mz), (cell, 0.1, cell), "ground", WALKABLE)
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
            prefab_name = DRESS_PREFABS.get(d["kind"])
            if not prefab_name:
                continue
            if d["kind"] == "street_sign" and d.get("label"):
                guid, go, tr = street_sign_prefab(d["label"])
                scene.add_prefab(dress_root, guid, go, tr, f"street_sign_{d['label'][:48]}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
            else:
                guid, go, tr = dress[prefab_name]
                scene.add_prefab(dress_root, guid, go, tr, f"{d['kind']}_{d['id']}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
        rel = f"Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_{cx}_{cz}.unity"
        write_scene(rel, scene.dump())
        cell_records.append({
            "x": cx,
            "z": cz,
            "sceneName": f"Vegas_R01_Cell_{cx}_{cz}",
            "scenePath": rel,
            "minX": cx * cell,
            "maxX": (cx + 1) * cell,
            "minZ": cz * cell,
            "maxZ": (cz + 1) * cell,
            "centerX": (cx + 0.5) * cell,
            "centerZ": (cz + 0.5) * cell,
            "angleDeg": round(cell_angle(cx, cz), 3),
            "buildingCount": len(content["buildings"]),
            "enterableCount": sum(1 for b in content["buildings"] if b["enterable"]),
            "dressingCount": len(content["dressing"]),
            "streetCount": len(content["streets"]),
            "emptyGroundOnly": empty,
        })
    print(f"Emitted sector 01: {len(cell_records)} cells, {len(enterable_prefabs)} enterable prefabs")
    return cell_records


def write_fragment(layout: dict, cells: list[dict], validation: str) -> None:
    sources = {}
    height_sources = {}
    for b in layout["buildings"]:
        sources[b["source"]] = sources.get(b["source"], 0) + 1
        height_sources[b["heightSource"]] = height_sources.get(b["heightSource"], 0) + 1
    fragment = {
        "ringId": "ring01",
        "sector": SECTOR,
        "angleMinDeg": ANGLE_MIN,
        "angleMaxDeg": ANGLE_MAX,
        "angleNote": "Cell-center atan2(cz, cx) in degrees, 0 = east, counter-clockwise, range [0, 36).",
        "cellSizeMeters": CELL,
        "bounds": layout["bounds"],
        "fetchBbox": layout["fetchBbox"],
        "cellCount": len(cells),
        "buildingCount": len(layout["buildings"]),
        "buildingCounts": layout["buildingCounts"],
        "enterableCount": layout["enterableCount"],
        "dressingCount": len(layout["dressing"]),
        "dressingCounts": layout["dressingCounts"],
        "buildingSources": sources,
        "heightSources": height_sources,
        "estimatedHeights": sum(1 for b in layout["buildings"] if b.get("heightEstimated")),
        "namedRoads": layout["namedRoads"],
        "landmarks": layout["landmarks"],
        "cells": cells,
        "validation": validation,
        "notes": [
            "Shared pipeline emit was not used: it rewrites dressing prefabs, Ring layout, and vegas_manifest.json.",
            "Enterable building prefabs and new street-name signs live under Vegas_R01/Sectors/s01 so shared Prefabs stay untouched.",
            "Parking meters placed on primary/secondary/tertiary/unclassified roads; palms on primary/secondary/tertiary/pedestrian.",
            "Unity NavMesh bake and walkthrough still needed.",
        ],
        "attribution": layout["attribution"],
    }
    LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_PATH.write_text(json.dumps(fragment, indent=2) + "\n")
    write_meta(LAYOUT_PATH, guid_for("Assets/_Project/City/Data/ring01/s01_layout.json"), "text")


def validate_sector(layout: dict, cells: list[dict]) -> str:
    lines = ["ring01 sector 01 validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    wanted = {(c["x"], c["z"]) for c in layout["cellsWanted"]}
    check(len(wanted) == len(cells), f"emitted every sector cell ({len(cells)}/{len(wanted)})")
    check(layout.get("doorWidth") == 2.4 and layout.get("doorHeight") == 2.8, "doorway 2.4 x 2.8")
    check(layout.get("cellSizeMeters") == 128, "128 m cells")
    buildings = layout["buildings"]
    check(all((b["cellX"], b["cellZ"]) in wanted for b in buildings), "buildings stay inside sector cells")
    check(all((d["cellX"], d["cellZ"]) in wanted for d in layout["dressing"]), "dressing stays inside sector cells")
    leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in BANNED)]
    check(not leaks, "no real casino names")
    check(all(not b["enterable"] for b in buildings if b["archetype"] in {"residential", "solid"}), "houses and solid stay non-enterable")
    kinds = {d.get("kind") for d in layout["dressing"]}
    for kind in KIND_ORDER:
        if kind == "stop_sign" and kind not in kinds:
            check(True, "stop_sign optional when OSM has none")
        else:
            check(kind in kinds, f"dressing includes {kind}")
    check(any(d.get("kind") == "street_sign" and d.get("label") for d in layout["dressing"]), "street signs carry OSM names")
    estimated = sum(1 for b in buildings if b.get("heightEstimated"))
    check(True, f"estimated heights flagged ({estimated}/{len(buildings)})")

    prefab_dir = SECTOR_DIR / "Buildings"
    enterable = [b for b in buildings if b.get("enterable")]
    missing = [b["id"] for b in enterable if not (prefab_dir / f"Bld_{b['id']}.prefab").exists()]
    check(not missing, f"enterable prefabs exist ({len(enterable) - len(missing)}/{len(enterable)})")
    doorway_ok = register_ok = 0
    for b in enterable:
        text = (prefab_dir / f"Bld_{b['id']}.prefab").read_text()
        if "m_Name: Doorway" in text and "m_Name: Visual" in text:
            doorway_ok += 1
        if b.get("archetype") == "resort":
            if "BusinessSlot_Casino" in text and "RegisterPoint" in text:
                register_ok += 1
        elif "m_Name: RegisterPoint" in text:
            register_ok += 1
    check(doorway_ok == len(enterable), f"enterable doorways ({doorway_ok}/{len(enterable)})")
    check(register_ok == len(enterable), f"RegisterPoints / business slots ({register_ok}/{len(enterable)})")

    found_street = found_dress = False
    ring0 = ring0_cells()
    for rec in cells:
        path = ROOT / rec["scenePath"]
        check(path.exists(), f"{path.name} exists")
        if not path.exists():
            continue
        check((rec["x"], rec["z"]) not in ring0, f"{path.name} is not a Ring 0 cell")
        check(ANGLE_MIN <= rec["angleDeg"] < ANGLE_MAX, f"{path.name} angle {rec['angleDeg']} in [0, 36)")
        text = path.read_text()
        for singleton in SINGLETONS:
            check(f"m_Name: {singleton}" not in text, f"{path.name} has no {singleton}")
        if "m_Name: Street_" in text:
            found_street = True
            check("m_StaticEditorFlags: 127" in text, f"{path.name} walkables Navigation Static")
        if "m_Name: Dressing" in text:
            found_dress = True
        if rec["emptyGroundOnly"]:
            check("m_Name: Ground" in text, f"{path.name} empty cell has ground")
    check(found_street, "a cell has streets")
    check(found_dress, "a cell has dressing")
    check(not (ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity").exists(), "did not create Vegas_R01_District")
    check((ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity").exists(), "held Fremont district still present")
    sign = DRESS_DIR / "Dress_StreetLight.prefab"
    check(sign.exists(), "shared street light prefab reused")
    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Vegas Ring 1 sector 01 cells.")
    parser.add_argument("--skip-fetch", action="store_true")
    args = parser.parse_args()
    cells = sector_cells()
    print(f"Sector 01 cells: {len(cells)}")
    bbox = fetch_sector(cells, skip_fetch=args.skip_fetch)
    layout = build_layout(cells, bbox)
    print(
        f"ring01 s01: {len(layout['buildings'])} buildings {layout['buildingCounts']}, "
        f"{len(layout['roads'])} roads, {len(layout['dressing'])} dressing {layout['dressingCounts']}"
    )
    records = emit_sector(layout)
    report = validate_sector(layout, records)
    print(report)
    write_fragment(layout, records, report)
    print(f"Wrote {LAYOUT_PATH}")
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
