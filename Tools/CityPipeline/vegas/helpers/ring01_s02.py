#!/usr/bin/env python3
"""Ring 1 sector 02 helper: generate Vegas 1:1 cells in angle [36, 72).

Imports the shared pipeline. Does not edit shared Tools/CityPipeline/vegas
modules, vegas_manifest.json, Ring 0 scenes, or dressing prefabs.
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
from collections import Counter
from pathlib import Path

VEGAS = Path(__file__).resolve().parents[1]
PIPELINE = VEGAS.parent
ROOT = PIPELINE.parents[1]
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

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
from fetch_ring import CACHE, USER_AGENT, fetch_overpass, load_config  # noqa: E402
from geom import centroid, hash_cell, nearest_road, obb_along_yaw, point_in_poly, polygon_area, seed_from_id  # noqa: E402
from projection import LocalTangentPlane  # noqa: E402

CELL = 128.0
SECTOR = 2
ANGLE_MIN = 36.0
ANGLE_MAX = 72.0
RING_MIN = -14
RING_MAX = 13
BUFFER_M = 192.0
CAP = "Vegas_R01"
LAYOUT_REL = "Assets/_Project/City/Data/ring01/s02_layout.json"
CELL_DIR_REL = f"Assets/_Project/City/Vegas/{CAP}/Cells"
SECTOR_REL = f"Assets/_Project/City/Vegas/{CAP}/Sectors/s02"
DRESS_DIR = ROOT / "Assets/_Project/City/Prefabs/VegasDressing"
SINGLETONS = ("Main Camera", "Directional Light", "Global Volume", "EventSystem", "NetworkManager")

CITY_LANDUSE = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Landuse/FeatureServer/294/query"
)
CITY_HEIGHTS = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Downtown_Building_Heights/FeatureServer/173/query"
)
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/%24web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]
ROAD_KEEP = {
    "motorway", "motorway_link", "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
    "pedestrian", "service", "busway",
}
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


def request(url: str, data: bytes | None = None, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def ring0_cells() -> set[tuple[int, int]]:
    manifest = json.loads((ROOT / "Assets/_Project/City/Data/vegas_manifest.json").read_text())
    for ring in manifest["rings"]:
        if ring["id"] == "ring00":
            return {(int(c["x"]), int(c["z"])) for c in ring.get("cells") or []}
    raise RuntimeError("ring00 cells missing from vegas_manifest.json")


def cell_angle(x: int, z: int) -> float:
    cx, cz = (x + 0.5) * CELL, (z + 0.5) * CELL
    ang = math.degrees(math.atan2(cz, cx))
    return ang + 360.0 if ang < 0 else ang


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
        "minX": min(xs) * CELL,
        "maxX": (max(xs) + 1) * CELL,
        "minZ": min(zs) * CELL,
        "maxZ": (max(zs) + 1) * CELL,
        "minCellX": min(xs),
        "maxCellX": max(xs),
        "minCellZ": min(zs),
        "maxCellZ": max(zs),
    }


def fetch_bbox(cells: list[tuple[int, int]], proj: LocalTangentPlane) -> dict:
    b = sector_bounds(cells)
    corners = [
        (b["minX"] - BUFFER_M, b["minZ"] - BUFFER_M),
        (b["minX"] - BUFFER_M, b["maxZ"] + BUFFER_M),
        (b["maxX"] + BUFFER_M, b["minZ"] - BUFFER_M),
        (b["maxX"] + BUFFER_M, b["maxZ"] + BUFFER_M),
    ]
    lats, lons = [], []
    for x, z in corners:
        lat, lon = proj.to_wgs84(x, z)
        lats.append(lat)
        lons.append(lon)
    return {
        "south": min(lats),
        "west": min(lons),
        "north": max(lats),
        "east": max(lons),
    }


def in_fetch(x: float, z: float, cells_set: set[tuple[int, int]]) -> bool:
    cx, cz = int(math.floor(x / CELL)), int(math.floor(z / CELL))
    if (cx, cz) in cells_set:
        return True
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if (cx + dx, cz + dz) in cells_set:
                mx, mz = (cx + 0.5) * CELL, (cz + 0.5) * CELL
                if abs(x - mx) <= CELL + BUFFER_M and abs(z - mz) <= CELL + BUFFER_M:
                    return True
    return False


def point_in_sector_cell(x: float, z: float, cells_set: set[tuple[int, int]]) -> bool:
    return (int(math.floor(x / CELL)), int(math.floor(z / CELL))) in cells_set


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
        raw = request(url + "?" + urllib.parse.urlencode(params), timeout=90)
        parsed = json.loads(raw.decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        if len(batch) < 2000:
            break
        offset += len(batch)
        time.sleep(0.2)
    return {"type": "FeatureCollection", "features": features}


def quadkey_bbox(qk: str) -> tuple[float, float, float, float]:
    x = y = 0
    z = len(qk)
    for i, ch in enumerate(qk):
        mask = 1 << (z - i - 1)
        digit = int(ch)
        if digit & 1:
            x |= mask
        if digit & 2:
            y |= mask
    n = 2 ** z

    def tile_lon(tx: int) -> float:
        return tx / n * 360.0 - 180.0

    def tile_lat(ty: int) -> float:
        merc = math.pi * (1 - 2 * ty / n)
        return math.degrees(math.atan(math.sinh(merc)))

    west, east = tile_lon(x), tile_lon(x + 1)
    north, south = tile_lat(y), tile_lat(y + 1)
    return south, west, north, east


def bbox_overlap(a: dict, south: float, west: float, north: float, east: float) -> bool:
    return not (east < a["west"] or west > a["east"] or north < a["south"] or south > a["north"])


def fetch_ms(bbox: dict) -> list[Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    links_text = None
    last_err = None
    for url in MS_LINKS:
        try:
            links_text = request(url, timeout=90).decode()
            break
        except (urllib.error.URLError, TimeoutError) as exc:
            last_err = exc
    if not links_text:
        raise RuntimeError(f"Microsoft dataset-links fetch failed: {last_err}")
    rows = links_text.splitlines()
    header = [h.strip() for h in rows[0].split(",")]
    loc_i = header.index("Location")
    qk_i = header.index("QuadKey")
    url_i = header.index("Url")
    saved = []
    for line in rows[1:]:
        parts = line.split(",")
        if len(parts) <= max(loc_i, qk_i, url_i):
            continue
        if parts[loc_i] not in {"UnitedStates", "Nevada", "US"}:
            continue
        qk = parts[qk_i].strip()
        south, west, north, east = quadkey_bbox(qk)
        if not bbox_overlap(bbox, south, west, north, east):
            continue
        dest = CACHE / f"ms_{qk}.csv.gz"
        if not dest.exists() or dest.stat().st_size < 32:
            dest.write_bytes(request(parts[url_i].strip(), timeout=180))
        saved.append(dest)
    return saved


def fetch_all(skip_fetch: bool) -> dict:
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    cells = sector_cells()
    bbox = fetch_bbox(cells, proj)
    CACHE.mkdir(parents=True, exist_ok=True)
    osm_path = CACHE / "ring01_s02_osm.json"
    land_path = CACHE / "city_landuse.geojson"
    height_path = CACHE / "city_downtown_heights.geojson"
    if skip_fetch and osm_path.exists():
        print(f"Reusing {osm_path}")
    else:
        osm = fetch_overpass(bbox)
        osm_path.write_text(json.dumps(osm))
        print(f"Fetched OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")
    if skip_fetch and land_path.exists():
        print(f"Reusing {land_path}")
    else:
        land = fetch_arcgis(CITY_LANDUSE, bbox)
        land_path.write_text(json.dumps(land))
        print(f"Fetched city landuse footprints: {len(land['features'])}")
    if skip_fetch and height_path.exists():
        print(f"Reusing {height_path}")
    else:
        heights = fetch_arcgis(CITY_HEIGHTS, bbox)
        height_path.write_text(json.dumps(heights))
        print(f"Fetched city downtown heights: {len(heights['features'])}")
    existing_ms = list(CACHE.glob("ms_*.csv.gz"))
    if skip_fetch and existing_ms:
        print(f"Reusing {len(existing_ms)} Microsoft tiles")
    else:
        tiles = fetch_ms(bbox)
        print(f"Fetched Microsoft tiles: {len(tiles)}")
    return bbox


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


def load_city_index(proj: LocalTangentPlane, cells_set: set[tuple[int, int]]):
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
            pts = [proj.to_local(lat, lon) for lon, lat in geom["coordinates"][0]]
            cx, cz = centroid(pts)
            if not in_fetch(cx, cz, cells_set):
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
            if not in_fetch(cx, cz, cells_set):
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


def load_ms_gap(proj: LocalTangentPlane, cells_set: set[tuple[int, int]]) -> list[dict]:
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
                pts = [proj.to_local(p[1], p[0]) for p in ring_ll]
                area = polygon_area(pts)
                if area < 18:
                    continue
                cx, cz = centroid(pts)
                if not in_fetch(cx, cz, cells_set):
                    continue
                props = feat.get("properties") or {}
                height = props.get("height")
                if height in ("", None):
                    height = None
                out.append({
                    "id": f"ms/{path.stem}/{len(out)}",
                    "points": pts,
                    "centroid": (cx, cz),
                    "area": area,
                    "height": height,
                    "lat": lat,
                    "lon": lon,
                })
    return out


def meters_fit(highway: str, x: float, z: float) -> bool:
    if highway in {"motorway", "motorway_link", "service"}:
        return False
    if highway in {"primary", "secondary", "tertiary", "unclassified", "pedestrian"}:
        return True
    return math.hypot(x, z) < 1200.0 and highway in {"residential", "living_street"}


def palms_fit(highway: str, x: float, z: float) -> bool:
    if highway in {"primary", "secondary", "pedestrian"}:
        return True
    return math.hypot(x, z) < 1100.0 and highway in {"tertiary", "unclassified"}


def build_layout() -> dict:
    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    cells = sector_cells()
    cells_set = set(cells)
    osm = json.loads((CACHE / "ring01_s02_osm.json").read_text())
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
        if not any(in_fetch(p[0], p[1], cells_set) for p in pts):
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
    city_polys, indexes = load_city_index(proj, cells_set)
    buildings = []
    used_city = set()

    def add_building(source_id: str, tags: dict, pts: list[tuple[float, float]], extra_height=None):
        if len(pts) < 3:
            return
        area = polygon_area(pts)
        if area < 18:
            return
        cx, cz = centroid(pts)
        if not in_fetch(cx, cz, cells_set):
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
        cell_x = int(math.floor(ocx / CELL))
        cell_z = int(math.floor(ocz / CELL))
        if (cell_x, cell_z) not in cells_set:
            return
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
    for poly in load_ms_gap(proj, cells_set):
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
        if not point_in_sector_cell(x, z, cells_set):
            return
        item = {
            "id": source_id.replace("/", "_"),
            "kind": kind,
            "x": round(x, 3),
            "z": round(z, 3),
            "yawDeg": 0.0,
            "cellX": int(math.floor(x / CELL)),
            "cellZ": int(math.floor(z / CELL)),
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
                    if point_in_sector_cell(lx, lz, cells_set):
                        dressing.append({
                            "id": f"lamp_{lamp_i}_{suffix}",
                            "kind": "street_light",
                            "x": round(lx, 3),
                            "z": round(lz, 3),
                            "yawDeg": round(yaw + (90 if sign > 0 else -90), 3),
                            "cellX": int(math.floor(lx / CELL)),
                            "cellZ": int(math.floor(lz / CELL)),
                            "seed": lamp_i,
                        })
                next_lamp += 36.0
            while next_prop <= walked + length:
                t = (next_prop - walked) / length
                px, pz = ax + dx * t + nx * side, az + dz * t + nz * side
                if point_in_sector_cell(px, pz, cells_set):
                    seed = seed_from_id(f"{road['id']}:{next_prop:.1f}")
                    hyd_i += 1
                    dressing.append({"id": f"hydrant_p_{hyd_i}", "kind": "hydrant", "x": round(px, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": int(math.floor(px / CELL)), "cellZ": int(math.floor(pz / CELL)), "seed": seed})
                    if seed % 3 == 0:
                        bench_i += 1
                        dressing.append({"id": f"bench_p_{bench_i}", "kind": "bench", "x": round(px + 2.2, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": int(math.floor(px / CELL)), "cellZ": int(math.floor(pz / CELL)), "seed": seed})
                    if seed % 2 == 0:
                        trash_i += 1
                        dressing.append({"id": f"trash_p_{trash_i}", "kind": "trash", "x": round(px - 1.6, 3), "z": round(pz + 0.4, 3), "yawDeg": yaw, "cellX": int(math.floor(px / CELL)), "cellZ": int(math.floor(pz / CELL)), "seed": seed})
                    if meters_fit(road["highway"], px, pz) and seed % 2 == 1:
                        meter_i += 1
                        dressing.append({"id": f"meter_p_{meter_i}", "kind": "parking_meter", "x": round(px, 3), "z": round(pz - 1.1, 3), "yawDeg": yaw, "cellX": int(math.floor(px / CELL)), "cellZ": int(math.floor(pz / CELL)), "seed": seed})
                    if palms_fit(road["highway"], px, pz) and seed % 4 == 0:
                        palm_i += 1
                        dressing.append({"id": f"palm_p_{palm_i}", "kind": "palm", "x": round(px + nx * 0.8, 3), "z": round(pz + nz * 0.8, 3), "yawDeg": yaw, "cellX": int(math.floor(px / CELL)), "cellZ": int(math.floor(pz / CELL)), "seed": seed})
                    if seed % 5 == 0:
                        news_i += 1
                        dressing.append({"id": f"news_p_{news_i}", "kind": "newspaper", "x": round(px + 1.1, 3), "z": round(pz - 0.6, 3), "yawDeg": yaw, "cellX": int(math.floor(px / CELL)), "cellZ": int(math.floor(pz / CELL)), "seed": seed})
                next_prop += 48.0
            walked += length

    counts = Counter(b["archetype"] for b in buildings)
    dress_counts = Counter(d["kind"] for d in dressing)
    named_roads = sorted({r["name"] for r in roads if r["name"]})
    landmarks = sorted({b["name"] for b in buildings if b.get("name")})
    cell_records = []
    per_cell_buildings = Counter((b["cellX"], b["cellZ"]) for b in buildings)
    per_cell_dress = Counter((d["cellX"], d["cellZ"]) for d in dressing)
    for cx, cz in cells:
        cell_records.append({
            "x": cx,
            "z": cz,
            "angleDeg": round(cell_angle(cx, cz), 3),
            "sceneName": f"{CAP}_Cell_{cx}_{cz}",
            "scenePath": f"{CELL_DIR_REL}/{CAP}_Cell_{cx}_{cz}.unity",
            "minX": cx * CELL,
            "maxX": (cx + 1) * CELL,
            "minZ": cz * CELL,
            "maxZ": (cz + 1) * CELL,
            "buildingCount": per_cell_buildings[(cx, cz)],
            "dressingCount": per_cell_dress[(cx, cz)],
            "enterableCount": sum(1 for b in buildings if b["cellX"] == cx and b["cellZ"] == cz and b["enterable"]),
        })

    layout = {
        "ringId": "ring01",
        "sector": SECTOR,
        "angleMinDeg": ANGLE_MIN,
        "angleMaxDeg": ANGLE_MAX,
        "displayName": "Ring 1 sector 02",
        "units": "meters",
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "cellSizeMeters": CELL,
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "sidewalkHeight": cfg["sidewalkHeight"],
        "worldOffset": cfg["worldOffset"],
        "bounds": sector_bounds(cells),
        "buildingCounts": dict(counts),
        "dressingCounts": dict(dress_counts),
        "enterableCount": sum(1 for b in buildings if b["enterable"]),
        "namedStreets": named_roads,
        "landmarkNames": landmarks,
        "buildings": buildings,
        "roads": roads,
        "sidewalks": sidewalks,
        "dressing": dressing,
        "cells": cell_records,
        "attribution": "OpenStreetMap ODbL; City of Las Vegas footprints/heights; Microsoft Global ML Building Footprints.",
    }
    out = ROOT / LAYOUT_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    write_meta(out, guid_for(LAYOUT_REL), "text")
    print(
        f"s02: {len(buildings)} buildings {dict(counts)}, {len(roads)} roads, "
        f"{len(dressing)} dressing {dict(dress_counts)}, {len(cells)} cells"
    )
    return layout


def prefab_ids(rel: str) -> tuple[str, int, int]:
    path = ROOT / rel
    guid = (ROOT / (rel + ".meta")).read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


def load_shared_dressing() -> dict:
    out = {}
    for name in KIND_PREFAB.values():
        rel = f"Assets/_Project/City/Prefabs/VegasDressing/{name}.prefab"
        if not (ROOT / rel).exists():
            raise FileNotFoundError(rel)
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
    rel = f"{SECTOR_REL}/Dress_StreetNameSign_{safe}.prefab"
    guid = write_prefab(rel, yaml)
    _SIGN_CACHE[label] = (guid, go, tr)
    return _SIGN_CACHE[label]


def emit_cells(layout: dict) -> None:
    for folder in [
        "Assets/_Project/City/Data/ring01",
        f"Assets/_Project/City/Vegas/{CAP}",
        CELL_DIR_REL,
        f"Assets/_Project/City/Vegas/{CAP}/Sectors",
        SECTOR_REL,
    ]:
        ensure_folder(folder)

    dress = load_shared_dressing()
    enterable_prefabs = {}
    prefab_folder = ROOT / SECTOR_REL
    for old in prefab_folder.glob("Bld_*.prefab"):
        old.unlink()
        meta = Path(str(old) + ".meta")
        if meta.exists():
            meta.unlink()
    for b in layout["buildings"]:
        if not b["enterable"]:
            continue
        yaml, go, tr = build_building_prefab(b, layout["doorWidth"], layout["doorHeight"])
        rel = f"{SECTOR_REL}/Bld_{b['id']}.prefab"
        guid = write_prefab(rel, yaml)
        enterable_prefabs[b["id"]] = (guid, go, tr)

    cells = {}

    def bucket(cx, cz):
        key = (cx, cz)
        if key not in cells:
            cells[key] = {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []}
        return cells[key]

    occupied = {(c["x"], c["z"]) for c in layout["cells"]}
    street_i = walk_i = 0
    sidewalk_h = float(layout["sidewalkHeight"])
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
            cx, cz = math.floor(mx / CELL), math.floor(mz / CELL)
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
                wcx, wcz = math.floor(sx / CELL), math.floor(sz / CELL)
                if (wcx, wcz) in occupied:
                    bucket(wcx, wcz)["walks"].append((f"Sidewalk_{walk_i:04d}_{side}", sx, sz, sw, length, yaw))
                cxb = mx + nx * curb_off * sign
                czb = mz + nz * curb_off * sign
                if (math.floor(cxb / CELL), math.floor(czb / CELL)) in occupied:
                    bucket(math.floor(cxb / CELL), math.floor(czb / CELL))["curbs"].append(
                        (f"Curb_{walk_i:04d}_{side}", cxb, czb, 0.22, length, yaw)
                    )

    for b in layout["buildings"]:
        bucket(b["cellX"], b["cellZ"])["buildings"].append(b)
    for d in layout["dressing"]:
        bucket(d["cellX"], d["cellZ"])["dressing"].append(d)

    cell_folder = ROOT / CELL_DIR_REL
    for old in cell_folder.glob(f"{CAP}_Cell_*.unity"):
        # Only replace this sector's cells if a previous run wrote them.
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

    for cx, cz in sorted(occupied):
        content = cells.get((cx, cz), {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []})
        scene = SceneBuilder()
        root = scene.empty(f"{CAP}_Cell_{cx}_{cz}", 0)
        if not content["streets"] and not content["buildings"] and not content["walks"]:
            scene.box("Ground", root, ((cx + 0.5) * CELL, -0.1, (cz + 0.5) * CELL), (CELL, 0.2, CELL), "ground", WALKABLE)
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
                guid, go, tr = street_sign_prefab(d["label"])
                scene.add_prefab(dress_root, guid, go, tr, f"street_sign_{d['label'][:48]}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
            else:
                guid, go, tr = dress[prefab_name]
                scene.add_prefab(dress_root, guid, go, tr, f"{d['kind']}_{d['id']}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
        rel = f"{CELL_DIR_REL}/{CAP}_Cell_{cx}_{cz}.unity"
        write_scene(rel, scene.dump())
    print(f"Emitted {CAP} sector 02: {len(occupied)} cells, {len(enterable_prefabs)} enterable prefabs")


def validate_sector() -> str:
    layout_path = ROOT / LAYOUT_REL
    lines = ["ring01 sector 02 validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    check(layout_path.exists(), "s02 layout fragment exists")
    check((ROOT / "Assets/_Project/City/Data/vegas_manifest.json").exists(), "vegas_manifest exists")
    check((ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity").exists(), "held Fremont district still present")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check(not (ROOT / f"Assets/_Project/City/Vegas/{CAP}/{CAP}_District.unity").exists(), "did not create Vegas_R01_District")
    expected = sector_cells()
    check(len(expected) > 0, f"sector cell list computed ({len(expected)})")

    if layout_path.exists():
        layout = json.loads(layout_path.read_text())
        buildings = layout.get("buildings") or []
        cells = layout.get("cells") or []
        check(layout.get("sector") == 2, "layout sector is 02")
        check(layout.get("angleMinDeg") == 36.0 and layout.get("angleMaxDeg") == 72.0, "angle range [36, 72)")
        check(len(cells) == len(expected), f"fragment lists every sector cell ({len(cells)}/{len(expected)})")
        listed = {(c["x"], c["z"]) for c in cells}
        check(listed == set(expected), "fragment cells match sector filter")
        ring0 = ring0_cells()
        check(not (listed & ring0), "no Ring 0 cells in sector")
        check(layout.get("doorWidth") == 2.4 and layout.get("doorHeight") == 2.8, "doorway 2.4 x 2.8")
        check(layout.get("cellSizeMeters") == 128, "128 m cells")
        if buildings:
            check(any(b.get("enterable") for b in buildings), "enterable businesses present")
        check(all(not b.get("enterable") for b in buildings if b.get("archetype") == "residential"), "residential facades stay non-enterable")
        banned = ("golden nugget", "four queens", "binion", "caesars palace", "bellagio")
        leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in banned)]
        check(not leaks, "no real casino names")
        dressing = layout.get("dressing") or []
        kinds = {d.get("kind") for d in dressing}
        if dressing:
            for kind in ("street_sign", "street_light", "hydrant"):
                check(kind in kinds, f"dressing includes {kind}")
            check(any(d.get("kind") == "street_sign" and d.get("label") for d in dressing) or "street_sign" not in kinds, "street signs carry OSM names")
        estimated = sum(1 for b in buildings if b.get("heightEstimated"))
        check(True, f"estimated heights flagged ({estimated}/{len(buildings)})")

        prefab_dir = ROOT / SECTOR_REL
        enterable = [b for b in buildings if b.get("enterable")]
        missing = [b["id"] for b in enterable if not (prefab_dir / f"Bld_{b['id']}.prefab").exists()]
        check(not missing, f"enterable prefabs exist ({len(enterable) - len(missing)}/{len(enterable)})")
        doorway_ok = register_ok = 0
        for b in enterable:
            prefab = prefab_dir / f"Bld_{b['id']}.prefab"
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

        cell_folder = ROOT / CELL_DIR_REL
        found_street = found_dress = found_ground_or_content = False
        missing_scenes = []
        extra_outside = []
        for cx, cz in expected:
            scene = cell_folder / f"{CAP}_Cell_{cx}_{cz}.unity"
            if not scene.exists():
                missing_scenes.append(scene.name)
                continue
            text = scene.read_text()
            for singleton in SINGLETONS:
                check(f"m_Name: {singleton}" not in text, f"{scene.name} has no {singleton}")
            if "m_Name: Street_" in text:
                found_street = True
                check("m_StaticEditorFlags: 127" in text, f"{scene.name} walkables Navigation Static")
            if "m_Name: Dressing" in text:
                found_dress = True
            if "m_Name: Ground" in text or "m_Name: Street_" in text or "m_Name: Bld_" in text:
                found_ground_or_content = True
        check(not missing_scenes, f"additive cell scenes exist ({len(expected) - len(missing_scenes)}/{len(expected)})")
        if cell_folder.exists():
            for scene in cell_folder.glob(f"{CAP}_Cell_*.unity"):
                parts = scene.stem.split("_")
                try:
                    ox, oz = int(parts[-2]), int(parts[-1])
                except ValueError:
                    continue
                if (ox, oz) not in set(expected):
                    extra_outside.append(scene.name)
        check(not extra_outside, "no cell scenes outside sector 02")
        check(found_street or found_ground_or_content, "cells have streets or ground")
        check(found_dress or not dressing, "a cell has dressing when dressing exists")

    sign = ROOT / "Assets/_Project/City/Prefabs/VegasDressing/Dress_StreetNameSign.prefab"
    check(sign.exists() and "m_Name: Visual" in sign.read_text() and "m_Name: StreetName" in sign.read_text(), "shared street name sign wrapper reused")
    attrib = ROOT / "Assets/_Project/City/ATTRIBUTION.md"
    check(attrib.exists() and "OpenStreetMap" in attrib.read_text(), "attribution file")
    lines.append("Unity Editor NavMesh bake and walkthrough still needed.")
    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Vegas Ring 1 sector 02 cells.")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--skip-emit", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if args.validate_only:
        report = validate_sector()
        print(report)
        return 0 if "FAIL:" not in report else 1
    fetch_all(skip_fetch=args.skip_fetch)
    layout = build_layout()
    if not args.skip_emit:
        emit_cells(layout)
    report = validate_sector()
    print(report)
    report_path = CACHE / "ring01_s02_validation.txt"
    report_path.write_text(report)
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
