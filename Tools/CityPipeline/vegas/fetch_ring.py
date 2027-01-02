#!/usr/bin/env python3
"""Fetch OSM + City of Las Vegas + Microsoft footprints for one Vegas ring."""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from ring_cells import ring_fetch_bbox

PIPELINE = Path(__file__).resolve().parent
CACHE = PIPELINE.parent / ".cache" / "vegas"
USER_AGENT = "GabagoolCityPipeline/1.0 (vegas 1to1 ring builder)"
OVERPASS_ENDPOINTS = [
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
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


def load_config() -> dict:
    return json.loads((PIPELINE / "config.json").read_text())


def ring_by_id(cfg: dict, ring_id: str) -> dict:
    for ring in cfg["rings"]:
        if ring["id"] == ring_id:
            return ring
    raise KeyError(ring_id)


def _request(url: str, data: bytes | None = None, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def ring_query_bbox(ring: dict) -> dict:
    ring_id = ring.get("id")
    if ring_id:
        try:
            bbox = ring_fetch_bbox(ring_id)
            if bbox:
                return bbox
        except (KeyError, FileNotFoundError, json.JSONDecodeError):
            pass
    return {k: ring[k] for k in ("south", "west", "north", "east")}


def overpass_query(ring: dict) -> str:
    bbox = ring_query_bbox(ring)
    south, west, north, east = bbox["south"], bbox["west"], bbox["north"], bbox["east"]
    return f"""
[out:json][timeout:90];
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
  node["amenity"="taxi"]({south},{west},{north},{east});
  node["railway"="station"]({south},{west},{north},{east});
  node["emergency"="fire_hydrant"]({south},{west},{north},{east});
  node["amenity"="bench"]({south},{west},{north},{east});
  node["amenity"="waste_basket"]({south},{west},{north},{east});
  node["amenity"="vending_machine"]({south},{west},{north},{east});
);
out geom;
""".strip()


def fetch_overpass(ring: dict) -> dict:
    body = urllib.parse.urlencode({"data": overpass_query(ring)}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(3):
            try:
                raw = _request(endpoint, data=body, timeout=120)
                parsed = json.loads(raw.decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    return parsed
                last_error = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Overpass fetch failed: {last_error}")


def fetch_arcgis(url: str, bbox: dict, page: int = 2000) -> dict:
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
            "resultRecordCount": str(page),
            "resultOffset": str(offset),
        }
        raw = _request(url + "?" + urllib.parse.urlencode(params), timeout=120)
        parsed = json.loads(raw.decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        if len(batch) < page:
            break
        offset += len(batch)
        if offset > 200000:
            break
        time.sleep(0.15)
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
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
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
        if dest.exists() and dest.stat().st_size > 32:
            written.append(dest)
            continue
        tile_url = (row.get("Url") or "").strip()
        if not tile_url:
            continue
        dest.write_bytes(_request(tile_url, timeout=180))
        written.append(dest)
        print(f"Fetched Microsoft tile {qk} ({dest.stat().st_size} bytes)")
    if not written:
        print("WARNING: no Microsoft tiles matched the ring bbox")
    return written


def fetch_ring(ring_id: str, skip_fetch: bool = False) -> Path:
    cfg = load_config()
    ring = ring_by_id(cfg, ring_id)
    CACHE.mkdir(parents=True, exist_ok=True)
    bbox = ring_query_bbox(ring)
    osm_path = CACHE / f"{ring_id}_osm.json"
    land_path = CACHE / "city_landuse.geojson"
    height_path = CACHE / "city_downtown_heights.geojson"
    bbox_path = CACHE / f"{ring_id}_bbox.json"
    bbox_path.write_text(json.dumps(bbox, indent=2) + "\n")

    if skip_fetch and osm_path.exists() and land_path.exists() and any(CACHE.glob("ms_*.csv.gz")):
        print(f"Reusing cached GIS for {ring_id}")
        return CACHE

    if skip_fetch and osm_path.exists():
        print(f"Reusing cached OSM {osm_path}")
    else:
        osm = fetch_overpass(ring)
        osm_path.write_text(json.dumps(osm))
        print(f"Fetched {ring_id} OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")

    land_bbox_path = CACHE / "city_landuse_bbox.json"
    cached_land_bbox = json.loads(land_bbox_path.read_text()) if land_bbox_path.exists() else None
    land_covers = bool(
        cached_land_bbox
        and cached_land_bbox["south"] <= bbox["south"]
        and cached_land_bbox["west"] <= bbox["west"]
        and cached_land_bbox["north"] >= bbox["north"]
        and cached_land_bbox["east"] >= bbox["east"]
    )
    if land_path.exists() and land_covers:
        print(f"Reusing cached city landuse {land_path}")
    else:
        fetch_bbox = dict(bbox)
        if cached_land_bbox:
            fetch_bbox = {
                "south": min(bbox["south"], cached_land_bbox["south"]),
                "west": min(bbox["west"], cached_land_bbox["west"]),
                "north": max(bbox["north"], cached_land_bbox["north"]),
                "east": max(bbox["east"], cached_land_bbox["east"]),
            }
        land = fetch_arcgis(CITY_LANDUSE, fetch_bbox)
        land_path.write_text(json.dumps(land))
        land_bbox_path.write_text(json.dumps(fetch_bbox, indent=2) + "\n")
        print(f"Fetched city landuse footprints: {len(land.get('features', []))}")

    if height_path.exists() and (skip_fetch or land_covers):
        print(f"Reusing cached downtown heights {height_path}")
    else:
        try:
            heights = fetch_arcgis(CITY_HEIGHTS, bbox)
            height_path.write_text(json.dumps(heights))
            print(f"Fetched city downtown heights: {len(heights.get('features', []))}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            print(f"City heights unreachable ({exc}); continuing without them.")

    existing_ms = [p for p in CACHE.glob("ms_*.csv.gz") if p.stat().st_size > 32]
    if skip_fetch and existing_ms:
        print(f"Reusing {len(existing_ms)} Microsoft tiles")
    else:
        tiles = fetch_ms_tiles(bbox)
        print(f"Fetched Microsoft tiles: {len(tiles)}")
    return CACHE
