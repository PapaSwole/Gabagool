#!/usr/bin/env python3
"""Vegas West facade kits with punched openings and real footprint silhouettes.

LOD0 punches window and door openings, then adds reveals, frames, sills,
mullions, parapets, and rooftop plant. LOD1 keeps openings and simple frames.
LOD2 is the footprint extrusion. Impostors are crossed billboards.
Styles vary by building seed so neighboring masses do not share one rhythm.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

PIPE = Path(__file__).resolve().parents[6] / "Tools/CityPipeline"
sys.path.insert(0, str(PIPE))
from geom import MeshBuf  # noqa: E402

DOOR_W = 2.4
DOOR_H = 2.8
SLOTS = [
    "stucco", "plaster", "brick", "concrete", "travertine", "glass", "goldglass",
    "roof", "tile", "street", "sidewalk", "ground", "foliage", "trim", "metal", "bronze",
]


def _seed(n: int) -> int:
    return (1664525 * (n & 0xFFFFFFFF) + 1013904223) & 0xFFFFFFFF


def building_seed(building: dict) -> int:
    raw = building.get("id") or "west"
    acc = 2166136261
    for ch in raw:
        acc = ((acc ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return acc


def style_for(building: dict) -> str:
    cat = building.get("category")
    name = (building.get("name") or "").lower()
    if building.get("hero") == "red_rock" or "red rock" in name:
        return "resort_tower"
    if cat == "warehouse":
        return "industrial_tilt_up"
    if cat in {"business", "bank", "nightlife", "syndicate"}:
        return "stucco_strip_mall" if float(building.get("height") or 0) < 16 else "midcentury"
    if float(building.get("height") or 0) >= 28:
        return "resort_tower"
    return "summerlin_mediterranean"


def wall_slot(style: str, seed: int) -> str:
    if style == "summerlin_mediterranean":
        return "stucco" if seed % 3 else "plaster"
    return {
        "stucco_strip_mall": "plaster",
        "industrial_tilt_up": "concrete",
        "midcentury": "travertine",
        "resort_tower": "travertine",
    }.get(style, "stucco")


def roof_slot(style: str) -> str:
    return "tile" if style == "summerlin_mediterranean" else "roof"


def glass_slot(style: str) -> str:
    return "goldglass" if style == "resort_tower" else "glass"


def _edges(footprint):
    pts = [(float(p[0]), float(p[1])) for p in footprint]
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts = pts[:-1]
    raw = []
    for i, (x0, z0) in enumerate(pts):
        x1, z1 = pts[(i + 1) % len(pts)]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz)
        if length < 0.45:
            continue
        tx, tz = dx / length, dz / length
        raw.append((x0, z0, length, tx, tz, tz, -tx))
    cx = sum(p[0] for p in pts) / max(1, len(pts))
    cz = sum(p[1] for p in pts) / max(1, len(pts))
    edges = []
    for x0, z0, length, tx, tz, nx, nz in raw:
        mx, mz = x0 + tx * length * 0.5, z0 + tz * length * 0.5
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        edges.append((x0, z0, length, tx, tz, nx, nz))
    return edges, pts


def _pt(x0, z0, tx, tz, nx, nz, u, y, inset=0.0):
    return (x0 + tx * u - nx * inset, y, z0 + tz * u - nz * inset)


def _wall_quad(buf, mat, edge, u0, u1, y0, y1, inset=0.0):
    if u1 - u0 < 0.04 or y1 - y0 < 0.04:
        return
    x0, z0, _length, tx, tz, nx, nz = edge
    p0 = _pt(x0, z0, tx, tz, nx, nz, u0, y0, inset)
    p1 = _pt(x0, z0, tx, tz, nx, nz, u1, y0, inset)
    p2 = _pt(x0, z0, tx, tz, nx, nz, u1, y1, inset)
    p3 = _pt(x0, z0, tx, tz, nx, nz, u0, y1, inset)
    # Reverse the horizontal edge so the geometric normal matches the outward normal.
    buf.add_quad(mat, p0, p3, p2, p1, (nx, 0, nz))


def _reveal(buf, edge, u0, u1, y0, y1, recess):
    x0, z0, _length, tx, tz, nx, nz = edge
    # Jambs, head, and sill returns from the outer wall back to the glass.
    outer = [
        _pt(x0, z0, tx, tz, nx, nz, u0, y0),
        _pt(x0, z0, tx, tz, nx, nz, u1, y0),
        _pt(x0, z0, tx, tz, nx, nz, u1, y1),
        _pt(x0, z0, tx, tz, nx, nz, u0, y1),
    ]
    inner = [
        _pt(x0, z0, tx, tz, nx, nz, u0, y0, recess),
        _pt(x0, z0, tx, tz, nx, nz, u1, y0, recess),
        _pt(x0, z0, tx, tz, nx, nz, u1, y1, recess),
        _pt(x0, z0, tx, tz, nx, nz, u0, y1, recess),
    ]
    buf.add_quad("trim", outer[0], inner[0], inner[3], outer[3], (-tx, 0, -tz))
    buf.add_quad("trim", inner[1], outer[1], outer[2], inner[2], (tx, 0, tz))
    buf.add_quad("trim", outer[3], outer[2], inner[2], inner[3], (0, 1, 0))
    buf.add_quad("trim", inner[0], inner[1], outer[1], outer[0], (0, -1, 0))
    buf.add_quad(glass_slot_from_edge, inner[0], inner[3], inner[2], inner[1], (nx, 0, nz))


# Set per building before reveals are emitted.
glass_slot_from_edge = "glass"


def _openings_for_edge(edge, height, style, seed, ei, lod, door_edge):
    _x0, _z0, length, _tx, _tz, _nx, _nz = edge
    if lod >= 2 or length < 2.2:
        return []
    if style == "resort_tower":
        bay, win_w, win_h, sill = 2.15, 1.55, 2.15, 0.55
    elif style == "industrial_tilt_up":
        bay, win_w, win_h, sill = 4.6, 1.8, 1.15, 2.4
    elif style == "stucco_strip_mall":
        bay, win_w, win_h, sill = 3.6, 2.2, 2.35, 0.35
    elif style == "midcentury":
        bay, win_w, win_h, sill = 3.1, 1.7, 1.7, 0.85
    else:
        bay, win_w, win_h, sill = 3.3, 1.15, 1.45, 0.95
    # Seed shifts bay width slightly so neighbors differ.
    bay *= 0.92 + ((_seed(seed + ei) >> 5) % 17) * 0.01
    stories = max(1, int(round(height / 3.25)))
    floor_h = height / stories
    cols = max(1, int((length - 1.1) / bay))
    if lod == 1:
        cols = max(1, (cols + 1) // 2)
        win_w *= 0.92
    margin = max(0.45, (length - cols * bay) * 0.5)
    openings = []
    door_u = length * 0.5
    for story in range(stories):
        y0 = story * floor_h + (sill if story else max(0.12, sill * 0.45))
        y1 = min(height - 0.28, y0 + win_h)
        if y1 - y0 < 0.6:
            continue
        for col in range(cols):
            u = margin + bay * (col + 0.5)
            if ((_seed(seed + ei * 31 + story * 11 + col) >> 7) % 13) == 0 and story > 0:
                continue
            if story == 0 and ei == door_edge and abs(u - door_u) < (DOOR_W * 0.5 + win_w * 0.5 + 0.25):
                continue
            openings.append((u - win_w * 0.5, u + win_w * 0.5, y0, y1, "window"))
    if ei == door_edge and length >= DOOR_W + 0.8:
        openings.append((door_u - DOOR_W * 0.5, door_u + DOOR_W * 0.5, 0.02, DOOR_H, "door"))
    openings.sort()
    return openings


def _emit_wall(buf, edge, height, wall, openings, recess, lod, glass):
    global glass_slot_from_edge
    glass_slot_from_edge = glass
    length = edge[2]
    if not openings:
        _wall_quad(buf, wall, edge, 0.0, length, 0.0, height)
        return
    # Horizontal bands: solid below/above each opening row is handled by
    # splitting the wall into vertical strips between sorted openings, then
    # filling above and below each opening inside its strip.
    cuts = [0.0]
    for u0, u1, _y0, _y1, _kind in openings:
        cuts.append(max(0.0, u0))
        cuts.append(min(length, u1))
    cuts.append(length)
    cuts = sorted(set(round(c, 4) for c in cuts))
    for i in range(len(cuts) - 1):
        a, b = cuts[i], cuts[i + 1]
        if b - a < 0.03:
            continue
        mid = (a + b) * 0.5
        covering = [op for op in openings if op[0] - 1e-3 <= mid <= op[1] + 1e-3]
        if not covering:
            _wall_quad(buf, wall, edge, a, b, 0.0, height)
            continue
        covering.sort(key=lambda op: op[2])
        cursor = 0.0
        for u0, u1, y0, y1, kind in covering:
            _wall_quad(buf, wall, edge, a, b, cursor, y0)
            if lod == 0:
                _reveal(buf, edge, max(a, u0), min(b, u1), y0, y1, recess)
            else:
                _wall_quad(buf, glass, edge, a, b, y0, y1, recess * 0.45)
            if lod == 0 and kind == "window":
                # Mullion and projecting sill.
                mu = (max(a, u0) + min(b, u1)) * 0.5
                x0, z0, _ln, tx, tz, nx, nz = edge
                px, _py, pz = _pt(x0, z0, tx, tz, nx, nz, mu, 0.0, recess * 0.5)
                buf.add_box("metal", px, (y0 + y1) * 0.5, pz, 0.045, y1 - y0, 0.045)
                sx, _sy, sz = _pt(x0, z0, tx, tz, nx, nz, mu, y0 - 0.04, -0.06)
                buf.add_box("trim", sx, y0 - 0.03, sz, max(0.3, (u1 - u0) + 0.12), 0.07, 0.16)
            cursor = max(cursor, y1)
        _wall_quad(buf, wall, edge, a, b, cursor, height)


def _roof(buf, pts, height, style, lod, seed):
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    mat = roof_slot(style)
    if style == "summerlin_mediterranean" and lod <= 1:
        rise = 1.35 + (seed % 5) * 0.08
        peak = height + rise
        for i, (x0, z0) in enumerate(pts):
            x1, z1 = pts[(i + 1) % len(pts)]
            buf.add_tri(mat, (cx, peak, cz), (x0, height, z0), (x1, height, z1), (0, 1, 0), (0.5, 0.5), (0, 0), (1, 0))
        return peak
    for i, (x0, z0) in enumerate(pts):
        x1, z1 = pts[(i + 1) % len(pts)]
        buf.add_tri(mat, (cx, height, cz), (x0, height, z0), (x1, height, z1), (0, 1, 0), (0.5, 0.5), (0, 0), (1, 0))
    return height


def _parapet(buf, edges, height):
    for edge in edges:
        x0, z0, length, tx, tz, nx, nz = edge
        _wall_quad(buf, "trim", edge, 0.0, length, height, height + 0.42, inset=-0.08)
        # Cap.
        p0 = _pt(x0, z0, tx, tz, nx, nz, 0.0, height + 0.42, -0.08)
        p1 = _pt(x0, z0, tx, tz, nx, nz, length, height + 0.42, -0.08)
        p2 = _pt(x0, z0, tx, tz, nx, nz, length, height + 0.42, 0.06)
        p3 = _pt(x0, z0, tx, tz, nx, nz, 0.0, height + 0.42, 0.06)
        buf.add_quad("trim", p0, p1, p2, p3, (0, 1, 0))


def build_building(buf: MeshBuf, building: dict, origin: tuple[float, float], lod: int) -> None:
    ox, oz = origin
    fp = [[p[0] - ox, p[1] - oz] for p in building["footprint"]]
    style = style_for(building)
    seed = building_seed(building)
    wall = wall_slot(style, seed)
    glass = glass_slot(style)
    height = max(3.0, float(building["height"]))
    edges, pts = _edges(fp)
    if len(pts) < 3 or not edges:
        return
    if lod >= 2:
        for edge in edges:
            _wall_quad(buf, wall, edge, 0.0, edge[2], 0.0, height)
        _roof(buf, pts, height, style, lod, seed)
        return

    door_edge = max(range(len(edges)), key=lambda i: edges[i][2])
    recess = 0.22 if lod == 0 else 0.08
    for ei, edge in enumerate(edges):
        openings = _openings_for_edge(edge, height, style, seed, ei, lod, door_edge)
        _emit_wall(buf, edge, height, wall, openings, recess, lod, glass)

    roof_top = _roof(buf, pts, height, style, lod, seed)
    if lod != 0:
        return

    if style != "summerlin_mediterranean":
        _parapet(buf, edges, height)

    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    area = float(building.get("area") or 0)
    if area > 220:
        buf.add_box("metal", cx + 1.1, roof_top + 0.55, cz - 0.7, 1.7, 1.05, 1.15)
        buf.add_box("metal", cx - 1.3, roof_top + 0.42, cz + 0.9, 1.15, 0.8, 0.95)
    if style == "industrial_tilt_up" or (area > 900 and seed % 4 == 0):
        buf.add_cylinder("metal", cx + 2.4, roof_top, cz + 1.6, 0.85, 2.4, segments=10)
    if style in {"stucco_strip_mall", "midcentury"}:
        edge = edges[door_edge]
        x0, z0, length, tx, tz, nx, nz = edge
        mx, mz = x0 + tx * length * 0.5, z0 + tz * length * 0.5
        awn = min(length * 0.55, 9.0)
        buf.add_box("bronze", mx + nx * 0.85, 3.05, mz + nz * 0.85, awn, 0.08, 1.45)
        buf.add_box("metal", mx + nx * 0.18, 4.15, mz + nz * 0.18, min(4.8, awn), 0.7, 0.12)
    if style == "summerlin_mediterranean" and height >= 6.2 and seed % 2 == 0:
        edge = edges[door_edge]
        x0, z0, length, tx, tz, nx, nz = edge
        u = length * (0.28 + (seed % 5) * 0.08)
        bx, _by, bz = _pt(x0, z0, tx, tz, nx, nz, u, 0.0, -0.55)
        buf.add_box("trim", bx, 3.15, bz, 1.8, 0.12, 1.05)
        buf.add_box("metal", bx, 3.55, bz + nz * 0.42, 1.7, 0.7, 0.05)


def build_impostor(buf: MeshBuf, building: dict, origin: tuple[float, float]) -> None:
    ox, oz = origin
    cx = float(building["centerX"]) - ox
    cz = float(building["centerZ"]) - oz
    w = max(4.0, float(building["width"]))
    d = max(4.0, float(building["depth"]))
    h = max(3.0, float(building["height"]))
    wall = wall_slot(style_for(building), building_seed(building))
    buf.add_quad(wall, (cx - w * 0.5, 0, cz), (cx + w * 0.5, 0, cz), (cx + w * 0.5, h, cz), (cx - w * 0.5, h, cz), (0, 0, 1))
    buf.add_quad(wall, (cx, 0, cz - d * 0.5), (cx, 0, cz + d * 0.5), (cx, h, cz + d * 0.5), (cx, h, cz - d * 0.5), (1, 0, 0))


def build_red_rock(buf: MeshBuf, origin_local: tuple[float, float], lod: int) -> None:
    """Hero massing from public references.

    Low travertine casino podium, a ~60 m hotel tower, a taller second tower,
    bronze curtain-wall mullions, and a columned porte-cochere.
    """
    ox, oz = origin_local
    buf.add_box("travertine", ox, 7.0, oz, 92.0, 14.0, 68.0)
    buf.add_box("goldglass", ox - 18.0, 37.0, oz - 6.0, 28.0, 60.0, 22.0)
    buf.add_box("goldglass", ox + 22.0, 41.0, oz + 8.0, 24.0, 68.0, 20.0)
    if lod >= 2:
        return
    # Podium storefront band.
    buf.add_box("glass", ox, 2.2, oz - 34.15, 70.0, 3.6, 0.12)
    if lod == 1:
        buf.add_box("travertine", ox, 5.2, oz - 42.0, 26.0, 0.4, 14.0)
        return
    for i in range(-7, 8):
        buf.add_box("bronze", ox - 18.0 + i * 1.85, 37.0, oz - 17.15, 0.07, 58.0, 0.07)
        buf.add_box("bronze", ox + 22.0 + i * 1.55, 41.0, oz - 2.15, 0.07, 66.0, 0.07)
    for story in range(18):
        y = 9.0 + story * 3.15
        buf.add_box("bronze", ox - 18.0, y, oz - 17.12, 27.4, 0.08, 0.08)
        buf.add_box("bronze", ox + 22.0, y + 4.0, oz - 2.12, 23.4, 0.08, 0.08)
    # Porte-cochere, columns, bronze fascia, and a sign blade.
    buf.add_box("travertine", ox, 5.35, oz - 42.0, 28.0, 0.42, 16.0)
    for dx in (-11.0, -3.6, 3.6, 11.0):
        buf.add_cylinder("travertine", ox + dx, 0.0, oz - 46.5, 0.42, 5.15, segments=12)
        buf.add_cylinder("travertine", ox + dx, 0.0, oz - 37.6, 0.42, 5.15, segments=12)
    buf.add_box("bronze", ox, 5.62, oz - 49.7, 28.4, 0.16, 0.22)
    buf.add_box("bronze", ox + 16.5, 8.4, oz - 34.4, 0.18, 4.6, 1.4)
    buf.add_box("metal", ox - 8.0, 14.7, oz + 4.0, 3.2, 1.3, 2.2)
    buf.add_cylinder("metal", ox + 10.0, 14.0, oz + 6.0, 1.1, 2.8, segments=10)
    for dx in (-6.0, 0.0, 6.0):
        buf.add_cylinder("foliage", ox - 18.0 + dx, 67.0, oz - 6.0, 0.16, 4.2, segments=6)
