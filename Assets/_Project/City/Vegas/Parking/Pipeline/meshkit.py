#!/usr/bin/env python3
"""Procedural parking meshes: lots, garage shells, porte-cocheres, lanes."""

from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]


class MeshBuf:
    def __init__(self):
        self.groups: dict[str, dict] = {}

    def _g(self, mat: str) -> dict:
        if mat not in self.groups:
            self.groups[mat] = {"v": [], "n": [], "uv": [], "f": []}
        return self.groups[mat]

    def add_tri(self, mat, p0, p1, p2, n, uv0, uv1, uv2):
        g = self._g(mat)
        base = len(g["v"])
        g["v"].extend([p0, p1, p2])
        g["n"].extend([n, n, n])
        g["uv"].extend([uv0, uv1, uv2])
        g["f"].append((base, base + 1, base + 2))

    def add_quad(self, mat, p0, p1, p2, p3, n, uv_scale=1.0):
        def uv(p, origin, u_axis, v_axis):
            dx = (p[0] - origin[0], p[1] - origin[1], p[2] - origin[2])
            u = (dx[0] * u_axis[0] + dx[1] * u_axis[1] + dx[2] * u_axis[2]) / uv_scale
            v = (dx[0] * v_axis[0] + dx[1] * v_axis[1] + dx[2] * v_axis[2]) / uv_scale
            return (u, v)

        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        l1 = math.sqrt(e1[0] ** 2 + e1[1] ** 2 + e1[2] ** 2) or 1.0
        l2 = math.sqrt(e2[0] ** 2 + e2[1] ** 2 + e2[2] ** 2) or 1.0
        u_axis = (e1[0] / l1, e1[1] / l1, e1[2] / l1)
        v_axis = (e2[0] / l2, e2[1] / l2, e2[2] / l2)
        uv0 = uv(p0, p0, u_axis, v_axis)
        uv1 = uv(p1, p0, u_axis, v_axis)
        uv2 = uv(p2, p0, u_axis, v_axis)
        uv3 = uv(p3, p0, u_axis, v_axis)
        self.add_tri(mat, p0, p1, p2, n, uv0, uv1, uv2)
        self.add_tri(mat, p0, p2, p3, n, uv0, uv2, uv3)

    def add_box(self, mat, cx, cy, cz, sx, sy, sz, uv_scale=2.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, x1 = cx - hx, cx + hx
        y0, y1 = cy - hy, cy + hy
        z0, z1 = cz - hz, cz + hz
        self.add_quad(mat, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), uv_scale)
        self.add_quad(mat, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1), uv_scale)
        self.add_quad(mat, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0), uv_scale)
        self.add_quad(mat, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0), uv_scale)
        self.add_quad(mat, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0), uv_scale)
        self.add_quad(mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0), uv_scale)

    def add_cylinder(self, mat, cx, cy, cz, radius, height, segments=12, uv_scale=1.0):
        y0, y1 = cy, cy + height
        for i in range(segments):
            a0 = (i / segments) * math.tau
            a1 = ((i + 1) / segments) * math.tau
            x0, z0 = cx + math.cos(a0) * radius, cz + math.sin(a0) * radius
            x1, z1 = cx + math.cos(a1) * radius, cz + math.sin(a1) * radius
            nx = math.cos((a0 + a1) * 0.5)
            nz = math.sin((a0 + a1) * 0.5)
            self.add_quad(mat, (x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0), (nx, 0, nz), uv_scale)
        for i in range(segments):
            a0 = (i / segments) * math.tau
            a1 = ((i + 1) / segments) * math.tau
            x0, z0 = cx + math.cos(a0) * radius, cz + math.sin(a0) * radius
            x1, z1 = cx + math.cos(a1) * radius, cz + math.sin(a1) * radius
            self.add_tri(mat, (cx, y1, cz), (x0, y1, z0), (x1, y1, z1), (0, 1, 0), (0.5, 0.5), (0, 0), (1, 0))

    def tri_count(self) -> int:
        return sum(len(g["f"]) for g in self.groups.values())

    def write_obj(self, rel: str) -> None:
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = ["# Gabagool Vegas parking mesh, 1 unit = 1 meter, Y-up\n"]
        v_off = 1
        for mat, g in self.groups.items():
            if not g["f"]:
                continue
            lines.append(f"g {mat}\nusemtl {mat}\n")
            for v in g["v"]:
                lines.append(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
            for uv in g["uv"]:
                lines.append(f"vt {uv[0]:.4f} {uv[1]:.4f}\n")
            for n in g["n"]:
                lines.append(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n")
            for a, b, c in g["f"]:
                ia, ib, ic = a + v_off, b + v_off, c + v_off
                lines.append(f"f {ia}/{ia}/{ia} {ib}/{ib}/{ib} {ic}/{ic}/{ic}\n")
            v_off += len(g["v"])
        path.write_text("".join(lines))


def _rot(x, z, yaw_deg):
    a = math.radians(yaw_deg)
    c, s = math.cos(a), math.sin(a)
    return x * c - z * s, x * s + z * c


def add_oriented_box(buf: MeshBuf, mat, cx, cy, cz, sx, sy, sz, yaw_deg, uv_scale=2.0):
    hx, hz = sx * 0.5, sz * 0.5
    corners = [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]
    world = []
    for lx, lz in corners:
        rx, rz = _rot(lx, lz, yaw_deg)
        world.append((cx + rx, cz + rz))
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5
    p = [(world[i][0], y0, world[i][1]) for i in range(4)]
    q = [(world[i][0], y1, world[i][1]) for i in range(4)]
    buf.add_quad(mat, p[0], p[1], q[1], q[0], _normal(p[0], p[1], q[0]), uv_scale)
    buf.add_quad(mat, p[1], p[2], q[2], q[1], _normal(p[1], p[2], q[1]), uv_scale)
    buf.add_quad(mat, p[2], p[3], q[3], q[2], _normal(p[2], p[3], q[2]), uv_scale)
    buf.add_quad(mat, p[3], p[0], q[0], q[3], _normal(p[3], p[0], q[3]), uv_scale)
    buf.add_quad(mat, q[0], q[1], q[2], q[3], (0, 1, 0), uv_scale)
    buf.add_quad(mat, p[3], p[2], p[1], p[0], (0, -1, 0), uv_scale)


def _normal(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    l = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / l, ny / l, nz / l


def triangulate_polygon(poly: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    """Ear clipping for a simple ring. poly is closed or open."""
    pts = list(poly)
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts = pts[:-1]
    n = len(pts)
    if n < 3:
        return []
    idx = list(range(n))
    # ensure CCW
    area = 0.0
    for i in range(n):
        x1, z1 = pts[i]
        x2, z2 = pts[(i + 1) % n]
        area += x1 * z2 - x2 * z1
    if area < 0:
        idx.reverse()

    def cross(i, j, k):
        ax, az = pts[idx[i]]
        bx, bz = pts[idx[j]]
        cx, cz = pts[idx[k]]
        return (bx - ax) * (cz - az) - (bz - az) * (cx - ax)

    def inside(i, j, k, p):
        ax, az = pts[idx[i]]
        bx, bz = pts[idx[j]]
        cx, cz = pts[idx[k]]
        px, pz = pts[idx[p]]
        c1 = (bx - ax) * (pz - az) - (bz - az) * (px - ax)
        c2 = (cx - bx) * (pz - bz) - (cz - bz) * (px - bx)
        c3 = (ax - cx) * (pz - cz) - (az - cz) * (px - cx)
        return c1 >= -1e-8 and c2 >= -1e-8 and c3 >= -1e-8

    faces = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        ear = False
        m = len(idx)
        for i in range(m):
            prev, cur, nxt = (i - 1) % m, i, (i + 1) % m
            if cross(prev, cur, nxt) <= 1e-10:
                continue
            if any(inside(prev, cur, nxt, p) for p in range(m) if p not in (prev, cur, nxt)):
                continue
            faces.append((idx[prev], idx[cur], idx[nxt]))
            del idx[cur]
            ear = True
            break
        if not ear:
            break
    if len(idx) == 3:
        faces.append((idx[0], idx[1], idx[2]))
    return faces


def add_polygon_slab(buf: MeshBuf, mat, poly, y, uv_scale=2.0):
    pts = list(poly)
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts = pts[:-1]
    faces = triangulate_polygon(pts)
    for i, j, k in faces:
        p0 = (pts[i][0], y, pts[i][1])
        p1 = (pts[j][0], y, pts[j][1])
        p2 = (pts[k][0], y, pts[k][1])
        buf.add_tri(
            mat,
            p0,
            p1,
            p2,
            (0, 1, 0),
            (pts[i][0] / uv_scale, pts[i][1] / uv_scale),
            (pts[j][0] / uv_scale, pts[j][1] / uv_scale),
            (pts[k][0] / uv_scale, pts[k][1] / uv_scale),
        )


def add_stall_stripes(buf: MeshBuf, stalls: list[dict], y=0.03):
    for stall in stalls:
        add_oriented_box(
            buf,
            "paint",
            stall["x"],
            y,
            stall["z"],
            stall["w"],
            0.012,
            stall["d"],
            stall["yaw"],
            uv_scale=1.0,
        )


def build_garage_mesh(width: float, depth: float, levels: int, lod: int, seed: int) -> MeshBuf:
    buf = MeshBuf()
    levels = max(3, min(levels, 8))
    floor_h = 3.15
    height = levels * floor_h
    wall_t = 0.38
    col = 0.55
    # Ground slab, walkable.
    buf.add_box("asphalt", 0, 0.04, 0, width - 0.4, 0.08, depth - 0.4, 2.0)
    # Perimeter walls with recessed openings.
    if lod == 0:
        _garage_facade(buf, width, depth, height, wall_t, seed, detailed=True)
        _garage_columns(buf, width, depth, height, col)
        _garage_decks(buf, width, depth, levels, floor_h, detailed=True)
        _garage_ramp(buf, width, depth, floor_h, detailed=True)
        _garage_core(buf, width, depth, height)
        _garage_roof(buf, width, depth, height, detailed=True)
        _garage_lights(buf, width, depth, height)
    elif lod == 1:
        _garage_facade(buf, width, depth, height, wall_t, seed, detailed=False)
        _garage_decks(buf, width, depth, levels, floor_h, detailed=False)
        _garage_ramp(buf, width, depth, floor_h, detailed=False)
        _garage_roof(buf, width, depth, height, detailed=False)
    else:
        buf.add_box("concrete", 0, height * 0.5, 0, width, height, depth, 3.0)
        buf.add_box("roof", 0, height + 0.2, 0, width + 0.3, 0.4, depth + 0.3, 3.0)
    return buf


def _garage_facade(buf, width, depth, height, wall_t, seed, detailed):
    # Solid end walls and side spandrels; openings stay recessed.
    buf.add_box("concrete", 0, height * 0.5, depth * 0.5 - wall_t * 0.5, width, height, wall_t, 2.2)
    buf.add_box("concrete", -width * 0.5 + wall_t * 0.5, height * 0.5, 0, wall_t, height, depth, 2.2)
    buf.add_box("concrete", width * 0.5 - wall_t * 0.5, height * 0.5, 0, wall_t, height, depth, 2.2)
    # Front wall with a 7.2 m vehicle opening and pedestrian door.
    opening_w = min(7.2, width * 0.35)
    left = -width * 0.5
    right = width * 0.5
    zf = -depth * 0.5 + wall_t * 0.5
    # left pier
    lw = (width - opening_w) * 0.5 - 1.4
    buf.add_box("concrete", left + lw * 0.5, height * 0.5, zf, lw, height, wall_t, 2.2)
    buf.add_box("concrete", right - lw * 0.5, height * 0.5, zf, lw, height, wall_t, 2.2)
    # header over opening
    buf.add_box("concrete", 0, height - 0.7, zf, opening_w + 0.4, 1.4, wall_t, 2.2)
    # pedestrian door recess
    buf.add_box("metal", -opening_w * 0.5 - 0.9, 1.3, zf - 0.08, 1.2, 2.6, 0.12, 1.0)
    if detailed:
        # bronze trim band and sign bracket
        buf.add_box("bronze", 0, 3.4, zf - 0.12, opening_w + 2.2, 0.18, 0.16, 1.0)
        buf.add_box("sign", 0, 4.3, zf - 0.2, 3.4, 0.7, 0.08, 1.0)
        # parapet
        buf.add_box("stucco", 0, height + 0.45, 0, width + 0.2, 0.9, depth + 0.2, 2.0)
        # recessed bay rhythm
        bays = max(3, int(width / 7.5))
        for i in range(bays):
            x = -width * 0.5 + (i + 0.5) * (width / bays)
            if abs(x) < opening_w * 0.6:
                continue
            for level in range(1, int(height / 3.15)):
                y = level * 3.15 + 1.4
                buf.add_box("shadow", x, y, zf - 0.12, 2.4, 1.3, 0.18, 1.0)
                buf.add_box("metal", x, y, zf - 0.22, 2.5, 0.08, 0.08, 1.0)


def _garage_columns(buf, width, depth, height, col):
    nx = max(2, int(width / 8.0))
    nz = max(2, int(depth / 8.0))
    for i in range(nx + 1):
        for j in range(nz + 1):
            x = -width * 0.5 + 1.2 + i * ((width - 2.4) / nx)
            z = -depth * 0.5 + 1.2 + j * ((depth - 2.4) / nz)
            buf.add_box("concrete", x, height * 0.5, z, col, height, col, 1.5)


def _garage_decks(buf, width, depth, levels, floor_h, detailed):
    for level in range(1, levels):
        y = level * floor_h
        buf.add_box("concrete", 0, y, 0, width - 0.8, 0.28, depth - 0.8, 2.4)
        if detailed:
            # edge beam and metal rail
            buf.add_box("concrete", 0, y + 0.35, -depth * 0.5 + 0.35, width - 0.6, 0.45, 0.22, 1.5)
            buf.add_box("metal", 0, y + 0.85, -depth * 0.5 + 0.28, width - 0.8, 0.06, 0.06, 1.0)
            posts = max(4, int(width / 2.4))
            for i in range(posts):
                x = -width * 0.5 + 0.6 + i * ((width - 1.2) / max(1, posts - 1))
                buf.add_box("metal", x, y + 0.55, -depth * 0.5 + 0.28, 0.05, 0.7, 0.05, 1.0)


def _garage_ramp(buf, width, depth, floor_h, detailed):
    ramp_w = min(6.4, width * 0.22)
    x = width * 0.5 - ramp_w * 0.5 - 1.0
    # Ground-to-level-1 ramp as stacked wedges approximated by boxes.
    steps = 10 if detailed else 4
    length = min(18.0, depth - 4.0)
    for i in range(steps):
        t = (i + 0.5) / steps
        z = -depth * 0.5 + 2.0 + t * length
        y = t * floor_h
        buf.add_box("concrete", x, y, z, ramp_w, 0.22, length / steps + 0.05, 2.0)
        if detailed:
            buf.add_box("metal", x - ramp_w * 0.5, y + 0.55, z, 0.06, 0.9, length / steps, 1.0)


def _garage_core(buf, width, depth, height):
    buf.add_box("stucco", -width * 0.5 + 3.2, height * 0.5, depth * 0.5 - 3.2, 4.4, height + 1.2, 4.4, 2.0)
    buf.add_box("metal", -width * 0.5 + 3.2, 1.3, depth * 0.5 - 5.45, 1.3, 2.6, 0.1, 1.0)


def _garage_roof(buf, width, depth, height, detailed):
    buf.add_box("roof", 0, height + 0.12, 0, width - 0.2, 0.24, depth - 0.2, 2.5)
    if detailed:
        buf.add_box("metal", -width * 0.2, height + 1.1, depth * 0.15, 2.4, 1.6, 1.8, 1.2)
        buf.add_cylinder("metal", width * 0.22, height + 0.24, -depth * 0.18, 0.7, 1.8, 10, 1.0)
        buf.add_box("concrete", width * 0.18, height + 0.7, depth * 0.22, 3.2, 1.1, 2.2, 1.5)


def _garage_lights(buf, width, depth, height):
    for x in (-width * 0.25, width * 0.25):
        buf.add_cylinder("metal", x, 0.0, -depth * 0.5 + 1.4, 0.08, 4.6, 8, 1.0)
        buf.add_box("lamp", x, 4.7, -depth * 0.5 + 1.4, 0.45, 0.12, 0.45, 1.0)


def build_porte_mesh(width: float, depth: float, lod: int) -> MeshBuf:
    buf = MeshBuf()
    canopy_y = 5.4
    # Drive slab
    buf.add_box("asphalt", 0, 0.03, 0, width, 0.06, depth, 2.0)
    cols_x = max(2, int(width / 6.0))
    for i in range(cols_x + 1):
        x = -width * 0.5 + 0.6 + i * ((width - 1.2) / cols_x)
        for z in (-depth * 0.5 + 0.7, depth * 0.5 - 0.7):
            if lod == 0:
                buf.add_cylinder("travertine", x, 0.0, z, 0.32, canopy_y, 14, 1.0)
                buf.add_box("bronze", x, canopy_y - 0.15, z, 0.5, 0.18, 0.5, 1.0)
            else:
                buf.add_box("travertine", x, canopy_y * 0.5, z, 0.5, canopy_y, 0.5, 1.5)
    # Canopy with thickness, fascia, and coffers
    buf.add_box("stucco", 0, canopy_y + 0.18, 0, width + 1.2, 0.36, depth + 1.0, 2.0)
    buf.add_box("bronze", 0, canopy_y - 0.05, 0, width + 1.3, 0.12, depth + 1.1, 1.5)
    if lod == 0:
        nx = max(3, int(width / 2.4))
        nz = max(2, int(depth / 2.4))
        for i in range(nx):
            for j in range(nz):
                x = -width * 0.5 + (i + 0.5) * (width / nx)
                z = -depth * 0.5 + (j + 0.5) * (depth / nz)
                buf.add_box("lamp", x, canopy_y - 0.02, z, 0.28, 0.06, 0.28, 1.0)
        # valet desk
        buf.add_box("travertine", -width * 0.35, 0.55, depth * 0.15, 1.6, 1.1, 0.7, 1.0)
        buf.add_box("bronze", -width * 0.35, 1.15, depth * 0.15, 1.7, 0.08, 0.8, 1.0)
    elif lod >= 2:
        buf.add_box("stucco", 0, canopy_y, 0, width, 0.4, depth, 3.0)
    return buf


def build_lane_mesh(kind: str, length: float, lod: int) -> MeshBuf:
    buf = MeshBuf()
    width = 3.6 if kind == "taxi" else 3.4
    buf.add_box("asphalt", 0, 0.025, 0, width, 0.05, length, 2.0)
    paint = "taxi" if kind == "taxi" else "rideshare"
    # curb paint and lane ticks, kept inside the lane so public roads stay clear
    buf.add_box(paint, -width * 0.5 + 0.08, 0.04, 0, 0.12, 0.02, length - 0.4, 1.0)
    buf.add_box(paint, width * 0.5 - 0.08, 0.04, 0, 0.12, 0.02, length - 0.4, 1.0)
    if lod == 0:
        ticks = max(2, int(length / 4.0))
        for i in range(ticks):
            z = -length * 0.5 + 1.5 + i * ((length - 3.0) / max(1, ticks - 1))
            buf.add_box(paint, 0, 0.04, z, 1.4, 0.015, 0.18, 1.0)
        buf.add_box("sign", width * 0.5 + 0.35, 1.4, -length * 0.5 + 0.8, 0.08, 2.8, 0.08, 1.0)
        buf.add_box("sign", width * 0.5 + 0.35, 2.5, -length * 0.5 + 0.8, 0.7, 0.7, 0.06, 1.0)
    return buf


def build_impostor(width: float, height: float, depth: float) -> MeshBuf:
    buf = MeshBuf()
    buf.add_quad(
        "concrete",
        (-width * 0.5, 0, 0),
        (width * 0.5, 0, 0),
        (width * 0.5, height, 0),
        (-width * 0.5, height, 0),
        (0, 0, -1),
        4.0,
    )
    buf.add_quad(
        "concrete",
        (0, 0, -depth * 0.5),
        (0, 0, depth * 0.5),
        (0, height, depth * 0.5),
        (0, height, -depth * 0.5),
        (1, 0, 0),
        4.0,
    )
    return buf
