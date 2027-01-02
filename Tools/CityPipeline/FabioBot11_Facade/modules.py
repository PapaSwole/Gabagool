"""Low-level facade geometry modules: walls, recesses, ledges, cornices, bays."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

_PIPELINE = Path(__file__).resolve().parents[1]
if str(_PIPELINE) not in sys.path:
    sys.path.insert(0, str(_PIPELINE))

from geom import MeshBuf, oriented_wall_quad

FACE_NAMES = ("front", "back", "left", "right")
DOOR_W = 2.4
DOOR_H = 2.8
WALL_SKIN = 0.02


def facade_axes(face: str, width: float, depth: float):
    hw, hd = width * 0.5, depth * 0.5
    if face == "front":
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


def point_on_face(origin, u_axis, v_axis, normal, u, v, n_off):
    return (
        origin[0] + u_axis[0] * u + v_axis[0] * v + normal[0] * n_off,
        origin[1] + u_axis[1] * u + v_axis[1] * v + normal[1] * n_off,
        origin[2] + u_axis[2] * u + v_axis[2] * v + normal[2] * n_off,
    )


def add_oriented_box(mesh: MeshBuf, mat, origin, u_axis, normal, u, y, n_off, su, sy, sn):
    cx = origin[0] + u_axis[0] * u + normal[0] * n_off
    cy = y
    cz = origin[2] + u_axis[2] * u + normal[2] * n_off
    sx = abs(u_axis[0]) * su + abs(normal[0]) * sn
    sz = abs(u_axis[2]) * su + abs(normal[2]) * sn
    if sx < 1e-4:
        sx = sn if abs(normal[0]) > 0.5 else su
    if sz < 1e-4:
        sz = sn if abs(normal[2]) > 0.5 else su
    mesh.add_box(mat, cx, cy, cz, max(sx, 0.02), sy, max(sz, 0.02), uv_scale=1.5)


def _clamp_hole(hole, span, height):
    u0, u1, v0, v1 = hole
    u0 = max(0.0, min(span, u0))
    u1 = max(0.0, min(span, u1))
    v0 = max(0.0, min(height, v0))
    v1 = max(0.0, min(height, v1))
    if u1 - u0 < 0.04 or v1 - v0 < 0.04:
        return None
    return (u0, u1, v0, v1)


def emit_wall_with_holes(
    mesh: MeshBuf,
    mat: str,
    origin,
    u_axis,
    v_axis,
    normal,
    span: float,
    height: float,
    holes: Sequence[tuple[float, float, float, float]],
    inset: float = WALL_SKIN,
):
    cleaned = []
    for hole in holes:
        item = _clamp_hole(hole, span, height)
        if item:
            cleaned.append(item)
    us = {0.0, span}
    vs = {0.0, height}
    for u0, u1, v0, v1 in cleaned:
        us.update((u0, u1))
        vs.update((v0, v1))
    u_list = sorted(us)
    v_list = sorted(vs)
    for i in range(len(u_list) - 1):
        for j in range(len(v_list) - 1):
            u0, u1 = u_list[i], u_list[i + 1]
            v0, v1 = v_list[j], v_list[j + 1]
            if u1 - u0 < 1e-4 or v1 - v0 < 1e-4:
                continue
            cu = (u0 + u1) * 0.5
            cv = (v0 + v1) * 0.5
            if any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in cleaned):
                continue
            oriented_wall_quad(
                mesh, mat, origin, u_axis, v_axis, u0, u1, v0, v1, normal, uv_scale=2.0, inset=inset
            )


def emit_recess_jambs(
    mesh: MeshBuf,
    mat: str,
    origin,
    u_axis,
    v_axis,
    normal,
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    depth: float,
    outer: float = WALL_SKIN,
):
    inner = outer - depth
    # Left jamb
    p = [
        point_on_face(origin, u_axis, v_axis, normal, u0, v0, outer),
        point_on_face(origin, u_axis, v_axis, normal, u0, v1, outer),
        point_on_face(origin, u_axis, v_axis, normal, u0, v1, inner),
        point_on_face(origin, u_axis, v_axis, normal, u0, v0, inner),
    ]
    mesh.add_quad(mat, p[0], p[1], p[2], p[3], u_axis, uv_scale=1.5)
    # Right jamb
    p = [
        point_on_face(origin, u_axis, v_axis, normal, u1, v0, inner),
        point_on_face(origin, u_axis, v_axis, normal, u1, v1, inner),
        point_on_face(origin, u_axis, v_axis, normal, u1, v1, outer),
        point_on_face(origin, u_axis, v_axis, normal, u1, v0, outer),
    ]
    mesh.add_quad(mat, p[0], p[1], p[2], p[3], (-u_axis[0], -u_axis[1], -u_axis[2]), uv_scale=1.5)
    # Head
    down = (0.0, -1.0, 0.0)
    p = [
        point_on_face(origin, u_axis, v_axis, normal, u0, v1, outer),
        point_on_face(origin, u_axis, v_axis, normal, u1, v1, outer),
        point_on_face(origin, u_axis, v_axis, normal, u1, v1, inner),
        point_on_face(origin, u_axis, v_axis, normal, u0, v1, inner),
    ]
    mesh.add_quad(mat, p[0], p[1], p[2], p[3], down, uv_scale=1.5)
    # Sill return
    p = [
        point_on_face(origin, u_axis, v_axis, normal, u0, v0, inner),
        point_on_face(origin, u_axis, v_axis, normal, u1, v0, inner),
        point_on_face(origin, u_axis, v_axis, normal, u1, v0, outer),
        point_on_face(origin, u_axis, v_axis, normal, u0, v0, outer),
    ]
    mesh.add_quad(mat, p[0], p[1], p[2], p[3], (0.0, 1.0, 0.0), uv_scale=1.5)


def emit_recessed_window(
    mesh: MeshBuf,
    origin,
    u_axis,
    v_axis,
    normal,
    u: float,
    y: float,
    ww: float,
    wh: float,
    recess: float,
    frame_t: float,
    sill_depth: float,
    sill_height: float,
    wall_slot: str,
    trim_slot: str,
    glass_slot: str,
    lod: int,
):
    u0, u1 = u - ww * 0.5, u + ww * 0.5
    v0, v1 = y - wh * 0.5, y + wh * 0.5
    emit_recess_jambs(mesh, wall_slot, origin, u_axis, v_axis, normal, u0, u1, v0, v1, recess)
    glass_inset = WALL_SKIN - recess + 0.015
    oriented_wall_quad(
        mesh,
        glass_slot,
        origin,
        u_axis,
        v_axis,
        u0 + 0.03,
        u1 - 0.03,
        v0 + 0.03,
        v1 - 0.03,
        normal,
        uv_scale=1.0,
        inset=glass_inset,
    )
    if lod == 0:
        t = frame_t
        oriented_wall_quad(mesh, trim_slot, origin, u_axis, v_axis, u0 - t, u1 + t, v1, v1 + t, normal, 1.0, WALL_SKIN + 0.01)
        oriented_wall_quad(mesh, trim_slot, origin, u_axis, v_axis, u0 - t, u1 + t, v0 - t, v0, normal, 1.0, WALL_SKIN + 0.01)
        oriented_wall_quad(mesh, trim_slot, origin, u_axis, v_axis, u0 - t, u0, v0, v1, normal, 1.0, WALL_SKIN + 0.01)
        oriented_wall_quad(mesh, trim_slot, origin, u_axis, v_axis, u1, u1 + t, v0, v1, normal, 1.0, WALL_SKIN + 0.01)
        add_oriented_box(
            mesh, trim_slot, origin, u_axis, normal, u, v0 - sill_height * 0.5, sill_depth * 0.45, ww + 0.16, sill_height, sill_depth
        )
        oriented_wall_quad(
            mesh, trim_slot, origin, u_axis, v_axis, u - 0.02, u + 0.02, v0 + 0.06, v1 - 0.06, normal, 1.0, glass_inset + 0.01
        )
    elif lod == 1:
        add_oriented_box(
            mesh, trim_slot, origin, u_axis, normal, u, v0 - 0.03, sill_depth * 0.3, ww + 0.1, 0.05, sill_depth * 0.7
        )


def emit_storefront_bay(
    mesh: MeshBuf,
    origin,
    u_axis,
    v_axis,
    normal,
    u0: float,
    u1: float,
    bulkhead: float,
    height: float,
    recess: float,
    wall_slot: str,
    trim_slot: str,
    glass_slot: str,
    metal_slot: str,
    lod: int,
):
    if u1 - u0 < 0.55:
        return
    v0, v1 = bulkhead, bulkhead + height
    emit_recess_jambs(mesh, wall_slot, origin, u_axis, v_axis, normal, u0, u1, v0, v1, recess)
    glass_inset = WALL_SKIN - recess + 0.02
    oriented_wall_quad(
        mesh, glass_slot, origin, u_axis, v_axis, u0 + 0.05, u1 - 0.05, v0 + 0.04, v1 - 0.08, normal, 1.0, glass_inset
    )
    add_oriented_box(
        mesh, trim_slot, origin, u_axis, normal, (u0 + u1) * 0.5, bulkhead * 0.5, 0.04, u1 - u0, bulkhead, 0.1
    )
    if lod <= 1:
        add_oriented_box(
            mesh, metal_slot, origin, u_axis, normal, (u0 + u1) * 0.5, v1 + 0.04, 0.06, u1 - u0 + 0.06, 0.08, 0.1
        )
    if lod == 0:
        mid = (u0 + u1) * 0.5
        oriented_wall_quad(mesh, metal_slot, origin, u_axis, v_axis, mid - 0.025, mid + 0.025, v0, v1, normal, 1.0, glass_inset + 0.01)


def emit_floor_ledge(mesh, mat, origin, u_axis, normal, span, y, depth, height):
    add_oriented_box(mesh, mat, origin, u_axis, normal, span * 0.5, y, depth * 0.45, span + 0.04, height, depth)


def emit_cornice(mesh, mat, origin, u_axis, normal, span, wall_h, overhang, height):
    add_oriented_box(
        mesh, mat, origin, u_axis, normal, span * 0.5, wall_h + height * 0.35, overhang * 0.4, span + overhang, height, overhang
    )


def emit_parapet(mesh, mat, origin, u_axis, v_axis, normal, span, wall_h, parapet_h):
    if parapet_h < 0.08:
        return
    oriented_wall_quad(
        mesh, mat, origin, u_axis, v_axis, 0.0, span, wall_h, wall_h + parapet_h, normal, uv_scale=2.0, inset=WALL_SKIN
    )
    add_oriented_box(
        mesh, mat, origin, u_axis, normal, span * 0.5, wall_h + parapet_h + 0.03, 0.05, span + 0.04, 0.06, 0.12
    )


def emit_door_surround(mesh, trim_slot, origin, u_axis, normal, span, door_w, door_h):
    add_oriented_box(mesh, trim_slot, origin, u_axis, normal, span * 0.5 - door_w * 0.5 - 0.08, door_h * 0.5, 0.05, 0.12, door_h, 0.12)
    add_oriented_box(mesh, trim_slot, origin, u_axis, normal, span * 0.5 + door_w * 0.5 + 0.08, door_h * 0.5, 0.05, 0.12, door_h, 0.12)
    add_oriented_box(mesh, trim_slot, origin, u_axis, normal, span * 0.5, door_h + 0.1, 0.05, door_w + 0.28, 0.14, 0.12)


def window_columns(span: float, win_w: float, gap: float, lod: int, max_cols: int) -> list[float]:
    margin = 0.7
    usable = max(1.2, span - margin * 2.0)
    spacing_target = win_w + gap
    cols = max(1, int(usable / spacing_target))
    cols = min(cols, max_cols)
    if lod == 2:
        cols = max(1, min(cols, 4))
    spacing = usable / cols
    start = margin + spacing * 0.5
    return [start + c * spacing for c in range(cols)]


def roof_anchor(building: dict) -> dict:
    """Hook for the rooftop-props bot. No HVAC or clutter is generated here."""
    height = max(3.2, float(building.get("height") or 3.2))
    return {
        "name": "RoofAnchor",
        "position": (0.0, height, 0.0),
        "width": float(building.get("width") or 1.0),
        "depth": float(building.get("depth") or 1.0),
        "height": height,
        "archetype": building.get("archetype") or "solid",
        "enterable": bool(building.get("enterable")),
    }
