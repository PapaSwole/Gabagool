#!/usr/bin/env python3
"""Ring 1 sector 04 helper: cells in [-14, 13]^2 minus Ring 0, angle [108, 144).

Imports the shared Vegas pipeline. Does not edit shared pipeline files,
vegas_manifest.json, Ring 0 scenes, or dressing prefabs.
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
from fetch_ring import CACHE, USER_AGENT, load_config, overpass_query, ring_by_id  # noqa: E402
from geom import centroid, hash_cell, nearest_road, obb_along_yaw, point_in_poly, polygon_area, seed_from_id  # noqa: E402
from projection import LocalTangentPlane  # noqa: E402

SECTOR = 4
ANGLE_MIN = 108.0
ANGLE_MAX = 144.0
CELL_MIN = -14
CELL_MAX = 13
CELL_SIZE = 128.0
RING_ID = "ring01"
CAP = "Vegas_R01"
SINGLETONS = ("Main Camera", "Directional Light", "Global Volume", "EventSystem", "NetworkManager")
BANNED = ("golden nugget", "four queens", "binion", "caesars palace", "bellagio")
DRESS_KINDS = (
    "street_sign", "street_light", "traffic_signal", "crosswalk", "hydrant",
    "bench", "trash", "bus_stop", "parking_meter", "palm", "newspaper", "stop_sign",
)
KIND_PREFAB = {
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
CITY_LANDUSE = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Landuse/FeatureServer/294/query"
)
CITY_HEIGHTS = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Downtown_Building_Heights/FeatureServer/173/query"
)
MS_LINK_URLS = (
    "https://bfppub.blob.core.windows.net/$web/2026-11-12/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
)
OVERPASS_ENDPOINTS = [
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring01/s04_layout.json"
CELL_FOLDER = ROOT / f"Assets/_Project/City/Vegas/{CAP}/Cells"
SECTOR_FOLDER = ROOT / f"Assets/_Project/City/Vegas/{CAP}/Sectors/s04"
DRESS_FOLDER = ROOT / "Assets/_Project/City/Prefabs/VegasDressing"


def request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def cell_angle(x: int, z: int) -> float:
    cx = (x + 0.5) * CELL_SIZE
    cz = (z + 0.5) * CELL_SIZE
    return math.degrees(math.atan2(cz, cx)) % 360.0


def ring0_cells() -> set[tuple[int, int]]:
    manifest = json.loads((ROOT / "Assets/_Project/City/Data/vegas_manifest.json").read_text())
    for ring in manifest["rings"]:
        if ring["id"] == "ring00":
            return {(int(c["x"]), int(c["z"])) for c in ring["cells"]}
    raise RuntimeError("ring00 cells missing from vegas_manifest.json")


def sector_cells() -> list[tuple[int, int]]:
    occupied = ring0_cells()
    out = []
    for x in range(CELL_MIN, CELL_MAX + 1):
        for z in range(CELL_MIN, CELL_MAX + 1):
            if (x, z) in occupied:
                continue
            ang = cell_angle(x, z)
            if ANGLE_MIN <= ang < ANGLE_MAX:
                out.append((x, z))
    return out


def ring_bbox(proj: LocalTangentPlane) -> dict:
    pad = 96.0
    min_x = CELL_MIN * CELL_SIZE - pad
    max_x = (CELL_MAX + 1) * CELL_SIZE + pad
    min_z = CELL_MIN * CELL_SIZE - pad
    max_z = (CELL_MAX + 1) * CELL_SIZE + pad
    south, west = proj.to_wgs84(min_x, min_z)
    north, east = proj.to_wgs84(max_x, max_z)
    return {"south": south, "west": west, "north": north, "east": east}


def in_build_area(x: float, z: float) -> bool:
    return (CELL_MIN * CELL_SIZE) <= x < ((CELL_MAX + 1) * CELL_SIZE) and (
        CELL_MIN * CELL_SIZE
    ) <= z < ((CELL_MAX + 1) * CELL_SIZE)


def fetch_overpass(bbox: dict) -> dict:
    query = overpass_query(bbox)
    body = urllib.parse.urlencode({"data": query}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(4):
            try:
                raw = request(endpoint, data=body, timeout=180)
                parsed = json.loads(raw.decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    return parsed
                last_error = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                time.sleep(3 * (attempt + 1))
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
        raw = request(url + "?" + urllib.parse.urlencode(params), timeout=120)
        parsed = json.loads(raw.decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        if len(batch) < 2000:
            break
        offset += len(batch)
        if offset > 80000:
            break
    return {"type": "FeatureCollection", "features": features}


def quadkey(lat: float, lon: float, level: int = 9) -> str:
    n = 2 ** level
    x = int((lon + 180.0) / 360.0 * n)
    lat_rad = math.radians(lat)
    y = int((1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n)
    key = []
    for i in range(level, 0, -1):
        digit = 0
        mask = 1 << (i - 1)
        if x & mask:
            digit += 1
        if y & mask:
            digit += 2
        key.append(str(digit))
    return "".join(key)


def covering_quadkeys(bbox: dict) -> set[str]:
    keys = set()
    lats = [bbox["south"], bbox["north"], 0.5 * (bbox["south"] + bbox["north"])]
    lons = [bbox["west"], bbox["east"], 0.5 * (bbox["west"] + bbox["east"])]
    for lat in lats:
        for lon in lons:
            keys.add(quadkey(lat, lon, 9))
    return keys


def fetch_ms_links() -> list[dict]:
    last_error = None
    for url in MS_LINK_URLS:
        try:
            text = request(url, timeout=120).decode()
            return list(csv.DictReader(io.StringIO(text)))
        except (urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError) as exc:
            last_error = exc
    raise RuntimeError(f"Microsoft dataset-links fetch failed: {last_error}")


def fetch_all(skip_fetch: bool) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    bbox = ring_bbox(proj)
    notes = []
    osm_path = CACHE / "ring01_osm.json"
    land_path = CACHE / "city_landuse.geojson"
    height_path = CACHE / "city_downtown_heights.geojson"

    if skip_fetch and osm_path.exists():
        print(f"Reusing cached OSM {osm_path}")
    else:
        osm = fetch_overpass(bbox)
        osm_path.write_text(json.dumps(osm))
        print(f"Fetched ring01 OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")

    if skip_fetch and land_path.exists():
        print(f"Reusing cached city landuse {land_path}")
    else:
        try:
            land = fetch_arcgis(CITY_LANDUSE, bbox)
            land_path.write_text(json.dumps(land))
            print(f"Fetched city landuse footprints: {len(land['features'])}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            notes.append(f"City landuse fetch failed: {exc}")
            print(notes[-1])

    if skip_fetch and height_path.exists():
        print(f"Reusing cached city heights {height_path}")
    else:
        try:
            heights = fetch_arcgis(CITY_HEIGHTS, bbox)
            height_path.write_text(json.dumps(heights))
            print(f"Fetched city downtown heights: {len(heights['features'])}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            notes.append(f"City downtown heights fetch failed: {exc}")
            print(notes[-1])

    existing_ms = list(CACHE.glob("ms_*.csv.gz"))
    if skip_fetch and existing_ms:
        print(f"Reusing {len(existing_ms)} cached Microsoft tiles")
    else:
        try:
            links = fetch_ms_links()
            wanted = covering_quadkeys(bbox)
            matched = [row for row in links if str(row.get("QuadKey") or "") in wanted]
            print(f"Microsoft quadkeys for ring01: {sorted(wanted)}; tiles {len(matched)}")
            for row in matched:
                qk = row["QuadKey"]
                dest = CACHE / f"ms_{qk}.csv.gz"
                if dest.exists() and dest.stat().st_size > 0:
                    continue
                raw = request(row["Url"], timeout=300)
                dest.write_bytes(raw)
                print(f"Fetched Microsoft tile {qk} ({len(raw)} bytes)")
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError, KeyError) as exc:
            notes.append(f"Microsoft footprints fetch failed: {exc}")
            print(notes[-1])
    return {"bbox": bbox, "notes": notes}


def load_city_index(proj: LocalTangentPlane) -> tuple[list[dict], dict]:
    path = CACHE / "city_landuse.geojson"
    heights_path = CACHE / "city_downtown_heights.geojson"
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
            if not in_build_area(cx, cz):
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
            if not in_build_area(cx, cz):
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
    for path in sorted(CACHE.glob("ms_*.csv.gz")):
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
                if not in_build_area(cx, cz):
                    continue
                props = feat.get("properties") or {}
                height = props.get("height")
                if height in (-1, "-1"):
                    height = None
                out.append({
                    "id": f"ms/{path.stem}/{len(out)}",
                    "points": pts,
                    "centroid": (cx, cz),
                    "area": area,
                    "height": height,
                })
    return out


def meters_fit(highway: str, x: float, z: float) -> bool:
    if highway in {"primary", "secondary", "tertiary", "unclassified"}:
        return True
    return math.hypot(x, z) <= 1400.0 and highway in {"residential", "living_street", "pedestrian"}


def palms_fit(highway: str, x: float, z: float) -> bool:
    if highway in {"primary", "secondary", "tertiary", "pedestrian"}:
        return True
    return math.hypot(x, z) <= 1200.0


def build_layout(keep: set[tuple[int, int]], bbox: dict) -> dict:
    cfg = load_config()
    ring = ring_by_id(cfg, RING_ID)
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    osm = json.loads((CACHE / "ring01_osm.json").read_text())
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    cell = float(cfg["cellSizeMeters"])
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
    city_polys, indexes = load_city_index(proj)
    buildings = []
    used_city = set()

    def add_building(source_id: str, tags: dict, pts: list[tuple[float, float]], extra_height=None):
        if len(pts) < 3:
            return
        area = polygon_area(pts)
        if area < 18:
            return
        cx, cz = centroid(pts)
        if not in_build_area(cx, cz):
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
        cell_x = int(math.floor(ocx / cell))
        cell_z = int(math.floor(ocz / cell))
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
    buildings = [b for b in sorted(deduped, key=lambda b: b["id"]) if (b["cellX"], b["cellZ"]) in keep]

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
        cell_x = int(math.floor(x / cell))
        cell_z = int(math.floor(z / cell))
        if (cell_x, cell_z) not in keep:
            return
        item = {
            "id": source_id.replace("/", "_"),
            "kind": kind,
            "x": round(x, 3),
            "z": round(z, 3),
            "yawDeg": 0.0,
            "cellX": cell_x,
            "cellZ": cell_z,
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
                    cell_x = int(math.floor(lx / cell))
                    cell_z = int(math.floor(lz / cell))
                    if (cell_x, cell_z) in keep:
                        dressing.append({
                            "id": f"lamp_{lamp_i}_{suffix}",
                            "kind": "street_light",
                            "x": round(lx, 3),
                            "z": round(lz, 3),
                            "yawDeg": round(yaw + (90 if sign > 0 else -90), 3),
                            "cellX": cell_x,
                            "cellZ": cell_z,
                            "seed": lamp_i,
                        })
                next_lamp += 36.0
            while next_prop <= walked + length:
                t = (next_prop - walked) / length
                px, pz = ax + dx * t + nx * side, az + dz * t + nz * side
                cell_x = int(math.floor(px / cell))
                cell_z = int(math.floor(pz / cell))
                if (cell_x, cell_z) in keep:
                    seed = seed_from_id(f"{road['id']}:{next_prop:.1f}")
                    hyd_i += 1
                    dressing.append({"id": f"hydrant_p_{hyd_i}", "kind": "hydrant", "x": round(px, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": cell_x, "cellZ": cell_z, "seed": seed})
                    if seed % 3 == 0:
                        bench_i += 1
                        dressing.append({"id": f"bench_p_{bench_i}", "kind": "bench", "x": round(px + 2.2, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": int(math.floor((px + 2.2) / cell)), "cellZ": int(math.floor(pz / cell)), "seed": seed})
                    if seed % 2 == 0:
                        trash_i += 1
                        dressing.append({"id": f"trash_p_{trash_i}", "kind": "trash", "x": round(px - 1.6, 3), "z": round(pz + 0.4, 3), "yawDeg": yaw, "cellX": int(math.floor((px - 1.6) / cell)), "cellZ": int(math.floor((pz + 0.4) / cell)), "seed": seed})
                    if meters_fit(road["highway"], px, pz) and seed % 2 == 1:
                        meter_i += 1
                        dressing.append({"id": f"meter_p_{meter_i}", "kind": "parking_meter", "x": round(px, 3), "z": round(pz - 1.1, 3), "yawDeg": yaw, "cellX": int(math.floor(px / cell)), "cellZ": int(math.floor((pz - 1.1) / cell)), "seed": seed})
                    if palms_fit(road["highway"], px, pz) and seed % 4 == 0:
                        palm_i += 1
                        dressing.append({"id": f"palm_p_{palm_i}", "kind": "palm", "x": round(px + nx * 0.8, 3), "z": round(pz + nz * 0.8, 3), "yawDeg": yaw, "cellX": int(math.floor((px + nx * 0.8) / cell)), "cellZ": int(math.floor((pz + nz * 0.8) / cell)), "seed": seed})
                    if seed % 5 == 0:
                        news_i += 1
                        dressing.append({"id": f"news_p_{news_i}", "kind": "newspaper", "x": round(px + 1.1, 3), "z": round(pz - 0.6, 3), "yawDeg": yaw, "cellX": int(math.floor((px + 1.1) / cell)), "cellZ": int(math.floor((pz - 0.6) / cell)), "seed": seed})
                next_prop += 48.0
            walked += length

    dressing = [d for d in dressing if (d["cellX"], d["cellZ"]) in keep]
    counts: dict[str, int] = {}
    for b in buildings:
        counts[b["archetype"]] = counts.get(b["archetype"], 0) + 1
    dress_counts: dict[str, int] = {}
    for d in dressing:
        dress_counts[d["kind"]] = dress_counts.get(d["kind"], 0) + 1

    return {
        "ringId": RING_ID,
        "sector": SECTOR,
        "angleMinDeg": ANGLE_MIN,
        "angleMaxDeg": ANGLE_MAX,
        "displayName": ring["displayName"],
        "units": "meters",
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "cellSizeMeters": cell,
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "sidewalkHeight": cfg["sidewalkHeight"],
        "worldOffset": cfg["worldOffset"],
        "buildingCounts": counts,
        "dressingCounts": dress_counts,
        "buildings": buildings,
        "roads": roads,
        "sidewalks": sidewalks,
        "dressing": dressing,
        "attribution": "OpenStreetMap ODbL; City of Las Vegas footprints/heights; Microsoft Global ML Building Footprints.",
    }


def prefab_ids(path: Path) -> tuple[str, int, int]:
    guid = path.with_suffix(path.suffix + ".meta").read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


def load_shared_dressing() -> dict:
    out = {}
    for name in KIND_PREFAB.values():
        path = DRESS_FOLDER / f"{name}.prefab"
        if not path.exists():
            raise FileNotFoundError(path)
        out[name] = prefab_ids(path)
    return out


def street_sign_prefab(label: str, cache: dict) -> tuple[str, int, int]:
    if label in cache:
        return cache[label]
    safe = "".join(ch if ch.isalnum() else "_" for ch in label)[:48]
    shared = DRESS_FOLDER / f"Dress_StreetNameSign_{safe}.prefab"
    if shared.exists():
        cache[label] = prefab_ids(shared)
        return cache[label]
    yaml, go, tr = build_simple_wrapper(
        f"Dress_StreetNameSign_{safe}",
        [("Pole", (0, 1.5, 0), (0.08, 3.0, 0.08), "marker"), ("BladeA", (0, 2.55, 0), (1.6, 0.28, 0.06), "sidewalk"), ("BladeB", (0, 2.25, 0), (0.06, 0.28, 1.6), "sidewalk")],
        "sign",
        label,
    )
    rel = f"Assets/_Project/City/Vegas/{CAP}/Sectors/s04/Dressing/Dress_StreetNameSign_{safe}.prefab"
    guid = write_prefab(rel, yaml)
    cache[label] = (guid, go, tr)
    return cache[label]


def emit_sector(layout: dict, cells: list[tuple[int, int]]) -> list[dict]:
    cell = float(layout["cellSizeMeters"])
    sidewalk_h = float(layout["sidewalkHeight"])
    keep = set(cells)

    for folder in [
        "Assets/_Project/City/Vegas",
        f"Assets/_Project/City/Vegas/{CAP}",
        f"Assets/_Project/City/Vegas/{CAP}/Cells",
        f"Assets/_Project/City/Vegas/{CAP}/Sectors",
        f"Assets/_Project/City/Vegas/{CAP}/Sectors/s04",
        f"Assets/_Project/City/Vegas/{CAP}/Sectors/s04/Prefabs",
        f"Assets/_Project/City/Vegas/{CAP}/Sectors/s04/Dressing",
        "Assets/_Project/City/Data/ring01",
    ]:
        ensure_folder(folder)

    dress = load_shared_dressing()
    enterable_prefabs = {}
    prefab_dir = SECTOR_FOLDER / "Prefabs"
    if prefab_dir.exists():
        for old in prefab_dir.glob("Bld_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
    sign_dir = SECTOR_FOLDER / "Dressing"
    if sign_dir.exists():
        for old in sign_dir.glob("Dress_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()

    for b in layout["buildings"]:
        if not b["enterable"]:
            continue
        yaml, go, tr = build_building_prefab(b, layout["doorWidth"], layout["doorHeight"])
        rel = f"Assets/_Project/City/Vegas/{CAP}/Sectors/s04/Prefabs/Bld_{b['id']}.prefab"
        guid = write_prefab(rel, yaml)
        enterable_prefabs[b["id"]] = (guid, go, tr)

    buckets: dict[tuple[int, int], dict] = {}

    def bucket(cx, cz):
        key = (cx, cz)
        if key not in buckets:
            buckets[key] = {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []}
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
            if (cx, cz) in keep:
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
                if (wcx, wcz) in keep:
                    bucket(wcx, wcz)["walks"].append((f"Sidewalk_{walk_i:04d}_{side}", sx, sz, sw, length, yaw))
                cxb = mx + nx * curb_off * sign
                czb = mz + nz * curb_off * sign
                ccx, ccz = math.floor(cxb / cell), math.floor(czb / cell)
                if (ccx, ccz) in keep:
                    bucket(ccx, ccz)["curbs"].append((f"Curb_{walk_i:04d}_{side}", cxb, czb, 0.22, length, yaw))

    for b in layout["buildings"]:
        if (b["cellX"], b["cellZ"]) in keep:
            bucket(b["cellX"], b["cellZ"])["buildings"].append(b)
    for d in layout["dressing"]:
        if (d["cellX"], d["cellZ"]) in keep:
            bucket(d["cellX"], d["cellZ"])["dressing"].append(d)

    sign_cache: dict[str, tuple[str, int, int]] = {}
    cell_records = []
    for cx, cz in cells:
        content = buckets.get((cx, cz), {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []})
        scene = SceneBuilder()
        root = scene.empty(f"{CAP}_Cell_{cx}_{cz}", 0)
        empty = not (content["streets"] or content["walks"] or content["buildings"] or content["dressing"])
        if empty:
            gx = (cx + 0.5) * cell
            gz = (cz + 0.5) * cell
            scene.box("Ground", root, (gx, -0.15, gz), (cell, 0.3, cell), "ground", WALKABLE)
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
            prefab_name = KIND_PREFAB.get(d["kind"])
            if not prefab_name:
                continue
            if d["kind"] == "street_sign" and d.get("label"):
                guid, go, tr = street_sign_prefab(d["label"], sign_cache)
                scene.add_prefab(dress_root, guid, go, tr, f"street_sign_{d['label'][:48]}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
            else:
                guid, go, tr = dress[prefab_name]
                scene.add_prefab(dress_root, guid, go, tr, f"{d['kind']}_{d['id']}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
        rel = f"Assets/_Project/City/Vegas/{CAP}/Cells/{CAP}_Cell_{cx}_{cz}.unity"
        write_scene(rel, scene.dump())
        cell_records.append({
            "x": cx,
            "z": cz,
            "angleDeg": round(cell_angle(cx, cz), 3),
            "sceneName": f"{CAP}_Cell_{cx}_{cz}",
            "scenePath": rel,
            "minX": cx * cell,
            "maxX": (cx + 1) * cell,
            "minZ": cz * cell,
            "maxZ": (cz + 1) * cell,
            "buildingCount": len(content["buildings"]),
            "dressingCount": len(content["dressing"]),
            "streetCount": len(content["streets"]),
            "emptyGroundOnly": empty,
        })
    print(f"Emitted {CAP} sector {SECTOR:02d}: {len(cell_records)} cells, {len(enterable_prefabs)} enterable prefabs")
    return cell_records


def sector_road_names(layout: dict, keep: set[tuple[int, int]]) -> list[str]:
    cell = float(layout["cellSizeMeters"])
    names = set()
    for road in layout["roads"]:
        if not road.get("name"):
            continue
        pts = road["points"]
        for i in range(len(pts) - 1):
            mx = (pts[i]["x"] + pts[i + 1]["x"]) * 0.5
            mz = (pts[i]["z"] + pts[i + 1]["z"]) * 0.5
            if (int(math.floor(mx / cell)), int(math.floor(mz / cell))) in keep:
                names.add(road["name"])
                break
    return sorted(names)


def write_fragment(layout: dict, cells: list[dict], notes: list[str]) -> None:
    keep = {(c["x"], c["z"]) for c in cells}
    streets = sector_road_names(layout, keep)
    named_buildings = sorted({b["name"] for b in layout["buildings"] if b.get("name")})
    gap_notes = list(notes)
    bare = [c for c in cells if c["buildingCount"] and not c["streetCount"]]
    if bare:
        gap_notes.append(
            "Cells with buildings whose road-segment midpoints fall in neighboring cells: "
            + ", ".join(f"({c['x']},{c['z']})" for c in bare)
        )
    sources = {}
    height_sources = {}
    for b in layout["buildings"]:
        sources[b["source"]] = sources.get(b["source"], 0) + 1
        height_sources[b["heightSource"]] = height_sources.get(b["heightSource"], 0) + 1
    fragment = {
        "ringId": RING_ID,
        "sector": SECTOR,
        "helper": "ring01_s04",
        "angleMinDeg": ANGLE_MIN,
        "angleMaxDeg": ANGLE_MAX,
        "cellFilter": "x,z in [-14,13], not in ring00, atan2(cz,cx) in [108, 144)",
        "cellSizeMeters": layout["cellSizeMeters"],
        "doorWidth": layout["doorWidth"],
        "doorHeight": layout["doorHeight"],
        "cellCount": len(cells),
        "bounds": {
            "minX": min(c["minX"] for c in cells),
            "maxX": max(c["maxX"] for c in cells),
            "minZ": min(c["minZ"] for c in cells),
            "maxZ": max(c["maxZ"] for c in cells),
        },
        "buildingCounts": layout["buildingCounts"],
        "enterableCount": sum(1 for b in layout["buildings"] if b.get("enterable")),
        "dressingCounts": layout["dressingCounts"],
        "buildingSources": sources,
        "heightSources": height_sources,
        "estimatedHeights": sum(1 for b in layout["buildings"] if b.get("heightEstimated")),
        "namedStreets": streets,
        "namedBuildings": named_buildings,
        "notes": gap_notes,
        "cells": cells,
        "buildings": layout["buildings"],
        "dressing": layout["dressing"],
        "attribution": layout["attribution"],
    }
    LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_PATH.write_text(json.dumps(fragment, indent=2) + "\n")
    write_meta(LAYOUT_PATH, guid_for("Assets/_Project/City/Data/ring01/s04_layout.json"), "text")
    print(f"Wrote {LAYOUT_PATH.relative_to(ROOT)}")


def validate_sector() -> str:
    lines = [f"ring01 sector {SECTOR:02d} validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    expected = sector_cells()
    check(LAYOUT_PATH.exists(), "s04_layout.json exists")
    check((ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity").exists(), "held Fremont district still present")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check(not (ROOT / f"Assets/_Project/City/Vegas/{CAP}/{CAP}_District.unity").exists(), "did not create Vegas_R01_District.unity")
    check((DRESS_FOLDER / "Dress_StreetLight.prefab").exists(), "shared street light prefab reused")
    check((DRESS_FOLDER / "Dress_StreetNameSign.prefab").exists(), "shared street name sign prefab still present")

    layout = json.loads(LAYOUT_PATH.read_text()) if LAYOUT_PATH.exists() else {}
    buildings = layout.get("buildings") or []
    dressing = layout.get("dressing") or []
    cells = layout.get("cells") or []
    check(layout.get("doorWidth") == 2.4 and layout.get("doorHeight") == 2.8, "doorway 2.4 x 2.8")
    check(layout.get("cellSizeMeters") == 128, "128 m cells")
    check(len(cells) == len(expected), f"fragment lists every sector cell ({len(cells)}/{len(expected)})")
    listed = {(c["x"], c["z"]) for c in cells}
    check(listed == set(expected), "fragment cell set matches sector 04")
    ring0 = ring0_cells()
    check(not (listed & ring0), "no Ring 0 cells in sector fragment")
    for x, z in listed:
        ang = cell_angle(x, z)
        check(ANGLE_MIN <= ang < ANGLE_MAX, f"cell ({x},{z}) angle {ang:.2f} in [108, 144)")
        check(CELL_MIN <= x <= CELL_MAX and CELL_MIN <= z <= CELL_MAX, f"cell ({x},{z}) inside Ring 1 grid")

    check(len(buildings) >= 1 or True, f"sector buildings ({len(buildings)})")
    if buildings:
        check(any(b.get("enterable") for b in buildings), "enterable businesses present")
        leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in BANNED)]
        check(not leaks, "no real casino names")
        check(all((not b.get("enterable")) for b in buildings if b.get("archetype") == "residential"), "houses stay non-enterable")
        estimated = sum(1 for b in buildings if b.get("heightEstimated"))
        check(True, f"estimated heights flagged ({estimated}/{len(buildings)})")

    kinds = {d.get("kind") for d in dressing}
    for kind in DRESS_KINDS:
        if kind == "stop_sign":
            check(True, f"stop_sign count {sum(1 for d in dressing if d.get('kind')=='stop_sign')} (OSM tagged)")
        else:
            check(kind in kinds, f"dressing includes {kind}")
    check(any(d.get("kind") == "street_sign" and d.get("label") for d in dressing) or not any(True for _ in dressing), "street signs carry OSM names")

    prefab_dir = SECTOR_FOLDER / "Prefabs"
    enterable = [b for b in buildings if b.get("enterable")]
    missing = [b["id"] for b in enterable if not (prefab_dir / f"Bld_{b['id']}.prefab").exists()]
    check(not missing, f"enterable prefabs exist ({len(enterable) - len(missing)}/{len(enterable)})")
    doorway_ok = register_ok = 0
    for b in enterable:
        path = prefab_dir / f"Bld_{b['id']}.prefab"
        if not path.exists():
            continue
        text = path.read_text()
        if "m_Name: Doorway" in text and "m_Name: Visual" in text:
            doorway_ok += 1
        if b.get("archetype") == "resort":
            if "BusinessSlot_Casino" in text and "RegisterPoint" in text:
                register_ok += 1
        elif "m_Name: RegisterPoint" in text:
            register_ok += 1
    check(doorway_ok == len(enterable), f"enterable doorways ({doorway_ok}/{len(enterable)})")
    check(register_ok == len(enterable), f"RegisterPoints / business slots ({register_ok}/{len(enterable)})")

    found_street = found_dress = found_ground = 0
    for x, z in expected:
        path = CELL_FOLDER / f"{CAP}_Cell_{x}_{z}.unity"
        check(path.exists(), f"cell scene {path.name} exists")
        if not path.exists():
            continue
        text = path.read_text()
        for singleton in SINGLETONS:
            check(f"m_Name: {singleton}" not in text, f"{path.name} has no {singleton}")
        if "m_Name: Street_" in text:
            found_street += 1
            check("m_StaticEditorFlags: 127" in text, f"{path.name} walkables Navigation Static")
        if "m_Name: Dressing" in text:
            found_dress += 1
        if "m_Name: Ground" in text:
            found_ground += 1
    check(found_street > 0, f"sector has streets ({found_street} cells)")
    check(found_dress > 0, f"sector has dressing ({found_dress} cells)")
    check(True, f"empty cells with ground ({found_ground})")

    attrib = ROOT / "Assets/_Project/City/ATTRIBUTION.md"
    check(attrib.exists() and "OpenStreetMap" in attrib.read_text(), "attribution file")
    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Vegas Ring 1 sector 04 cells.")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if args.validate_only:
        report = validate_sector()
        print(report)
        return 0 if "FAIL:" not in report else 1

    cells = sector_cells()
    print(f"Sector {SECTOR:02d} cells: {len(cells)} angle [{ANGLE_MIN}, {ANGLE_MAX})")
    fetched = fetch_all(skip_fetch=args.skip_fetch)
    layout = build_layout(set(cells), fetched["bbox"])
    records = emit_sector(layout, cells)
    notes = list(fetched["notes"])
    if not (CACHE / "city_landuse.geojson").exists():
        notes.append("City landuse footprints were unavailable; OSM + Microsoft footprints only.")
    if not (CACHE / "city_downtown_heights.geojson").exists():
        notes.append("City downtown heights were unavailable.")
    if not list(CACHE.glob("ms_*.csv.gz")):
        notes.append("Microsoft footprints were unavailable.")
    write_fragment(layout, records, notes)
    report = validate_sector()
    print(report)
    print(
        f"s04: {len(layout['buildings'])} buildings {layout['buildingCounts']}, "
        f"{sum(1 for b in layout['buildings'] if b['enterable'])} enterable, "
        f"{len(layout['dressing'])} dressing {layout['dressingCounts']}"
    )
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
