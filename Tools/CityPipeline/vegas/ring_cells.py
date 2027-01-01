#!/usr/bin/env python3
"""Cell-grid membership for Vegas 1:1 rings.

Rings after Ring 0 are defined by 128 m cells, not by the old annulus/bbox
filters. A cell belongs to a ring when its integer (x, z) is inside the ring
grid and not already claimed by an earlier generated ring.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent
ROOT = PIPELINE.parents[2]
MANIFEST_PATH = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
CONFIG_PATH = PIPELINE / "config.json"
CELL = 128.0
SECTOR_COUNT = 10
SECTOR_DEGREES = 360.0 / SECTOR_COUNT

# Ring 1 is the square of cells x,z in [-14, 13], minus Ring 0.
RING01_CELL_MIN = -14
RING01_CELL_MAX = 13

# Ring 2 covers the North Strip / Strat cells south of the Ring 1 square,
# matching the planned WGS84 bbox without overlapping rings 0-1.
RING02_CELL_MIN_X = -24
RING02_CELL_MAX_X = -10
RING02_CELL_MIN_Z = -37
RING02_CELL_MAX_Z = -15

METER_HIGHWAYS = {
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential",
    "living_street", "pedestrian",
}
PALM_HIGHWAYS = {
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "pedestrian",
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return load_json(MANIFEST_PATH)
    return load_json(CONFIG_PATH)


def ring_record(ring_id: str, source: dict | None = None) -> dict:
    data = source or load_manifest()
    for ring in data.get("rings") or []:
        if ring.get("id") == ring_id:
            return ring
    cfg = load_json(CONFIG_PATH)
    for ring in cfg.get("rings") or []:
        if ring.get("id") == ring_id:
            return ring
    raise KeyError(ring_id)


def cell_of(x: float, z: float, cell: float = CELL) -> tuple[int, int]:
    return int(math.floor(x / cell)), int(math.floor(z / cell))


def cell_center(x: int, z: int, cell: float = CELL) -> tuple[float, float]:
    return (x + 0.5) * cell, (z + 0.5) * cell


def cell_angle(x: int, z: int, cell: float = CELL) -> float:
    cx, cz = cell_center(x, z, cell)
    return math.degrees(math.atan2(cz, cx)) % 360.0


def cells_from_ring_entry(ring: dict) -> set[tuple[int, int]]:
    listed = ring.get("cells") or []
    if listed:
        return {(int(c["x"]), int(c["z"])) for c in listed}
    return set()


def occupied_cells_before(ring_id: str, manifest: dict | None = None) -> set[tuple[int, int]]:
    data = manifest or load_manifest()
    occupied: set[tuple[int, int]] = set()
    for ring in data.get("rings") or []:
        if ring.get("id") == ring_id:
            break
        occupied |= cells_from_ring_entry(ring)
        if ring.get("id") == "ring00" and not cells_from_ring_entry(ring):
            occupied |= ring00_cells_from_disk()
    return occupied


def ring00_cells_from_disk() -> set[tuple[int, int]]:
    folder = ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells"
    out = set()
    if not folder.exists():
        return out
    for path in folder.glob("Vegas_R00_Cell_*.unity"):
        stem = path.stem.replace("Vegas_R00_Cell_", "")
        xs, zs = stem.split("_")
        out.add((int(xs), int(zs)))
    return out


def grid_cells(min_x: int, max_x: int, min_z: int, max_z: int) -> list[tuple[int, int]]:
    return [(x, z) for x in range(min_x, max_x + 1) for z in range(min_z, max_z + 1)]


def ring_cell_bounds(ring: dict) -> tuple[int, int, int, int] | None:
    keys = ("cellMinX", "cellMaxX", "cellMinZ", "cellMaxZ")
    if all(k in ring for k in keys):
        return int(ring["cellMinX"]), int(ring["cellMaxX"]), int(ring["cellMinZ"]), int(ring["cellMaxZ"])
    bounds = ring.get("cellBounds") or {}
    if all(k in bounds for k in keys):
        return int(bounds["cellMinX"]), int(bounds["cellMaxX"]), int(bounds["cellMinZ"]), int(bounds["cellMaxZ"])
    if ring.get("id") == "ring01":
        return RING01_CELL_MIN, RING01_CELL_MAX, RING01_CELL_MIN, RING01_CELL_MAX
    if ring.get("id") == "ring02":
        return RING02_CELL_MIN_X, RING02_CELL_MAX_X, RING02_CELL_MIN_Z, RING02_CELL_MAX_Z
    return None


def ring_cells(ring_id: str, manifest: dict | None = None) -> list[tuple[int, int]]:
    data = manifest or load_manifest()
    ring = ring_record(ring_id, data)
    listed = cells_from_ring_entry(ring)
    if listed and ring.get("status") == "generated":
        return sorted(listed)
    bounds = ring_cell_bounds(ring)
    occupied = occupied_cells_before(ring_id, data)
    if bounds:
        min_x, max_x, min_z, max_z = bounds
        return sorted(c for c in grid_cells(min_x, max_x, min_z, max_z) if c not in occupied)
    if listed:
        return sorted(listed)
    return []


def ring_cell_set(ring_id: str, manifest: dict | None = None) -> set[tuple[int, int]]:
    return set(ring_cells(ring_id, manifest))


def sector_index_for_angle(angle: float) -> int:
    return int(angle // SECTOR_DEGREES) + 1


def sector_cells(ring_id: str, sector: int, manifest: dict | None = None) -> list[tuple[int, int]]:
    cells = ring_cells(ring_id, manifest)
    ring = ring_record(ring_id, manifest)
    split = (ring.get("sectorSplit") or {}).get("mode") or ("angle" if ring_id == "ring01" else "bands")
    if split == "angle":
        lo = (sector - 1) * SECTOR_DEGREES
        hi = sector * SECTOR_DEGREES
        return [c for c in cells if lo <= cell_angle(*c) < hi]
    return band_sector_cells(cells, sector)


def band_sector_cells(cells: list[tuple[int, int]], sector: int, sector_count: int = SECTOR_COUNT) -> list[tuple[int, int]]:
    if not cells:
        return []
    ordered = sorted(cells, key=lambda c: (c[1], c[0]))
    n = len(ordered)
    start = (sector - 1) * n // sector_count
    end = sector * n // sector_count
    return ordered[start:end]


def sector_bounds(cells: list[tuple[int, int]], cell: float = CELL) -> dict:
    xs = [c[0] for c in cells]
    zs = [c[1] for c in cells]
    return {
        "minCellX": min(xs),
        "maxCellX": max(xs),
        "minCellZ": min(zs),
        "maxCellZ": max(zs),
        "minX": min(xs) * cell,
        "maxX": (max(xs) + 1) * cell,
        "minZ": min(zs) * cell,
        "maxZ": (max(zs) + 1) * cell,
    }


def parse_cell_token(token: str) -> tuple[int, int]:
    text = token.strip().replace(":", ",").replace("_", ",")
    parts = [p for p in text.split(",") if p]
    if len(parts) != 2:
        raise ValueError(f"Bad cell token {token!r}; use x,z")
    return int(parts[0]), int(parts[1])


def parse_cells_arg(value: str | None) -> list[tuple[int, int]] | None:
    if not value:
        return None
    return [parse_cell_token(part) for part in value.split(";") if part.strip()]


def meters_fit(highway: str) -> bool:
    return highway in METER_HIGHWAYS


def palms_fit(highway: str) -> bool:
    return highway in PALM_HIGHWAYS


def ring_fetch_bbox(ring_id: str, pad_m: float = 220.0) -> dict:
    from projection import LocalTangentPlane

    cfg = load_json(CONFIG_PATH)
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    cells = ring_cells(ring_id)
    if not cells:
        ring = ring_record(ring_id)
        return {k: ring[k] for k in ("south", "west", "north", "east")}
    bounds = sector_bounds(cells)
    corners = [
        (bounds["minX"] - pad_m, bounds["minZ"] - pad_m),
        (bounds["minX"] - pad_m, bounds["maxZ"] + pad_m),
        (bounds["maxX"] + pad_m, bounds["minZ"] - pad_m),
        (bounds["maxX"] + pad_m, bounds["maxZ"] + pad_m),
    ]
    lats, lons = [], []
    for x, z in corners:
        lat, lon = proj.to_wgs84(x, z)
        lats.append(lat)
        lons.append(lon)
    return {"south": min(lats), "west": min(lons), "north": max(lats), "east": max(lons)}
