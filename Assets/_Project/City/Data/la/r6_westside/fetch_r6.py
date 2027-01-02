#!/usr/bin/env python3
"""Fetch and cache OSM, LARIAC, and Microsoft footprints for LA R6 Westside."""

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

ROOT = Path(__file__).resolve().parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r6_westside"
TMP_CACHE = Path("/tmp/r6_westside_cache")
USER_AGENT = "GabagoolCityPipeline/1.0 (la r6 westside cache)"
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
]
LARIAC_URLS = [
    "https://public.gis.lacounty.gov/public/rest/services/LACounty_Dynamic/LARIAC_Buildings_2020/MapServer/0/query",
    "https://arcgis.gis.lacounty.gov/public/rest/services/LACounty_Dynamic/LARIAC_Buildings_2020/MapServer/0/query",
    "https://dpw.gis.lacounty.gov/dpw/rest/services/buildingfootprints/MapServer/0/query",
]
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]

# Generous provisional bbox. Clip to coordinator polygon once la_regions.geojson exists.
BBOX = {
    "south": 33.968,
    "west": -118.560,
    "north": 34.130,
    "east": -118.360,
}
OSM_TILE = 0.025
LARIAC_PAGE = 1000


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
  way["natural"]({south},{west},{north},{east});
  way["amenity"]({south},{west},{north},{east});
  way["waterway"]({south},{west},{north},{east});
  relation["landuse"]({south},{west},{north},{east});
  relation["leisure"]({south},{west},{north},{east});
  relation["natural"]({south},{west},{north},{east});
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
  way["natural"="coastline"]({south},{west},{north},{east});
  way["natural"="beach"]({south},{west},{north},{east});
);
out geom;
""".strip()


def tiles(bbox: dict, step: float) -> list[tuple[float, float, float, float]]:
    out = []
    lat = bbox["south"]
    while lat < bbox["north"] - 1e-9:
        lon = bbox["west"]
        nlat = min(bbox["north"], lat + step)
        while lon < bbox["east"] - 1e-9:
            nlon = min(bbox["east"], lon + step)
            out.append((lat, lon, nlat, nlon))
            lon = nlon
        lat = nlat
    return out


def fetch_overpass_tile(south: float, west: float, north: float, east: float) -> dict:
    body = urllib.parse.urlencode({"data": overpass_query(south, west, north, east)}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(4):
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
    raise RuntimeError(f"Overpass tile failed {south, west, north, east}: {last_error}")


def fetch_osm() -> Path:
    tile_dir = CACHE / "osm_tiles"
    tile_dir.mkdir(parents=True, exist_ok=True)
    merged = {"elements": []}
    seen = set()
    jobs = tiles(BBOX, OSM_TILE)
    print(f"OSM tiles: {len(jobs)}", flush=True)
    for i, (south, west, north, east) in enumerate(jobs, 1):
        dest = tile_dir / f"t_{south:.3f}_{west:.3f}.json"
        if dest.exists() and dest.stat().st_size > 32:
            parsed = json.loads(dest.read_text())
        else:
            print(f"OSM {i}/{len(jobs)} {south:.3f},{west:.3f}", flush=True)
            parsed = fetch_overpass_tile(south, west, north, east)
            dest.write_text(json.dumps(parsed))
            time.sleep(0.4)
        for el in parsed.get("elements") or []:
            key = (el.get("type"), el.get("id"))
            if key in seen:
                continue
            seen.add(key)
            merged["elements"].append(el)
    out = CACHE / "osm_westside.json"
    out.write_text(json.dumps(merged))
    print(f"OSM merged elements: {len(merged['elements'])}", flush=True)
    return out


def fetch_lariac() -> Path:
    chunk_dir = CACHE / "lariac_chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    last_error = None
    for url in LARIAC_URLS:
        features = []
        offset = 0
        try:
            while True:
                chunk_path = chunk_dir / f"offset_{offset:06d}.geojson"
                if chunk_path.exists() and chunk_path.stat().st_size > 32:
                    parsed = json.loads(chunk_path.read_text())
                else:
                    params = {
                        "where": "1=1",
                        "geometry": f"{BBOX['west']},{BBOX['south']},{BBOX['east']},{BBOX['north']}",
                        "geometryType": "esriGeometryEnvelope",
                        "inSR": "4326",
                        "spatialRel": "esriSpatialRelIntersects",
                        "outFields": "OBJECTID,CODE,BLD_ID,HEIGHT,ELEV,AREA,STATUS",
                        "returnGeometry": "true",
                        "outSR": "4326",
                        "f": "geojson",
                        "resultRecordCount": str(LARIAC_PAGE),
                        "resultOffset": str(offset),
                    }
                    raw = _request(url + "?" + urllib.parse.urlencode(params), timeout=180)
                    parsed = json.loads(raw.decode())
                    if parsed.get("error"):
                        raise RuntimeError(parsed["error"])
                    chunk_path.write_text(json.dumps(parsed))
                    time.sleep(0.12)
                batch = parsed.get("features") or []
                features.extend(batch)
                print(f"LARIAC offset {offset} +{len(batch)} total {len(features)}", flush=True)
                if len(batch) < LARIAC_PAGE:
                    break
                offset += len(batch)
                if offset > 400000:
                    break
            out = CACHE / "lariac_westside.geojson"
            out.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
            print(f"LARIAC features: {len(features)} from {url}", flush=True)
            return out
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"LARIAC endpoint failed {url}: {exc}", flush=True)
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


def fetch_ms() -> list[Path]:
    tile_dir = CACHE / "ms_tiles"
    tile_dir.mkdir(parents=True, exist_ok=True)
    wanted = covering_quadkeys(BBOX)
    links_text = None
    last_error = None
    cached_links = TMP_CACHE / "ms_dataset_links.csv"
    if cached_links.exists() and cached_links.stat().st_size > 1000:
        links_text = cached_links.read_text()
    else:
        for url in MS_LINKS:
            try:
                links_text = _request(url, timeout=120).decode()
                cached_links.write_text(links_text)
                break
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = exc
    if not links_text:
        raise RuntimeError(f"Microsoft dataset-links fetch failed: {last_error}")
    rows = list(csv.DictReader(io.StringIO(links_text)))
    written = []
    for row in rows:
        qk = (row.get("QuadKey") or row.get("quadkey") or "").strip()
        if qk not in wanted:
            continue
        dest = tile_dir / f"ms_{qk}.csv.gz"
        if dest.exists() and dest.stat().st_size > 32:
            written.append(dest)
            continue
        tile_url = (row.get("Url") or row.get("url") or "").strip()
        if not tile_url:
            continue
        dest.write_bytes(_request(tile_url, timeout=180))
        written.append(dest)
        print(f"Microsoft tile {qk} ({dest.stat().st_size} bytes)", flush=True)
    print(f"Microsoft tiles: {len(written)} wanted {sorted(wanted)}", flush=True)
    return written


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    TMP_CACHE.mkdir(parents=True, exist_ok=True)
    status = {"bbox": BBOX, "started": time.time()}
    try:
        osm = fetch_osm()
        status["osm"] = str(osm)
        status["osmBytes"] = osm.stat().st_size
    except Exception as exc:  # noqa: BLE001
        status["osmError"] = str(exc)
        print("OSM failed", exc, flush=True)
    try:
        lariac = fetch_lariac()
        status["lariac"] = str(lariac)
        status["lariacBytes"] = lariac.stat().st_size
    except Exception as exc:  # noqa: BLE001
        status["lariacError"] = str(exc)
        print("LARIAC failed", exc, flush=True)
    try:
        ms = fetch_ms()
        status["msTiles"] = [str(p) for p in ms]
    except Exception as exc:  # noqa: BLE001
        status["msError"] = str(exc)
        print("MS failed", exc, flush=True)
    status["finished"] = time.time()
    (CACHE / "FETCH_STATUS.json").write_text(json.dumps(status, indent=2))
    (TMP_CACHE / "FETCH_STATUS.json").write_text(json.dumps(status, indent=2))
    print(json.dumps(status, indent=2), flush=True)


if __name__ == "__main__":
    main()
