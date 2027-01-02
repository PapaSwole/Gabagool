#!/usr/bin/env python3
"""Fetch OSM, Clark County footprints, and Microsoft fallback for Vegas South Strip."""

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

ROOT = Path(__file__).resolve().parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/south_strip"
UA = "GabagoolCityPipeline/1.0 (vegas south strip)"
OVERPASS = [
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

# Russell/Tropicana, I-15/Koval, plus Allegiant west and Welcome sign south.
BBOX = {"south": 36.078, "west": -115.192, "north": 36.105, "east": -115.158}


def _request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def overpass(kind: str, south: float, west: float, north: float, east: float) -> dict:
    bbox = f"{south},{west},{north},{east}"
    if kind == "roads":
        body = f'way["highway"]({bbox});'
    elif kind == "buildings":
        body = f'way["building"]({bbox}); relation["building"]({bbox});'
    else:
        body = (
            f'node["amenity"]({bbox}); node["shop"]({bbox}); node["tourism"]({bbox});'
            f'node["leisure"]({bbox}); way["amenity"]({bbox}); way["tourism"]({bbox});'
            f'way["leisure"]({bbox}); way["landuse"]({bbox});'
            f'node["highway"="traffic_signals"]({bbox}); node["highway"="bus_stop"]({bbox});'
        )
    query = f"[out:json][timeout:120];({body});out geom;"
    payload = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for ep in OVERPASS:
        for attempt in range(4):
            try:
                parsed = json.loads(_request(ep, payload, timeout=150).decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = ep
                    return parsed
                last = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last = exc
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Overpass {kind} failed: {last}")


def fetch_osm() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / "osm.json"
    if out.exists() and out.stat().st_size > 1000:
        print(f"Reusing {out}")
        return
    elements, seen = [], set()
    steps = 3
    dlat = (BBOX["north"] - BBOX["south"]) / steps
    dlon = (BBOX["east"] - BBOX["west"]) / steps
    for i in range(steps):
        for j in range(steps):
            south = BBOX["south"] + i * dlat
            north = south + dlat
            west = BBOX["west"] + j * dlon
            east = west + dlon
            for kind in ("roads", "buildings", "pois"):
                tile = CACHE / f"osm_{kind}_{i}_{j}.json"
                if tile.exists() and tile.stat().st_size > 32:
                    parsed = json.loads(tile.read_text())
                    print(f"reuse {kind} {i},{j} {len(parsed.get('elements') or [])}", flush=True)
                else:
                    print(f"fetch {kind} {i},{j}", flush=True)
                    parsed = overpass(kind, south, west, north, east)
                    tile.write_text(json.dumps(parsed))
                    time.sleep(0.8)
                for el in parsed.get("elements") or []:
                    key = (el.get("type"), el.get("id"))
                    if key in seen:
                        continue
                    seen.add(key)
                    elements.append(el)
    out.write_text(json.dumps({"bbox": BBOX, "elements": elements}))
    print(f"OSM elements {len(elements)}", flush=True)


def fetch_arcgis(url: str, page: int = 1000) -> dict:
    features, offset = [], 0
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
        parsed = json.loads(_request(url + "?" + urllib.parse.urlencode(params)).decode())
        batch = parsed.get("features") or []
        features.extend(batch)
        print(f"  arcgis {offset}+{len(batch)}", flush=True)
        if len(batch) < page:
            break
        offset += len(batch)
        if offset > 80000:
            break
        time.sleep(0.12)
    return {"type": "FeatureCollection", "features": features}


def fetch_city() -> None:
    land = CACHE / "city_landuse.geojson"
    if not (land.exists() and land.stat().st_size > 100):
        try:
            data = fetch_arcgis(CITY_LANDUSE)
            land.write_text(json.dumps(data))
            print(f"city landuse {len(data['features'])}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"city landuse failed: {exc}", flush=True)
    heights = CACHE / "city_heights.geojson"
    if not (heights.exists() and heights.stat().st_size > 100):
        try:
            data = fetch_arcgis(CITY_HEIGHTS)
            heights.write_text(json.dumps(data))
            print(f"city heights {len(data['features'])}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"city heights failed: {exc}", flush=True)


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


def fetch_ms() -> None:
    keys = {quadkey(BBOX["south"], BBOX["west"]), quadkey(BBOX["north"], BBOX["east"]),
            quadkey(BBOX["south"], BBOX["east"]), quadkey(BBOX["north"], BBOX["west"])}
    print("MS quadkeys", sorted(keys), flush=True)
    links = None
    for url in MS_LINKS:
        try:
            links = _request(url).decode()
            break
        except Exception as exc:  # noqa: BLE001
            print("MS links fail", exc, flush=True)
    if not links:
        return
    (CACHE / "ms_dataset_links.csv").write_text(links)
    rows = list(csv.DictReader(io.StringIO(links)))
    best = {}
    for row in rows:
        qk = (row.get("QuadKey") or "").strip()
        if qk not in keys:
            continue
        loc = (row.get("Location") or "").strip()
        size = row.get("Size") or ""
        prev = best.get(qk)
        # Prefer UnitedStates over coarse regional stubs.
        rank = 2 if loc == "UnitedStates" else 1 if loc == "NorthAmerica" else 0
        if prev is None or rank > prev[0]:
            best[qk] = (rank, row)
    for qk, (_, row) in best.items():
        dest = CACHE / f"ms_{qk}.csv.gz"
        if dest.exists() and dest.stat().st_size > 10000:
            print(f"reuse MS {qk}", flush=True)
            continue
        dest.write_bytes(_request(row["Url"], timeout=300))
        print(f"MS {qk} {dest.stat().st_size} bytes", flush=True)


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "bbox.json").write_text(json.dumps(BBOX, indent=2) + "\n")
    fetch_osm()
    fetch_city()
    fetch_ms()
    print("South Strip cache complete", flush=True)


if __name__ == "__main__":
    main()
