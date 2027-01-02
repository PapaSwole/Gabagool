#!/usr/bin/env python3
"""Vegas georeference for lighting and performance placement.

Reads the coordinator vegas.json / vegas_georeference.json when those files
exist. Falls back to the Fremont origin used by Ring 0-2 so probes line up
with the committed city. The Strip point 36.1147, -115.1728 is recorded as
the published fallback landmark, not as a second world origin.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]

CANDIDATE_CONFIGS = [
    ROOT / "Tools/CityPipeline/city/vegas.json",
    ROOT / "Assets/_Project/City/Data/vegas/vegas.json",
    ROOT / "Assets/_Project/City/Data/vegas/signage/inputs/vegas.json",
    ROOT / "Tools/CityPipeline/vegas/config.json",
]
CANDIDATE_GEOREF = [
    ROOT / "Assets/_Project/City/Data/vegas/vegas_georeference.json",
    ROOT / "Assets/_Project/City/Data/vegas/signage/inputs/vegas_georeference.json",
]

FREMONT_LAT = 36.17005
FREMONT_LON = -115.14155
STRIP_LAT = 36.1147
STRIP_LON = -115.1728
WGS84_A = 6378137.0
WGS84_E2 = 6.69437999014e-3


def _load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text())


def load_config() -> dict:
    for path in CANDIDATE_CONFIGS:
        data = _load_json(path)
        if data:
            data["_source"] = str(path.relative_to(ROOT))
            return data
    return {
        "id": "vegas",
        "originLat": FREMONT_LAT,
        "originLon": FREMONT_LON,
        "originName": "Fremont Street / Downtown Las Vegas geographic anchor",
        "south": 36.0,
        "west": -115.38,
        "north": 36.34,
        "east": -115.02,
        "cellSizeMeters": 128,
        "projection": "equirectangular fallback, +X east, +Z north, 1 unit = 1 m",
        "_source": "fallback",
    }


def load_georeference() -> dict | None:
    for path in CANDIDATE_GEOREF:
        data = _load_json(path)
        if data:
            data["_source"] = str(path.relative_to(ROOT))
            return data
    return None


def _radii(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    sin_lat = math.sin(lat)
    denom = math.sqrt(1.0 - WGS84_E2 * sin_lat * sin_lat)
    n = WGS84_A / denom
    m = WGS84_A * (1.0 - WGS84_E2) / (denom ** 3)
    return m, n * math.cos(lat)


class VegasProjection:
    def __init__(self, origin_lat: float, origin_lon: float, mode: str = "tangent"):
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        self.mode = mode
        self.m_per_deg_lat, self.m_per_deg_lon = _radii(origin_lat)
        # meters per degree of latitude/longitude at origin
        self.m_lat = self.m_per_deg_lat * math.pi / 180.0
        self.m_lon = self.m_per_deg_lon * math.pi / 180.0

    def to_local(self, lat: float, lon: float) -> tuple[float, float]:
        x = (lon - self.origin_lon) * self.m_lon
        z = (lat - self.origin_lat) * self.m_lat
        return x, z

    def to_ll(self, x: float, z: float) -> tuple[float, float]:
        lat = self.origin_lat + z / self.m_lat
        lon = self.origin_lon + x / self.m_lon
        return lat, lon


def active_projection() -> tuple[VegasProjection, dict]:
    cfg = load_config()
    georef = load_georeference()
    origin_lat = float(cfg.get("originLat", FREMONT_LAT))
    origin_lon = float(cfg.get("originLon", FREMONT_LON))
    if georef and isinstance(georef.get("worldOrigin"), dict):
        origin_lat = float(georef["worldOrigin"].get("lat", origin_lat))
        origin_lon = float(georef["worldOrigin"].get("lon", origin_lon))
    projection_name = str(cfg.get("projection") or "")
    mode = "equirectangular" if "equirectangular" in projection_name.lower() else "tangent"
    proj = VegasProjection(origin_lat, origin_lon, mode=mode)
    meta = {
        "configSource": cfg.get("_source"),
        "georefSource": None if georef is None else georef.get("_source"),
        "originLat": origin_lat,
        "originLon": origin_lon,
        "originName": cfg.get("originName") or (georef or {}).get("worldOrigin", {}).get("name"),
        "projection": cfg.get("projection"),
        "mode": mode,
        "south": cfg.get("south", 36.0),
        "west": cfg.get("west", -115.38),
        "north": cfg.get("north", 36.34),
        "east": cfg.get("east", -115.02),
        "cellSizeMeters": cfg.get("cellSizeMeters", 128),
        "stripFallback": {
            "lat": STRIP_LAT,
            "lon": STRIP_LON,
            "world": dict(zip(("x", "z"), proj.to_local(STRIP_LAT, STRIP_LON))),
        },
        "metersPerDegreeAtOrigin": {"lat": proj.m_lat, "lon": proj.m_lon},
    }
    return proj, meta


if __name__ == "__main__":
    proj, meta = active_projection()
    print(json.dumps(meta, indent=2))
    print("strip", proj.to_local(STRIP_LAT, STRIP_LON))
    print("fremont", proj.to_local(FREMONT_LAT, FREMONT_LON))
