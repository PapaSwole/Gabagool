#!/usr/bin/env python3
"""Build South Strip gap buildings on their real footprints with facade depth."""

from __future__ import annotations

import json
import math
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))
from geom import MeshBuf, write_model_meta  # noqa: E402

LAYOUT = HERE / "south_strip_layout.json"
OUT = ROOT / "Assets/_Project/City/Vegas/SouthStrip/Meshes"
SKIP = {"osm_way_364489406"}


def seed_of(building: dict) -> int:
    return zlib.crc32(str(building["id"]).encode("utf-8")) & 0xFFFFFFFF


def style_of(building: dict) -> dict:
    seed = seed_of(building)
    cat = building.get("category")
    height = float(building.get("height") or 8.0)
    # Seed shifts rhythm so neighboring buildings do not share a window grid.
    win_jitter = ((seed % 7) - 3) * 0.04
    gap_jitter = (((seed // 7) % 5) - 2) * 0.05
    if cat == "nightlife" or height >= 36:
        return {
            "name": "gold_glass_tower" if seed % 2 == 0 else "strip_resort_tower",
            "wall": "stucco" if seed % 2 else "plaster",
            "floor": 3.55,
            "recess": 0.22,
            "win_w": 1.7 + win_jitter,
            "win_h": 2.15,
            "sill": 0.55,
            "gap": 0.42 + gap_jitter,
            "storefront": True,
            "awning": seed % 3 == 0,
        }
    if cat == "warehouse":
        return {
            "name": "industrial_tiltup",
            "wall": "concrete",
            "floor": 4.2,
            "recess": 0.16,
            "win_w": 1.4 + win_jitter,
            "win_h": 1.2,
            "sill": 1.6,
            "gap": 1.4 + gap_jitter,
            "storefront": False,
            "awning": False,
        }
    if height < 16:
        motor = seed % 2 == 0
        return {
            "name": "midcentury_motor" if motor else "stucco_strip_mall",
            "wall": "stucco",
            "floor": 3.2 if motor else 3.6,
            "recess": 0.28,
            "win_w": (1.35 if motor else 1.15) + win_jitter,
            "win_h": 1.45,
            "sill": 0.85,
            "gap": 0.7 + gap_jitter,
            "storefront": True,
            "awning": True,
        }
    return {
        "name": "strip_resort_tower",
        "wall": "stucco",
        "floor": 3.4,
        "recess": 0.24,
        "win_w": 1.25 + win_jitter,
        "win_h": 1.6,
        "sill": 0.8,
        "gap": 0.55 + gap_jitter,
        "storefront": True,
        "awning": seed % 2 == 0,
    }


def add_box(buf: MeshBuf, mat: str, cx, cy, cz, sx, sy, sz) -> None:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    faces = (
        ((cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz), (0, -1, 0)),
        ((cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz + hz), (0, 1, 0)),
        ((cx + hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz + hz), (cx + hx, cy - hy, cz + hz), (1, 0, 0)),
        ((cx - hx, cy + hy, cz - hz), (cx - hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz + hz), (cx - hx, cy + hy, cz + hz), (-1, 0, 0)),
        ((cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz), (0, 0, 1)),
        ((cx - hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz - hz), (cx + hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz - hz), (0, 0, -1)),
    )
    for p0, p1, p2, p3, n in faces:
        buf.add_quad(mat, p0, p1, p2, p3, n, 2.0)


def ring_of(building: dict) -> list[tuple[float, float]]:
    pts = [(float(p["x"]), float(p["z"])) for p in building.get("footprint") or []]
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts


def outward(a, b, cx, cz):
    dx, dz = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dz) or 1.0
    nx, nz = dz / length, -dx / length
    mx, mz = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
    if (mx - cx) * nx + (mz - cz) * nz < 0:
        nx, nz = -nx, -nz
    return nx, nz, length, dx / length, dz / length


def wall_point(a, tx, tz, nx, nz, u, y, inset=0.0):
    return (a[0] + tx * u - nx * inset, y, a[1] + tz * u - nz * inset)


def add_wall_rect(buf, mat, a, tx, tz, nx, nz, u0, u1, y0, y1):
    if u1 - u0 < 0.04 or y1 - y0 < 0.04:
        return
    p0 = wall_point(a, tx, tz, nx, nz, u0, y0)
    p1 = wall_point(a, tx, tz, nx, nz, u1, y0)
    p2 = wall_point(a, tx, tz, nx, nz, u1, y1)
    p3 = wall_point(a, tx, tz, nx, nz, u0, y1)
    buf.add_quad(mat, p0, p1, p2, p3, (nx, 0.0, nz), 2.0)


def build_mesh(building: dict, lod: int) -> MeshBuf:
    buf = MeshBuf()
    ring = ring_of(building)
    if len(ring) < 3:
        return buf
    style = style_of(building)
    height = max(4.0, float(building.get("height") or 8.0))
    cx = float(building["centerX"])
    cz = float(building["centerZ"])
    wall = style["wall"]
    floors = max(1, int(round(height / style["floor"])))
    recess = style["recess"] if lod == 0 else style["recess"] * 0.5
    enterable = bool(building.get("enterable"))
    longest = 0.0
    longest_edge = None
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        nx, nz, length, tx, tz = outward(a, b, cx, cz)
        if length > longest:
            longest = length
            longest_edge = (a, b, nx, nz, tx, tz, length)
        if lod >= 2 or length < 4.0:
            add_wall_rect(buf, wall, a, tx, tz, nx, nz, 0.0, length, 0.0, height)
            continue
        cols = max(1, int((length - 1.0) / (style["win_w"] + style["gap"])))
        if lod == 1:
            cols = max(1, cols // 2)
        usable = cols * style["win_w"] + max(0, cols - 1) * style["gap"]
        start = max(0.35, (length - usable) * 0.5)
        openings = []
        for fl in range(floors):
            storefront = fl == 0 and style["storefront"]
            y0 = fl * style["floor"] + (0.12 if storefront else style["sill"])
            wh = min(style["floor"] - 0.55, (style["floor"] - 0.45) if storefront else style["win_h"])
            if y0 + wh > height - 0.35:
                continue
            for c in range(cols):
                u0 = start + c * (style["win_w"] + style["gap"])
                u1 = min(length - 0.3, u0 + style["win_w"])
                if u1 - u0 < 0.4:
                    continue
                openings.append((u0, u1, y0, y0 + wh, storefront))
        # Wall piers and spandrels leave real openings instead of covering the glass.
        cuts = sorted({0.0, length, *[u for op in openings for u in (op[0], op[1])]})
        bands = sorted({0.0, height, *[y for op in openings for y in (op[2], op[3])]})
        for ui in range(len(cuts) - 1):
            for yi in range(len(bands) - 1):
                u0, u1 = cuts[ui], cuts[ui + 1]
                y0, y1 = bands[yi], bands[yi + 1]
                mid_u = (u0 + u1) * 0.5
                mid_y = (y0 + y1) * 0.5
                if any(op[0] < mid_u < op[1] and op[2] < mid_y < op[3] for op in openings):
                    continue
                add_wall_rect(buf, wall, a, tx, tz, nx, nz, u0, u1, y0, y1)
        for u0, u1, y0, y1, storefront in openings:
            glass = (
                wall_point(a, tx, tz, nx, nz, u0, y0, recess),
                wall_point(a, tx, tz, nx, nz, u1, y0, recess),
                wall_point(a, tx, tz, nx, nz, u1, y1, recess),
                wall_point(a, tx, tz, nx, nz, u0, y1, recess),
            )
            buf.add_quad("glass", glass[0], glass[1], glass[2], glass[3], (nx, 0.0, nz), 1.5)
            if lod == 0:
                # Reveals, sill, and a lit room behind the glass so the opening is not a black void.
                buf.add_quad(wall, wall_point(a, tx, tz, nx, nz, u0, y0), glass[0], glass[3], wall_point(a, tx, tz, nx, nz, u0, y1), (tx, 0.0, tz), 2.0)
                buf.add_quad(wall, glass[1], wall_point(a, tx, tz, nx, nz, u1, y0), wall_point(a, tx, tz, nx, nz, u1, y1), glass[2], (-tx, 0.0, -tz), 2.0)
                sill_y = y0 - 0.05
                buf.add_quad(
                    "trim",
                    wall_point(a, tx, tz, nx, nz, u0 - 0.04, sill_y, -0.08),
                    wall_point(a, tx, tz, nx, nz, u1 + 0.04, sill_y, -0.08),
                    wall_point(a, tx, tz, nx, nz, u1 + 0.04, y0, -0.08),
                    wall_point(a, tx, tz, nx, nz, u0 - 0.04, y0, -0.08),
                    (nx, 0.0, nz),
                    2.0,
                )
                room_depth = 3.6 if storefront and enterable else 1.15
                back = (
                    wall_point(a, tx, tz, nx, nz, u0 + 0.04, y0 + 0.04, recess + room_depth),
                    wall_point(a, tx, tz, nx, nz, u1 - 0.04, y0 + 0.04, recess + room_depth),
                    wall_point(a, tx, tz, nx, nz, u1 - 0.04, y1 - 0.04, recess + room_depth),
                    wall_point(a, tx, tz, nx, nz, u0 + 0.04, y1 - 0.04, recess + room_depth),
                )
                buf.add_quad("interior", back[0], back[1], back[2], back[3], (nx, 0.0, nz), 2.0)
                if storefront and enterable:
                    buf.add_quad(
                        "interior",
                        wall_point(a, tx, tz, nx, nz, u0, 0.04, recess),
                        wall_point(a, tx, tz, nx, nz, u1, 0.04, recess),
                        wall_point(a, tx, tz, nx, nz, u1, 0.04, recess + room_depth),
                        wall_point(a, tx, tz, nx, nz, u0, 0.04, recess + room_depth),
                        (0.0, 1.0, 0.0),
                        2.0,
                    )
                    buf.add_quad(
                        "interior",
                        wall_point(a, tx, tz, nx, nz, u0, y1, recess + room_depth),
                        wall_point(a, tx, tz, nx, nz, u1, y1, recess + room_depth),
                        wall_point(a, tx, tz, nx, nz, u1, y1, recess),
                        wall_point(a, tx, tz, nx, nz, u0, y1, recess),
                        (0.0, -1.0, 0.0),
                        2.0,
                    )
        if lod == 0 and style.get("awning") and longest_edge and a == longest_edge[0]:
            buf.add_quad(
                "trim",
                wall_point(a, tx, tz, nx, nz, 0.4, 2.7, -0.05),
                wall_point(a, tx, tz, nx, nz, length - 0.4, 2.7, -0.05),
                wall_point(a, tx, tz, nx, nz, length - 0.4, 2.85, -1.15),
                wall_point(a, tx, tz, nx, nz, 0.4, 2.85, -1.15),
                (0.0, 1.0, 0.0),
                2.0,
            )
        buf.add_quad(
            "trim",
            wall_point(a, tx, tz, nx, nz, 0.0, height, -0.16),
            wall_point(a, tx, tz, nx, nz, length, height, -0.16),
            wall_point(a, tx, tz, nx, nz, length, height + 0.32, -0.16),
            wall_point(a, tx, tz, nx, nz, 0.0, height + 0.32, -0.16),
            (nx, 0.0, nz),
            2.0,
        )
    origin = ring[0]
    for i in range(1, len(ring) - 1):
        b, c = ring[i], ring[i + 1]
        buf.add_tri("roof", (origin[0], height, origin[1]), (b[0], height, b[1]), (c[0], height, c[1]), (0, 1, 0), (0, 0), (1, 0), (0, 1))
    if lod == 0:
        add_box(buf, "metal", cx + 2.2, height + 1.1, cz - 1.4, 3.2, 2.2, 1.8)
        add_box(buf, "metal", cx - 2.6, height + 0.9, cz + 1.8, 2.4, 1.8, 1.4)
        if height >= 28:
            add_box(buf, "concrete", cx, height + 2.4, cz, 3.4, 3.4, 4.2)
    return buf


def main() -> None:
    layout = json.loads(LAYOUT.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = []
    tris = 0
    for building in layout["buildings"]:
        if building.get("reused") or building["id"] in SKIP:
            continue
        entry = {"id": building["id"], "style": style_of(building)["name"], "lods": {}}
        for lod in (0, 1, 2):
            mesh = build_mesh(building, lod)
            rel = f"Assets/_Project/City/Vegas/SouthStrip/Meshes/{building['id']}_LOD{lod}.obj"
            guid = mesh.write_obj(rel, ["stucco", "plaster", "concrete", "glass", "trim", "interior", "roof", "metal"])
            write_model_meta(rel)
            entry["lods"][str(lod)] = {"rel": rel, "guid": guid, "tris": mesh.tri_count()}
            if lod == 0:
                tris += mesh.tri_count()
        catalog.append(entry)
    (HERE / "footprint_facade_catalog.json").write_text(json.dumps({"buildings": catalog, "lod0Tris": tris}, indent=2) + "\n")
    print(json.dumps({"buildings": len(catalog), "lod0Tris": tris}))


if __name__ == "__main__":
    main()
