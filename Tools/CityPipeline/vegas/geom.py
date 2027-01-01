#!/usr/bin/env python3
"""Shared geometry helpers for the Vegas 1:1 pipeline."""

from __future__ import annotations

import hashlib
import math


def seed_from_id(source_id: str) -> int:
    return int(hashlib.sha256(source_id.encode()).hexdigest()[:8], 16)


def polygon_area(pts: list[tuple[float, float]]) -> float:
    if len(pts) < 3:
        return 0.0
    a = 0.0
    for i in range(len(pts) - 1):
        a += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    if pts[0] != pts[-1]:
        a += pts[-1][0] * pts[0][1] - pts[0][0] * pts[-1][1]
    return abs(a) * 0.5


def centroid(pts: list[tuple[float, float]]) -> tuple[float, float]:
    ring = pts[:-1] if len(pts) > 1 and pts[0] == pts[-1] else pts
    if not ring:
        return 0.0, 0.0
    return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)


def point_in_poly(x: float, z: float, pts: list[tuple[float, float]]) -> bool:
    ring = pts[:-1] if len(pts) > 1 and pts[0] == pts[-1] else pts
    inside = False
    j = len(ring) - 1
    for i, (xi, zi) in enumerate(ring):
        xj, zj = ring[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def dist_point_seg(px, pz, ax, az, bx, bz) -> tuple[float, float, float]:
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az), ax, az
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    qx, qz = ax + t * dx, az + t * dz
    return math.hypot(px - qx, pz - qz), qx, qz


def obb_along_yaw(pts, yaw) -> tuple[float, float, float, float]:
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    us = [p[0] * rx + p[1] * rz for p in pts]
    vs = [p[0] * tx + p[1] * tz for p in pts]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)
    width = max(4.0, max_u - min_u)
    depth = max(4.0, max_v - min_v)
    cu = 0.5 * (min_u + max_u)
    cv = 0.5 * (min_v + max_v)
    cx = cu * rx + cv * tx
    cz = cu * rz + cv * tz
    return cx, cz, width, depth


def nearest_road(cx, cz, roads: list[dict]):
    best = None
    best_d = 1e9
    qx = qz = 0.0
    yaw = 0.0
    for road in roads:
        pts = road["points"]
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


def hash_cell(x: float, z: float, size: float = 32.0) -> tuple[int, int]:
    return int(math.floor(x / size)), int(math.floor(z / size))
