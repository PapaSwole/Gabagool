#!/usr/bin/env python3
"""Offline builder for LA Landmarks Set B.

Unity 6000.7.1f1 is the target editor, but this cloud VM has no Unity license.
This script writes OBJ meshes, URP materials, prefab YAML, metas, and the
placement manifest so the assets are complete before the first Editor import.
The C# menu Tools/Gabagool/Landmarks/Build LA Set B rebuilds the same set
when a licensed Editor is available.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
SETB = Path(__file__).resolve().parents[1]
MESH = SETB / "Meshes"
PREFAB = SETB / "Prefabs"
KIT = PREFAB / "Kit"
MAT = SETB / "Materials"
TEX = SETB / "Textures"

SLOTS = [
    "concrete", "white", "wood", "asphalt", "grass", "dirt", "seat_blue", "seat_red",
    "metal", "glass", "gold", "neon", "palm_trunk", "palm_leaf", "sand", "dark",
]
PALETTE = [
    (0.72, 0.70, 0.66), (0.93, 0.93, 0.91), (0.55, 0.38, 0.22), (0.18, 0.18, 0.19),
    (0.28, 0.48, 0.22), (0.62, 0.46, 0.28), (0.18, 0.38, 0.72), (0.72, 0.16, 0.16),
    (0.55, 0.57, 0.60), (0.45, 0.62, 0.72), (0.82, 0.68, 0.28), (0.95, 0.35, 0.55),
    (0.42, 0.32, 0.20), (0.22, 0.46, 0.18), (0.86, 0.78, 0.58), (0.12, 0.12, 0.13),
]


def guid_for(rel: str) -> str:
    return hashlib.md5(f"gabagool-la-setb:{rel}".encode()).hexdigest()


def rel_of(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


class Mesh:
    def __init__(self) -> None:
        self.groups = {s: {"v": [], "n": [], "uv": [], "f": []} for s in SLOTS}

    def _uv(self, slot: str) -> tuple[float, float]:
        i = SLOTS.index(slot)
        return ((i % 4) + 0.5) / 4.0, ((i // 4) + 0.5) / 4.0

    def tri(self, slot: str, a, b, c) -> None:
        ax, ay, az = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        bx, by, bz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz)
        if mag < 1e-10:
            return
        n = (nx / mag, ny / mag, nz / mag)
        g = self.groups[slot]
        base = len(g["v"])
        uv = self._uv(slot)
        for p in (a, b, c):
            g["v"].append(p)
            g["n"].append(n)
            g["uv"].append(uv)
        g["f"].append((base, base + 1, base + 2))

    def quad(self, slot, a, b, c, d) -> None:
        self.tri(slot, a, b, c)
        self.tri(slot, a, c, d)

    def box(self, slot, cx, cy, cz, sx, sy, sz, yaw=0.0) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        rad = math.radians(yaw)
        c, s = math.cos(rad), math.sin(rad)

        def xf(x, y, z):
            return (cx + x * c + z * s, cy + y, cz - x * s + z * c)

        p = [
            xf(-hx, -hy, -hz), xf(hx, -hy, -hz), xf(hx, -hy, hz), xf(-hx, -hy, hz),
            xf(-hx, hy, -hz), xf(hx, hy, -hz), xf(hx, hy, hz), xf(-hx, hy, hz),
        ]
        self.quad(slot, p[0], p[1], p[2], p[3])
        self.quad(slot, p[4], p[7], p[6], p[5])
        self.quad(slot, p[0], p[4], p[5], p[1])
        self.quad(slot, p[1], p[5], p[6], p[2])
        self.quad(slot, p[2], p[6], p[7], p[3])
        self.quad(slot, p[3], p[7], p[4], p[0])

    def cylinder(self, slot, x, y, z, radius, height, sides, caps=True) -> None:
        sides = max(6, sides)
        for i in range(sides):
            a0 = i / sides * math.tau
            a1 = (i + 1) / sides * math.tau
            b0 = (x + math.cos(a0) * radius, y, z + math.sin(a0) * radius)
            b1 = (x + math.cos(a1) * radius, y, z + math.sin(a1) * radius)
            t0 = (b0[0], y + height, b0[2])
            t1 = (b1[0], y + height, b1[2])
            self.quad(slot, b0, b1, t1, t0)
            if caps:
                self.tri(slot, (x, y, z), b1, b0)
                self.tri(slot, (x, y + height, z), t0, t1)

    def cone(self, slot, x, y, z, radius, height, sides) -> None:
        sides = max(6, sides)
        tip = (x, y + height, z)
        for i in range(sides):
            a0 = i / sides * math.tau
            a1 = (i + 1) / sides * math.tau
            b0 = (x + math.cos(a0) * radius, y, z + math.sin(a0) * radius)
            b1 = (x + math.cos(a1) * radius, y, z + math.sin(a1) * radius)
            self.tri(slot, b0, b1, tip)
            self.tri(slot, (x, y, z), b1, b0)

    def disk(self, slot, x, y, z, radius, sides) -> None:
        sides = max(8, sides)
        for i in range(sides):
            a0 = i / sides * math.tau
            a1 = (i + 1) / sides * math.tau
            p0 = (x + math.cos(a0) * radius, y, z + math.sin(a0) * radius)
            p1 = (x + math.cos(a1) * radius, y, z + math.sin(a1) * radius)
            self.tri(slot, (x, y, z), p0, p1)

    def torus(self, slot, cx, cy, cz, radius, tube, radial, tubular) -> None:
        radial = max(8, radial)
        tubular = max(4, tubular)
        for i in range(radial):
            u0 = i / radial * math.tau
            u1 = (i + 1) / radial * math.tau
            for j in range(tubular):
                v0 = j / tubular * math.tau
                v1 = (j + 1) / tubular * math.tau

                def pt(u, v):
                    rx = math.cos(u)
                    ry = math.sin(u)
                    return (
                        cx + (radius + tube * math.cos(v)) * rx,
                        cy + (radius + tube * math.cos(v)) * ry,
                        cz + tube * math.sin(v),
                    )

                self.quad(slot, pt(u0, v0), pt(u1, v0), pt(u1, v1), pt(u0, v1))

    def sphere(self, slot, cx, cy, cz, radius, lon, lat) -> None:
        lon = max(6, lon)
        lat = max(4, lat)
        for y in range(lat):
            v0 = y / lat
            v1 = (y + 1) / lat
            phi0 = (v0 - 0.5) * math.pi
            phi1 = (v1 - 0.5) * math.pi
            for x in range(lon):
                u0 = x / lon * math.tau
                u1 = (x + 1) / lon * math.tau

                def sph(u, phi):
                    cp = math.cos(phi)
                    return (cx + cp * math.cos(u) * radius, cy + math.sin(phi) * radius, cz + cp * math.sin(u) * radius)

                self.quad(slot, sph(u0, phi0), sph(u1, phi0), sph(u1, phi1), sph(u0, phi1))

    def arch(self, slot, a, b, apex_y, width, depth, segments) -> None:
        segments = max(8, segments)
        dx, dz = b[0] - a[0], b[2] - a[2]
        length = math.hypot(dx, dz) or 1.0
        sx, sz = -dz / length * width * 0.5, dx / length * width * 0.5
        prev = None
        for i in range(segments + 1):
            t = i / segments
            px = a[0] + (b[0] - a[0]) * t
            pz = a[2] + (b[2] - a[2]) * t
            base_y = a[1] + (b[1] - a[1]) * t
            py = base_y + (apex_y - base_y) * (4 * t * (1 - t))
            left = (px - sx, py, pz - sz)
            right = (px + sx, py, pz + sz)
            if prev:
                self.quad(slot, prev[0], left, right, prev[1])
                up = depth
                self.quad(slot, (prev[0][0], prev[0][1] + up, prev[0][2]), (prev[1][0], prev[1][1] + up, prev[1][2]),
                          (right[0], right[1] + up, right[2]), (left[0], left[1] + up, left[2]))
            prev = (left, right)

    def palm(self, x, y, z, height, lod) -> None:
        self.cylinder("palm_trunk", x, y, z, 0.28, height, 8 if lod == 0 else 5)
        fronds = 8 if lod == 0 else 5 if lod == 1 else 3
        crown = (x, y + height, z)
        for i in range(fronds):
            a = i / fronds * math.tau
            dx, dz = math.cos(a), math.sin(a)
            tip = (x + dx * (2.4 if lod == 2 else 3.4), y + height - 0.6, z + dz * (2.4 if lod == 2 else 3.4))
            side = 0.45 if lod == 0 else 0.35
            sx, sz = -dz * side, dx * side
            self.tri("palm_leaf", crown, (tip[0] + sx, tip[1], tip[2] + sz), (tip[0] - sx, tip[1], tip[2] - sz))

    def seat(self, x, y, z, yaw, slot) -> None:
        self.box(slot, x, y + 0.22, z, 0.48, 0.08, 0.42, yaw)
        rad = math.radians(yaw)
        self.box(slot, x + math.sin(rad) * 0.18, y + 0.48, z + math.cos(rad) * 0.18, 0.48, 0.46, 0.08, yaw)

    def tri_count(self) -> int:
        return sum(len(g["f"]) for g in self.groups.values())

    def used(self) -> list[str]:
        return [s for s in SLOTS if self.groups[s]["f"]]

    def write_obj(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = ["# LA Set B mesh, 1 unit = 1 meter, Y-up\n", f"mtllib {path.stem}.mtl\n"]
        v_off = vt_off = vn_off = 1
        for slot in self.used():
            g = self.groups[slot]
            lines.append(f"g {slot}\nusemtl {slot}\n")
            for p in g["v"]:
                lines.append(f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
            for uv in g["uv"]:
                lines.append(f"vt {uv[0]:.4f} {uv[1]:.4f}\n")
            for n in g["n"]:
                lines.append(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n")
            for a, b, c in g["f"]:
                def idx(i):
                    return f"{i + v_off}/{i + vt_off}/{i + vn_off}"
                lines.append(f"f {idx(a)} {idx(b)} {idx(c)}\n")
            n = len(g["v"])
            v_off += n
            vt_off += n
            vn_off += n
        path.write_text("".join(lines))
        mtl = path.with_suffix(".mtl")
        mtl_lines = []
        for slot in self.used():
            r, g, b = PALETTE[SLOTS.index(slot)]
            mtl_lines.append(f"newmtl {slot}\nKd {r:.3f} {g:.3f} {b:.3f}\n")
        mtl.write_text("".join(mtl_lines))


def build_pier(lod: int) -> Mesh:
    m = Mesh()
    length, width = 500.0, 42.0
    m.box("wood", 0, 0.15, 0, width, 0.3, length)
    m.box("concrete", 22, 0.12, -40, 48, 0.24, 220)
    piles = 28 if lod == 0 else 14 if lod == 1 else 6
    for i in range(piles):
        z = -length * 0.5 + 8 + i * ((length - 16) / max(1, piles - 1))
        m.cylinder("wood", -width * 0.45, -8, z, 0.35, 8, 6 if lod == 0 else 4)
        m.cylinder("wood", width * 0.45, -8, z, 0.35, 8, 6 if lod == 0 else 4)
    if lod < 2:
        rails = 40 if lod == 0 else 16
        for i in range(rails):
            z = -length * 0.5 + i * (length / rails)
            m.box("metal", -width * 0.5, 1.05, z, 0.08, 1.1, 0.08)
            m.box("metal", width * 0.5, 1.05, z, 0.08, 1.1, 0.08)
        m.box("metal", -width * 0.5, 1.55, 0, 0.06, 0.06, length)
        m.box("metal", width * 0.5, 1.55, 0, 0.06, 0.06, length)
    m.box("white", 0, 8.5, -length * 0.5 + 6, 28, 3.2, 1.2)
    m.box("neon", 0, 8.5, -length * 0.5 + 5.3, 26, 2.2, 0.2)
    m.box("concrete", -12, 4.2, -length * 0.5 + 6, 1.4, 8.4, 1.4)
    m.box("concrete", 12, 4.2, -length * 0.5 + 6, 1.4, 8.4, 1.4)
    m.box("white", -8, 6, -150, 28, 12, 36)
    m.box("seat_red", -8, 12.4, -150, 30, 1.2, 38)
    if lod == 0:
        m.cylinder("gold", -8, 4, -150, 8, 6, 12)
    m.box("white", 10, 3.5, -40, 16, 7, 22)
    m.box("neon", 10, 6.2, -28.8, 12, 1.4, 0.2)
    m.box("white", -12, 3.2, -20, 14, 6.4, 18)
    # Ferris wheel
    radius, hub_y = 13.0, 27.0
    ox, oz = 8.0, 10.0
    m.box("metal", ox - 4.5, 12, oz, 1.1, 24, 1.1)
    m.box("metal", ox + 4.5, 12, oz, 1.1, 24, 1.1)
    m.box("metal", ox, 1.2, oz, 12, 2.4, 6)
    m.torus("white", ox, hub_y, oz, radius, 0.35 if lod == 2 else 0.55, 20 if lod == 0 else 12 if lod == 1 else 8, 6 if lod == 0 else 4)
    spokes = 20 if lod == 0 else 10 if lod == 1 else 6
    for i in range(spokes):
        a = i / spokes * math.tau
        rx, ry = math.cos(a) * radius, math.sin(a) * radius
        m.box("neon", ox + rx * 0.5, hub_y + ry * 0.5, oz, 0.12, radius, 0.12)
        if lod < 2:
            m.box("seat_blue", ox + rx, hub_y + ry - 1.1, oz, 1.6, 1.8, 1.4)
    if lod == 0:
        m.box("white", 0, 2.4, 210, 18, 4.8, 16)
    return m


def build_theme(lod: int) -> Mesh:
    m = Mesh()
    sides = 24 if lod == 0 else 14 if lod == 1 else 8
    m.cylinder("white", 0, 0, 0, 28, 6.5, sides)
    m.cylinder("concrete", 0, 6.5, 0, 26, 0.6, sides)
    m.cylinder("white", 0, 0, 0, 4.6, 26, 16 if lod == 0 else 10)
    m.cylinder("glass", 0, 22.5, 0, 11.5, 4.2, sides)
    m.cylinder("white", 0, 26.7, 0, 12.2, 1.4, sides)
    m.disk("white", 0, 28.1, 0, 12.2, sides)
    m.sphere("white", 0, 24.6, 0, 12.4, sides, 10 if lod == 0 else 6)
    span, apex = 51.8, 41.15
    segs = 18 if lod == 0 else 10 if lod == 1 else 6
    w = 2.4 if lod == 2 else 3.2
    m.arch("white", (-span, 1.5, 0), (span, 1.5, 0), apex, w, 1.6, segs)
    m.arch("white", (0, 1.5, -span), (0, 1.5, span), apex, w, 1.6, segs)
    if lod == 0:
        m.box("glass", 18, 2.2, 0, 0.2, 3.6, 6)
    return m


def build_dodger(lod: int) -> Mesh:
    m = Mesh()
    m.box("grass", 0, 0.05, 18, 150, 0.1, 170)
    m.box("dirt", 0, 0.08, -28, 42, 0.08, 42, 45)
    m.box("dirt", 0, 0.1, -8, 6, 0.12, 6)
    decks = 2 if lod == 2 else 3
    segs = 28 if lod == 0 else 16 if lod == 1 else 10
    for d in range(decks):
        inner = 48 + d * 16
        outer = inner + 14
        y = 2 + d * 10
        for i in range(segs):
            a0 = math.radians(-150 + 300 * i / segs)
            a1 = math.radians(-150 + 300 * (i + 1) / segs)
            i0 = (math.sin(a0) * inner, y, math.cos(a0) * inner - 20)
            i1 = (math.sin(a1) * inner, y, math.cos(a1) * inner - 20)
            o0 = (math.sin(a0) * outer, y, math.cos(a0) * outer - 20)
            o1 = (math.sin(a1) * outer, y, math.cos(a1) * outer - 20)
            m.quad("concrete", i0, i1, (i1[0], i1[1] + 8, i1[2]), (i0[0], i0[1] + 8, i0[2]))
            m.quad("concrete", (o0[0], o0[1] + 8, o0[2]), (o1[0], o1[1] + 8, o1[2]), o1, o0)
            m.quad("concrete", (i0[0], i0[1] + 8, i0[2]), (i1[0], i1[1] + 8, i1[2]), (o1[0], o1[1] + 8, o1[2]), (o0[0], o0[1] + 8, o0[2]))
        if lod < 2:
            rows = 4 if lod == 0 else 2
            seat_segs = 36 if lod == 0 else 16
            slot = "seat_blue" if d == 0 else "seat_red"
            for r in range(rows):
                rad = inner + 2 + (outer - inner - 4) * (r + 0.5) / rows
                for i in range(seat_segs):
                    a = math.radians(-145 + 290 * (i + 0.5) / seat_segs)
                    x, z = math.sin(a) * rad, math.cos(a) * rad - 20
                    yaw = math.degrees(math.atan2(-math.sin(a), -math.cos(a)))
                    if lod == 0:
                        m.seat(x, y + 0.4 + r * 0.55, z, yaw, slot)
                    else:
                        m.box(slot, x, y + 0.65 + r * 0.55, z, 2.4, 0.4, 0.7, yaw)
    m.box("concrete", -62, 6, 78, 36, 12, 28)
    m.box("concrete", 62, 6, 78, 36, 12, 28)
    folds = 6 if lod == 0 else 3
    for side in (-62, 62):
        for i in range(folds):
            x = side - 19 + (i + 0.5) * (38 / folds)
            y = 13.2 + (1.4 if i % 2 == 0 else 0)
            m.box("metal", x, y, 78, 38 / folds + 0.2, 0.35, 30)
    m.box("white", 0, 22, -92, 18, 28, 8)
    m.box("seat_blue", 0, 30, -87.8, 14, 8, 0.4)
    if lod == 0:
        for i in range(6):
            a = math.radians(-140 + i * 56)
            x, z = math.sin(a) * 118, math.cos(a) * 118
            m.cylinder("metal", x, 0, z, 0.6, 42, 6)
            m.box("white", x, 42, z, 6, 1.2, 2)
    return m


def build_coliseum(lod: int) -> Mesh:
    m = Mesh()
    m.box("grass", 0, -9.6, 0, 110, 0.2, 55)
    m.box("dirt", 0, -9.5, 0, 8, 0.1, 55)
    rings = 2 if lod == 2 else 3
    sides = 36 if lod == 0 else 20 if lod == 1 else 12
    for r in range(rings):
        rx, rz = 78 + r * 18, 52 + r * 14
        y = -8 + r * 9
        for i in range(sides):
            a0 = i / sides * math.tau
            a1 = (i + 1) / sides * math.tau
            p0 = (math.cos(a0) * rx, y, math.sin(a0) * rz)
            p1 = (math.cos(a1) * rx, y, math.sin(a1) * rz)
            q0 = (math.cos(a0) * (rx - 8), y, math.sin(a0) * (rz - 6))
            q1 = (math.cos(a1) * (rx - 8), y, math.sin(a1) * (rz - 6))
            m.quad("concrete", p0, p1, (p1[0], p1[1] + 8, p1[2]), (p0[0], p0[1] + 8, p0[2]))
            m.quad("concrete", (q0[0], q0[1] + 8, q0[2]), (q1[0], q1[1] + 8, q1[2]), q1, q0)
            m.quad("concrete", (p0[0], p0[1] + 8, p0[2]), (p1[0], p1[1] + 8, p1[2]), (q1[0], q1[1] + 8, q1[2]), (q0[0], q0[1] + 8, q0[2]))
        if lod < 2:
            count = 40 if lod == 0 else 18
            for i in range(count):
                a = i / count * math.tau
                x, z = math.cos(a) * (rx - 4), math.sin(a) * (rz - 3)
                yaw = math.degrees(math.atan2(-math.cos(a), -math.sin(a)))
                if lod == 0:
                    m.seat(x, y + 0.5, z, yaw, "seat_red")
                else:
                    m.box("seat_red", x, y + 0.7, z, 2.2, 0.35, 0.6, yaw)
    px = 128
    m.box("concrete", px, 8, 0, 10, 22, 78)
    arches = 15 if lod == 0 else 9 if lod == 1 else 5
    for i in range(arches):
        z = -32 + i * (64 / max(1, arches - 1))
        h = 14 if i == arches // 2 else 9
        m.box("dark", px + 4.6, h * 0.45, z, 1.2, h, 3.2)
    m.cylinder("concrete", px, 18, 0, 2.2, 16, 8)
    m.cone("gold", px, 34, 0, 2.4, 3.6, 8)
    m.sphere("neon", px, 38.2, 0, 1.3, 8, 6)
    if lod == 0:
        m.box("white", 0, 18, -78, 48, 10, 8)
    return m


def build_venice(lod: int) -> Mesh:
    m = Mesh()
    length, width = 960.0, 15.2
    m.box("concrete", 0, 0.08, 0, width, 0.16, length)
    m.box("sand", -18, 0.02, 0, 20, 0.04, length)
    palms = 32 if lod == 0 else 16 if lod == 1 else 8
    for i in range(palms):
        z = -length * 0.5 + 20 + i * ((length - 40) / max(1, palms - 1))
        m.palm(-10.5, 0, z, 10 if lod == 2 else 14, lod)
    stalls = 6 if lod == 2 else 16
    for i in range(stalls):
        z = -360 + i * 48
        m.box("white", 9.4, 1.8, z, 4.2, 3.6, 5.5)
        m.box("neon", 7.2, 3.4, z, 0.15, 0.8, 4.6)
        if lod == 0:
            m.box("wood", 7.0, 1.1, z, 1.2, 0.9, 3.2)
    m.box("sand", -12, 0.05, -40, 16, 0.1, 28)
    if lod < 2:
        m.box("metal", -12, 1.2, -26, 16, 2.4, 0.12)
        m.box("metal", -12, 1.2, -54, 16, 2.4, 0.12)
        m.cylinder("concrete", -14, -0.6, 80, 8, 0.8, 16 if lod == 0 else 10, False)
        m.box("white", 12, 2.2, 140, 0.4, 4.4, 36)
        m.box("neon", 11.7, 2.2, 140, 0.1, 3.6, 32)
    return m


def add_facade(m: Mesh, x, z, facing, lod, variant) -> None:
    w, d, h = 14.0, 12.0, 11.0 + (variant % 3)
    wall = "white" if variant % 2 == 0 else "concrete"
    m.box(wall, x + facing * d * 0.5, h * 0.5, z, d, h, w)
    m.box("dark", x + facing * 0.2, 2.2, z, 0.3, 4.4, 3.2)
    if lod < 2:
        m.box("glass", x + facing * 0.15, 2.4, z - 3.6, 0.12, 3.2, 3.4)
        m.box("glass", x + facing * 0.15, 2.4, z + 3.6, 0.12, 3.2, 3.4)
        m.box("gold", x + facing * 0.4, 5.4, z, 0.8, 0.25, 8)
    if lod == 0:
        m.box("glass", x + facing * 0.15, 7.6, z, 0.12, 2.2, 10)


def build_rodeo(lod: int) -> Mesh:
    m = Mesh()
    length = 465.0
    m.box("asphalt", 0, 0.04, 0, 12.2, 0.08, length)
    m.box("grass", 0, 0.12, 0, 2.4, 0.16, length - 20)
    m.box("concrete", -9.0, 0.1, 0, 5.6, 0.12, length)
    m.box("concrete", 9.0, 0.1, 0, 5.6, 0.12, length)
    for i in range(12):
        z = -length * 0.5 + 28 + i * 36
        add_facade(m, -16.4, z, 1, lod, i)
        add_facade(m, 16.4, z, -1, lod, i + 3)
    palms = 20 if lod == 0 else 10 if lod == 1 else 6
    for i in range(palms):
        z = -length * 0.5 + 16 + i * ((length - 32) / max(1, palms - 1))
        m.palm(-7.4, 0, z, 12, lod)
        m.palm(7.4, 0, z, 12, lod)
        if lod < 2:
            m.palm(0, 0.2, z, 9, lod)
    if lod < 2:
        furniture = 14 if lod == 0 else 7
        for i in range(furniture):
            z = -200 + i * 30
            m.box("wood", -8.6, 0.45, z, 1.6, 0.45, 0.55)
            m.box("concrete", 8.6, 0.4, z + 8, 1.4, 0.8, 1.4)
            m.cylinder("metal", -6.6, 0, z + 12, 0.08, 4.6, 6)
            m.sphere("white", -6.6, 4.7, z + 12, 0.28, 6, 4)
    return m


def build_storefront(variant: int, lod: int) -> Mesh:
    m = Mesh()
    add_facade(m, 0, 0, 1, lod, variant)
    return m


def build_palm(lod: int) -> Mesh:
    m = Mesh()
    m.palm(0, 0, 0, 12, lod)
    return m


def build_planter(lod: int) -> Mesh:
    m = Mesh()
    m.box("concrete", 0, 0.4, 0, 1.6, 0.8, 1.6)
    m.palm(0, 0.8, 0, 3 if lod == 2 else 4.5, lod)
    return m


def build_bench(_lod: int) -> Mesh:
    m = Mesh()
    m.box("wood", 0, 0.42, 0, 1.8, 0.08, 0.5)
    m.box("wood", 0, 0.7, -0.22, 1.8, 0.5, 0.08)
    m.box("metal", -0.75, 0.2, 0, 0.08, 0.4, 0.45)
    m.box("metal", 0.75, 0.2, 0, 0.08, 0.4, 0.45)
    return m


def build_lamp(_lod: int) -> Mesh:
    m = Mesh()
    m.cylinder("metal", 0, 0, 0, 0.08, 4.8, 6)
    m.sphere("white", 0, 4.95, 0, 0.28, 8, 6)
    return m


def write_png(path: Path) -> None:
    size, cells = 256, 4
    cell = size // cells
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            slot = (y // cell) * 4 + (x // cell)
            r, g, b = PALETTE[slot]
            n = ((x * 13 + y * 7 + slot * 3) % 11) / 80.0
            raw.extend((
                min(255, int((r * (0.94 + n)) * 255)),
                min(255, int((g * (0.94 + n)) * 255)),
                min(255, int((b * (0.94 + n)) * 255)),
            ))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def write_meta(path: Path, kind: str) -> None:
    guid = guid_for(rel_of(path))
    meta = path.with_suffix(path.suffix + ".meta") if path.suffix else Path(str(path) + ".meta")
    if path.is_dir() or kind == "folder":
        meta = Path(str(path) + ".meta")
        meta.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
        return
    if kind == "script":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "MonoImporter:\n"
            "  externalObjects: {}\n"
            "  serializedVersion: 2\n"
            "  defaultReferences: []\n"
            "  executionOrder: 0\n"
            "  icon: {instanceID: 0}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "mat":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 2100000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "prefab":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "PrefabImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "obj":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "ModelImporter:\n"
            "  serializedVersion: 22200\n"
            "  internalIDToNameTable: []\n"
            "  externalObjects: {}\n"
            "  materials:\n"
            "    materialImportMode: 0\n"
            "    materialName: 0\n"
            "    materialSearch: 1\n"
            "    materialLocation: 1\n"
            "  meshes:\n"
            "    globalScale: 1\n"
            "    meshCompression: 0\n"
            "    addColliders: 0\n"
            "    useFileUnits: 1\n"
            "    weldVertices: 1\n"
            "    indexFormat: 0\n"
            "  importAnimation: 0\n"
            "  animationType: 0\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "tex":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "TextureImporter:\n"
            "  mipmaps:\n"
            "    enableMipMap: 1\n"
            "    sRGBTexture: 1\n"
            "  textureSettings:\n"
            "    filterMode: 1\n"
            "    wrapU: 1\n"
            "    wrapV: 1\n"
            "  maxTextureSize: 256\n"
            "  streamingMipmaps: 1\n"
        )
    else:
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "TextScriptImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    meta.write_text(body)


def write_material(path: Path, color, metallic, smoothness, atlas_guid: str | None, emission=False, transparent=False) -> None:
    tex = f"{{fileID: 2800000, guid: {atlas_guid}, type: 3}}" if atlas_guid else "{fileID: 0}"
    path.write_text(
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
        "--- !u!21 &2100000\nMaterial:\n"
        "  serializedVersion: 8\n"
        f"  m_Name: {path.stem}\n"
        "  m_Shader: {fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}\n"
        "  m_ValidKeywords: []\n"
        "  m_InvalidKeywords: []\n"
        "  m_LightmapFlags: 4\n"
        "  m_EnableInstancingVariants: 1\n"
        "  m_DoubleSidedGI: 0\n"
        "  m_CustomRenderQueue: -1\n"
        "  stringTagMap:\n"
        "    RenderType: Opaque\n"
        "  disabledShaderPasses:\n"
        "  - MOTIONVECTORS\n"
        "  m_SavedProperties:\n"
        "    serializedVersion: 3\n"
        "    m_TexEnvs:\n"
        "    - _BaseMap:\n"
        f"        m_Texture: {tex}\n"
        "        m_Scale: {x: 1, y: 1}\n"
        "        m_Offset: {x: 0, y: 0}\n"
        "    - _MainTex:\n"
        f"        m_Texture: {tex}\n"
        "        m_Scale: {x: 1, y: 1}\n"
        "        m_Offset: {x: 0, y: 0}\n"
        "    m_Ints: []\n"
        "    m_Floats:\n"
        f"    - _Metallic: {metallic}\n"
        f"    - _Smoothness: {smoothness}\n"
        f"    - _Surface: {1 if transparent else 0}\n"
        "    m_Colors:\n"
        f"    - _BaseColor: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: {color[3] if len(color) > 3 else 1}}}\n"
        f"    - _Color: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}\n"
        f"    - _EmissionColor: {{r: {1.6 if emission else 0}, g: {0.4 if emission else 0}, b: {0.8 if emission else 0}, a: 1}}\n"
    )
    write_meta(path, "mat")


class PrefabWriter:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.next_id = 100000

    def nid(self) -> int:
        self.next_id += 1
        return self.next_id

    def add(self, text: str) -> None:
        self.parts.append(text)

    def dump(self, path: Path) -> None:
        path.write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n" + "".join(self.parts))
        write_meta(path, "prefab")


def go_block(fid, name, comps, static=127) -> str:
    lines = [
        f"--- !u!1 &{fid}\nGameObject:\n",
        "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n",
        "  serializedVersion: 6\n  m_Component:\n",
    ]
    for c in comps:
        lines.append(f"  - component: {{fileID: {c}}}\n")
    lines.append(
        f"  m_Layer: 0\n  m_Name: {name}\n  m_TagString: Untagged\n  m_Icon: {{fileID: 0}}\n  m_NavMeshLayer: 0\n"
        f"  m_StaticEditorFlags: {static}\n  m_IsActive: 1\n"
    )
    return "".join(lines)


def tr_block(fid, go, children, father, pos=(0, 0, 0)) -> str:
    kids = "".join(f"  - {{fileID: {c}}}\n" for c in children) if children else "  m_Children: []\n"
    if children:
        kids = "  m_Children:\n" + kids
    return (
        f"--- !u!4 &{fid}\nTransform:\n"
        "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n  serializedVersion: 2\n"
        "  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}\n"
        f"  m_LocalPosition: {{x: {pos[0]}, y: {pos[1]}, z: {pos[2]}}}\n"
        "  m_LocalScale: {x: 1, y: 1, z: 1}\n  m_ConstrainProportionsScale: 0\n"
        f"{kids}  m_Father: {{fileID: {father}}}\n  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n"
    )


def renderer_block(fid, go, mat_guids) -> str:
    mats = "".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}\n" for g in mat_guids)
    return (
        f"--- !u!23 &{fid}\nMeshRenderer:\n"
        "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n  m_CastShadows: 1\n  m_ReceiveShadows: 1\n  m_DynamicOccludee: 1\n"
        "  m_StaticShadowCaster: 0\n  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n  m_ReflectionProbeUsage: 1\n  m_RayTracingMode: 2\n"
        "  m_RayTraceProcedural: 0\n  m_RenderingLayerMask: 1\n  m_RendererPriority: 0\n  m_Materials:\n"
        f"{mats}"
        "  m_StaticBatchInfo:\n    firstSubMesh: 0\n    subMeshCount: 0\n  m_StaticBatchRoot: {fileID: 0}\n"
        "  m_ProbeAnchor: {fileID: 0}\n  m_LightProbeVolumeOverride: {fileID: 0}\n  m_ScaleInLightmap: 1\n  m_ReceiveGI: 1\n"
        "  m_PreserveUVs: 0\n  m_IgnoreNormalsForChartDetection: 0\n  m_ImportantGI: 0\n  m_StitchLightmapSeams: 1\n"
        "  m_SelectedEditorRenderState: 3\n  m_MinimumChartSize: 4\n  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n"
        "  m_LightmapParameters: {fileID: 0}\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n  m_SortingOrder: 0\n  m_MaskInteraction: 0\n"
    )


def write_landmark_prefab(path: Path, name: str, mesh_guids, mat_for_lod, colliders, slots, identity, footprint, script_guids) -> None:
    w = PrefabWriter()
    root_go, root_tr = 100001, 100002
    lod_ids = []
    child_trs = []
    extra_root = []
    # identity / footprint / lodgroup ids
    id_comp, fp_comp, lod_comp = 100010, 100011, 100012
    extra_root = [id_comp, fp_comp, lod_comp]
    col_ids = []
    for i, _ in enumerate(colliders):
        col_ids.append(100020 + i)
    extra_root.extend(col_ids)

    slot_nodes = []
    for slot in slots:
        slot_nodes.append(slot)

    # We'll emit after collecting children transforms.
    lod_renderers = []
    lod_parts = []
    next_local = 200000
    for lod in range(3):
        go, tr, mf, mr = next_local, next_local + 1, next_local + 2, next_local + 3
        next_local += 10
        child_trs.append(tr)
        lod_renderers.append(mr)
        lod_parts.append(go_block(go, f"LOD{lod}", [tr, mf, mr]))
        lod_parts.append(tr_block(tr, go, [], root_tr))
        lod_parts.append(
            f"--- !u!33 &{mf}\nMeshFilter:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Mesh: {{fileID: 4300000, guid: {mesh_guids[lod]}, type: 3}}\n"
        )
        lod_parts.append(renderer_block(mr, go, mat_for_lod[lod]))

    slot_parts = []
    for slot in slots:
        sgo, str_ = next_local, next_local + 1
        marker = next_local + 2
        dgo, dtr = next_local + 3, next_local + 4
        rgo, rtr = next_local + 5, next_local + 6
        next_local += 10
        child_trs.append(str_)
        slot_parts.append(go_block(sgo, f"BusinessSlot_{slot['id']}", [str_, marker], static=0))
        slot_parts.append(tr_block(str_, sgo, [dtr, rtr], root_tr, slot["pos"]))
        slot_parts.append(
            f"--- !u!114 &{marker}\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {sgo}}}\n"
            f"  m_Enabled: 1\n  m_EditorHideFlags: 0\n  m_Script: {{fileID: 11500000, guid: {script_guids['slot']}, type: 3}}\n"
            "  m_Name: \n  m_EditorClassIdentifier: \n"
            f"  slotId: {slot['id']}\n  displayName: {slot['name']}\n  landmarkId: {identity['id']}\n"
            "  leasable: 1\n  purchasable: 1\n"
            f"  doorway: {{fileID: {dtr}}}\n  registerPoint: {{fileID: {rtr}}}\n"
            "  interiorSize: {x: 8, y: 4, z: 10}\n"
        )
        slot_parts.append(go_block(dgo, "Doorway", [dtr], static=0))
        slot_parts.append(tr_block(dtr, dgo, [], str_))
        slot_parts.append(go_block(rgo, "RegisterPoint", [rtr], static=0))
        slot_parts.append(tr_block(rtr, rgo, [], str_, (0, 0, 1.5)))

    w.add(go_block(root_go, name, [root_tr] + extra_root))
    w.add(tr_block(root_tr, root_go, child_trs, 0))
    w.add(
        f"--- !u!114 &{id_comp}\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {root_go}}}\n"
        f"  m_Enabled: 1\n  m_EditorHideFlags: 0\n  m_Script: {{fileID: 11500000, guid: {script_guids['identity']}, type: 3}}\n"
        "  m_Name: \n  m_EditorClassIdentifier: \n"
        f"  landmarkId: {identity['id']}\n  displayName: {identity['name']}\n"
        f"  latitude: {identity['lat']}\n  longitude: {identity['lon']}\n  headingDeg: {identity['heading']}\n"
        f"  footprintMeters: {{x: {identity['fx']}, y: {identity['fz']}}}\n  heightMeters: {identity['height']}\n"
    )
    poly = "".join(f"  - {{x: {p[0]}, y: {p[1]}}}\n" for p in footprint)
    w.add(
        f"--- !u!114 &{fp_comp}\nMonoBehaviour:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {root_go}}}\n"
        f"  m_Enabled: 1\n  m_EditorHideFlags: 0\n  m_Script: {{fileID: 11500000, guid: {script_guids['footprint']}, type: 3}}\n"
        "  m_Name: \n  m_EditorClassIdentifier: \n  localPolygonXZ:\n"
        f"{poly}  roadClearanceMeters: 2\n"
    )
    w.add(
        f"--- !u!205 &{lod_comp}\nLODGroup:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
        f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {root_go}}}\n"
        "  serializedVersion: 2\n  m_LocalReferencePoint: {x: 0, y: 0, z: 0}\n  m_Size: 40\n  m_FadeMode: 1\n"
        "  m_AnimateCrossFading: 1\n  m_LastLODIsBillboard: 0\n  m_LODs:\n"
        f"  - screenRelativeHeight: 0.28\n    fadeTransitionWidth: 0.2\n    renderers:\n    - renderer: {{fileID: {lod_renderers[0]}}}\n"
        f"  - screenRelativeHeight: 0.1\n    fadeTransitionWidth: 0.2\n    renderers:\n    - renderer: {{fileID: {lod_renderers[1]}}}\n"
        f"  - screenRelativeHeight: 0.02\n    fadeTransitionWidth: 0.2\n    renderers:\n    - renderer: {{fileID: {lod_renderers[2]}}}\n"
        "  m_Enabled: 1\n"
    )
    for i, col in enumerate(colliders):
        w.add(
            f"--- !u!65 &{col_ids[i]}\nBoxCollider:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {root_go}}}\n"
            "  m_Material: {fileID: 0}\n  m_IncludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n  m_ExcludeLayers:\n"
            "    serializedVersion: 2\n    m_Bits: 0\n  m_LayerOverridePriority: 0\n  m_IsTrigger: 0\n  m_ProvidesContacts: 0\n"
            f"  m_Enabled: 1\n  serializedVersion: 3\n  m_Size: {{x: {col[1][0]}, y: {col[1][1]}, z: {col[1][2]}}}\n"
            f"  m_Center: {{x: {col[0][0]}, y: {col[0][1]}, z: {col[0][2]}}}\n"
        )
    for part in lod_parts + slot_parts:
        w.add(part)
    w.dump(path)


def rect_poly(hx, hz):
    return [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]


def ellipse_poly(rx, rz, sides=16):
    return [(math.cos(i / sides * math.tau) * rx, math.sin(i / sides * math.tau) * rz) for i in range(sides)]


def rodeo_poly():
    return [(-35, -232.5), (-6.1, -232.5), (-6.1, 232.5), (-35, 232.5), (35, 232.5), (6.1, 232.5), (6.1, -232.5), (35, -232.5)]


def main() -> None:
    for folder in (MESH, PREFAB, KIT, MAT, TEX, SETB / "Editor", SETB / "Runtime"):
        folder.mkdir(parents=True, exist_ok=True)
        write_meta(folder, "folder")

    atlas = TEX / "T_LA_SetB_Atlas.png"
    write_png(atlas)
    write_meta(atlas, "tex")
    atlas_guid = guid_for(rel_of(atlas))
    write_material(MAT / "M_LA_SetB_Atlas.mat", (1, 1, 1), 0.05, 0.28, atlas_guid)
    write_material(MAT / "M_LA_SetB_Glass.mat", (0.45, 0.62, 0.72, 0.55), 0.05, 0.85, None, transparent=True)
    write_material(MAT / "M_LA_SetB_Neon.mat", (0.95, 0.35, 0.55), 0.0, 0.4, None, emission=True)
    atlas_mat = guid_for(rel_of(MAT / "M_LA_SetB_Atlas.mat"))
    glass_mat = guid_for(rel_of(MAT / "M_LA_SetB_Glass.mat"))
    neon_mat = guid_for(rel_of(MAT / "M_LA_SetB_Neon.mat"))

    script_guids = {
        "slot": guid_for("Assets/_Project/Landmarks/LA/SetB/Runtime/LaBusinessSlotMarker.cs"),
        "identity": guid_for("Assets/_Project/Landmarks/LA/SetB/Runtime/LaLandmarkIdentity.cs"),
        "footprint": guid_for("Assets/_Project/Landmarks/LA/SetB/Runtime/LaClearFootprint.cs"),
    }
    for script in (SETB / "Runtime").glob("*.cs"):
        write_meta(script, "script")
    for script in (SETB / "Editor").glob("*.cs"):
        write_meta(script, "script")
    for extra in (SETB / "Editor").glob("*.py"):
        write_meta(extra, "text")
    for doc in list(SETB.glob("*.md")) + [SETB / "la_landmarks_setB.json"]:
        if doc.exists():
            write_meta(doc, "text")

    def mats_for(mesh: Mesh) -> list[str]:
        out = []
        for slot in mesh.used():
            if slot == "glass":
                out.append(glass_mat)
            elif slot == "neon":
                out.append(neon_mat)
            else:
                out.append(atlas_mat)
        return out or [atlas_mat]

    landmarks = [
        dict(id="santa_monica_pier", coordinator_id="santa_monica_pier", name="Santa Monica Pier", prefab="LM_SantaMonicaPier",
             lat=34.009134, lon=-118.497351, heading=240.52, fx=90, fz=500, height=40.0,
             builder=build_pier, poly=rect_poly(45, 250),
             colliders=[((0, 0.15, 0), (42, 0.4, 500)), ((22, 0.12, -40), (48, 0.3, 220))],
             slots=[
                 {"id": "pier_carousel", "name": "Pier Carousel House", "pos": (-8, 0, -150)},
                 {"id": "pier_park_shop", "name": "Pacific Park Shop", "pos": (10, 0, -40)},
                 {"id": "pier_bait", "name": "Pier Concession", "pos": (-12, 0, -20)},
             ]),
        dict(id="lax_theme_building", coordinator_id="lax_theme_building", name="LAX Theme Building", prefab="LM_LAXThemeBuilding",
             lat=33.944136, lon=-118.402475, heading=352.97, fx=104, fz=104, height=41.15,
             builder=build_theme, poly=rect_poly(52, 52),
             colliders=[((0, 3.2, 0), (56, 6.5, 56))],
             slots=[{"id": "lax_theme_uso", "name": "Theme Building USO", "pos": (16, 0, 0)}]),
        dict(id="dodger_stadium", coordinator_id="dodger_stadium", name="Dodger Stadium", prefab="LM_DodgerStadium",
             lat=34.073332, lon=-118.240324, heading=26.0, fx=270, fz=255, height=38.0,
             builder=build_dodger, poly=rect_poly(135, 128),
             colliders=[((0, 0.1, 10), (160, 0.3, 180)), ((0, 14, -70), (180, 28, 50))],
             slots=[{"id": "dodger_concession", "name": "Dodger Stadium Concession", "pos": (0, 0, -92)}]),
        dict(id="los_angeles_memorial_coliseum", coordinator_id="los_angeles_memorial_coliseum", name="LA Memorial Coliseum", prefab="LM_MemorialColiseum",
             lat=34.013938, lon=-118.288133, heading=5.86, fx=316, fz=225, height=37.6,
             builder=build_coliseum, poly=ellipse_poly(158, 112),
             colliders=[((0, -9.5, 0), (110, 0.4, 55)), ((0, 6, 0), (250, 20, 170))],
             slots=[{"id": "coliseum_concession", "name": "Coliseum Concession", "pos": (0, 0, -78)}]),
        dict(id="venice_boardwalk", name="Venice Beach Boardwalk", prefab="LM_VeniceBoardwalk",
             lat=33.985671, lon=-118.472617, heading=323.94, fx=40, fz=960, height=18.0,
             builder=build_venice, poly=rect_poly(8, 480),
             colliders=[((0, 0.08, 0), (15.2, 0.2, 960))],
             slots=[{"id": f"venice_stall_{i:02d}", "name": f"Venice Boardwalk Stall {i+1}", "pos": (9.4, 0, -360 + i * 48)} for i in range(16)]),
        dict(id="rodeo_drive", name="Rodeo Drive", prefab="LM_RodeoDrive",
             lat=34.068891, lon=-118.402916, heading=324.82, fx=70, fz=465, height=14.0,
             builder=build_rodeo, poly=rodeo_poly(),
             colliders=[((-9.0, 0.1, 0), (5.6, 0.2, 465)), ((9.0, 0.1, 0), (5.6, 0.2, 465))]
             + [(((-22.4 if side == 0 else 22.4), 6, -465 * 0.5 + 28 + i * 36), (12, 12, 14)) for i in range(12) for side in (0, 1)],
             slots=(
                 [{"id": f"rodeo_west_{i:02d}", "name": f"Rodeo West {i+1}", "pos": (-16.4, 0, -465 * 0.5 + 28 + i * 36)} for i in range(12)]
                 + [{"id": f"rodeo_east_{i:02d}", "name": f"Rodeo East {i+1}", "pos": (16.4, 0, -465 * 0.5 + 28 + i * 36)} for i in range(12)]
             )),
    ]

    manifest_landmarks = []
    for lm in landmarks:
        mesh_guids = []
        mat_lods = []
        tris = []
        for lod in range(3):
            mesh = lm["builder"](lod)
            obj = MESH / f"{lm['prefab']}_LOD{lod}.obj"
            mesh.write_obj(obj)
            write_meta(obj, "obj")
            write_meta(obj.with_suffix(".mtl"), "text")
            mesh_guids.append(guid_for(rel_of(obj)))
            mat_lods.append(mats_for(mesh))
            tris.append(mesh.tri_count())
            print(f"{lm['prefab']} LOD{lod} tris={tris[-1]}")
        prefab_path = PREFAB / f"{lm['prefab']}.prefab"
        write_landmark_prefab(
            prefab_path, lm["prefab"], mesh_guids, mat_lods, lm["colliders"], lm["slots"],
            {"id": lm["id"], "name": lm["name"], "lat": lm["lat"], "lon": lm["lon"], "heading": lm["heading"],
             "fx": lm["fx"], "fz": lm["fz"], "height": lm["height"]},
            lm["poly"], script_guids,
        )
        manifest_landmarks.append({
            "id": lm["id"], "name": lm["name"],
            "prefab": rel_of(prefab_path),
            "lat": lm["lat"], "lon": lm["lon"],
            "heading": lm["heading"], "heading_deg": lm["heading"],
            "footprint_m": {"x": lm["fx"], "z": lm["fz"]},
            "footprintMeters": {"width": lm["fx"], "depth": lm["fz"]},
            "height_m": lm["height"], "heightMeters": lm["height"],
            "coordinatorId": lm.get("coordinator_id", lm["id"]),
            "lod_tris": {"lod0": tris[0], "lod1": tris[1], "lod2": tris[2]},
            "clear_footprint_xz": [[round(p[0], 2), round(p[1], 2)] for p in lm["poly"]],
        })

    kit_items = [
        ("Kit_Rodeo_Storefront_A", lambda lod: build_storefront(0, lod), True),
        ("Kit_Rodeo_Storefront_B", lambda lod: build_storefront(1, lod), True),
        ("Kit_Rodeo_Storefront_C", lambda lod: build_storefront(2, lod), True),
        ("Kit_Palm_King", build_palm, False),
        ("Kit_Planter", build_planter, False),
        ("Kit_Bench", build_bench, False),
        ("Kit_Lamp", build_lamp, False),
    ]
    kit_manifest = []
    for name, builder, business in kit_items:
        mesh_guids, mat_lods, tris = [], [], []
        for lod in range(3):
            mesh = builder(lod)
            obj = MESH / f"{name}_LOD{lod}.obj"
            mesh.write_obj(obj)
            write_meta(obj, "obj")
            write_meta(obj.with_suffix(".mtl"), "text")
            mesh_guids.append(guid_for(rel_of(obj)))
            mat_lods.append(mats_for(mesh))
            tris.append(mesh.tri_count())
        slots = [{"id": name.lower(), "name": name, "pos": (0, 0, 0)}] if business else []
        write_landmark_prefab(
            KIT / f"{name}.prefab", name, mesh_guids, mat_lods,
            [((0, 1, 0), (2, 2, 2))], slots,
            {"id": name.lower(), "name": name, "lat": 0, "lon": 0, "heading": 0, "fx": 2, "fz": 2, "height": 2},
            rect_poly(1, 1), script_guids,
        )
        kit_manifest.append({"id": name.lower(), "prefab": rel_of(KIT / f"{name}.prefab"), "business_slot": business, "lod_tris": {"lod0": tris[0], "lod1": tris[1], "lod2": tris[2]}})
        print(f"{name} LOD tris={tris}")

    manifest = {
        "schema": "gabagool.la_landmarks.v1",
        "set": "B",
        "units": "meters",
        "pivot": "ground_center",
        "heading_convention": "compass_degrees_clockwise_from_north_of_local_+Z",
        "georeference": {
            "anchor_name": "Downtown LA",
            "anchor_lat": 34.0483,
            "anchor_lon": -118.2517,
            "axis": "+X east, +Y up, +Z north",
            "meters_per_unit": 1,
            "projection": "equirectangular_local_tangent",
            "coordinator_branch": "cursor/la-city-pipeline",
            "la_json": "Tools/CityPipeline/city/la.json",
            "coordinator_status": "match la.json originLat/originLon and local tangent plane",
        },
        "landmarks": manifest_landmarks,
        "kit": kit_manifest,
    }
    man_path = SETB / "la_landmarks_setB.json"
    man_path.write_text(json.dumps(manifest, indent=2) + "\n")
    write_meta(man_path, "text")
    for doc in SETB.glob("*.md"):
        write_meta(doc, "text")
    print("Wrote", man_path)


if __name__ == "__main__":
    main()
