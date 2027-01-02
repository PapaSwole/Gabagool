#!/usr/bin/env python3
"""Road / building geometry: area highways, OBB overlap, trim, and fill."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path
from typing import Iterable

_GEOM_PATH = Path(__file__).resolve().parent / "geom.py"
_SPEC = importlib.util.spec_from_file_location("vegas_geom", _GEOM_PATH)
_GEOM = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(_GEOM)
centroid = _GEOM.centroid  # re-exported for repair helpers
dist_point_seg = _GEOM.dist_point_seg
obb_along_yaw = _GEOM.obb_along_yaw
point_in_poly = _GEOM.point_in_poly
polygon_area = _GEOM.polygon_area

AREA_HIGHWAYS = {"pedestrian", "service", "footway", "path"}
CLIP_HIGHWAYS = {"service"}
PUBLIC_CLEARANCE = 0.35
MIN_BUILDING = 4.0
MIN_ENTERABLE_WIDTH = 3.6
FILL_STEP = 3.0
OVERLAP_EPS = 0.15


def _pts(road: dict) -> list[tuple[float, float]]:
    pts = road.get("points") or []
    if not pts:
        return []
    if isinstance(pts[0], dict):
        return [(float(p["x"]), float(p["z"])) for p in pts]
    return [(float(p[0]), float(p[1])) for p in pts]


def is_closed(pts: list[tuple[float, float]], tol: float = 0.35) -> bool:
    if len(pts) < 4:
        return False
    return math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= tol


def is_area_road(road: dict) -> bool:
    if road.get("area"):
        return True
    pts = _pts(road)
    highway = road.get("highway") or ""
    return highway in AREA_HIGHWAYS and is_closed(pts) and polygon_area(pts) >= 80.0


def yaw_axes(yaw_deg: float) -> tuple[float, float, float, float]:
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    # Unity local +X / +Z at this yaw.
    return c, -s, s, c


def obb_corners(cx: float, cz: float, width: float, depth: float, yaw_deg: float) -> list[tuple[float, float]]:
    ax, az, bx, bz = yaw_axes(yaw_deg)
    hw, hd = width * 0.5, depth * 0.5
    corners = []
    for sx, sz in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)):
        corners.append((cx + ax * sx + bx * sz, cz + az * sx + bz * sz))
    return corners


def sat_overlap(a: list[tuple[float, float]], b: list[tuple[float, float]], eps: float = OVERLAP_EPS) -> float:
    def axes(corners):
        out = []
        for i in range(len(corners)):
            x1, z1 = corners[i]
            x2, z2 = corners[(i + 1) % len(corners)]
            ex, ez = x2 - x1, z2 - z1
            length = math.hypot(ex, ez) or 1.0
            out.append((-ez / length, ex / length))
        return out

    def proj(corners, axis):
        dots = [p[0] * axis[0] + p[1] * axis[1] for p in corners]
        return min(dots), max(dots)

    min_pen = 1e9
    for axis in axes(a) + axes(b):
        amin, amax = proj(a, axis)
        bmin, bmax = proj(b, axis)
        if amax < bmin + eps or bmax < amin + eps:
            return 0.0
        min_pen = min(min_pen, min(amax, bmax) - max(amin, bmin))
    return min_pen


def road_segments(road: dict) -> list[dict]:
    if is_area_road(road):
        return []
    pts = _pts(road)
    width = float(road.get("width") or 8.0)
    segs = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        length = math.hypot(dx, dz)
        if length < 1.0:
            continue
        segs.append(
            {
                "x": (ax + bx) * 0.5,
                "z": (az + bz) * 0.5,
                "width": width,
                "length": length,
                "yaw": math.degrees(math.atan2(dx, dz)),
                "ax": ax,
                "az": az,
                "bx": bx,
                "bz": bz,
                "road": road,
            }
        )
    return segs


def all_linear_segments(roads: Iterable[dict]) -> list[dict]:
    segs = []
    for road in roads:
        segs.extend(road_segments(road))
    return segs


def building_obb(building: dict) -> list[tuple[float, float]]:
    return obb_corners(
        float(building["centerX"]),
        float(building["centerZ"]),
        float(building["width"]),
        float(building["depth"]),
        float(building.get("yawDeg") or 0.0),
    )


def segment_obb(seg: dict) -> list[tuple[float, float]]:
    return obb_corners(seg["x"], seg["z"], seg["width"], seg["length"], seg["yaw"])


def point_in_building(x: float, z: float, building: dict) -> bool:
    ax, az, bx, bz = yaw_axes(float(building.get("yawDeg") or 0.0))
    dx = x - float(building["centerX"])
    dz = z - float(building["centerZ"])
    u = dx * ax + dz * az
    v = dx * bx + dz * bz
    return abs(u) <= float(building["width"]) * 0.5 and abs(v) <= float(building["depth"]) * 0.5


def area_contains(road: dict, x: float, z: float) -> bool:
    pts = _pts(road)
    return is_area_road(road) and point_in_poly(x, z, pts)


def fill_area_strips(road: dict, step: float = FILL_STEP) -> list[tuple[float, float, float, float]]:
    """Axis-aligned strips covering an area highway polygon. Returns (cx, cz, width, depth)."""
    pts = _pts(road)
    if len(pts) < 3:
        return []
    zs = [p[1] for p in pts]
    min_z, max_z = min(zs), max(zs)
    strips = []
    z = min_z + step * 0.5
    ring = pts[:-1] if is_closed(pts) else pts
    while z <= max_z:
        xs = []
        for i in range(len(ring)):
            x1, z1 = ring[i]
            x2, z2 = ring[(i + 1) % len(ring)]
            if (z1 > z) == (z2 > z):
                continue
            t = (z - z1) / ((z2 - z1) or 1e-12)
            xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x_a, x_b = xs[i], xs[i + 1]
            width = x_b - x_a
            if width < 0.6:
                continue
            strips.append(((x_a + x_b) * 0.5, z, width, min(step, max_z - min_z)))
        z += step
    return strips


def nearest_linear_road(cx: float, cz: float, roads: list[dict]):
    best = None
    best_d = 1e9
    qx = qz = 0.0
    yaw = 0.0
    for road in roads:
        if is_area_road(road):
            continue
        pts = _pts(road)
        for i in range(len(pts) - 1):
            d, x, z = dist_point_seg(cx, cz, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
            if d < best_d:
                best_d = d
                best = road
                qx, qz = x, z
                dx, dz = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
                length = math.hypot(dx, dz) or 1.0
                yaw = math.atan2(dx / length, dz / length)
    return best, best_d, qx, qz, yaw


def fit_obb_to_facing(pts: list[tuple[float, float]], yaw_deg: float, door_width: float = 2.4) -> tuple[float, float, float, float]:
    ocx, ocz, width, depth = obb_along_yaw(pts, math.radians(yaw_deg))
    if width < door_width + 1.2:
        width = door_width + 1.2
    return ocx, ocz, width, depth


def _hash_segments(segs: list[dict], cell: float = 64.0) -> dict[tuple[int, int], list[int]]:
    buckets: dict[tuple[int, int], list[int]] = {}
    for i, seg in enumerate(segs):
        rad = max(seg["width"], seg["length"]) * 0.5 + 4.0
        for ix in range(int(math.floor((seg["x"] - rad) / cell)), int(math.floor((seg["x"] + rad) / cell)) + 1):
            for iz in range(int(math.floor((seg["z"] - rad) / cell)), int(math.floor((seg["z"] + rad) / cell)) + 1):
                buckets.setdefault((ix, iz), []).append(i)
    return buckets


def _candidate_segs(building: dict, segs: list[dict], buckets: dict, cell: float = 64.0) -> list[dict]:
    rad = max(float(building["width"]), float(building["depth"])) * 0.5 + 4.0
    cx, cz = float(building["centerX"]), float(building["centerZ"])
    found = set()
    for ix in range(int(math.floor((cx - rad) / cell)), int(math.floor((cx + rad) / cell)) + 1):
        for iz in range(int(math.floor((cz - rad) / cell)), int(math.floor((cz + rad) / cell)) + 1):
            found.update(buckets.get((ix, iz), []))
    return [segs[i] for i in found]


def building_road_hits(building: dict, segs: list[dict], buckets: dict | None = None) -> list[tuple[float, dict]]:
    corners = building_obb(building)
    cand = _candidate_segs(building, segs, buckets) if buckets is not None else segs
    hits = []
    for seg in cand:
        pen = sat_overlap(corners, segment_obb(seg))
        if pen > OVERLAP_EPS:
            hits.append((pen, seg))
    hits.sort(key=lambda item: -item[0])
    return hits


def _min_size(building: dict) -> tuple[float, float]:
    min_w = MIN_ENTERABLE_WIDTH if building.get("enterable") else MIN_BUILDING
    return min_w, MIN_BUILDING


def trim_building_off_roads(building: dict, segs: list[dict], buckets: dict | None = None) -> bool:
    """Shift / shrink a building OBB until it clears linear roads. Returns True if changed."""
    changed = False
    min_w, min_d = _min_size(building)
    for _ in range(32):
        hits = building_road_hits(building, segs, buckets)
        if not hits:
            break
        pen, seg = hits[0]
        cx, cz = float(building["centerX"]), float(building["centerZ"])
        _, qx, qz = dist_point_seg(cx, cz, seg["ax"], seg["az"], seg["bx"], seg["bz"])
        vx, vz = cx - qx, cz - qz
        dist = math.hypot(vx, vz)
        if dist < 1e-4:
            # Center sits on the centerline: push toward the building's local -Z / facing.
            yaw = math.radians(float(building.get("yawDeg") or 0.0))
            vx, vz = -math.sin(yaw), -math.cos(yaw)
            dist = 1.0
        nx, nz = vx / dist, vz / dist
        push = pen + PUBLIC_CLEARANCE
        building["centerX"] = round(cx + nx * push, 3)
        building["centerZ"] = round(cz + nz * push, 3)
        changed = True
        hits = building_road_hits(building, segs, buckets)
        if not hits:
            break
        # Shrink the axis most aligned with the road normal.
        ax, az, bx, bz = yaw_axes(float(building.get("yawDeg") or 0.0))
        align_w = abs(nx * ax + nz * az)
        align_d = abs(nx * bx + nz * bz)
        shrink = hits[0][0] + PUBLIC_CLEARANCE
        if align_w >= align_d and float(building["width"]) - shrink >= min_w:
            building["width"] = round(float(building["width"]) - shrink, 3)
            building["centerX"] = round(float(building["centerX"]) + nx * shrink * 0.5, 3)
            building["centerZ"] = round(float(building["centerZ"]) + nz * shrink * 0.5, 3)
        elif float(building["depth"]) - shrink >= min_d:
            building["depth"] = round(float(building["depth"]) - shrink, 3)
            building["centerX"] = round(float(building["centerX"]) + nx * shrink * 0.5, 3)
            building["centerZ"] = round(float(building["centerZ"]) + nz * shrink * 0.5, 3)
        elif float(building["width"]) - shrink >= min_w:
            building["width"] = round(float(building["width"]) - shrink, 3)
            building["centerX"] = round(float(building["centerX"]) + nx * shrink * 0.5, 3)
            building["centerZ"] = round(float(building["centerZ"]) + nz * shrink * 0.5, 3)
        else:
            # Last resort: keep the doorway minimum and slide farther off the road.
            building["centerX"] = round(float(building["centerX"]) + nx * (shrink + 1.0), 3)
            building["centerZ"] = round(float(building["centerZ"]) + nz * (shrink + 1.0), 3)
    if changed:
        cell = 128.0
        building["cellX"] = int(math.floor(float(building["centerX"]) / cell))
        building["cellZ"] = int(math.floor(float(building["centerZ"]) / cell))
    return changed


def clip_service_roads(roads: list[dict], buildings: list[dict]) -> int:
    """Drop service-road vertices that sit inside a building. Returns removed vertex count."""
    removed = 0
    b_buckets: dict[tuple[int, int], list[dict]] = {}
    for building in buildings:
        key = (int(math.floor(float(building["centerX"]) / 64.0)), int(math.floor(float(building["centerZ"]) / 64.0)))
        b_buckets.setdefault(key, []).append(building)

    def inside_any(x, z) -> bool:
        ix, iz = int(math.floor(x / 64.0)), int(math.floor(z / 64.0))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for building in b_buckets.get((ix + dx, iz + dz), []):
                    if point_in_building(x, z, building):
                        return True
        return False

    for road in roads:
        if (road.get("highway") or "") not in CLIP_HIGHWAYS or is_area_road(road):
            continue
        pts = road.get("points") or []
        if len(pts) < 2:
            continue
        kept = []
        samples = []
        for i, p in enumerate(pts):
            x, z = (float(p["x"]), float(p["z"])) if isinstance(p, dict) else (float(p[0]), float(p[1]))
            samples.append((x, z, p))
            if i == 0:
                continue
            ax, az, _ = samples[i - 1]
            steps = max(1, int(math.hypot(x - ax, z - az) / 4.0))
            for step in range(1, steps):
                t = step / steps
                samples.append((ax + (x - ax) * t, az + (z - az) * t, None))
        # Keep original vertices whose neighborhood stays outside buildings.
        for i, p in enumerate(pts):
            x, z = (float(p["x"]), float(p["z"])) if isinstance(p, dict) else (float(p[0]), float(p[1]))
            blocked = inside_any(x, z)
            if not blocked and i > 0:
                px, pz = (float(pts[i - 1]["x"]), float(pts[i - 1]["z"])) if isinstance(pts[i - 1], dict) else (float(pts[i - 1][0]), float(pts[i - 1][1]))
                mx, mz = (x + px) * 0.5, (z + pz) * 0.5
                blocked = inside_any(mx, mz)
            if blocked:
                removed += 1
                if kept and kept[-1] is not None:
                    kept.append(None)
                continue
            kept.append({"x": round(x, 3), "z": round(z, 3)})
        # Split into the longest remaining run so emit still sees a polyline.
        runs = []
        current = []
        for item in kept:
            if item is None:
                if len(current) >= 2:
                    runs.append(current)
                current = []
            else:
                current.append(item)
        if len(current) >= 2:
            runs.append(current)
        if not runs:
            road["points"] = []
            road["clipped"] = True
        else:
            runs.sort(key=len, reverse=True)
            road["points"] = runs[0]
            if len(runs) > 1:
                road["clippedRuns"] = len(runs)
    return removed


def resolve_layout(layout: dict) -> dict:
    """Mark area roads, trim buildings off public roads, clip service drives."""
    roads = layout.get("roads") or []
    buildings = layout.get("buildings") or []
    for road in roads:
        if is_area_road(road):
            road["area"] = True
    segs = all_linear_segments(roads)
    buckets = _hash_segments(segs)
    trimmed = 0
    for building in buildings:
        if trim_building_off_roads(building, segs, buckets):
            trimmed += 1
    clipped = clip_service_roads(roads, buildings)
    # Recompute linear segments after clipping and trim until stable.
    for _ in range(4):
        segs = all_linear_segments(roads)
        buckets = _hash_segments(segs)
        moved = 0
        for building in buildings:
            if trim_building_off_roads(building, segs, buckets):
                trimmed += 1
                moved += 1
        clipped += clip_service_roads(roads, buildings)
        if moved == 0:
            break
    layout["roadBuildingTrimmed"] = trimmed
    layout["serviceVerticesClipped"] = clipped
    return layout


def collect_intersections(buildings: list[dict], roads: list[dict]) -> list[dict]:
    segs = all_linear_segments(roads)
    buckets = _hash_segments(segs)
    area_roads = [r for r in roads if is_area_road(r)]
    hits = []
    for building in buildings:
        for pen, seg in building_road_hits(building, segs, buckets):
            road = seg["road"]
            hits.append(
                {
                    "building": building.get("id"),
                    "road": road.get("name") or road.get("id"),
                    "highway": road.get("highway"),
                    "penetration": round(pen, 3),
                    "x": building.get("centerX"),
                    "z": building.get("centerZ"),
                }
            )
            break
    return hits


def clip_strips_against_buildings(
    strips: list[tuple[float, float, float, float]],
    buildings: list[dict],
) -> list[tuple[float, float, float, float]]:
    """Keep plaza fill out of building OBBs."""
    if not buildings:
        return strips
    buckets: dict[tuple[int, int], list[dict]] = {}
    for building in buildings:
        key = (int(math.floor(float(building["centerX"]) / 64.0)), int(math.floor(float(building["centerZ"]) / 64.0)))
        buckets.setdefault(key, []).append(building)
    out = []
    for cx, cz, width, depth in strips:
        x0, x1 = cx - width * 0.5, cx + width * 0.5
        blocked = []
        ix, iz = int(math.floor(cx / 64.0)), int(math.floor(cz / 64.0))
        nearby = []
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                nearby.extend(buckets.get((ix + dx, iz + dz), []))
        for building in nearby:
            corners = building_obb(building)
            xs = [p[0] for p in corners]
            zs = [p[1] for p in corners]
            if cz + depth * 0.5 < min(zs) or cz - depth * 0.5 > max(zs):
                continue
            if x1 < min(xs) or x0 > max(xs):
                continue
            blocked.append((min(xs) - 0.2, max(xs) + 0.2))
        spans = [(x0, x1)]
        for bx0, bx1 in blocked:
            next_spans = []
            for sx0, sx1 in spans:
                if bx1 <= sx0 or bx0 >= sx1:
                    next_spans.append((sx0, sx1))
                    continue
                if bx0 > sx0:
                    next_spans.append((sx0, bx0))
                if bx1 < sx1:
                    next_spans.append((bx1, sx1))
            spans = next_spans
        for sx0, sx1 in spans:
            if sx1 - sx0 >= 0.6:
                out.append(((sx0 + sx1) * 0.5, cz, sx1 - sx0, depth))
    return out


def mark_area_roads_from_osm_tags(road: dict, tags: dict, pts: list[tuple[float, float]]) -> None:
    closed = is_closed(pts)
    area_tag = (tags.get("area") == "yes") or (tags.get("area:highway") not in (None, "", "no"))
    if area_tag or ((road.get("highway") in AREA_HIGHWAYS) and closed and polygon_area(pts) >= 80.0):
        road["area"] = True
