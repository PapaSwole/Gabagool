#!/usr/bin/env python3
"""Fetch and cache V8 Eastside GIS: OSM, City of Las Vegas footprints, Microsoft fallback."""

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

ROOT = Path(__file__).resolve().parents[4]
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/east"
CACHE.mkdir(parents=True, exist_ok=True)
LOG = CACHE / "fetch.log"

USER_AGENT = "GabagoolCityPipeline/1.0 (Vegas V8 Eastside)"
# V8 draft bounds with a small pad so border streets are complete.
BBOX = {"south": 36.078, "west": -115.160, "north": 36.201, "east": -115.015}
TILE = 0.028

OVERPASS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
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
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
]


def log(msg: str) -> None:
    line = time.strftime("%H:%M:%S") + " " + msg
    print(line, flush=True)
    with LOG.open("a") as fh:
        fh.write(line + "\n")


def request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def tiles(bbox: dict) -> list[dict]:
    out = []
    lat = bbox["south"]
    while lat < bbox["north"] - 1e-9:
        lon = bbox["west"]
        north = min(bbox["north"], lat + TILE)
        while lon < bbox["east"] - 1e-9:
            east = min(bbox["east"], lon + TILE)
            out.append({"south": lat, "west": lon, "north": north, "east": east})
            lon = east
        lat = north
    return out


def overpass(query: str) -> dict:
    body = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for endpoint in OVERPASS:
        for attempt in range(3):
            try:
                raw = request(endpoint, data=body, timeout=180)
                parsed = json.loads(raw.decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    return parsed
                last = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last = exc
                log(f"Overpass {endpoint} attempt {attempt + 1} failed: {exc}")
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Overpass failed: {last}")


def fetch_osm_kind(kind: str, query_body: str) -> None:
    dest = CACHE / f"osm_{kind}.json"
    if dest.exists() and dest.stat().st_size > 64:
        log(f"reuse {dest.name}")
        return
    elements = []
    seen = set()
    for i, tile in enumerate(tiles(BBOX)):
        part = CACHE / f"osm_{kind}_{i:02d}.json"
        if part.exists() and part.stat().st_size > 32:
            parsed = json.loads(part.read_text())
        else:
            q = (
                f"[out:json][timeout:90];\n(\n{query_body.format(**tile)}\n);\nout geom;\n"
            )
            log(f"fetch {kind} tile {i} {tile}")
            parsed = overpass(q)
            part.write_text(json.dumps(parsed))
            time.sleep(0.4)
        for el in parsed.get("elements") or []:
            key = (el.get("type"), el.get("id"))
            if key in seen:
                continue
            seen.add(key)
            elements.append(el)
        log(f"  {kind} tile {i}: {len(parsed.get('elements') or [])} (unique {len(elements)})")
    dest.write_text(json.dumps({"elements": elements}))
    log(f"wrote {dest.name}: {len(elements)}")


def fetch_arcgis(url: str, dest: Path, page: int = 2000) -> None:
    if dest.exists() and dest.stat().st_size > 64:
        log(f"reuse {dest.name}")
        return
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
        raw = request(url + "?" + urllib.parse.urlencode(params), timeout=180)
        parsed = json.loads(raw.decode())
        if parsed.get("error"):
            raise RuntimeError(parsed["error"])
        batch = parsed.get("features") or []
        features.extend(batch)
        log(f"  {dest.name} offset {offset}: +{len(batch)} (total {len(features)})")
        if len(batch) < page:
            break
        offset += len(batch)
        if offset > 400000:
            break
        time.sleep(0.12)
    dest.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    log(f"wrote {dest.name}: {len(features)}")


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
            lon += 0.02
        lat += 0.02
    keys.add(quadkey(bbox["north"], bbox["east"], 9))
    keys.add(quadkey(bbox["south"], bbox["west"], 9))
    return keys


def fetch_ms() -> None:
    wanted = covering_quadkeys(BBOX)
    log(f"Microsoft quadkeys: {sorted(wanted)}")
    links_text = None
    last = None
    for url in MS_LINKS:
        try:
            links_text = request(url, timeout=180).decode()
            log(f"got Microsoft dataset-links from {url}")
            break
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
            log(f"Microsoft links failed {url}: {exc}")
    if not links_text:
        raise RuntimeError(f"Microsoft dataset-links fetch failed: {last}")
    rows = list(csv.DictReader(io.StringIO(links_text)))
    got = 0
    for row in rows:
        qk = (row.get("QuadKey") or "").strip()
        if qk not in wanted:
            continue
        dest = CACHE / f"ms_{qk}.csv.gz"
        if dest.exists() and dest.stat().st_size > 32:
            got += 1
            continue
        tile_url = (row.get("Url") or "").strip()
        if not tile_url:
            continue
        log(f"download MS {qk}")
        dest.write_bytes(request(tile_url, timeout=240))
        got += 1
    log(f"Microsoft tiles ready: {got}")


def main() -> None:
    log(f"V8 fetch start {BBOX}")
    (CACHE / "bbox.json").write_text(json.dumps(BBOX, indent=2) + "\n")
    fetch_osm_kind(
        "roads",
        'way["highway"]({south},{west},{north},{east});\n'
        'node["highway"="traffic_signals"]({south},{west},{north},{east});\n'
        'node["highway"="stop"]({south},{west},{north},{east});\n'
        'node["highway"="bus_stop"]({south},{west},{north},{east});',
    )
    fetch_osm_kind(
        "buildings",
        'way["building"]({south},{west},{north},{east});\n'
        'relation["building"]({south},{west},{north},{east});',
    )
    fetch_osm_kind(
        "pois",
        'node["amenity"]({south},{west},{north},{east});\n'
        'node["shop"]({south},{west},{north},{east});\n'
        'node["tourism"]({south},{west},{north},{east});\n'
        'way["amenity"]({south},{west},{north},{east});\n'
        'way["leisure"="park"]({south},{west},{north},{east});\n'
        'way["landuse"]({south},{west},{north},{east});',
    )
    try:
        fetch_arcgis(CITY_LANDUSE, CACHE / "city_landuse.geojson")
    except Exception as exc:
        log(f"city landuse failed: {exc}")
    try:
        fetch_arcgis(CITY_HEIGHTS, CACHE / "city_heights.geojson", page=1000)
    except Exception as exc:
        log(f"city heights failed: {exc}")
    try:
        fetch_ms()
    except Exception as exc:
        log(f"Microsoft fetch failed: {exc}")
    log("V8 fetch done")


if __name__ == "__main__":
    main()
