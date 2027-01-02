#!/usr/bin/env python3
"""Report Vegas building-building and road-through-building overlaps.

Reads the committed cell scenes, which are the geometry the game actually
loads. Layout JSON is incomplete for some Ring 1 sectors, so scenes are the
source of truth.

Buildings are oriented boxes. The generator used to measure those boxes along
the nearest road tangent, then place them with a street-facing yaw about 90
degrees off that tangent. Width and depth therefore landed on the wrong axes.
This validator checks the boxes that the cell scenes actually instance.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Iterable

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from scene_city import parse_cell, street_as_road  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ROAD_EPS = 0.04
BUILDING_EPS = 0.04

RING_CELLS = {
    "ring00": ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells",
    "ring01": ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells",
    "ring02": ROOT / "Assets/_Project/City/Vegas/Vegas_R02/Cells",
}


def yaw_axes(yaw_deg: float) -> tuple[float, float, float, float]:
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    return rx, rz, tx, tz


def obb_corners(cx: float, cz: float, width: float, depth: float, yaw_deg: float) -> list[tuple[float, float]]:
    rx, rz, tx, tz = yaw_axes(yaw_deg)
    hw, hd = width * 0.5, depth * 0.5
    return [
        (cx + rx * hw * su + tx * hd * sv, cz + rz * hw * su + tz * hd * sv)
        for su, sv in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))
    ]


def building_corners(building: dict) -> list[tuple[float, float]]:
    return obb_corners(
        float(building["centerX"]),
        float(building["centerZ"]),
        float(building["width"]),
        float(building["depth"]),
        float(building.get("yawDeg") or 0.0),
    )


def _axes(corners: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out = []
    n = len(corners)
    for i in range(n):
        x1, z1 = corners[i]
        x2, z2 = corners[(i + 1) % n]
        ex, ez = x2 - x1, z2 - z1
        length = math.hypot(ex, ez) or 1.0
        out.append((-ez / length, ex / length))
    return out


def sat_overlap(a: list[tuple[float, float]], b: list[tuple[float, float]], eps: float = 0.0) -> bool:
    for ax, az in _axes(a) + _axes(b):
        pa = [x * ax + z * az for x, z in a]
        pb = [x * ax + z * az for x, z in b]
        if max(pa) < min(pb) + eps or max(pb) < min(pa) + eps:
            return False
    return True


def road_segments(roads: Iterable[dict]) -> list[dict]:
    segs = []
    for road in roads:
        pts = road.get("points") or []
        width = float(road.get("width") or 8.0)
        name = road.get("name") or road.get("highway") or road.get("id") or "road"
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            if isinstance(p, dict):
                ax, az = float(p["x"]), float(p["z"])
                bx, bz = float(q["x"]), float(q["z"])
            else:
                ax, az = float(p[0]), float(p[1])
                bx, bz = float(q[0]), float(q[1])
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 0.75:
                continue
            yaw = math.degrees(math.atan2(dx, dz))
            segs.append(
                {
                    "id": f"{road.get('id', name)}:{i}",
                    "name": name,
                    "centerX": (ax + bx) * 0.5,
                    "centerZ": (az + bz) * 0.5,
                    "width": width,
                    "depth": length,
                    "yawDeg": yaw,
                    "corners": obb_corners((ax + bx) * 0.5, (az + bz) * 0.5, width, length, yaw),
                }
            )
    return segs


class SpatialHash:
    def __init__(self, cell: float = 32.0):
        self.cell = cell
        self.buckets: dict[tuple[int, int], list[int]] = {}

    def _key(self, x: float, z: float) -> tuple[int, int]:
        return int(math.floor(x / self.cell)), int(math.floor(z / self.cell))

    def insert_corners(self, idx: int, corners: list[tuple[float, float]]) -> None:
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        minx, maxx, minz, maxz = min(xs), max(xs), min(zs), max(zs)
        x0, z0 = self._key(minx, minz)
        x1, z1 = self._key(maxx, maxz)
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                self.buckets.setdefault((x, z), []).append(idx)

    def query_corners(self, corners: list[tuple[float, float]], pad: float = 8.0) -> list[int]:
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        minx, maxx = min(xs) - pad, max(xs) + pad
        minz, maxz = min(zs) - pad, max(zs) + pad
        x0, z0 = self._key(minx, minz)
        x1, z1 = self._key(maxx, maxz)
        found: set[int] = set()
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                found.update(self.buckets.get((x, z), []))
        return list(found)


def find_overlaps(buildings: list[dict], roads: list[dict], eps_road: float = ROAD_EPS, eps_b: float = BUILDING_EPS) -> dict:
    live = [b for b in buildings if not b.get("_removed")]
    segs = roads if roads and "corners" in (roads[0] or {}) else road_segments(roads)
    road_hash = SpatialHash()
    for i, seg in enumerate(segs):
        road_hash.insert_corners(i, seg["corners"])
    b_hash = SpatialHash()
    corners = []
    for i, building in enumerate(live):
        c = building_corners(building)
        corners.append(c)
        b_hash.insert_corners(i, c)

    road_hits = []
    for i, building in enumerate(live):
        for ri in road_hash.query_corners(corners[i], pad=2.0):
            if sat_overlap(corners[i], segs[ri]["corners"], eps=eps_road):
                road_hits.append(
                    {
                        "building": building.get("id"),
                        "name": building.get("name") or "",
                        "road": segs[ri]["name"],
                        "roadId": segs[ri]["id"],
                    }
                )
                break

    building_hits = []
    seen = set()
    for i, building in enumerate(live):
        for j in b_hash.query_corners(corners[i], pad=2.0):
            if j <= i:
                continue
            key = (i, j)
            if key in seen:
                continue
            seen.add(key)
            if sat_overlap(corners[i], corners[j], eps=eps_b):
                building_hits.append(
                    {
                        "a": live[i].get("id"),
                        "b": live[j].get("id"),
                        "aName": live[i].get("name") or "",
                        "bName": live[j].get("name") or "",
                    }
                )
    return {
        "buildings": len(live),
        "roadHits": road_hits,
        "buildingHits": building_hits,
        "roadHitCount": len(road_hits),
        "buildingHitCount": len(building_hits),
    }


def load_scenes(rings: list[str]) -> tuple[list[dict], list[dict]]:
    buildings = []
    roads = []
    for ring in rings:
        folder = RING_CELLS[ring]
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.unity")):
            parsed = parse_cell(path)
            buildings.extend(parsed["buildings"])
            roads.extend(street_as_road(street) for street in parsed["streets"])
    return buildings, roads


def validate_overlaps(rings: list[str] | None = None) -> str:
    rings = rings or ["ring00", "ring01", "ring02"]
    buildings, roads = load_scenes(rings)
    report = find_overlaps(buildings, roads)
    lines = [
        "vegas overlap validation",
        f"rings: {', '.join(rings)}",
        f"buildings: {report['buildings']}",
        f"street segments: {len(roads)}",
    ]
    if report["roadHitCount"] == 0:
        lines.append("PASS: no road geometry passes through a building")
    else:
        lines.append(f"FAIL: {report['roadHitCount']} building(s) intersect a road")
        for hit in report["roadHits"][:20]:
            lines.append(f"  road {hit['building']} x {hit['road']}")
    if report["buildingHitCount"] == 0:
        lines.append("PASS: no building footprints intersect")
    else:
        lines.append(f"FAIL: {report['buildingHitCount']} building-building overlap(s)")
        for hit in report["buildingHits"][:20]:
            lines.append(f"  buildings {hit['a']} x {hit['b']}")
    ok = report["roadHitCount"] == 0 and report["buildingHitCount"] == 0
    lines.append("All checks passed (2)." if ok else "overlap check failed.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Vegas building and road overlaps.")
    parser.add_argument("--ring", action="append", choices=("ring00", "ring01", "ring02"))
    args = parser.parse_args()
    text = validate_overlaps(args.ring)
    print(text)
    return 0 if "FAIL:" not in text else 1


if __name__ == "__main__":
    raise SystemExit(main())
