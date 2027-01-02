#!/usr/bin/env python3
"""Dedup overlapping footprints and keep buildings, roads, and dressing apart."""

from __future__ import annotations

import math
from collections import defaultdict

from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

from overlap import (
    BUILDING_GAP,
    MIN_BUILDING_AREA,
    MIN_BUILDING_SIDE,
    ROAD_CLEARANCE,
    SIDEWALK_DRESSING,
    building_polygon,
    emitted_polygon,
    obb_polygon,
    source_polygon,
    polygons_intersect,
    road_polygons,
    source_rank,
)
from ring_cells import cell_of

PROTECTED_IDS = {"relation_18772105"}  # downtown business hall east of the plaza


def _valid(poly: Polygon) -> Polygon:
    if poly.is_empty:
        return poly
    if not poly.is_valid:
        poly = make_valid(poly)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.geom_type != "Polygon":
        poly = poly.convex_hull
    return poly


def _priority_sorted(buildings: list[dict]) -> list[dict]:
    return sorted(buildings, key=source_rank)


def dedup_buildings(buildings: list[dict]) -> tuple[list[dict], int]:
    kept: list[dict] = []
    kept_polys: list[Polygon] = []
    dropped = 0
    for building in _priority_sorted(buildings):
        poly = _valid(source_polygon(building))
        if (poly.is_empty or poly.area < 8.0) and building.get("id") not in PROTECTED_IDS:
            dropped += 1
            continue
        duplicate = False
        for other in kept_polys:
            if not poly.intersects(other):
                continue
            inter = poly.intersection(other).area
            smaller = min(poly.area, other.area) or 1.0
            union = poly.union(other).area or 1.0
            if inter / smaller >= 0.28 or inter / union >= 0.18:
                duplicate = True
                break
        if duplicate and building.get("id") not in PROTECTED_IDS:
            dropped += 1
            continue
        kept.append(building)
        kept_polys.append(poly)
    return kept, dropped


def _obstacle_union(roads: list[Polygon], walks: list[Polygon]):
    geoms = [p.buffer(ROAD_CLEARANCE) for p in roads + walks if not p.is_empty]
    if not geoms:
        return None
    return unary_union(geoms)


def _apply_obb(building: dict, poly: Polygon) -> dict:
    yaw_deg = float(building.get("yawDeg") or 0.0)
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    coords = list(_valid(poly).exterior.coords)
    us = [p[0] * rx + p[1] * rz for p in coords]
    vs = [p[0] * tx + p[1] * tz for p in coords]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)
    width = max(MIN_BUILDING_SIDE, max_u - min_u)
    depth = max(MIN_BUILDING_SIDE, max_v - min_v)
    cu = 0.5 * (min_u + max_u)
    cv = 0.5 * (min_v + max_v)
    cx = cu * rx + cv * tx
    cz = cu * rz + cv * tz
    building = dict(building)
    building["centerX"] = round(cx, 3)
    building["centerZ"] = round(cz, 3)
    building["width"] = round(width, 3)
    building["depth"] = round(depth, 3)
    building["area"] = round(float(_valid(poly).area), 2)
    building["cellX"], building["cellZ"] = cell_of(cx, cz)
    building["footprint"] = [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in coords[:-1]]
    return building


def trim_against(poly: Polygon, obstacle) -> Polygon | None:
    if obstacle is None or obstacle.is_empty or not poly.intersects(obstacle):
        return poly
    remain = _valid(poly.difference(obstacle))
    if remain.is_empty or remain.area < MIN_BUILDING_AREA:
        return None
    return remain


def resolve_building_gaps(buildings: list[dict]) -> tuple[list[dict], int, int]:
    kept: list[dict] = []
    kept_polys: list[Polygon] = []
    trimmed = dropped = 0
    for building in _priority_sorted(buildings):
        poly = _valid(obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0))
        obstacle = None
        nearby = []
        if kept_polys:
            tree = STRtree(kept_polys)
            for idx in tree.query(poly.buffer(BUILDING_GAP + 0.01)):
                other = kept_polys[int(idx)]
                if other.distance(poly) <= BUILDING_GAP + 0.01:
                    nearby.append(other.buffer(BUILDING_GAP))
            if nearby:
                obstacle = unary_union(nearby)
        if obstacle is not None and polygons_intersect(poly, obstacle):
            remain = trim_against(poly, obstacle)
            if remain is None:
                dropped += 1
                continue
            building = _apply_obb(building, remain)
            poly = _valid(obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0))
            still = False
            if kept_polys:
                tree = STRtree(kept_polys)
                for idx in tree.query(poly.buffer(BUILDING_GAP)):
                    other = kept_polys[int(idx)]
                    if polygons_intersect(poly.buffer(BUILDING_GAP * 0.5), other.buffer(BUILDING_GAP * 0.5)):
                        still = True
                        break
            if still:
                obstacle_kept = unary_union(nearby) if nearby else obstacle
                shrunk = _shrink_clear(building, obstacle_kept)
                if shrunk is None:
                    dropped += 1
                    continue
                building = shrunk
                poly = _valid(obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0))
            trimmed += 1
        kept.append(building)
        kept_polys.append(poly)
    return kept, trimmed, dropped


def clear_roads(buildings: list[dict], layout: dict) -> tuple[list[dict], int, int]:
    roads, walks = road_polygons(layout)
    obstacle = _obstacle_union(roads, walks)
    kept = []
    trimmed = dropped = 0
    for building in buildings:
        poly = _valid(obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0))
        if obstacle is not None and poly.intersects(obstacle) and poly.intersection(obstacle).area > 0.05:
            remain = trim_against(poly, obstacle)
            if remain is None:
                if building.get("id") in PROTECTED_IDS:
                    kept.append(building)
                    continue
                dropped += 1
                continue
            building = _apply_obb(building, remain)
            poly = obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0)
            if poly.intersects(obstacle) and poly.intersection(obstacle).area > 0.05:
                # Last resort: shrink toward centroid until clear or too small.
                shrunk = _shrink_clear(building, obstacle)
                if shrunk is None:
                    dropped += 1
                    continue
                building = shrunk
            trimmed += 1
        kept.append(building)
    return kept, trimmed, dropped


def _shrink_clear(building: dict, obstacle) -> dict | None:
    cx, cz = float(building["centerX"]), float(building["centerZ"])
    width, depth = float(building["width"]), float(building["depth"])
    yaw = float(building.get("yawDeg") or 0.0)
    for _ in range(12):
        poly = obb_polygon(cx, cz, width, depth, yaw)
        if not poly.intersects(obstacle) or poly.intersection(obstacle).area <= 0.05:
            out = dict(building)
            out["centerX"], out["centerZ"] = round(cx, 3), round(cz, 3)
            out["width"], out["depth"] = round(width, 3), round(depth, 3)
            out["cellX"], out["cellZ"] = cell_of(cx, cz)
            corners = list(obb_polygon(cx, cz, width, depth, yaw).exterior.coords)[:-1]
            out["footprint"] = [{"x": round(px, 3), "z": round(pz, 3)} for px, pz in corners]
            return out
        width *= 0.92
        depth *= 0.92
        if width < MIN_BUILDING_SIDE or depth < MIN_BUILDING_SIDE or width * depth < MIN_BUILDING_AREA:
            return None
        # Nudge away from the obstacle centroid.
        hit = poly.intersection(obstacle)
        if not hit.is_empty:
            hx, hz = hit.centroid.x, hit.centroid.y
            vx, vz = cx - hx, cz - hz
            length = math.hypot(vx, vz) or 1.0
            cx += 0.4 * vx / length
            cz += 0.4 * vz / length
    return None


def _clear_point(x: float, z: float, b_union, road_union, walk_union, sidewalk: bool) -> bool:
    pt = Point(x, z)
    if b_union is not None and b_union.covers(pt):
        return False
    if sidewalk:
        if walk_union is None or walk_union.distance(pt) > 0.45:
            return False
        if road_union is not None and road_union.contains(pt) and walk_union.distance(pt) > 0.05:
            return False
    return True


def _snap_dressing(x: float, z: float, target, b_union, road_union, walk_union, sidewalk: bool) -> tuple[float, float] | None:
    if target is None or target.is_empty:
        return None
    pt = Point(x, z)
    candidate = nearest_points(pt, target)[1]
    if _clear_point(candidate.x, candidate.y, b_union, road_union, walk_union, sidewalk):
        return candidate.x, candidate.y
    # Walk a short ring around the nearest sidewalk/road point until the spot is clear.
    for radius in (0.8, 1.6, 2.4, 3.5, 5.0, 7.0):
        for step in range(12):
            ang = step * math.pi / 6.0
            sx = candidate.x + math.cos(ang) * radius
            sz = candidate.y + math.sin(ang) * radius
            snapped = nearest_points(Point(sx, sz), target)[1]
            if _clear_point(snapped.x, snapped.y, b_union, road_union, walk_union, sidewalk):
                return snapped.x, snapped.y
    return None


def relocate_dressing(layout: dict) -> tuple[list[dict], int]:
    buildings = layout.get("buildings") or []
    roads, walks = road_polygons(layout)
    b_polys = [obb_polygon(b["centerX"], b["centerZ"], b["width"], b["depth"], b.get("yawDeg") or 0.0) for b in buildings]
    b_union = unary_union(b_polys) if b_polys else None
    road_union = unary_union(roads) if roads else None
    walk_union = unary_union(walks) if walks else None
    moved = 0
    out = []
    for item in layout.get("dressing") or []:
        kind = item.get("kind")
        x, z = float(item["x"]), float(item["z"])
        pt = Point(x, z)
        in_building = bool(b_union and b_union.covers(pt))
        if kind == "crosswalk":
            if not in_building:
                out.append(item)
                continue
        elif _clear_point(x, z, b_union, road_union, walk_union, sidewalk=True):
            out.append(item)
            continue
        target = road_union if kind == "crosswalk" else walk_union
        snapped = _snap_dressing(x, z, target, b_union, road_union, walk_union, sidewalk=(kind != "crosswalk"))
        if snapped is None:
            moved += 1
            continue
        placed = dict(item)
        placed["x"] = round(snapped[0], 3)
        placed["z"] = round(snapped[1], 3)
        placed["cellX"], placed["cellZ"] = cell_of(snapped[0], snapped[1])
        out.append(placed)
        moved += 1
    return out, moved


def refresh_counts(layout: dict) -> dict:
    buildings = layout.get("buildings") or []
    dressing = layout.get("dressing") or []
    counts: dict[str, int] = {}
    enterable = 0
    for b in buildings:
        counts[b.get("archetype") or "solid"] = counts.get(b.get("archetype") or "solid", 0) + 1
        if b.get("enterable"):
            enterable += 1
    dress_counts: dict[str, int] = {}
    for d in dressing:
        dress_counts[d.get("kind")] = dress_counts.get(d.get("kind"), 0) + 1
    layout["buildingCounts"] = counts
    layout["dressingCounts"] = dress_counts
    layout["enterableCount"] = enterable
    layout["buildingCount"] = len(buildings)
    layout["dressingCount"] = len(dressing)
    occupied = {(int(c["x"]), int(c["z"])) for c in layout.get("cells") or []}
    if occupied:
        cell = float(layout.get("cellSizeMeters") or 128)
        layout["cells"] = [
            {
                **c,
                "buildingCount": sum(1 for b in buildings if int(b["cellX"]) == int(c["x"]) and int(b["cellZ"]) == int(c["z"])),
                "dressingCount": sum(1 for d in dressing if int(d.get("cellX", 0)) == int(c["x"]) and int(d.get("cellZ", 0)) == int(c["z"])),
            }
            for c in layout["cells"]
        ]
    return layout


def apply_clearance(layout: dict, extra_obstacles: list[dict] | None = None) -> dict:
    stats = {
        "inputBuildings": len(layout.get("buildings") or []),
        "dedupDropped": 0,
        "roadTrimmed": 0,
        "roadDropped": 0,
        "gapTrimmed": 0,
        "gapDropped": 0,
        "dressingMoved": 0,
    }
    buildings, dropped = dedup_buildings(list(layout.get("buildings") or []))
    stats["dedupDropped"] = dropped
    layout = dict(layout)
    layout["buildings"] = buildings
    buildings, trimmed, dropped = clear_roads(buildings, layout)
    stats["roadTrimmed"] = trimmed
    stats["roadDropped"] = dropped
    if extra_obstacles:
        # Treat other-ring buildings as hard obstacles.
        layout_extra = dict(layout)
        fake_roads = []
        for other in extra_obstacles:
            fake_roads.append(
                {
                    "width": 0.1,
                    "sidewalkWidth": 0.0,
                    "points": [
                        {"x": other["centerX"] - 0.05, "z": other["centerZ"]},
                        {"x": other["centerX"] + 0.05, "z": other["centerZ"]},
                    ],
                }
            )
        # Direct polygon difference against other buildings is clearer.
        other_polys = [
            obb_polygon(o["centerX"], o["centerZ"], o["width"], o["depth"], o.get("yawDeg") or 0.0).buffer(BUILDING_GAP)
            for o in extra_obstacles
        ]
        obstacle = unary_union(other_polys) if other_polys else None
        kept = []
        for building in buildings:
            poly = obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0)
            if obstacle is not None and polygons_intersect(poly, obstacle):
                remain = trim_against(poly, obstacle)
                if remain is None:
                    stats["gapDropped"] += 1
                    continue
                building = _apply_obb(building, remain)
                poly = obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0)
                if polygons_intersect(poly, obstacle):
                    shrunk = _shrink_clear(building, obstacle)
                    if shrunk is None:
                        stats["gapDropped"] += 1
                        continue
                    building = shrunk
                    poly = obb_polygon(building["centerX"], building["centerZ"], building["width"], building["depth"], building.get("yawDeg") or 0.0)
                    if polygons_intersect(poly, obstacle):
                        stats["gapDropped"] += 1
                        continue
                stats["gapTrimmed"] += 1
            kept.append(building)
        buildings = kept
    buildings, trimmed, dropped = resolve_building_gaps(buildings)
    stats["gapTrimmed"] += trimmed
    stats["gapDropped"] += dropped
    layout["buildings"] = buildings
    dressing, moved = relocate_dressing(layout)
    stats["dressingMoved"] = moved
    layout["dressing"] = dressing
    layout["clearanceStats"] = stats
    stats["outputBuildings"] = len(buildings)
    return refresh_counts(layout)
