#!/usr/bin/env python3
"""Fetch OSM parking, arrivals, buildings, and roads for the Las Vegas valley."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

CACHE = Path("/tmp/vegas-parking-cache")
USER_AGENT = "GabagoolVegasParking/1.0 (Ricky-bot-15; OSM ODbL)"
ENDPOINTS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
]


def load_georef() -> dict:
    for path in (
        Path("Tools/CityPipeline/city/vegas.json"),
        CACHE / "vegas.json",
        Path("Tools/CityPipeline/vegas/config.json"),
    ):
        if path.exists():
            return json.loads(path.read_text())
    return {
        "south": 36.0,
        "west": -115.38,
        "north": 36.34,
        "east": -115.02,
        "originLat": 36.1147,
        "originLon": -115.1728,
        "osmTileDegrees": 0.06,
    }


def tiles(cfg: dict, step: float) -> list[tuple[float, float, float, float]]:
    south, west, north, east = cfg["south"], cfg["west"], cfg["north"], cfg["east"]
    out = []
    lat = south
    while lat < north - 1e-9:
        lon = west
        nlat = min(north, lat + step)
        while lon < east - 1e-9:
            nlon = min(east, lon + step)
            out.append((lat, lon, nlat, nlon))
            lon = nlon
        lat = nlat
    return out


def overpass(query: str, timeout: int = 180) -> dict:
    data = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for endpoint in ENDPOINTS:
        for attempt in range(3):
            try:
                req = urllib.request.Request(
                    endpoint, data=data, headers={"User-Agent": USER_AGENT}
                )
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return json.loads(resp.read().decode())
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last = exc
                time.sleep(2 + attempt * 3)
    raise RuntimeError(f"Overpass failed: {last}")


def parking_query(s, w, n, e) -> str:
    return f"""
[out:json][timeout:120];
(
  way["amenity"="parking"]({s},{w},{n},{e});
  relation["amenity"="parking"]({s},{w},{n},{e});
  way["building"="parking"]({s},{w},{n},{e});
  relation["building"="parking"]({s},{w},{n},{e});
  way["parking"~"surface|multi-storey|underground|rooftop|carports"]({s},{w},{n},{e});
  node["amenity"="taxi"]({s},{w},{n},{e});
  way["amenity"="taxi"]({s},{w},{n},{e});
  way["building"="roof"]({s},{w},{n},{e});
  way["highway"="service"]["covered"="yes"]({s},{w},{n},{e});
  way["tourism"="hotel"]({s},{w},{n},{e});
  way["amenity"="casino"]({s},{w},{n},{e});
  way["building"="hotel"]({s},{w},{n},{e});
  relation["tourism"="hotel"]({s},{w},{n},{e});
  relation["building"="hotel"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
"""


def building_query(s, w, n, e) -> str:
    return f"""
[out:json][timeout:120];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
"""


def road_query(s, w, n, e) -> str:
    return f"""
[out:json][timeout:120];
(
  way["highway"~"motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link"]({s},{w},{n},{e});
);
out body;
>;
out skel qt;
"""


def merge_elements(chunks: list[dict]) -> dict:
    seen = set()
    elements = []
    for chunk in chunks:
        for el in chunk.get("elements") or []:
            key = (el.get("type"), el.get("id"))
            if key in seen:
                continue
            seen.add(key)
            elements.append(el)
    return {"copyright": "OpenStreetMap contributors, ODbL", "elements": elements}


def fetch_tile(name: str, query_fn, idx: int, bbox) -> dict:
    tile_path = CACHE / f"{name}_{idx:03d}.json"
    if tile_path.exists() and tile_path.stat().st_size > 50:
        return json.loads(tile_path.read_text())
    s, w, n, e = bbox
    print(f"  {name} tile {idx} {s:.3f},{w:.3f},{n:.3f},{e:.3f}", flush=True)
    payload = overpass(query_fn(s, w, n, e))
    tile_path.write_text(json.dumps(payload))
    return payload


def fetch_kind(name: str, query_fn, cfg: dict, step: float) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"osm_{name}.json"
    if out.exists() and out.stat().st_size > 1000:
        print(f"reuse {out}", flush=True)
        return out
    tlist = tiles(cfg, step)
    print(f"{name}: {len(tlist)} tiles step={step}", flush=True)
    chunks = [None] * len(tlist)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = {
            pool.submit(fetch_tile, name, query_fn, i + 1, bbox): i
            for i, bbox in enumerate(tlist)
        }
        for fut in as_completed(futs):
            chunks[futs[fut]] = fut.result()
    merged = merge_elements(chunks)
    out.write_text(json.dumps(merged))
    print(f"wrote {out} elements={len(merged['elements'])}", flush=True)
    return out


def main() -> None:
    cfg = load_georef()
    fetch_kind("parking", parking_query, cfg, 0.08)
    fetch_kind("buildings", building_query, cfg, 0.05)
    fetch_kind("roads", road_query, cfg, 0.05)


if __name__ == "__main__":
    main()
