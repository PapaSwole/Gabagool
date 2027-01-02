#!/usr/bin/env python3
"""V8 Eastside frame: Fremont origin, region polygon, existing Ring 0-2 cells."""

from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parents[4]
CONFIG = ROOT / "config/cities/vegas.json"
REGIONS = ROOT / "Assets/_Project/City/Data/vegas/vegas_regions.geojson"
MANIFEST = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas/east"
DATA = ROOT / "Assets/_Project/City/Data/vegas/eastside"
SCENE_ROOT = ROOT / "Assets/_Project/City/Vegas/Eastside"
MESH_ROOT = ROOT / "Assets/_Project/City/Meshes/Eastside"
CELL = 128.0


def load_config() -> dict:
    return json.loads(CONFIG.read_text())


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


class Frame:
    def __init__(self) -> None:
        cfg = load_config()
        self.origin_lat = float(cfg["originLat"])
        self.origin_lon = float(cfg["originLon"])
        self.m_lat, self.m_lon = meters_per_degree(self.origin_lat)

    def to_local(self, lat: float, lon: float) -> tuple[float, float]:
        return (lon - self.origin_lon) * self.m_lon, (lat - self.origin_lat) * self.m_lat

    def to_wgs84(self, x: float, z: float) -> tuple[float, float]:
        return self.origin_lat + z / self.m_lat, self.origin_lon + x / self.m_lon


def load_v8():
    data = json.loads(REGIONS.read_text())
    for feat in data["features"]:
        if (feat.get("properties") or {}).get("id") == "V8":
            geom = shape(feat["geometry"])
            if not geom.is_valid:
                geom = geom.buffer(0)
            return geom, feat["properties"]
    raise RuntimeError("V8 polygon missing from vegas_regions.geojson")


def existing_ring_cells() -> set[tuple[int, int]]:
    manifest = json.loads(MANIFEST.read_text())
    cells = set()
    for ring in manifest.get("rings") or []:
        if ring.get("id") not in {"ring00", "ring01", "ring02"}:
            continue
        for cell in ring.get("cells") or []:
            cells.add((int(cell["x"]), int(cell["z"])))
    return cells


def cell_of(x: float, z: float) -> tuple[int, int]:
    return math.floor(x / CELL), math.floor(z / CELL)


class Region:
    def __init__(self) -> None:
        self.frame = Frame()
        self.poly, self.props = load_v8()
        self.prepared = prep(self.poly)
        self.skip_cells = existing_ring_cells()

    def contains_ll(self, lat: float, lon: float) -> bool:
        return self.prepared.contains(Point(lon, lat)) or self.poly.touches(Point(lon, lat))

    def contains_xz(self, x: float, z: float) -> bool:
        lat, lon = self.frame.to_wgs84(x, z)
        return self.contains_ll(lat, lon)

    def cell_allowed(self, cx: int, cz: int) -> bool:
        if (cx, cz) in self.skip_cells:
            return False
        x = (cx + 0.5) * CELL
        z = (cz + 0.5) * CELL
        return self.contains_xz(x, z)
