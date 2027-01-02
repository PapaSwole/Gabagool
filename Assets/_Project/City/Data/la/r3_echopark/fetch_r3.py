#!/usr/bin/env python3
"""Fetch and cache OSM, LARIAC, and Microsoft footprints for LA R3 Echo Park."""

from __future__ import annotations

import csv
import io
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r3_echopark"
USER_AGENT = "GabagoolCityPipeline/1.0 (la r3 echopark cache)"
OVERPASS_ENDPOINTS = [
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
LARIAC_URLS = [
    "https://dpw.gis.lacounty.gov/dpw/rest/services/buildingfootprints/MapServer/0/query",
    "https://public.gis.lacounty.gov/public/rest/services/LACounty_Dynamic/LARIAC_Buildings_2020/MapServer/0/query",
]
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]

# Generous provisional bbox. Clip to the coordinator polygon once la_regions.geojson exists.
BBOX = {"south": 34.055, "west": -118.335, "north": 34.180, "east": -118.210}


def _request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def bbox_ql() -> str:
    b = BBOX
    return f"{b['south']},{b['west']},{b['north']},{b['east']}"


def fetch_overpass(name: str, query: str) -> dict:
    dest = CACHE / f"{name}.json"
    if dest.exists() and dest.stat().st_size > 64:
        parsed = json.loads(dest.read_text())
        print(f"Reusing {dest.name} ({len(parsed.get('elements', []))} elements)")
        return parsed
    body = urllib.parse.urlencode({"data": query}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(3):
            try:
                print(f"Overpass {name} via {endpoint} attempt {attempt + 1}", flush=True)
                raw = _request(endpoint, data=body, timeout=180)
                parsed = json.loads(raw.decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    dest.write_text(json.dumps(parsed))
                    print(f"Wrote {dest.name} elements={len(parsed['elements'])}", flush=True)
                    return parsed
                last_error = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                print(f"  fail: {exc}", flush=True)
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Overpass {name} failed: {last_error}")


def fetch_lariac() -> dict:
    dest = CACHE / "lariac_buildings.geojson"
    if dest.exists() and dest.stat().st_size > 64:
        parsed = json.loads(dest.read_text())
        print(f"Reusing {dest.name} ({len(parsed.get('features', []))} features)")
        return parsed
    last_error = None
    for url in LARIAC_URLS:
        try:
            features = []
            offset = 0
            page = 1000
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
                print(f"LARIAC offset={offset} batch={len(batch)} total={len(features)}", flush=True)
                if len(batch) < page:
                    break
                offset += len(batch)
                if offset > 400000:
                    break
                time.sleep(0.12)
            out = {"type": "FeatureCollection", "features": features, "_source": url}
            dest.write_text(json.dumps(out))
            print(f"Wrote {dest.name} features={len(features)}", flush=True)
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


def fetch_ms_tiles() -> list[Path]:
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
        print(f"Fetched Microsoft tile {qk} ({dest.stat().st_size} bytes)", flush=True)
    if not written:
        print("WARNING: no Microsoft tiles matched the R3 bbox", flush=True)
    return written


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "bbox.json").write_text(json.dumps(BBOX, indent=2) + "\n")
    bb = bbox_ql()
    queries = {
        "osm_highways": (
            f'[out:json][timeout:180];(way["highway"]({bb});relation["highway"]({bb});'
            f'node["highway"="traffic_signals"]({bb});node["highway"="stop"]({bb});'
            f'node["highway"="crossing"]({bb});node["highway"="bus_stop"]({bb}););out geom;'
        ),
        "osm_buildings": f'[out:json][timeout:180];(way["building"]({bb});relation["building"]({bb}););out geom;',
        "osm_landuse": (
            f'[out:json][timeout:180];(way["landuse"]({bb});relation["landuse"]({bb});'
            f'way["leisure"]({bb});relation["leisure"]({bb});way["amenity"]({bb});'
            f'relation["amenity"]({bb}););out geom;'
        ),
        "osm_pois": (
            f'[out:json][timeout:180];(node["amenity"]({bb});node["shop"]({bb});'
            f'node["tourism"]({bb});node["leisure"]({bb});way["tourism"]({bb});'
            f'node["historic"]({bb}););out geom;'
        ),
        "osm_water": (
            f'[out:json][timeout:180];(way["natural"="water"]({bb});relation["natural"="water"]({bb});'
            f'way["waterway"]({bb});relation["waterway"]({bb});way["leisure"="park"]({bb});'
            f'relation["leisure"="park"]({bb}););out geom;'
        ),
    }
    errors = {}
    for name, query in queries.items():
        try:
            fetch_overpass(name, query)
        except Exception as exc:  # noqa: BLE001
            errors[name] = str(exc)
            print(f"ERROR {name}: {exc}", flush=True)
    try:
        fetch_lariac()
    except Exception as exc:  # noqa: BLE001
        errors["lariac"] = str(exc)
        print(f"ERROR lariac: {exc}", flush=True)
    try:
        tiles = fetch_ms_tiles()
        print(f"Microsoft tiles: {len(tiles)}", flush=True)
    except Exception as exc:  # noqa: BLE001
        errors["microsoft"] = str(exc)
        print(f"ERROR microsoft: {exc}", flush=True)
    (CACHE / "fetch_status.json").write_text(json.dumps({"bbox": BBOX, "errors": errors}, indent=2) + "\n")
    print("DONE", json.dumps(errors), flush=True)


if __name__ == "__main__":
    main()
