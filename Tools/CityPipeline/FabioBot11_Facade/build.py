"""Assemble multi-layer facade LOD meshes from archetype parameters."""

from __future__ import annotations

import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PIPELINE = _HERE.parent
if str(_PIPELINE) not in sys.path:
    sys.path.insert(0, str(_PIPELINE))
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from geom import BUILDING_SLOTS, MAT_GLASS, MAT_ROOF, MAT_TRIM, MAT_WALL, MeshBuf  # noqa: E402
from modules import (  # noqa: E402
    DOOR_H,
    DOOR_W,
    FACE_NAMES,
    WALL_SKIN,
    emit_cornice,
    emit_door_surround,
    emit_floor_ledge,
    emit_parapet,
    emit_recessed_window,
    emit_storefront_bay,
    emit_wall_with_holes,
    facade_axes,
    roof_anchor,
    window_columns,
)
from params import FacadeParams, infer_archetype, params_for  # noqa: E402

INTERIOR = "interior"
SLOTS = list(BUILDING_SLOTS) + [INTERIOR]


def _stories(building: dict, params: FacadeParams, wall_h: float) -> int:
    tagged = int(building.get("stories") or 0)
    if tagged > 0:
        return max(1, tagged)
    return max(1, int(round(wall_h / max(2.6, params.floor_height))))


def _window_size(params: FacadeParams, lod: int) -> tuple[float, float]:
    if lod == 2:
        return params.window_width * 0.85, params.window_height * 0.8
    return params.window_width, params.window_height


def _max_cols(params: FacadeParams, lod: int) -> int:
    if lod == 0:
        return params.max_cols_lod0
    if lod == 1:
        return params.max_cols_lod1
    return params.max_cols_lod2


def _collect_openings(
    face: str,
    span: float,
    wall_h: float,
    stories: int,
    floor_h: float,
    params: FacadeParams,
    lod: int,
    enterable: bool,
    door_w: float,
    door_h: float,
):
    holes = []
    windows = []
    bays = []
    ww, wh = _window_size(params, lod)
    cols = window_columns(span, ww, params.window_gap if lod == 0 else params.window_gap + 0.25, lod, _max_cols(params, lod))
    ground_storefront = params.has_storefront and face == "front" and enterable
    if enterable and face == "front":
        holes.append((span * 0.5 - door_w * 0.5, span * 0.5 + door_w * 0.5, 0.0, door_h))

    for s in range(stories):
        y0 = s * floor_h
        if s == 0 and ground_storefront:
            glass_h = min(params.storefront_height, max(1.6, floor_h - params.storefront_bulkhead - 0.45))
            left = (0.45, span * 0.5 - door_w * 0.5 - 0.14)
            right = (span * 0.5 + door_w * 0.5 + 0.14, span - 0.45)
            for u0, u1 in (left, right):
                if u1 - u0 > 0.55:
                    holes.append((u0, u1, params.storefront_bulkhead, params.storefront_bulkhead + glass_h))
                    bays.append((u0, u1, glass_h))
            continue
        y_mid = y0 + min(floor_h - 0.35, params.window_sill + wh * 0.5)
        if y_mid + wh * 0.5 > wall_h - 0.2:
            y_mid = wall_h - 0.25 - wh * 0.5
        if y_mid - wh * 0.5 < y0 + 0.25:
            continue
        for u in cols:
            if enterable and face == "front" and s == 0:
                if abs(u - span * 0.5) < door_w * 0.5 + ww * 0.5 + 0.1:
                    continue
            u0, u1 = u - ww * 0.5, u + ww * 0.5
            v0, v1 = y_mid - wh * 0.5, y_mid + wh * 0.5
            if u0 < 0.2 or u1 > span - 0.2:
                continue
            holes.append((u0, u1, v0, v1))
            windows.append((u, y_mid, ww, wh))
        if s + 1 >= params.max_rows_lod0 and lod == 0:
            break
    return holes, windows, bays


def _emit_face(mesh: MeshBuf, building: dict, face: str, lod: int, params: FacadeParams, wall_h: float, door_w: float, door_h: float):
    width, depth = float(building["width"]), float(building["depth"])
    origin, u_axis, v_axis, normal, span = facade_axes(face, width, depth)
    enterable = bool(building.get("enterable"))
    stories = _stories(building, params, wall_h)
    floor_h = wall_h / stories
    holes, windows, bays = _collect_openings(
        face, span, wall_h, stories, floor_h, params, lod, enterable, door_w, door_h
    )
    emit_wall_with_holes(mesh, params.wall_slot, origin, u_axis, v_axis, normal, span, wall_h, holes)

    if lod <= 1:
        for u, y, ww, wh in windows:
            emit_recessed_window(
                mesh,
                origin,
                u_axis,
                v_axis,
                normal,
                u,
                y,
                ww,
                wh,
                params.recess_depth if lod == 0 else params.recess_depth * 0.7,
                params.frame_thickness,
                params.sill_depth,
                params.sill_height,
                params.wall_slot,
                params.trim_slot,
                params.glass_slot,
                lod,
            )
        for u0, u1, glass_h in bays:
            emit_storefront_bay(
                mesh,
                origin,
                u_axis,
                v_axis,
                normal,
                u0,
                u1,
                params.storefront_bulkhead,
                glass_h,
                params.storefront_recess if lod == 0 else params.storefront_recess * 0.65,
                params.wall_slot,
                params.trim_slot,
                params.glass_slot,
                params.metal_slot,
                lod,
            )
    else:
        from geom import oriented_wall_quad

        for u, y, ww, wh in windows:
            oriented_wall_quad(
                mesh,
                params.glass_slot,
                origin,
                u_axis,
                v_axis,
                u - ww * 0.4,
                u + ww * 0.4,
                y - wh * 0.4,
                y + wh * 0.4,
                normal,
                1.0,
                WALL_SKIN + 0.01,
            )
        for u0, u1, glass_h in bays:
            oriented_wall_quad(
                mesh,
                params.glass_slot,
                origin,
                u_axis,
                v_axis,
                u0,
                u1,
                params.storefront_bulkhead,
                params.storefront_bulkhead + glass_h,
                normal,
                1.0,
                WALL_SKIN + 0.01,
            )

    if lod <= 1:
        for s in range(1, stories):
            emit_floor_ledge(
                mesh, params.trim_slot, origin, u_axis, normal, span, s * floor_h, params.ledge_depth, params.ledge_height
            )
    emit_cornice(mesh, params.trim_slot, origin, u_axis, normal, span, wall_h, params.cornice_overhang, params.cornice_height)
    if lod <= 1:
        emit_parapet(mesh, params.wall_slot, origin, u_axis, v_axis, normal, span, wall_h + params.cornice_height * 0.2, params.parapet_height)
    if face == "front" and enterable and lod <= 1:
        emit_door_surround(mesh, params.trim_slot, origin, u_axis, normal, span, door_w, door_h)


def _emit_roof(mesh: MeshBuf, building: dict, wall_h: float, params: FacadeParams):
    w, d = float(building["width"]), float(building["depth"])
    mesh.add_box(params.roof_slot, 0.0, wall_h + 0.04, 0.0, max(0.4, w - 0.08), 0.08, max(0.4, d - 0.08), uv_scale=3.0)


def _emit_interior(mesh: MeshBuf, building: dict, wall_h: float, door_w: float, door_h: float):
    if not building.get("enterable"):
        return
    w, d = float(building["width"]), float(building["depth"])
    hw, hd = w * 0.5, d * 0.5
    t = 0.04
    inner_h = max(door_h + 0.2, min(wall_h - 0.15, 4.2 if building.get("archetype") in ("tower", "resort") else wall_h - 0.15))
    # Interior lining so hidden box walls still read as a room.
    mesh.add_box(INTERIOR, 0.0, inner_h * 0.5, hd - t, w - 0.08, inner_h, t, uv_scale=2.0)
    mesh.add_box(INTERIOR, -hw + t, inner_h * 0.5, 0.0, t, inner_h, d - 0.08, uv_scale=2.0)
    mesh.add_box(INTERIOR, hw - t, inner_h * 0.5, 0.0, t, inner_h, d - 0.08, uv_scale=2.0)
    side = max(0.2, hw - door_w * 0.5)
    mesh.add_box(INTERIOR, -hw + side * 0.5, inner_h * 0.5, -hd + t, side, inner_h, t, uv_scale=2.0)
    mesh.add_box(INTERIOR, hw - side * 0.5, inner_h * 0.5, -hd + t, side, inner_h, t, uv_scale=2.0)
    header_h = max(0.15, inner_h - door_h)
    mesh.add_box(INTERIOR, 0.0, door_h + header_h * 0.5, -hd + t, door_w, header_h, t, uv_scale=2.0)
    mesh.add_box(INTERIOR, 0.0, inner_h, 0.0, w - 0.1, 0.06, d - 0.1, uv_scale=2.0)


def wall_height(building: dict) -> float:
    height = max(3.2, float(building.get("height") or 3.2))
    if building.get("enterable") and building.get("archetype") in ("tower", "resort"):
        return max(height, 4.2)
    return height


def build_facade_mesh(
    building: dict,
    lod: int = 0,
    params: FacadeParams | None = None,
    door_w: float = DOOR_W,
    door_h: float = DOOR_H,
) -> MeshBuf:
    if params is None:
        params = params_for(infer_archetype(building))
    mesh = MeshBuf()
    wall_h = wall_height(building)
    for face in FACE_NAMES:
        _emit_face(mesh, building, face, lod, params, wall_h, door_w, door_h)
    _emit_roof(mesh, building, wall_h, params)
    if lod == 0:
        _emit_interior(mesh, building, wall_h, door_w, door_h)
    return mesh


def build_facade_lods(
    building: dict,
    params: FacadeParams | None = None,
    door_w: float = DOOR_W,
    door_h: float = DOOR_H,
) -> dict[int, MeshBuf]:
    """Public entry for archetype bots and future pipeline rebuilds."""
    if params is None:
        params = params_for(infer_archetype(building))
    return {lod: build_facade_mesh(building, lod, params, door_w, door_h) for lod in (0, 1, 2)}


def emit_building_facade_meshes(building: dict, folder: str, params: FacadeParams | None = None, door_w: float = DOOR_W, door_h: float = DOOR_H) -> dict:
    lods = build_facade_lods(building, params, door_w, door_h)
    out = {}
    bid = building["id"]
    for lod, mesh in lods.items():
        rel = f"{folder}/Bld_{bid}_FacadeLOD{lod}.obj"
        guid = mesh.write_obj(rel, SLOTS)
        out[lod] = {"rel": rel, "guid": guid, "tris": mesh.tri_count(), "slots": [s for s in SLOTS if s in mesh.groups]}
    out["roofAnchor"] = roof_anchor(building)
    return out
