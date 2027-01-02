#!/usr/bin/env python3
"""Fetch and cache OSM, LARIAC, and Microsoft footprints for LA R1 Hollywood."""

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

ROOT = Path(__file__).resolve().parents[5]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r1_hollywood"
USER_AGENT = "GabagoolCityPipeline/1.0 (la r1 hollywood cache)"
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
]
LARIAC_URLS = [
    "https://services5.arcgis.com/7nsPwEMP38bSkCjy/arcgis/rest/services/Building_Footprints/FeatureServer/0/query",
    "https://public.gis.lacounty.gov/public/rest/services/LACounty_Dynamic/LARIAC_Buildings_2020/MapServer/0/query",
    "https://dpw.gis.lacounty.gov/dpw/rest/services/buildingfootprints/MapServer/0/query",
]
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]

# Generous provisional bbox covering Hollywood, WeHo, Sunset Strip, nearby hills.
# Clip to the coordinator polygon once la_regions.geojson exists.
BBOX = {
    "south": 34.070,
    "west": -118.420,
    "north": 34.150,
    "east": -118.280,
}


def _request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def overpass_query(south: float, west: float, north: float, east: float) -> str:
    return f"""
[out:json][timeout:180];
(
  way["building"]({south},{west},{north},{east});
  relation["building"]({south},{west},{north},{east});
  way["highway"]({south},{west},{north},{east});
  way["landuse"]({south},{west},{north},{east});
  way["leisure"]({south},{west},{north},{east});
  way["amenity"]({south},{west},{north},{east});
  relation["landuse"]({south},{west},{north},{east});
  relation["leisure"]({south},{west},{north},{east});
  node["highway"="traffic_signals"]({south},{west},{north},{east});
  node["highway"="stop"]({south},{west},{north},{east});
  node["highway"="crossing"]({south},{west},{north},{east});
  node["highway"="bus_stop"]({south},{west},{north},{east});
  node["amenity"]({south},{west},{north},{east});
  node["shop"]({south},{west},{north},{east});
  node["tourism"]({south},{west},{north},{east});
  node["leisure"]({south},{west},{north},{east});
  node["office"]({south},{west},{north},{east});
  way["shop"]({south},{west},{north},{east});
  way["tourism"]({south},{west},{north},{east});
  way["office"]({south},{west},{north},{east});
  node["railway"="station"]({south},{west},{north},{east});
  node["emergency"="fire_hydrant"]({south},{west},{north},{east});
);
out geom;
""".strip()


def fetch_overpass_tile(south: float, west: float, north: float, east: float) -> dict:
    body = urllib.parse.urlencode({"data": overpass_query(south, west, north, east)}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(4):
            try:
                raw = _request(endpoint, data=body, timeout=200)
                parsed = json.loads(raw.decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    return parsed
                last_error = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Overpass fetch failed: {last_error}")


def fetch_osm() -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / "osm.json"
    if out.exists() and out.stat().st_size > 1000:
        print(f"Reusing {out}")
        return out
    tiles = []
    lat_steps = 2
    lon_steps = 2
    dlat = (BBOX["north"] - BBOX["south"]) / lat_steps
    dlon = (BBOX["east"] - BBOX["west"]) / lon_steps
    elements = []
    seen = set()
    for i in range(lat_steps):
        for j in range(lon_steps):
            south = BBOX["south"] + i * dlat
            north = BBOX["south"] + (i + 1) * dlat
            west = BBOX["west"] + j * dlon
            east = BBOX["west"] + (j + 1) * dlon
            print(f"OSM tile {i},{j} {south:.4f},{west:.4f},{north:.4f},{east:.4f}", flush=True)
            parsed = fetch_overpass_tile(south, west, north, east)
            tile_path = CACHE / f"osm_tile_{i}_{j}.json"
            tile_path.write_text(json.dumps(parsed))
            tiles.append(str(tile_path.name))
            for el in parsed.get("elements") or []:
                key = (el.get("type"), el.get("id"))
                if key in seen:
                    continue
                seen.add(key)
                elements.append(el)
            time.sleep(1.5)
    payload = {"bbox": BBOX, "tiles": tiles, "elements": elements}
    out.write_text(json.dumps(payload))
    print(f"Wrote OSM elements: {len(elements)}", flush=True)
    return out


def fetch_arcgis(url: str, page: int = 1000) -> dict:
    features = []
    offset = 0
    while True:
        params = {
            "where": "1=1",
            "geometry": f"{BBOX['west']},{BBOX['south']},{BBOX['east']},{BBOX['north']}",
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
        raw = _request(url + "?" + urllib.parse.urlencode(params), timeout=180)
        parsed = json.loads(raw.decode())
        if parsed.get("error"):
            raise RuntimeError(parsed["error"])
        batch = parsed.get("features") or []
        features.extend(batch)
        print(f"  LARIAC offset {offset} +{len(batch)} total {len(features)}", flush=True)
        if len(batch) < page:
            break
        offset += len(batch)
        if offset > 250000:
            break
        time.sleep(0.12)
    return {"type": "FeatureCollection", "features": features, "source": url}


def fetch_lariac() -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / "lariac_buildings.geojson"
    if out.exists() and out.stat().st_size > 1000:
        print(f"Reusing {out}")
        return out
    last_error = None
    for url in LARIAC_URLS:
        try:
            print(f"LARIAC {url}", flush=True)
            data = fetch_arcgis(url)
            if data["features"]:
                out.write_text(json.dumps(data))
                print(f"Wrote LARIAC features: {len(data['features'])}", flush=True)
                return out
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"LARIAC failed {url}: {exc}", flush=True)
    raise RuntimeError(f"LARIAC fetch failed: {last_error}")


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


def covering_quadkeys() -> set[str]:
    keys = set()
    lat = BBOX["south"]
    while lat <= BBOX["north"] + 1e-9:
        lon = BBOX["west"]
        while lon <= BBOX["east"] + 1e-9:
            keys.add(quadkey(lat, lon, 9))
            lon += 0.01
        lat += 0.01
    keys.add(quadkey(BBOX["north"], BBOX["east"], 9))
    keys.add(quadkey(BBOX["south"], BBOX["west"], 9))
    keys.add(quadkey(BBOX["north"], BBOX["west"], 9))
    keys.add(quadkey(BBOX["south"], BBOX["east"], 9))
    return keys


def fetch_ms() -> list[Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    wanted = covering_quadkeys()
    print(f"Microsoft quadkeys: {sorted(wanted)}", flush=True)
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
    (CACHE / "ms_dataset_links.csv").write_text(links_text)
    rows = list(csv.DictReader(io.StringIO(links_text)))
    written = []
    for row in rows:
        qk = (row.get("QuadKey") or "").strip()
        loc = (row.get("Location") or row.get("location") or "").strip()
        if qk not in wanted and "California" not in loc and loc not in ("UnitedStates", "United States"):
            if qk not in wanted:
                continue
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
        print(f"Fetched Microsoft tile {qk} ({dest.stat().st_size} bytes)", flush=True)
    print(f"Microsoft tiles: {len(written)}", flush=True)
    return written


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "bbox.json").write_text(json.dumps(BBOX, indent=2) + "\n")
    fetch_osm()
    fetch_lariac()
    fetch_ms()
    print("R1 cache complete", flush=True)


if __name__ == "__main__":
    main()
