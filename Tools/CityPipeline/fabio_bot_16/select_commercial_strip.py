#!/usr/bin/env python3
"""Select commercial-strip buildings for the Fabio-bot-16 archetype.

Keeps gameplay archetype as commercial. Adds visualArchetype=commercial_strip
for two-story sun-faded stucco strip malls off the Strip / Downtown, especially
along arterials such as Charleston, Flamingo, Sahara, and Maryland Parkway.
"""

from __future__ import annotations

import math
from typing import Iterable

VISUAL_ARCHETYPE = "commercial_strip"
DOOR_W = 2.4
DOOR_H = 2.8

DOWNTOWN_RADIUS_M = 800.0
STRIP_CORRIDOR_Z_MAX = -1400.0
STRIP_ROAD_DIST_M = 85.0
ARTERIAL_DIST_M = 95.0
MAX_HEIGHT_M = 12.0
MIN_HEIGHT_M = 3.0
MAX_STORIES = 3
MIN_SPAN_M = 8.0

ARTERIAL_TOKENS = (
    "charleston",
    "flamingo",
    "sahara",
    "maryland",
    "tropicana",
    "desert inn",
    "spring mountain",
    "charleston boulevard",
    "flamingo road",
    "sahara avenue",
    "maryland parkway",
)

STRIP_TOKENS = (
    "las vegas boulevard",
    "las vegas blvd",
)


def _norm_name(name: str | None) -> str:
    return (name or "").strip().lower()


def is_alley(name: str | None) -> bool:
    return "alley" in _norm_name(name)


def is_strip_road(name: str | None) -> bool:
    n = _norm_name(name)
    return any(tok in n for tok in STRIP_TOKENS)


def is_arterial_road(name: str | None) -> bool:
    n = _norm_name(name)
    if not n or is_alley(n) or is_strip_road(n):
        return False
    return any(tok in n for tok in ARTERIAL_TOKENS)


def _point_seg_dist(px: float, pz: float, ax: float, az: float, bx: float, bz: float) -> float:
    dx, dz = bx - ax, bz - az
    length2 = dx * dx + dz * dz
    if length2 < 1e-8:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / length2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def nearest_named_road_distance(x: float, z: float, roads: Iterable[dict], predicate) -> float:
    best = 1e9
    for road in roads or []:
        if not predicate(road.get("name")):
            continue
        pts = road.get("points") or []
        if len(pts) == 1:
            best = min(best, math.hypot(x - float(pts[0]["x"]), z - float(pts[0]["z"])))
            continue
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            d = _point_seg_dist(x, z, float(a["x"]), float(a["z"]), float(b["x"]), float(b["z"]))
            if d < best:
                best = d
                if best <= 1.0:
                    return best
    return best


def in_downtown_core(x: float, z: float) -> bool:
    return math.hypot(x, z) < DOWNTOWN_RADIUS_M


def on_strip_corridor(x: float, z: float, roads: Iterable[dict] | None) -> bool:
    if z > STRIP_CORRIDOR_Z_MAX:
        return False
    if roads:
        return nearest_named_road_distance(x, z, roads, is_strip_road) <= STRIP_ROAD_DIST_M
    # Runtime fallback without road polylines: Strip runs south-southwest of Downtown.
    return x < -1800.0 and z < STRIP_CORRIDOR_Z_MAX and abs(x + 2700.0) < 420.0


def is_commercial_strip(building: dict, roads: Iterable[dict] | None = None) -> bool:
    if (building.get("visualArchetype") or "") == VISUAL_ARCHETYPE:
        return True
    if (building.get("archetype") or "") != "commercial":
        return False
    if building.get("enterable") is False:
        return False
    height = float(building.get("height") or 0.0)
    stories = int(building.get("stories") or 1)
    if height < MIN_HEIGHT_M or height > MAX_HEIGHT_M or stories > MAX_STORIES:
        return False
    width = float(building.get("width") or 0.0)
    depth = float(building.get("depth") or 0.0)
    if max(width, depth) < MIN_SPAN_M:
        return False
    x = float(building.get("centerX") or 0.0)
    z = float(building.get("centerZ") or 0.0)
    if in_downtown_core(x, z):
        return False
    if on_strip_corridor(x, z, roads):
        return False
    if roads:
        arterial = nearest_named_road_distance(x, z, roads, is_arterial_road)
        if arterial <= ARTERIAL_DIST_M:
            return True
        # Other off-core commercial cells still read as valley strip retail.
        return bool(building.get("streetFacing", True))
    return True


def tag_buildings(buildings: list[dict], roads: list[dict] | None = None) -> int:
    tagged = 0
    for building in buildings:
        if is_commercial_strip(building, roads):
            building["visualArchetype"] = VISUAL_ARCHETYPE
            tagged += 1
        elif building.get("visualArchetype") == VISUAL_ARCHETYPE:
            building.pop("visualArchetype", None)
    return tagged


def catalog_record(building: dict) -> dict:
    return {
        "id": building["id"],
        "x": round(float(building["centerX"]), 3),
        "z": round(float(building["centerZ"]), 3),
        "yaw": round(float(building.get("yawDeg") or 0.0), 3),
        "w": round(float(building["width"]), 3),
        "d": round(float(building["depth"]), 3),
        "h": round(float(building["height"]), 3),
        "s": int(building.get("stories") or 1),
        "seed": int(building.get("seed") or 0) & 0x7FFFFFFF,
        "street": 1 if building.get("streetFacing", True) else 0,
    }
