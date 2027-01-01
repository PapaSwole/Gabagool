#!/usr/bin/env python3
"""Fetch OSM + clip cached city/MS footprints for one Vegas ring."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent
CACHE = PIPELINE.parent / ".cache" / "vegas"
USER_AGENT = "GabagoolCityPipeline/1.0 (vegas 1to1 ring builder)"
OVERPASS_ENDPOINTS = [
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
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


def overpass_query(ring: dict) -> str:
    south, west, north, east = ring["south"], ring["west"], ring["north"], ring["east"]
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
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Overpass fetch failed: {last_error}")


def fetch_ring(ring_id: str, skip_fetch: bool = False) -> Path:
    cfg = load_config()
    ring = ring_by_id(cfg, ring_id)
    CACHE.mkdir(parents=True, exist_ok=True)
    osm_path = CACHE / f"{ring_id}_osm.json"
    if skip_fetch and osm_path.exists():
        print(f"Reusing cached OSM {osm_path}")
        return CACHE
    osm = fetch_overpass(ring)
    osm_path.write_text(json.dumps(osm))
    print(f"Fetched {ring_id} OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")
    return CACHE
