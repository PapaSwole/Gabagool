#!/usr/bin/env python3
"""Deterministic Fremont facade meshes: windows, storefronts, trim, rooftop clutter, LODs."""

from __future__ import annotations

import math
from typing import Iterable

from geom import (
    BUILDING_SLOTS,
    MAT_GLASS,
    MAT_METAL,
    MAT_NEON,
    MAT_ROOF,
    MAT_SIGN,
    MAT_TRIM,
    MAT_WALL,
    MeshBuf,
)

WALL_T = 0.3
DOOR_CLEAR = 0.08


class Rng:
    def __init__(self, seed: int):
        self.s = seed & 0xFFFFFFFF

    def next(self) -> int:
        self.s = (1664525 * self.s + 1013904223) & 0xFFFFFFFF
        return self.s

    def rand(self) -> float:
        return self.next() / 4294967296.0

    def randf(self, a: float, b: float) -> float:
        return a + (b - a) * self.rand()

    def randi(self, a: int, b: int) -> int:
        return a + (self.next() % (b - a + 1))

    def choice(self, items):
        return items[self.next() % len(items)]


def wall_material_key(building: dict) -> str:
    rng = Rng(int(building["seed"]))
    arch = building["archetype"]
    if arch == "tower":
        return "concrete"
    if arch == "resort":
        return rng.choice(["plaster", "stucco", "plasterAlt"])
    if arch == "residential":
        return rng.choice(["stucco", "brick", "plaster"])
    if arch == "solid":
        return rng.choice(["concrete", "brickAlt"])
    return rng.choice(["stucco", "brick", "plaster", "brickAlt", "concrete"])


def _facade_axes(face: str, width: float, depth: float):
    hw, hd = width * 0.5, depth * 0.5
    if face == "front":  # local -Z, street
        origin = (-hw, 0.0, -hd)
        u_axis = (1.0, 0.0, 0.0)
        normal = (0.0, 0.0, -1.0)
        span = width
    elif face == "back":
        origin = (hw, 0.0, hd)
        u_axis = (-1.0, 0.0, 0.0)
        normal = (0.0, 0.0, 1.0)
        span = width
    elif face == "left":
        origin = (-hw, 0.0, hd)
        u_axis = (0.0, 0.0, -1.0)
        normal = (-1.0, 0.0, 0.0)
        span = depth
    else:
        origin = (hw, 0.0, -hd)
        u_axis = (0.0, 0.0, 1.0)
        normal = (1.0, 0.0, 0.0)
        span = depth
    v_axis = (0.0, 1.0, 0.0)
    return origin, u_axis, v_axis, normal, span


def _add_oriented_box(mesh: MeshBuf, mat, origin, u_axis, normal, u, y, n_off, su, sy, sn):
    # Box centered on facade: u along wall, y up, n along outward normal.
    cx = origin[0] + u_axis[0] * u + normal[0] * n_off
    cy = y
    cz = origin[2] + u_axis[2] * u + normal[2] * n_off
    # Convert oriented size to axis-aligned because facades are axis-aligned in local space.
    sx = abs(u_axis[0]) * su + abs(normal[0]) * sn
    sz = abs(u_axis[2]) * su + abs(normal[2]) * sn
    if sx < 1e-4:
        sx = sn if abs(normal[0]) > 0.5 else su
    if sz < 1e-4:
        sz = sn if abs(normal[2]) > 0.5 else su
    mesh.add_box(mat, cx, cy, cz, max(sx, 0.02), sy, max(sz, 0.02), uv_scale=1.5)


def _window(
    mesh: MeshBuf,
    origin,
    u_axis,
    v_axis,
    normal,
    u,
    y,
    ww,
    wh,
    lod: int,
    recess=0.12,
):
    # Recessed glass quad + thin frame/sill. Quads keep LOD0 affordable on large resorts.
    from geom import oriented_wall_quad

    u0, u1 = u - ww * 0.43, u + ww * 0.43
    v0, v1 = y - wh * 0.43, y + wh * 0.43
    # Glass sits just proud of the wall skin so it stays visible without boolean holes.
    oriented_wall_quad(mesh, MAT_GLASS, origin, u_axis, v_axis, u0, u1, v0, v1, normal, uv_scale=1.0, inset=0.035)
    if lod == 0:
        t = 0.07
        oriented_wall_quad(mesh, MAT_TRIM, origin, u_axis, v_axis, u - ww * 0.5, u + ww * 0.5, y + wh * 0.5 - t, y + wh * 0.5 + t, normal, 1.0, 0.05)
        oriented_wall_quad(mesh, MAT_TRIM, origin, u_axis, v_axis, u - ww * 0.5, u + ww * 0.5, y - wh * 0.5 - t, y - wh * 0.5 + t, normal, 1.0, 0.05)
        oriented_wall_quad(mesh, MAT_TRIM, origin, u_axis, v_axis, u - ww * 0.5 - t, u - ww * 0.5 + t, y - wh * 0.5, y + wh * 0.5, normal, 1.0, 0.05)
        oriented_wall_quad(mesh, MAT_TRIM, origin, u_axis, v_axis, u + ww * 0.5 - t, u + ww * 0.5 + t, y - wh * 0.5, y + wh * 0.5, normal, 1.0, 0.05)
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, u, y - wh * 0.5 - 0.05, 0.08, ww + 0.16, 0.07, 0.16)
        oriented_wall_quad(mesh, MAT_TRIM, origin, u_axis, v_axis, u - 0.02, u + 0.02, y - wh * 0.4, y + wh * 0.4, normal, 1.0, 0.045)
    elif lod == 1:
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, u, y - wh * 0.5 - 0.04, 0.04, ww + 0.1, 0.05, 0.1)


def _in_door(face: str, u: float, y: float, span: float, door_w: float, door_h: float, enterable: bool) -> bool:
    if not enterable or face != "front":
        return False
    return abs(u - span * 0.5) < (door_w * 0.5 + 0.15) and y < door_h + 0.2


def _emit_facade(
    mesh: MeshBuf,
    building: dict,
    face: str,
    lod: int,
    door_w: float,
    door_h: float,
    wall_h: float,
    rng: Rng,
):
    w, d = building["width"], building["depth"]
    origin, u_axis, v_axis, normal, span = _facade_axes(face, w, d)
    enterable = bool(building["enterable"])
    stories = max(1, int(building["stories"]))
    floor_h = wall_h / stories
    arch = building["archetype"]

    # Outer wall skin, slightly outside collision shell.
    mesh_origin = origin
    # Full wall quad
    from geom import oriented_wall_quad

    oriented_wall_quad(mesh, MAT_WALL, origin, u_axis, v_axis, 0.0, span, 0.0, wall_h, normal, uv_scale=2.0, inset=0.02)

    # Corner pilasters
    if lod <= 1:
        pw = 0.28 if lod == 0 else 0.22
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, pw * 0.5, wall_h * 0.5, 0.08, pw, wall_h, 0.16)
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, span - pw * 0.5, wall_h * 0.5, 0.08, pw, wall_h, 0.16)

    # Floor trim bands
    if lod == 0:
        for s in range(1, stories):
            y = s * floor_h
            _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, span * 0.5, y, 0.05, span, 0.12, 0.1)

    # Cornice + parapet
    if lod <= 1:
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, span * 0.5, wall_h + 0.08, 0.1, span + 0.1, 0.18, 0.22)
        _add_oriented_box(mesh, MAT_WALL, origin, u_axis, normal, span * 0.5, wall_h + 0.38, 0.04, span, 0.45, 0.12)

    # Windows / storefront
    margin = 0.7
    usable = max(1.2, span - margin * 2)
    win_w = 1.15 if arch != "tower" else 1.45
    win_h = 1.55 if arch != "residential" else 1.35
    gap = 0.7 if lod == 0 else 1.05
    cols = max(1, int(usable / (win_w + gap)))
    max_cols = 10 if lod == 0 else (6 if lod == 1 else 4)
    if span > 40:
        max_cols = 14 if lod == 0 else max_cols
    cols = min(cols, max_cols)
    if lod == 2:
        cols = max(1, min(cols, 4))
    spacing = usable / cols
    start_u = margin + spacing * 0.5

    ground_storefront = arch in ("commercial", "resort", "tower") and face == "front"
    for s in range(stories):
        y_mid = s * floor_h + floor_h * (0.52 if s else 0.55)
        if s == 0 and ground_storefront:
            # Commercial glazing band, leaving the doorway clear.
            glass_h = min(2.5, floor_h - 0.7)
            glass_y = 0.35 + glass_h * 0.5
            left_u0 = 0.45
            left_u1 = span * 0.5 - door_w * 0.5 - 0.12
            right_u0 = span * 0.5 + door_w * 0.5 + 0.12
            right_u1 = span - 0.45
            if left_u1 - left_u0 > 0.6:
                cu = (left_u0 + left_u1) * 0.5
                _add_oriented_box(mesh, MAT_GLASS, origin, u_axis, normal, cu, glass_y, 0.04, left_u1 - left_u0, glass_h, 0.04)
                if lod == 0:
                    _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, cu, glass_y + glass_h * 0.5, 0.02, left_u1 - left_u0 + 0.08, 0.08, 0.08)
            if right_u1 - right_u0 > 0.6:
                cu = (right_u0 + right_u1) * 0.5
                _add_oriented_box(mesh, MAT_GLASS, origin, u_axis, normal, cu, glass_y, 0.04, right_u1 - right_u0, glass_h, 0.04)
                if lod == 0:
                    _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, cu, glass_y + glass_h * 0.5, 0.02, right_u1 - right_u0 + 0.08, 0.08, 0.08)
            continue
        if s == 0 and enterable and face == "front":
            # Residential-style ground floor still keeps the door clear.
            pass
        for c in range(cols):
            u = start_u + c * spacing
            if _in_door(face, u, y_mid, span, door_w, door_h, enterable):
                continue
            if lod == 2:
                _add_oriented_box(mesh, MAT_GLASS, origin, u_axis, normal, u, y_mid, 0.04, win_w * 0.8, win_h * 0.75, 0.03)
            else:
                _window(mesh, origin, u_axis, v_axis, normal, u, y_mid, win_w, win_h, lod)

    # Door surround, awning, sign on street face.
    if face == "front" and enterable:
        # jambs sit outside the 2.4 m opening
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, span * 0.5 - door_w * 0.5 - 0.08, door_h * 0.5, 0.05, 0.12, door_h, 0.12)
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, span * 0.5 + door_w * 0.5 + 0.08, door_h * 0.5, 0.05, 0.12, door_h, 0.12)
        _add_oriented_box(mesh, MAT_TRIM, origin, u_axis, normal, span * 0.5, door_h + 0.1, 0.05, door_w + 0.28, 0.14, 0.12)
        if arch in ("commercial", "resort", "tower"):
            canopy_y = max(door_h + 0.35, 3.15)
            canopy_d = 1.35 if arch != "tower" else 1.6
            _add_oriented_box(mesh, MAT_METAL, origin, u_axis, normal, span * 0.5, canopy_y, canopy_d * 0.45, min(span - 0.4, door_w + 3.2), 0.08, canopy_d)
            if lod == 0:
                _add_oriented_box(mesh, MAT_NEON, origin, u_axis, normal, span * 0.5, canopy_y - 0.08, canopy_d * 0.85, min(span - 0.6, door_w + 2.8), 0.05, 0.06)
            sign_w = min(span - 1.0, 4.8)
            _add_oriented_box(mesh, MAT_SIGN, origin, u_axis, normal, span * 0.5, canopy_y + 0.55, 0.12, sign_w, 0.7, 0.1)
            if lod == 0 and arch == "resort":
                _add_oriented_box(mesh, MAT_NEON, origin, u_axis, normal, span * 0.5, canopy_y + 0.55, 0.18, sign_w * 0.92, 0.08, 0.04)


def _roof_and_clutter(mesh: MeshBuf, building: dict, wall_h: float, lod: int, rng: Rng):
    w, d = building["width"], building["depth"]
    mesh.add_box(MAT_ROOF, 0.0, wall_h + 0.04, 0.0, w - 0.1, 0.08, d - 0.1, uv_scale=3.0)
    if lod == 2:
        return
    # HVAC
    n_hvac = 1 + (rng.next() % (3 if building["archetype"] in ("resort", "tower") else 2))
    for i in range(n_hvac):
        x = rng.randf(-w * 0.3, w * 0.3)
        z = rng.randf(-d * 0.3, d * 0.3)
        mesh.add_box(MAT_METAL, x, wall_h + 0.55, z, rng.randf(1.2, 2.2), 0.9, rng.randf(0.9, 1.6), uv_scale=1.0)
        if lod == 0:
            mesh.add_cylinder(MAT_METAL, x, wall_h + 1.0, z, 0.18, 0.25, segments=8)
    # water tank on larger roofs
    if w * d > 180 or building["archetype"] in ("resort", "tower"):
        tx = rng.randf(-w * 0.25, w * 0.25)
        tz = rng.randf(-d * 0.25, d * 0.25)
        mesh.add_cylinder(MAT_METAL, tx, wall_h + 0.1, tz, 0.85, 1.8, segments=10 if lod == 0 else 6)
        mesh.add_box(MAT_METAL, tx, wall_h + 0.15, tz, 1.9, 0.12, 1.9)
    # stair bulkhead
    mesh.add_box(MAT_WALL, w * 0.28, wall_h + 1.15, d * 0.22, 2.4, 2.2, 2.6, uv_scale=2.0)
    mesh.add_box(MAT_ROOF, w * 0.28, wall_h + 2.3, d * 0.22, 2.6, 0.1, 2.8)
    # antenna
    if lod == 0:
        ax, az = -w * 0.3, -d * 0.28
        mesh.add_cylinder(MAT_METAL, ax, wall_h + 0.1, az, 0.04, 3.4, segments=6)
        mesh.add_box(MAT_METAL, ax, wall_h + 3.3, az, 0.9, 0.04, 0.04)
        mesh.add_box(MAT_METAL, ax, wall_h + 3.0, az, 0.04, 0.04, 0.7)


def build_lod_mesh(building: dict, lod: int, door_w: float, door_h: float) -> MeshBuf:
    rng = Rng(int(building["seed"]) ^ (lod * 9176))
    mesh = MeshBuf()
    height = max(3.2, float(building["height"]))
    stories = max(1, int(building["stories"]))
    # Keep visual height aligned with collision shell.
    wall_h = height
    if building["enterable"] and building["archetype"] in ("tower", "resort"):
        wall_h = max(height, 4.2)
    for face in ("front", "back", "left", "right"):
        _emit_facade(mesh, building, face, lod, door_w, door_h, wall_h, rng)
    _roof_and_clutter(mesh, building, wall_h, lod, rng)
    return mesh


def emit_building_meshes(building: dict, door_w: float, door_h: float, folder: str) -> dict:
    out = {}
    bid = building["id"]
    for lod in (0, 1, 2):
        mesh = build_lod_mesh(building, lod, door_w, door_h)
        rel = f"{folder}/Bld_{bid}_LOD{lod}.obj"
        guid = mesh.write_obj(rel, BUILDING_SLOTS)
        out[lod] = {"rel": rel, "guid": guid, "tris": mesh.tri_count(), "slots": [s for s in BUILDING_SLOTS if s in mesh.groups]}
    return out


def emit_shared_prop(name: str, builder) -> str:
    mesh = MeshBuf()
    builder(mesh)
    rel = f"Assets/_Project/City/Meshes/Shared/{name}.obj"
    return mesh.write_obj(rel, [MAT_METAL, MAT_TRIM, MAT_NEON, MAT_SIGN, "lamp", MAT_WALL])


def build_street_lamp(mesh: MeshBuf):
    mesh.add_cylinder(MAT_METAL, 0, 0, 0, 0.09, 4.6, segments=8)
    mesh.add_box(MAT_METAL, 0, 0.08, 0, 0.35, 0.16, 0.35)
    mesh.add_box(MAT_METAL, 0.45, 4.55, 0, 0.9, 0.08, 0.08)
    mesh.add_box("lamp", 0.85, 4.38, 0, 0.38, 0.18, 0.28)
    mesh.add_cylinder(MAT_METAL, 0.85, 4.28, 0, 0.16, 0.08, segments=8)


def build_traffic_light(mesh: MeshBuf):
    mesh.add_cylinder(MAT_METAL, 0, 0, 0, 0.08, 3.6, segments=8)
    mesh.add_box(MAT_METAL, 0.0, 3.7, 0.0, 0.28, 0.9, 0.28)
    mesh.add_box(MAT_NEON, 0.0, 3.95, 0.15, 0.16, 0.16, 0.04)
    mesh.add_box(MAT_SIGN, 0.0, 3.7, 0.15, 0.16, 0.16, 0.04)
    mesh.add_box("lamp", 0.0, 3.45, 0.15, 0.16, 0.16, 0.04)
    mesh.add_box(MAT_METAL, 0.7, 3.85, 0, 1.4, 0.08, 0.08)
    mesh.add_box(MAT_METAL, 1.35, 3.55, 0, 0.26, 0.7, 0.26)


def build_crosswalk_mesh(width: float, depth: float = 3.2) -> MeshBuf:
    mesh = MeshBuf()
    stripes = max(4, int(width / 0.7))
    stripe_w = 0.4
    gap = (width - stripes * stripe_w) / max(1, stripes)
    x = -width * 0.5 + stripe_w * 0.5
    for _ in range(stripes):
        mesh.add_box(MAT_SIGN, x, 0.01, 0.0, stripe_w, 0.02, depth, uv_scale=1.0)
        x += stripe_w + gap
    return mesh


def build_street_mesh(width: float, length: float, sidewalk=False) -> MeshBuf:
    mesh = MeshBuf()
    mat = MAT_WALL
    h = 0.15 if sidewalk else 0.2
    y = h * 0.5
    mesh.add_box(mat, 0.0, y, 0.0, width, h, length, uv_scale=4.0 if not sidewalk else 2.5)
    if not sidewalk:
        # dashed center line
        dash = 2.4
        gap = 2.0
        z = -length * 0.5 + 1.0
        while z < length * 0.5 - 1.0:
            mesh.add_box(MAT_SIGN, 0.0, h + 0.005, z + dash * 0.5, 0.12, 0.01, dash, uv_scale=1.0)
            z += dash + gap
        # edge lines
        mesh.add_box(MAT_TRIM, -width * 0.5 + 0.25, h + 0.005, 0.0, 0.1, 0.01, max(0.5, length - 0.4), uv_scale=1.0)
        mesh.add_box(MAT_TRIM, width * 0.5 - 0.25, h + 0.005, 0.0, 0.1, 0.01, max(0.5, length - 0.4), uv_scale=1.0)
    return mesh
