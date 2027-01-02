#!/usr/bin/env python3
"""Vegas georeference. Reads coordinator vegas.json when present."""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
CACHE = Path("/tmp/vegas-parking-cache")

# Fallback from the swarm brief: Las Vegas Strip, equirectangular.
FALLBACK_LAT = 36.1147
FALLBACK_LON = -115.1728

CANDIDATES = [
    ROOT / "Tools/CityPipeline/city/vegas.json",
    ROOT / "Assets/_Project/City/Data/vegas/vegas.json",
    ROOT / "Assets/_Project/City/Data/vegas/vegas_georeference.json",
    CACHE / "vegas.json",
    CACHE / "vegas_georeference.json",
    ROOT / "Tools/CityPipeline/vegas/config.json",
]


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


class Frame:
    def __init__(self, lat: float, lon: float, source: str, path: str, cfg: dict):
        self.origin_lat = lat
        self.origin_lon = lon
        self.source = source
        self.path = path
        self.cfg = cfg
        self.m_lat, self.m_lon = meters_per_degree(lat)

    def to_local(self, lat: float, lon: float) -> tuple[float, float]:
        x = (lon - self.origin_lon) * self.m_lon
        z = (lat - self.origin_lat) * self.m_lat
        return x, z

    def to_wgs84(self, x: float, z: float) -> tuple[float, float]:
        lat = self.origin_lat + z / self.m_lat
        lon = self.origin_lon + x / self.m_lon
        return lat, lon


def _read_origin(data: dict) -> tuple[float, float] | None:
    if "originLat" in data and "originLon" in data:
        return float(data["originLat"]), float(data["originLon"])
    world = data.get("worldOrigin") or {}
    if "lat" in world and "lon" in world:
        return float(world["lat"]), float(world["lon"])
    return None


def resolve() -> Frame:
    for path in CANDIDATES:
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError:
            continue
        origin = _read_origin(data)
        if origin:
            return Frame(origin[0], origin[1], "vegas.json", str(path), data)
    cfg = {
        "south": 36.0,
        "west": -115.38,
        "north": 36.34,
        "east": -115.02,
        "originLat": FALLBACK_LAT,
        "originLon": FALLBACK_LON,
    }
    return Frame(FALLBACK_LAT, FALLBACK_LON, "fallback-strip-equirectangular", "", cfg)


def valley_bbox(frame: Frame) -> dict:
    cfg = frame.cfg
    return {
        "south": float(cfg.get("south", 36.0)),
        "west": float(cfg.get("west", -115.38)),
        "north": float(cfg.get("north", 36.34)),
        "east": float(cfg.get("east", -115.02)),
    }
