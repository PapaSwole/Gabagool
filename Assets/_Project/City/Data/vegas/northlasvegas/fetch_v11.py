#!/usr/bin/env python3
"""Fetch the missing V11 strips: west of -115.255 and north of 36.310."""

from __future__ import annotations

import gzip
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/v11"
OLD = ROOT / "Tools/CityPipeline/.cache/vegas/north"
LOG = Path("/tmp/vegas_north_logs/v11_fetch.log")
UA = "GabagoolCityPipeline/1.0 (vegas v11)"
OVERPASS = [
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
# Coordinator V11 bounds with a small pad.
FULL = dict(south=36.190, west=-115.385, north=36.345, east=-115.015)
STRIPS = [
    dict(id="west", south=36.190, west=-115.385, north=36.345, east=-115.250),
    dict(id="north", south=36.305, west=-115.255, north=36.345, east=-115.015),
]
TILE = 0.03


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + " " + msg
    with LOG.open("a") as fh:
        fh.write(line + "\n")
    print(line, flush=True)


def request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def query(b: dict) -> str:
    bb = f"{b['south']},{b['west']},{b['north']},{b['east']}"
    return f"""
[out:json][timeout:180];
(
  way["building"]({bb});
  way["highway"]({bb});
  way["landuse"]({bb});
  way["amenity"]({bb});
  node["shop"]({bb});
  node["amenity"]({bb});
);
out geom;
""".strip()


def tiles(strip: dict) -> list[dict]:
    out = []
    lat = strip["south"]
    r = 0
    while lat < strip["north"] - 1e-9:
        lon = strip["west"]
        c = 0
        north = min(strip["north"], lat + TILE)
        while lon < strip["east"] - 1e-9:
            east = min(strip["east"], lon + TILE)
            out.append({"id": f"{strip['id']}_{r:02d}_{c:02d}", "south": lat, "west": lon, "north": north, "east": east})
            lon = east
            c += 1
        lat = north
        r += 1
    return out


def fetch_osm() -> None:
    for strip in STRIPS:
        for tile in tiles(strip):
            out = CACHE / f"osm_{tile['id']}.json"
            if out.exists() and out.stat().st_size > 100:
                continue
            body = urllib.parse.urlencode({"data": query(tile)}).encode()
            last = None
            ok = False
            for endpoint in OVERPASS:
                for attempt in range(3):
                    try:
                        log(f"OSM {tile['id']} {endpoint} attempt {attempt+1}")
                        parsed = json.loads(request(endpoint, data=body, timeout=200).decode())
                        if "elements" in parsed:
                            out.write_text(json.dumps(parsed))
                            log(f"OSM {tile['id']} OK {len(parsed['elements'])}")
                            ok = True
                            break
                    except Exception as exc:  # noqa: BLE001
                        last = exc
                        log(f"OSM {tile['id']} FAIL {exc}")
                        time.sleep(2 * (attempt + 1))
                if ok:
                    break
            if not ok:
                raise RuntimeError(f"{tile['id']} failed: {last}")


def clip_ms() -> None:
    out = CACHE / "ms_footprints.geojson"
    if out.exists() and out.stat().st_size > 1000:
        log("MS already clipped")
        return
    features = []
    tile_dir = OLD / "ms_tiles"
    # Existing tile may not cover the west/north edges. Clip whatever we have,
    # then download the covering quadkey again if the old tile is missing.
    tiles_gz = list(tile_dir.glob("*.csv.gz")) if tile_dir.exists() else []
    if not tiles_gz:
        raise SystemExit("Microsoft tile cache missing; rerun north fetch first")
    for tile in tiles_gz:
        raw = gzip.decompress(tile.read_bytes()).decode()
        for line in raw.splitlines():
            if not line.strip():
                continue
            parsed = json.loads(line)
            geom = parsed.get("geometry") if parsed.get("type") == "Feature" else parsed
            props = parsed.get("properties") or {}
            if not geom or geom.get("type") != "Polygon":
                continue
            coords = geom["coordinates"][0]
            xs = [c[0] for c in coords]
            ys = [c[1] for c in coords]
            if max(xs) < FULL["west"] or min(xs) > FULL["east"] or max(ys) < FULL["south"] or min(ys) > FULL["north"]:
                continue
            features.append({"type": "Feature", "properties": {"height": props.get("height")}, "geometry": geom})
    out.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    log(f"MS clipped {len(features)}")


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "bbox.json").write_text(json.dumps(FULL, indent=2) + "\n")
    clip_ms()
    fetch_osm()
    log("v11 fetch done")


if __name__ == "__main__":
    main()
