#!/usr/bin/env python3
"""Bake hyper-real facade meshes for Henderson / airport cells.

LOD0 has recessed windows, frames, sills, parapets, and rooftop plant.
LOD1 keeps the recesses without mullion bars. LOD2 is the footprint massing
with a roof cap. Meshes are combined per cell and material.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / "Tools/CityPipeline"))
from geom import MeshBuf, guid_for, write_model_meta  # noqa: E402

LAYOUT = ROOT / "Assets/_Project/City/Data/vegas/henderson_airport/layout.json"
MESH_DIR = "Assets/_Project/City/Vegas/HendersonAirport/Meshes"
CELL = 128.0

STYLE_WALL = {
    "henderson_stucco": "stucco",
    "stucco_strip_mall": "stucco",
    "tilt_up": "concrete",
    "curtain_office": "glass",
    "resort_tower": "glass",
    "airport_terminal": "metal",
}


def add_oriented_box(mesh, mat, origin, u_axis, normal, u, y, n_off, su, sy, sn):
    # Box centered at origin + u*u_axis + y*up + n_off*normal.
    ux, uz = u_axis
    nx, nz = normal
    cx = origin[0] + ux * u + nx * n_off
    cz = origin[1] + uz * u + nz * n_off
    hx, hy, hn = su * 0.5, sy * 0.5, sn * 0.5
    # corners in XZ
    def corner(du, dn, yv):
        return (
            cx + ux * du + nx * dn,
            yv,
            cz + uz * du + nz * dn,
        )
    y0, y1 = y - hy, y + hy
    p = [
        corner(-hx, -hn, y0), corner(hx, -hn, y0), corner(hx, hn, y0), corner(-hx, hn, y0),
        corner(-hx, -hn, y1), corner(hx, -hn, y1), corner(hx, hn, y1), corner(-hx, hn, y1),
    ]
    faces = (
        (0, 1, 5, 4, (0, -1, 0)),
        (3, 7, 6, 2, (0, 1, 0)),
        (0, 4, 7, 3, (-nx, 0, -nz)),
        (1, 2, 6, 5, (nx, 0, nz)),
        (0, 3, 2, 1, (-ux, 0, -uz)),
        (4, 5, 6, 7, (ux, 0, uz)),
    )
    # The last two normals above are approximate; recompute from axes.
    faces = (
        (0, 1, 5, 4, (-nx, 0, -nz)),
        (3, 7, 6, 2, (nx, 0, nz)),
        (0, 4, 7, 3, (-ux, 0, -uz)),
        (1, 2, 6, 5, (ux, 0, uz)),
        (4, 5, 6, 7, (0, 1, 0)),
        (0, 3, 2, 1, (0, -1, 0)),
    )
    for a, b, c, d, nrm in faces:
        mesh.add_quad(mat, p[a], p[b], p[c], p[d], nrm, uv_scale=1.6)


def footprint_edges(fp):
    edges = []
    n = len(fp)
    for i in range(n):
        x0, z0 = fp[i]
        x1, z1 = fp[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz)
        if length < 0.4:
            continue
        ux, uz = dx / length, dz / length
        # outward normal for CCW ring is right of edge; footprints may be either winding.
        edges.append((x0, z0, ux, uz, length))
    return edges


def winding_sign(fp) -> float:
    area = 0.0
    for i in range(len(fp)):
        x0, z0 = fp[i]
        x1, z1 = fp[(i + 1) % len(fp)]
        area += x0 * z1 - x1 * z0
    return 1.0 if area >= 0 else -1.0


def emit_building(mesh: MeshBuf, b: dict, lod: int, origin_x: float, origin_z: float) -> None:
    fp = [(p[0] - origin_x, p[1] - origin_z) for p in b["footprint"]]
    if len(fp) < 3:
        return
    height = max(3.2, float(b["height"]))
    wall = STYLE_WALL.get(b["style"], "stucco")
    sign = winding_sign(fp)
    door = b.get("door")
    seed = int(b["seed"])
    edges = footprint_edges(fp)
    # Walls follow the real footprint.
    for x0, z0, ux, uz, length in edges:
        # outward normal
        nx, nz = sign * uz, -sign * ux
        # wall quad from ground to height, slightly inset so trim reads
        p0 = (x0, 0.0, z0)
        p1 = (x0 + ux * length, 0.0, z0 + uz * length)
        p2 = (p1[0], height, p1[2])
        p3 = (p0[0], height, p0[2])
        mesh.add_quad(wall, p0, p1, p2, p3, (nx, 0, nz), uv_scale=1.8)
        if lod == 2:
            continue
        # Window bays. Leave the door bay clear on the street edge.
        bay = 3.2 if b["style"] != "resort_tower" else 2.4
        bay += ((seed % 5) - 2) * 0.12
        cols = max(1, int(length / bay))
        stories = max(1, int(b["stories"]))
        floor_h = height / stories
        for s in range(stories):
            if lod == 1 and s > 0 and s % 2 == 1 and stories > 4:
                continue
            y_mid = s * floor_h + floor_h * 0.55
            win_h = min(1.7, floor_h * 0.48)
            win_w = min(1.35, bay * 0.42)
            for c in range(cols):
                u = (c + 0.5) * (length / cols)
                wx = x0 + ux * u
                wz = z0 + uz * u
                if door and s == 0:
                    if math.hypot(wx + origin_x - door["x"], wz + origin_z - door["z"]) < 2.2:
                        continue
                # Recess the glass 0.18 m into the wall, then frame and sill.
                gx = wx - nx * 0.18
                gz = wz - nz * 0.18
                glass_slot = "glass" if s == 0 else "glass_upper"
                add_oriented_box(mesh, glass_slot, (gx, gz), (ux, uz), (nx, nz), 0.0, y_mid, 0.0, win_w, win_h, 0.04)
                if lod == 0:
                    add_oriented_box(mesh, "trim", (wx, wz), (ux, uz), (nx, nz), 0.0, y_mid, 0.02, win_w + 0.12, win_h + 0.12, 0.06)
                    add_oriented_box(mesh, "trim", (wx, wz), (ux, uz), (nx, nz), 0.0, y_mid - win_h * 0.5 - 0.04, 0.08, win_w + 0.18, 0.06, 0.16)
                    if b["style"] in {"resort_tower", "curtain_office"}:
                        add_oriented_box(mesh, "metal", (gx, gz), (ux, uz), (nx, nz), 0.0, y_mid, 0.03, 0.05, win_h, 0.05)
                # Occasional balcony on residential upper floors.
                if lod == 0 and b["style"] == "henderson_stucco" and s >= 1 and (seed + c + s) % 5 == 0:
                    add_oriented_box(mesh, "concrete", (wx, wz), (ux, uz), (nx, nz), 0.0, s * floor_h + 0.08, 0.55, win_w + 0.6, 0.08, 1.0)
                    add_oriented_box(mesh, "metal", (wx, wz), (ux, uz), (nx, nz), 0.0, s * floor_h + 0.55, 1.0, win_w + 0.6, 0.9, 0.04)

    # Roof and parapet.
    # Fan roof from centroid.
    cx = sum(p[0] for p in fp) / len(fp)
    cz = sum(p[1] for p in fp) / len(fp)
    for i in range(len(fp)):
        x0, z0 = fp[i]
        x1, z1 = fp[(i + 1) % len(fp)]
        mesh.add_tri("roof", (cx, height + 0.05, cz), (x0, height + 0.05, z0), (x1, height + 0.05, z1), (0, 1, 0), (0.5, 0.5), (0, 0), (1, 0))
    if lod < 2:
        for x0, z0, ux, uz, length in edges:
            nx, nz = sign * uz, -sign * ux
            add_oriented_box(mesh, wall, (x0 + ux * length * 0.5, z0 + uz * length * 0.5), (ux, uz), (nx, nz), 0.0, height + 0.35, 0.0, length, 0.7, 0.22)
    # Ground-floor room stays visible through the glass. No black void behind the lobby.
    if lod < 2:
        inset = []
        for x, z in fp:
            inset.append((cx + (x - cx) * 0.82, cz + (z - cz) * 0.82))
        for i in range(len(inset)):
            x0, z0 = inset[i]
            x1, z1 = inset[(i + 1) % len(inset)]
            nx_i, nz_i = cx - x0, cz - z0
            nlen = math.hypot(nx_i, nz_i) or 1.0
            mesh.add_quad("interior", (x0, 0.04, z0), (x1, 0.04, z1), (x1, 3.35, z1), (x0, 3.35, z0), (nx_i / nlen, 0, nz_i / nlen), uv_scale=2.0)
        for i in range(len(inset)):
            x0, z0 = inset[i]
            x1, z1 = inset[(i + 1) % len(inset)]
            mesh.add_tri("interior", (cx, 0.05, cz), (x1, 0.05, z1), (x0, 0.05, z0), (0, 1, 0), (0.5, 0.5), (1, 0), (0, 0))
            mesh.add_tri("interior", (cx, 3.35, cz), (x0, 3.35, z0), (x1, 3.35, z1), (0, -1, 0), (0.5, 0.5), (0, 0), (1, 0))
        if lod == 0:
            mesh.add_box("trim", cx, 0.55, cz, 1.8, 1.0, 0.7, uv_scale=1.2)
            mesh.add_box("sign", cx, 1.15, cz, 1.6, 0.08, 0.5, uv_scale=1.0)
    if lod == 0:
        # Rooftop plant, varied by seed, kept inside the footprint centroid.
        mesh.add_box("metal", cx + ((seed % 5) - 2) * 0.4, height + 0.7, cz, 1.6, 1.1, 1.2, uv_scale=1.2)
        if b["area"] > 180:
            mesh.add_box("metal", cx - 1.4, height + 0.55, cz + 1.1, 1.2, 0.8, 0.9, uv_scale=1.2)
        if b["style"] in {"resort_tower", "airport_terminal", "stucco_strip_mall"} and door:
            # Canopy and sign bracket at the door, outside the 2.4 m opening.
            fx, fz = door["forwardX"], door["forwardZ"]
            dx, dz = door["x"] - origin_x, door["z"] - origin_z
            ux, uz = -fz, fx
            add_oriented_box(mesh, "metal", (dx, dz), (ux, uz), (-fx, -fz), 0.0, 3.25, 1.1, 5.2, 0.1, 2.2)
            add_oriented_box(mesh, "sign", (dx, dz), (ux, uz), (-fx, -fz), 0.0, 4.05, 0.18, 3.6, 0.7, 0.08)
            if b["style"] == "resort_tower":
                add_oriented_box(mesh, "neon", (dx, dz), (ux, uz), (-fx, -fz), 0.0, 4.05, 0.24, 3.3, 0.08, 0.04)


def emit_road(mesh: MeshBuf, road: dict, origin_x: float, origin_z: float, cell_x: int, cell_z: int) -> None:
    pts = road["points"]
    half = road["width"] * 0.5
    walk = road["sidewalkWidth"]
    minx, maxx = cell_x * CELL, (cell_x + 1) * CELL
    minz, maxz = cell_z * CELL, (cell_z + 1) * CELL
    for i in range(len(pts) - 1):
        ax, az = pts[i]["x"], pts[i]["z"]
        bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
        mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
        if not (minx - 8 <= mx <= maxx + 8 and minz - 8 <= mz <= maxz + 8):
            continue
        dx, dz = bx - ax, bz - az
        length = math.hypot(dx, dz)
        if length < 0.5:
            continue
        ux, uz = dx / length, dz / length
        nx, nz = -uz, ux
        def strip(mat, y, half_w, y1=None):
            y1 = y if y1 is None else y1
            p0 = (ax - origin_x + nx * half_w, y, az - origin_z + nz * half_w)
            p1 = (bx - origin_x + nx * half_w, y, bz - origin_z + nz * half_w)
            p2 = (bx - origin_x - nx * half_w, y, bz - origin_z - nz * half_w)
            p3 = (ax - origin_x - nx * half_w, y, az - origin_z - nz * half_w)
            mesh.add_quad(mat, p0, p1, p2, p3, (0, 1, 0), uv_scale=4.0)
        strip("asphalt", 0.02, half)
        # Sidewalks sit outside the lane, raised 0.15 m.
        for side in (-1.0, 1.0):
            outer = half + walk
            inner = half
            y = 0.15
            p0 = (ax - origin_x + nx * side * outer, y, az - origin_z + nz * side * outer)
            p1 = (bx - origin_x + nx * side * outer, y, bz - origin_z + nz * side * outer)
            p2 = (bx - origin_x + nx * side * inner, y, bz - origin_z + nz * side * inner)
            p3 = (ax - origin_x + nx * side * inner, y, az - origin_z + nz * side * inner)
            mesh.add_quad("sidewalk", p0, p1, p2, p3, (0, 1, 0), uv_scale=2.0)


def main() -> None:
    layout = json.loads(LAYOUT.read_text())
    buildings = layout["buildings"]
    roads = layout["roads"]
    by_cell = {}
    for b in buildings:
        by_cell.setdefault((b["cellX"], b["cellZ"]), []).append(b)
    # Roads can touch cells that have no building centroid.
    road_cells = set()
    for road in roads:
        for p in road["points"]:
            road_cells.add((math.floor(p["x"] / CELL), math.floor(p["z"] / CELL)))
    cells = sorted(set(by_cell) | road_cells)
    out_dir = ROOT / MESH_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    tri_total = {0: 0, 1: 0, 2: 0}
    slots = ["stucco", "concrete", "glass", "glass_upper", "metal", "roof", "trim", "sign", "neon", "interior", "asphalt", "sidewalk"]
    for n, (cx, cz) in enumerate(cells):
        origin_x, origin_z = cx * CELL, cz * CELL
        entry = {"x": cx, "z": cz, "lods": {}}
        for lod in (0, 1, 2):
            mesh = MeshBuf()
            for b in by_cell.get((cx, cz), []):
                emit_building(mesh, b, lod, origin_x, origin_z)
            if lod == 0:
                for road in roads:
                    emit_road(mesh, road, origin_x, origin_z, cx, cz)
            rel = f"{MESH_DIR}/Cell_{cx}_{cz}_LOD{lod}.obj"
            mesh.write_obj(rel, slots)
            write_model_meta(rel)
            tris = mesh.tri_count()
            tri_total[lod] += tris
            entry["lods"][str(lod)] = {"path": rel, "guid": guid_for(rel), "tris": tris}
        manifest.append(entry)
        if n % 50 == 0:
            print(f"meshed {n+1}/{len(cells)}", flush=True)
    man_path = ROOT / "Assets/_Project/City/Data/vegas/henderson_airport/mesh_manifest.json"
    man_path.write_text(json.dumps({"cells": manifest, "tris": tri_total}, indent=2) + "\n")
    print(json.dumps({"cells": len(cells), "tris": tri_total}), flush=True)


if __name__ == "__main__":
    main()
