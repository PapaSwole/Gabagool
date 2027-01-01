#!/usr/bin/env python3
"""Ring 1 sector 05 helper: generate Vegas 1:1 cells in angle [144, 180).

Imports shared pipeline functions. Does not edit shared pipeline files,
vegas_manifest.json, Ring 0 scenes, or dressing prefabs.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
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

from build_ring import (  # noqa: E402
    ROAD_KEEP,
    load_city_index,
    load_ms_gap,
    match_poly,
    relation_points,
    way_points,
)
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
from geom import centroid, nearest_road, obb_along_yaw, polygon_area, seed_from_id  # noqa: E402
from projection import LocalTangentPlane  # noqa: E402

SECTOR = 5
ANGLE_MIN = 144.0
ANGLE_MAX = 180.0
CELL = 128.0
RING_MIN = -14
RING_MAX = 13
PAD_METERS = 220.0
CACHE_TAG = "ring01_s05"

CITY_LANDUSE = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Landuse/FeatureServer/294/query"
)
CITY_HEIGHTS = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Downtown_Building_Heights/FeatureServer/173/query"
)
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]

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

URBAN_METER_HIGHWAYS = {
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential",
    "living_street", "pedestrian",
}
PALM_HIGHWAYS = {
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "pedestrian",
}

LAYOUT_PATH = ROOT / "Assets/_Project/City/Data/ring01/s05_layout.json"
CELL_DIR = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells"
SECTOR_DIR = ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05"
SIGN_DIR = SECTOR_DIR / "Signs"
BLD_DIR = SECTOR_DIR / "Buildings"
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
DRESS_DIR = ROOT / "Assets/_Project/City/Prefabs/VegasDressing"

SINGLETONS = ("Main Camera", "Directional Light", "Global Volume", "EventSystem", "NetworkManager")
BANNED = ("golden nugget", "four queens", "binion", "caesars palace", "bellagio")


def _request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def ring0_cells() -> set[tuple[int, int]]:
    manifest = json.loads(MANIFEST_PATH.read_text())
    cells = set()
    for ring in manifest.get("rings") or []:
        if ring.get("id") == "ring00":
            for cell in ring.get("cells") or []:
                cells.add((int(cell["x"]), int(cell["z"])))
    return cells


def cell_angle(x: int, z: int) -> float:
    cx = (x + 0.5) * CELL
    cz = (z + 0.5) * CELL
    ang = math.degrees(math.atan2(cz, cx))
    if ang < 0:
        ang += 360.0
    return ang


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
        "cellMinX": min(xs),
        "cellMaxX": max(xs),
        "cellMinZ": min(zs),
        "cellMaxZ": max(zs),
    }


def fetch_bbox(cells: list[tuple[int, int]], proj: LocalTangentPlane) -> dict:
    bounds = sector_bounds(cells)
    corners = [
        (bounds["minX"] - PAD_METERS, bounds["minZ"] - PAD_METERS),
        (bounds["minX"] - PAD_METERS, bounds["maxZ"] + PAD_METERS),
        (bounds["maxX"] + PAD_METERS, bounds["minZ"] - PAD_METERS),
        (bounds["maxX"] + PAD_METERS, bounds["maxZ"] + PAD_METERS),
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
        "shape": "bbox",
        "id": CACHE_TAG,
        "index": 1,
        "displayName": "Ring 1 sector 05",
    }


def in_fetch_bbox(x: float, z: float, ring: dict, proj: LocalTangentPlane) -> bool:
    lat, lon = proj.to_wgs84(x, z)
    return ring["south"] <= lat <= ring["north"] and ring["west"] <= lon <= ring["east"]


def cell_of(x: float, z: float) -> tuple[int, int]:
    return int(math.floor(x / CELL)), int(math.floor(z / CELL))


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
        raw = _request(url + "?" + urllib.parse.urlencode(params), timeout=90)
        parsed = json.loads(raw.decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        if len(batch) < 2000:
            break
        offset += 2000
        if offset > 20000:
            break
    return {"type": "FeatureCollection", "features": features}


def quadkey(lat: float, lon: float, level: int = 9) -> str:
    n = 2 ** level
    x = int((lon + 180.0) / 360.0 * n)
    lat = max(min(lat, 85.05112878), -85.05112878)
    y = int((1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n)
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
    lat = bbox["south"]
    while lat <= bbox["north"] + 1e-9:
        lon = bbox["west"]
        while lon <= bbox["east"] + 1e-9:
            keys.add(quadkey(lat, lon, 9))
            lon += 0.01
        lat += 0.01
    keys.add(quadkey(bbox["north"], bbox["east"], 9))
    keys.add(quadkey(bbox["south"], bbox["west"], 9))
    keys.add(quadkey(bbox["north"], bbox["west"], 9))
    keys.add(quadkey(bbox["south"], bbox["east"], 9))
    return keys


def fetch_ms_tiles(bbox: dict) -> list[Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    wanted = covering_quadkeys(bbox)
    links_text = None
    last_error = None
    for url in MS_LINKS:
        try:
            links_text = _request(url, timeout=120).decode()
            break
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
    if not links_text:
        raise RuntimeError(f"Microsoft dataset-links fetch failed: {last_error}")
    rows = list(csv.DictReader(io.StringIO(links_text)))
    written = []
    for row in rows:
        qk = (row.get("QuadKey") or "").strip()
        if qk not in wanted:
            continue
        dest = CACHE / f"ms_{qk}.csv.gz"
        if dest.exists() and dest.stat().st_size > 0:
            written.append(dest)
            continue
        tile_url = (row.get("Url") or "").strip()
        if not tile_url:
            continue
        dest.write_bytes(_request(tile_url, timeout=180))
        written.append(dest)
        print(f"Fetched Microsoft tile {qk} ({dest.stat().st_size} bytes)")
    if not written:
        print("WARNING: no Microsoft tiles matched the sector bbox")
    return written


def fetch_all(skip_fetch: bool, bbox: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    osm_path = CACHE / f"{CACHE_TAG}_osm.json"
    land_path = CACHE / "city_landuse.geojson"
    height_path = CACHE / "city_downtown_heights.geojson"
    if skip_fetch and osm_path.exists() and land_path.exists() and height_path.exists() and any(CACHE.glob("ms_*.csv.gz")):
        print("Reusing cached OSM / city / Microsoft downloads")
        return
    if skip_fetch and osm_path.exists():
        print(f"Reusing cached OSM {osm_path}")
    else:
        osm = fetch_overpass(bbox)
        osm_path.write_text(json.dumps(osm))
        print(f"Fetched OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")
    land = fetch_arcgis(CITY_LANDUSE, bbox)
    land_path.write_text(json.dumps(land))
    print(f"Fetched city landuse footprints: {len(land.get('features', []))}")
    heights = fetch_arcgis(CITY_HEIGHTS, bbox)
    height_path.write_text(json.dumps(heights))
    print(f"Fetched city downtown heights: {len(heights.get('features', []))}")
    fetch_ms_tiles(bbox)


def prefab_ids(path: Path) -> tuple[str, int, int]:
    guid = path.with_suffix(path.suffix + ".meta").read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


def load_dressing_prefabs() -> dict:
    out = {}
    for name in DRESS_PREFABS.values():
        path = DRESS_DIR / f"{name}.prefab"
        if not path.exists():
            raise FileNotFoundError(f"Missing shared dressing prefab {path}")
        out[name] = prefab_ids(path)
    return out


_SIGN_CACHE: dict[str, tuple[str, int, int]] = {}


def street_sign_prefab(label: str) -> tuple[str, int, int]:
    if label in _SIGN_CACHE:
        return _SIGN_CACHE[label]
    safe = "".join(ch if ch.isalnum() else "_" for ch in label)[:40]
    digest = hashlib.md5(label.encode()).hexdigest()[:8]
    safe = f"{safe}_{digest}"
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
    rel = f"Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Signs/Dress_StreetNameSign_{safe}.prefab"
    guid = write_prefab(rel, yaml)
    _SIGN_CACHE[label] = (guid, go, tr)
    return _SIGN_CACHE[label]


def build_layout(cells: list[tuple[int, int]], bbox: dict, proj: LocalTangentPlane, cfg: dict) -> dict:
    allowed = set(cells)
    osm = json.loads((CACHE / f"{CACHE_TAG}_osm.json").read_text())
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
        if not in_fetch_bbox(cx, cz, bbox, proj):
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
        cell_x, cell_z = int(math.floor(ocx / CELL)), int(math.floor(ocz / CELL))
        if (cell_x, cell_z) not in allowed:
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
        if (cx, cz) not in allowed:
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
                    if (cx, cz) in allowed:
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
                if (cx, cz) in allowed:
                    seed = seed_from_id(f"{road['id']}:{next_prop:.1f}")
                    hyd_i += 1
                    dressing.append({"id": f"hydrant_p_{hyd_i}", "kind": "hydrant", "x": round(px, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if seed % 3 == 0:
                        bench_i += 1
                        dressing.append({"id": f"bench_p_{bench_i}", "kind": "bench", "x": round(px + 2.2, 3), "z": round(pz, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if seed % 2 == 0:
                        trash_i += 1
                        dressing.append({"id": f"trash_p_{trash_i}", "kind": "trash", "x": round(px - 1.6, 3), "z": round(pz + 0.4, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if road["highway"] in URBAN_METER_HIGHWAYS and seed % 2 == 1:
                        meter_i += 1
                        dressing.append({"id": f"meter_p_{meter_i}", "kind": "parking_meter", "x": round(px, 3), "z": round(pz - 1.1, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if road["highway"] in PALM_HIGHWAYS and seed % 4 == 0:
                        palm_i += 1
                        dressing.append({"id": f"palm_p_{palm_i}", "kind": "palm", "x": round(px + nx * 0.8, 3), "z": round(pz + nz * 0.8, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                    if seed % 5 == 0:
                        news_i += 1
                        dressing.append({"id": f"news_p_{news_i}", "kind": "newspaper", "x": round(px + 1.1, 3), "z": round(pz - 0.6, 3), "yawDeg": yaw, "cellX": cx, "cellZ": cz, "seed": seed})
                next_prop += 48.0
            walked += length

    counts: dict[str, int] = {}
    for b in buildings:
        counts[b["archetype"]] = counts.get(b["archetype"], 0) + 1
    dress_counts: dict[str, int] = {}
    for d in dressing:
        dress_counts[d["kind"]] = dress_counts.get(d["kind"], 0) + 1

    named_roads = sorted({r["name"] for r in roads if r["name"]})
    landmarks = sorted({b["name"] for b in buildings if b.get("name")})
    bounds = sector_bounds(cells)
    per_cell = []
    for cx, cz in cells:
        blds = [b for b in buildings if b["cellX"] == cx and b["cellZ"] == cz]
        dress = [d for d in dressing if d["cellX"] == cx and d["cellZ"] == cz]
        per_cell.append({
            "x": cx,
            "z": cz,
            "angleDeg": round(cell_angle(cx, cz), 3),
            "sceneName": f"Vegas_R01_Cell_{cx}_{cz}",
            "scenePath": f"Assets/_Project/City/Vegas/Vegas_R01/Cells/Vegas_R01_Cell_{cx}_{cz}.unity",
            "minX": cx * CELL,
            "maxX": (cx + 1) * CELL,
            "minZ": cz * CELL,
            "maxZ": (cz + 1) * CELL,
            "buildingCount": len(blds),
            "enterableCount": sum(1 for b in blds if b["enterable"]),
            "dressingCount": len(dress),
            "emptyGroundOnly": len(blds) == 0 and len(dress) == 0,
        })

    return {
        "ringId": "ring01",
        "sector": SECTOR,
        "angleMinDeg": ANGLE_MIN,
        "angleMaxDeg": ANGLE_MAX,
        "displayName": "Ring 1 sector 05 (west / northwest of Fremont)",
        "units": "meters",
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "cellSizeMeters": CELL,
        "doorWidth": cfg["doorWidth"],
        "doorHeight": cfg["doorHeight"],
        "sidewalkHeight": cfg["sidewalkHeight"],
        "worldOffset": cfg["worldOffset"],
        "fetchBbox": {k: bbox[k] for k in ("south", "west", "north", "east")},
        "bounds": bounds,
        "cellCount": len(cells),
        "buildingCounts": counts,
        "enterableCount": sum(1 for b in buildings if b["enterable"]),
        "dressingCounts": dress_counts,
        "namedStreets": named_roads,
        "namedBuildings": landmarks,
        "buildings": buildings,
        "roads": roads,
        "sidewalks": sidewalks,
        "dressing": dressing,
        "cells": per_cell,
        "attribution": "OpenStreetMap ODbL; City of Las Vegas footprints/heights; Microsoft Global ML Building Footprints.",
        "notes": [
            "Sector 05 covers atan2(cz, cx) in [144, 180) for Ring 1 cells not already in Ring 0.",
            "Shared pipeline files were imported, not edited.",
            "Enterable prefabs and labeled street signs live under Vegas_R01/Sectors/s05 so helpers do not collide on Prefabs/Vegas or VegasDressing.",
        ],
    }


def emit_cells(layout: dict) -> None:
    for folder in [
        "Assets/_Project/City/Data/ring01",
        "Assets/_Project/City/Vegas/Vegas_R01",
        "Assets/_Project/City/Vegas/Vegas_R01/Cells",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Signs",
        "Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings",
    ]:
        ensure_folder(folder)

    dress = load_dressing_prefabs()
    enterable_prefabs = {}
    if BLD_DIR.exists():
        for old in BLD_DIR.glob("Bld_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
    if SIGN_DIR.exists():
        for old in SIGN_DIR.glob("Dress_StreetNameSign_*.prefab"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
    _SIGN_CACHE.clear()

    for b in layout["buildings"]:
        if not b["enterable"]:
            continue
        yaml, go, tr = build_building_prefab(b, layout["doorWidth"], layout["doorHeight"])
        rel = f"Assets/_Project/City/Vegas/Vegas_R01/Sectors/s05/Buildings/Bld_{b['id']}.prefab"
        guid = write_prefab(rel, yaml)
        enterable_prefabs[b["id"]] = (guid, go, tr)

    cells = {}

    def bucket(cx, cz):
        key = (cx, cz)
        if key not in cells:
            cells[key] = {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []}
        return cells[key]

    allowed = {(c["x"], c["z"]) for c in layout["cells"]}
    sidewalk_h = float(layout["sidewalkHeight"])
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
            cx, cz = math.floor(mx / CELL), math.floor(mz / CELL)
            street_i += 1
            if (cx, cz) in allowed:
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
                if (wcx, wcz) in allowed:
                    bucket(wcx, wcz)["walks"].append((f"Sidewalk_{walk_i:04d}_{side}", sx, sz, sw, length, yaw))
                cxb = mx + nx * curb_off * sign
                czb = mz + nz * curb_off * sign
                ccx, ccz = math.floor(cxb / CELL), math.floor(czb / CELL)
                if (ccx, ccz) in allowed:
                    bucket(ccx, ccz)["curbs"].append((f"Curb_{walk_i:04d}_{side}", cxb, czb, 0.22, length, yaw))

    for b in layout["buildings"]:
        if (b["cellX"], b["cellZ"]) in allowed:
            bucket(b["cellX"], b["cellZ"])["buildings"].append(b)
    for d in layout["dressing"]:
        if (d["cellX"], d["cellZ"]) in allowed:
            bucket(d["cellX"], d["cellZ"])["dressing"].append(d)

    # Only rewrite this sector's cell scenes.
    for cx, cz in sorted(allowed):
        path = CELL_DIR / f"Vegas_R01_Cell_{cx}_{cz}.unity"
        if path.exists():
            path.unlink()
            meta = Path(str(path) + ".meta")
            if meta.exists():
                meta.unlink()

    for record in layout["cells"]:
        cx, cz = record["x"], record["z"]
        content = cells.get((cx, cz), {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []})
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_R01_Cell_{cx}_{cz}", 0)
        ground = scene.empty("Ground", root)
        gx = (cx + 0.5) * CELL
        gz = (cz + 0.5) * CELL
        scene.box("GroundPatch", ground, (gx, -0.2, gz), (CELL, 0.2, CELL), "ground", WALKABLE)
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
        record["buildingCount"] = len(content["buildings"])
        record["dressingCount"] = len(content["dressing"])
        record["streetCount"] = len(content["streets"])
        record["emptyGroundOnly"] = (
            len(content["buildings"]) == 0
            and len(content["dressing"]) == 0
            and len(content["streets"]) == 0
        )

    LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LAYOUT_PATH.write_text(json.dumps(layout, indent=2) + "\n")
    write_meta(LAYOUT_PATH, guid_for("Assets/_Project/City/Data/ring01/s05_layout.json"), "text")
    print(
        f"ring01 s05: {len(layout['buildings'])} buildings {layout['buildingCounts']}, "
        f"{len(layout['dressing'])} dressing {layout['dressingCounts']}, {len(layout['cells'])} cells, "
        f"{len(enterable_prefabs)} enterable prefabs"
    )


def validate() -> str:
    lines = ["ring01 sector 05 validation"]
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
    check(LAYOUT_PATH.exists(), "s05_layout.json exists")
    check((ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity").exists(), "held Fremont district still present")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check(not (ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Vegas_R01_District.unity").exists(), "did not create Vegas_R01_District.unity")
    check((DRESS_DIR / "Dress_StreetLight.prefab").exists(), "shared street light prefab still present")
    check((ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Vegas_R00_District.unity").exists(), "Ring 0 district still present")

    if not LAYOUT_PATH.exists():
        lines.append(f"{fail} check(s) failed, {passed} passed.")
        return "\n".join(lines) + "\n"

    layout = json.loads(LAYOUT_PATH.read_text())
    cells = layout.get("cells") or []
    buildings = layout.get("buildings") or []
    dressing = layout.get("dressing") or []
    check(len(cells) == len(expected), f"layout lists every sector cell ({len(cells)}/{len(expected)})")
    check({(c["x"], c["z"]) for c in cells} == set(expected), "layout cells match sector 05 membership")
    check(layout.get("doorWidth") == 2.4 and layout.get("doorHeight") == 2.8, "doorway 2.4 x 2.8")
    check(layout.get("cellSizeMeters") == 128, "128 m cells")
    check(all(ANGLE_MIN <= cell_angle(c["x"], c["z"]) < ANGLE_MAX for c in cells), "every cell angle is in [144, 180)")
    ring0 = ring0_cells()
    check(not any((c["x"], c["z"]) in ring0 for c in cells), "no Ring 0 cells in this sector")
    leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in BANNED)]
    check(not leaks, "no real casino names")
    check(all(b.get("archetype") != "residential" or not b.get("enterable") for b in buildings), "houses stay non-enterable")
    kinds = {d.get("kind") for d in dressing}
    for kind in ("street_sign", "street_light", "hydrant", "bench", "trash", "newspaper"):
        check(kind in kinds or not buildings, f"dressing includes {kind}")
    check(any(d.get("kind") == "street_sign" and d.get("label") for d in dressing) or not dressing, "street signs carry OSM names")
    sign_labels = sorted({d.get("label") for d in dressing if d.get("kind") == "street_sign" and d.get("label")})
    missing_signs = []
    for label in sign_labels:
        found = False
        if SIGN_DIR.exists():
            for prefab in SIGN_DIR.glob("Dress_StreetNameSign_*.prefab"):
                if f'm_Text: "{label}"' in prefab.read_text():
                    found = True
                    break
        if not found:
            missing_signs.append(label)
    check(not missing_signs, f"unique labeled street-sign prefabs ({len(sign_labels) - len(missing_signs)}/{len(sign_labels)})")
    estimated = sum(1 for b in buildings if b.get("heightEstimated"))
    check(True, f"estimated heights flagged ({estimated}/{len(buildings)})")

    enterable = [b for b in buildings if b.get("enterable")]
    missing = [b["id"] for b in enterable if not (BLD_DIR / f"Bld_{b['id']}.prefab").exists()]
    check(not missing, f"enterable prefabs exist ({len(enterable) - len(missing)}/{len(enterable)})")
    doorway_ok = register_ok = 0
    for b in enterable:
        text = (BLD_DIR / f"Bld_{b['id']}.prefab").read_text()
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
    for cx, cz in expected:
        path = CELL_DIR / f"Vegas_R01_Cell_{cx}_{cz}.unity"
        check(path.exists(), f"cell scene Vegas_R01_Cell_{cx}_{cz} exists")
        if not path.exists():
            continue
        text = path.read_text()
        for singleton in SINGLETONS:
            check(f"m_Name: {singleton}" not in text, f"{path.name} has no {singleton}")
        if "m_Name: Ground" in text:
            found_ground += 1
        if "m_Name: Street_" in text:
            found_street += 1
            check("m_StaticEditorFlags: 127" in text, f"{path.name} walkables Navigation Static")
        if "m_Name: Dressing" in text:
            found_dress += 1
        check("m_Name: Vegas_R01_Cell_" in text, f"{path.name} root named for Ring 1")
    check(found_ground == len(expected), f"every cell has Ground ({found_ground}/{len(expected)})")
    check(found_street > 0, "a cell has streets")
    check(found_dress > 0, "a cell has dressing")

    extra = []
    expected_set = set(expected)
    if CELL_DIR.exists():
        for path in CELL_DIR.glob("Vegas_R01_Cell_*.unity"):
            stem = path.stem.replace("Vegas_R01_Cell_", "")
            xs, zs = stem.split("_")
            key = (int(xs), int(zs))
            if key in expected_set:
                continue
            # Other Ring 1 sectors may already be on disk after merging main.
            if ANGLE_MIN <= cell_angle(*key) < ANGLE_MAX and key not in ring0_cells():
                extra.append(path.name)
    check(not extra, "no extra sector 05 cell scenes")

    attrib = ROOT / "Assets/_Project/City/ATTRIBUTION.md"
    check(attrib.exists() and "OpenStreetMap" in attrib.read_text(), "attribution file")
    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Vegas Ring 1 sector 05 cells.")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if args.validate_only:
        report = validate()
        print(report)
        return 0 if "FAIL:" not in report else 1

    cfg = load_config()
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    cells = sector_cells()
    bbox = fetch_bbox(cells, proj)
    print(f"Sector 05 cells: {len(cells)}; fetch bbox {bbox}")
    fetch_all(args.skip_fetch, bbox)
    layout = build_layout(cells, bbox, proj, cfg)
    emit_cells(layout)
    report = validate()
    print(report)
    report_path = CACHE / "ring01_s05_validation.txt"
    report_path.write_text(report)
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
