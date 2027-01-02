#!/usr/bin/env python3
"""Fetch OSM, City of Las Vegas footprints, and Microsoft footprints for Vegas West."""

from __future__ import annotations

import csv
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/west"
USER_AGENT = "GabagoolCityPipeline/1.0 (vegas west cache)"
OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
]
CITY_LANDUSE = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Landuse/FeatureServer/294/query"
)
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]
BBOX = {"south": 36.055, "west": -115.420, "north": 36.230, "east": -115.195}
TILE = 0.025


def _request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def overpass_query(south, west, north, east) -> str:
    return f"""
[out:json][timeout:180];
(
  way["building"]({south},{west},{north},{east});
  relation["building"]({south},{west},{north},{east});
  way["highway"]({south},{west},{north},{east});
  way["landuse"]({south},{west},{north},{east});
  way["leisure"]({south},{west},{north},{east});
  way["amenity"]({south},{west},{north},{east});
  node["amenity"]({south},{west},{north},{east});
  node["shop"]({south},{west},{north},{east});
  node["tourism"]({south},{west},{north},{east});
  node["leisure"]({south},{west},{north},{east});
  way["shop"]({south},{west},{north},{east});
  way["tourism"]({south},{west},{north},{east});
  node["highway"="traffic_signals"]({south},{west},{north},{east});
  node["highway"="stop"]({south},{west},{north},{east});
  node["highway"="crossing"]({south},{west},{north},{east});
);
out geom;
""".strip()


def tiles():
    out = []
    lat = BBOX["south"]
    while lat < BBOX["north"] - 1e-9:
        lon = BBOX["west"]
        nlat = min(BBOX["north"], lat + TILE)
        while lon < BBOX["east"] - 1e-9:
            nlon = min(BBOX["east"], lon + TILE)
            out.append((lat, lon, nlat, nlon))
            lon = nlon
        lat = nlat
    return out


def fetch_tile(job):
    south, west, north, east = job
    dest = CACHE / "osm_tiles" / f"t_{south:.3f}_{west:.3f}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 32:
        return dest
    body = urllib.parse.urlencode({"data": overpass_query(south, west, north, east)}).encode()
    last = None
    for endpoint in OVERPASS:
        for attempt in range(4):
            try:
                parsed = json.loads(_request(endpoint, data=body, timeout=180).decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    dest.write_text(json.dumps(parsed))
                    return dest
                last = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last = exc
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"tile {job} failed: {last}")


def fetch_osm():
    jobs = tiles()
    print(f"OSM tiles {len(jobs)}", flush=True)
    done = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = [pool.submit(fetch_tile, job) for job in jobs]
        for fut in as_completed(futs):
            fut.result()
            done += 1
            print(f"OSM {done}/{len(jobs)}", flush=True)
    merged = {"elements": []}
    seen = set()
    for path in sorted((CACHE / "osm_tiles").glob("t_*.json")):
        for el in json.loads(path.read_text()).get("elements") or []:
            key = (el.get("type"), el.get("id"))
            if key in seen:
                continue
            seen.add(key)
            merged["elements"].append(el)
    out = CACHE / "osm_west.json"
    out.write_text(json.dumps(merged))
    print(f"OSM merged {len(merged['elements'])}", flush=True)
    return out


def fetch_city():
    chunk_dir = CACHE / "city_chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    features = []
    offset = 0
    page = 2000
    while True:
        chunk = chunk_dir / f"offset_{offset:06d}.geojson"
        if chunk.exists() and chunk.stat().st_size > 32:
            parsed = json.loads(chunk.read_text())
        else:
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
            parsed = json.loads(_request(CITY_LANDUSE + "?" + urllib.parse.urlencode(params)).decode())
            chunk.write_text(json.dumps(parsed))
            time.sleep(0.1)
        batch = parsed.get("features") or []
        features.extend(batch)
        print(f"city offset {offset} +{len(batch)} total {len(features)}", flush=True)
        if len(batch) < page:
            break
        offset += len(batch)
        if offset > 300000:
            break
    out = CACHE / "city_west.geojson"
    out.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    print(f"city features {len(features)}", flush=True)
    return out


def quadkey(lat, lon, level=9):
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


def covering_quadkeys():
    keys = set()
    lat = BBOX["south"]
    while lat <= BBOX["north"] + 1e-9:
        lon = BBOX["west"]
        while lon <= BBOX["east"] + 1e-9:
            keys.add(quadkey(lat, lon))
            lon += 0.01
        lat += 0.01
    return keys


def fetch_ms():
    tile_dir = CACHE / "ms_tiles"
    tile_dir.mkdir(parents=True, exist_ok=True)
    links = None
    last = None
    for url in MS_LINKS:
        try:
            links = _request(url, timeout=120).decode()
            break
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
    if not links:
        raise RuntimeError(last)
    wanted = covering_quadkeys()
    written = []
    for row in csv.DictReader(links.splitlines()):
        qk = (row.get("QuadKey") or row.get("quadkey") or "").strip()
        if qk not in wanted:
            continue
        dest = tile_dir / f"ms_{qk}.csv.gz"
        if not (dest.exists() and dest.stat().st_size > 32):
            tile_url = (row.get("Url") or row.get("url") or "").strip()
            if tile_url:
                dest.write_bytes(_request(tile_url, timeout=180))
                print(f"ms {qk} {dest.stat().st_size}", flush=True)
        if dest.exists():
            written.append(dest)
    print(f"ms tiles {len(written)}", flush=True)
    return written


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    status = {"bbox": BBOX}
    try:
        status["osm"] = str(fetch_osm())
    except Exception as exc:  # noqa: BLE001
        status["osmError"] = str(exc)
        print("OSM failed", exc, flush=True)
    try:
        status["city"] = str(fetch_city())
    except Exception as exc:  # noqa: BLE001
        status["cityError"] = str(exc)
        print("city failed", exc, flush=True)
    try:
        status["ms"] = [str(p) for p in fetch_ms()]
    except Exception as exc:  # noqa: BLE001
        status["msError"] = str(exc)
        print("ms failed", exc, flush=True)
    (CACHE / "FETCH_STATUS.json").write_text(json.dumps(status, indent=2))
    print(json.dumps(status, indent=2), flush=True)


if __name__ == "__main__":
    main()
