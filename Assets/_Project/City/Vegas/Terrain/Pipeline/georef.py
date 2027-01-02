#!/usr/bin/env python3
"""Vegas georeference for the terrain layer.

Reads coordinator files when they exist, otherwise uses the Fremont origin
already shared by Rings 0-2. +X east, +Z north, 1 unit = 1 meter.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]

SEARCH = [
    ROOT / "Tools/CityPipeline/city/vegas.json",
    ROOT / "config/cities/vegas.json",
    ROOT / "Assets/_Project/City/Data/vegas/vegas.json",
    ROOT / "Assets/_Project/City/Data/vegas/vegas_georeference.json",
    ROOT / "Tools/CityPipeline/vegas/config.json",
    ROOT / "Assets/_Project/City/Data/vegas_manifest.json",
]

FALLBACK = {
    "originLat": 36.17005,
    "originLon": -115.14155,
    "originName": "Fremont Street / Downtown Las Vegas geographic anchor",
    "south": 36.0,
    "west": -115.38,
    "north": 36.34,
    "east": -115.02,
    "source": "fallback-fremont",
}


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


def _from_payload(data: dict, source: str) -> dict:
    origin = data.get("worldOrigin") or {}
    lat = data.get("originLat", origin.get("lat", FALLBACK["originLat"]))
    lon = data.get("originLon", origin.get("lon", FALLBACK["originLon"]))
    bbox = data.get("valleyBbox") or data
    return {
        "originLat": float(lat),
        "originLon": float(lon),
        "originName": data.get("originName") or origin.get("name") or FALLBACK["originName"],
        "south": float(bbox.get("south", FALLBACK["south"])),
        "west": float(bbox.get("west", FALLBACK["west"])),
        "north": float(bbox.get("north", FALLBACK["north"])),
        "east": float(bbox.get("east", FALLBACK["east"])),
        "source": source,
    }


def load_georef() -> dict:
    for path in SEARCH:
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        return _from_payload(data, str(path.relative_to(ROOT)))
    return dict(FALLBACK)


class LocalFrame:
    def __init__(self, georef: dict | None = None):
        self.georef = georef or load_georef()
        self.origin_lat = self.georef["originLat"]
        self.origin_lon = self.georef["originLon"]
        self.m_lat, self.m_lon = meters_per_degree(self.origin_lat)

    def to_local(self, lat: float, lon: float) -> tuple[float, float]:
        x = (lon - self.origin_lon) * self.m_lon
        z = (lat - self.origin_lat) * self.m_lat
        return x, z

    def to_wgs84(self, x: float, z: float) -> tuple[float, float]:
        lat = self.origin_lat + z / self.m_lat
        lon = self.origin_lon + x / self.m_lon
        return lat, lon
