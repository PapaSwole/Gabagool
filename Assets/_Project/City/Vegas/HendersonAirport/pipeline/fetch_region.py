#!/usr/bin/env python3
"""Cache OSM and Microsoft footprints for Henderson, Green Valley, and Harry Reid."""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/henderson_airport"
USER_AGENT = "GabagoolCityPipeline/1.0 (vegas henderson airport)"
OVERPASS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]

# Query pad around the assigned region. Clip happens in the layout stage.
BBOX = {"south": 35.945, "west": -115.245, "north": 36.125, "east": -114.895}
TILE = 0.03


def request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def tiles() -> list[tuple[float, float, float, float]]:
    out = []
    lat = BBOX["south"]
    while lat < BBOX["north"] - 1e-9:
        lon = BBOX["west"]
        north = min(BBOX["north"], lat + TILE)
        while lon < BBOX["east"] - 1e-9:
            east = min(BBOX["east"], lon + TILE)
            out.append((lat, lon, north, east))
            lon = east
        lat = north
    return out


def overpass(query: str) -> dict:
    last = None
    body = query.encode()
    for attempt in range(6):
        for endpoint in OVERPASS:
            try:
                raw = request(endpoint, data=body, timeout=180)
                return json.loads(raw.decode())
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last = exc
                print(f"overpass fail {endpoint}: {exc}", flush=True)
                time.sleep(2 + attempt * 3)
    raise RuntimeError(f"overpass failed: {last}")


def fetch_osm() -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    merged: dict[tuple, dict] = {}
    tile_dir = CACHE / "osm_tiles"
    tile_dir.mkdir(exist_ok=True)
    specs = tiles()
    print(f"OSM tiles {len(specs)}", flush=True)
    for i, (south, west, north, east) in enumerate(specs):
        path = tile_dir / f"t_{south:.3f}_{west:.3f}.json"
        if path.exists() and path.stat().st_size > 40:
            payload = json.loads(path.read_text())
        else:
            query = f"""
[out:json][timeout:90];
(
  way["highway"]({south},{west},{north},{east});
  way["building"]({south},{west},{north},{east});
  way["aeroway"]({south},{west},{north},{east});
  way["leisure"~"park|golf_course|stadium"]({south},{west},{north},{east});
  node["amenity"~"bank|casino|restaurant|bar|nightclub|fuel|marketplace"]({south},{west},{north},{east});
  node["shop"]({south},{west},{north},{east});
  node["tourism"~"hotel|motel|attraction"]({south},{west},{north},{east});
  node["aeroway"~"terminal|gate"]({south},{west},{north},{east});
);
out geom;
"""
            print(f"fetch tile {i+1}/{len(specs)} {south:.3f},{west:.3f}", flush=True)
            payload = overpass(query)
            path.write_text(json.dumps(payload))
            time.sleep(0.4)
        for el in payload.get("elements", []):
            merged[(el.get("type"), el.get("id"))] = el
    out = CACHE / "osm.json"
    out.write_text(json.dumps({"elements": list(merged.values())}))
    print(f"OSM elements {len(merged)} -> {out}", flush=True)
    return out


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
            keys.add(quadkey(lat, lon))
            lon += 0.02
        lat += 0.02
    keys.add(quadkey(BBOX["north"], BBOX["east"]))
    return keys


def fetch_microsoft() -> list[Path]:
    CACHE.mkdir(parents=True, exist_ok=True)
    wanted = covering_quadkeys()
    print(f"Microsoft quadkeys {sorted(wanted)}", flush=True)
    links = None
    last = None
    for url in MS_LINKS:
        try:
            links = request(url, timeout=120).decode()
            break
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
    if not links:
        raise RuntimeError(f"Microsoft links failed: {last}")
    written = []
    for row in csv.DictReader(io.StringIO(links)):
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
        print(f"download Microsoft {qk}", flush=True)
        dest.write_bytes(request(tile_url, timeout=240))
        written.append(dest)
        print(f"wrote {dest.name} {dest.stat().st_size}", flush=True)
    # sanity: gzip readable
    for path in written:
        with gzip.open(path, "rt") as handle:
            handle.readline()
    print(f"Microsoft tiles {len(written)}", flush=True)
    return written


def main() -> None:
    fetch_microsoft()
    fetch_osm()


if __name__ == "__main__":
    main()
