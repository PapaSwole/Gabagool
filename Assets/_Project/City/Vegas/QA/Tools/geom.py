#!/usr/bin/env python3
"""Shared 2D geometry for Vegas QA checks."""

from __future__ import annotations

import math
from typing import Iterable

from shapely.geometry import Polygon, box
from shapely.validation import make_valid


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


def obb_polygon(cx: float, cz: float, width: float, depth: float, yaw_deg: float) -> Polygon:
    return Polygon(obb_corners(cx, cz, width, depth, yaw_deg))


def sat_overlap(a: list[tuple[float, float]], b: list[tuple[float, float]], eps: float = 0.0) -> bool:
    def axes(corners: list[tuple[float, float]]) -> list[tuple[float, float]]:
        out = []
        n = len(corners)
        for i in range(n):
            x1, z1 = corners[i]
            x2, z2 = corners[(i + 1) % n]
            ex, ez = x2 - x1, z2 - z1
            length = math.hypot(ex, ez) or 1.0
            out.append((-ez / length, ex / length))
        return out

    for ax, az in axes(a) + axes(b):
        pa = [x * ax + z * az for x, z in a]
        pb = [x * ax + z * az for x, z in b]
        if max(pa) < min(pb) + eps or max(pb) < min(pa) + eps:
            return False
    return True


def as_polygon(geom) -> Polygon | None:
    if geom is None or geom.is_empty:
        return None
    if geom.geom_type == "Polygon":
        return geom if geom.is_valid else make_valid(geom)
    if geom.geom_type == "MultiPolygon":
        merged = make_valid(geom)
        return merged
    return None


def geojson_polygons(feature: dict, project_fn) -> list:
    geom = feature.get("geometry") or {}
    gtype = geom.get("type")
    coords = geom.get("coordinates") or []
    polys = []

    def ring_to_xy(ring: Iterable) -> list[tuple[float, float]]:
        pts = []
        for pt in ring:
            lon, lat = float(pt[0]), float(pt[1])
            pts.append(project_fn(lat, lon))
        return pts

    if gtype == "Polygon":
        if coords:
            polys.append(Polygon(ring_to_xy(coords[0]), [ring_to_xy(r) for r in coords[1:]]))
    elif gtype == "MultiPolygon":
        for poly in coords:
            if poly:
                polys.append(Polygon(ring_to_xy(poly[0]), [ring_to_xy(r) for r in poly[1:]]))
    elif gtype == "LineString":
        return []
    return [p if p.is_valid else make_valid(p) for p in polys if not p.is_empty]


def bbox_polygon(south: float, west: float, north: float, east: float, project_fn) -> Polygon:
    x0, z0 = project_fn(south, west)
    x1, z1 = project_fn(north, east)
    return box(min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))
