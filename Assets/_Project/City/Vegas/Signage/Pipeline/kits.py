#!/usr/bin/env python3
"""Hero-quality Vegas sign meshes. LOD0 keeps tubes, brackets, bolts, and cabinets."""

from __future__ import annotations

from meshlib import MeshBuf

MAT_PAINT = 0
MAT_STEEL = 1
MAT_CONCRETE = 2
MAT_BRONZE = 3
MAT_FACE = 4
MAT_NEON = 5
MAT_LED = 6
MAT_STUCCO = 7
MAT_IMPOSTOR = 8
MAT_STREET = 9
MAT_GOLD = 10
FACE_MATS = {MAT_FACE, MAT_NEON, MAT_LED, MAT_IMPOSTOR, MAT_STREET}


_add_box = MeshBuf.add_box


FACE_TILE = {"tile": 5}


def atlas_rect(tile: int):
    cols, rows = 4, 3
    c, r = tile % cols, tile // cols
    u0, u1 = c / cols, (c + 1) / cols
    v1, v0 = 1.0 - r / rows, 1.0 - (r + 1) / rows
    return (u0, v0, u1, v1)


def _add_box_uv(self, mat, cx, cy, cz, sx, sy, sz, uv_scale=1.0, unit_uv=False, uv_rect=None):
    if mat in FACE_MATS:
        unit_uv = True
        if mat == MAT_FACE:
            uv_rect = atlas_rect(FACE_TILE["tile"])
        elif mat == MAT_STREET:
            uv_rect = atlas_rect(9)
    return _add_box(self, mat, cx, cy, cz, sx, sy, sz, uv_scale, unit_uv, uv_rect)


MeshBuf.add_box = _add_box_uv


def _bolts(m: MeshBuf, xs, ys, z, r=0.018) -> None:
    for x in xs:
        for y in ys:
            m.add_cylinder(MAT_STEEL, x, y, z, r, 0.012, 6)


def strip_pylon(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 4.6, 16.5)
        return m
    segs = 12 if lod == 0 else (8 if lod == 1 else 6)
    m.add_box(MAT_CONCRETE, 0, 0.28, 0, 2.4, 0.56, 1.6)
    m.add_box(MAT_STUCCO, 0, 0.62, 0, 2.1, 0.18, 1.35)
    m.add_cylinder(MAT_STEEL, 0, 0.56, 0, 0.22, 7.4, segs)
    m.add_box(MAT_PAINT, 0, 9.4, 0, 3.6, 5.4, 0.42)
    m.add_box(MAT_FACE, 0, 9.4, 0.23, 3.25, 5.05, 0.06)
    m.add_box(MAT_GOLD, 0, 12.25, 0, 3.85, 0.22, 0.5)
    m.add_box(MAT_GOLD, 0, 6.55, 0, 3.85, 0.22, 0.5)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 9.4, 0.28, 3.35, 5.15, 0.04, 8)
        m.add_box(MAT_LED, 0, 7.55, 0.24, 3.1, 0.85, 0.05)
        m.add_box(MAT_BRONZE, 0, 11.55, 0.24, 3.1, 0.55, 0.05)
        for y in (7.0, 8.2, 10.6, 11.8):
            m.add_box(MAT_STEEL, -1.95, y, 0, 0.18, 0.08, 0.55)
            m.add_box(MAT_STEEL, 1.95, y, 0, 0.18, 0.08, 0.55)
        _bolts(m, (-1.55, 1.55), (7.0, 11.8), 0.24)
        m.add_cylinder(MAT_STEEL, 0, 12.4, 0, 0.08, 1.6, 8)
        m.add_box(MAT_NEON, 0, 14.15, 0, 0.18, 0.18, 0.18)
        m.add_box(MAT_PAINT, 0, 4.6, 0.55, 1.4, 0.9, 0.12)
        m.add_neon_frame(MAT_NEON, 0, 4.6, 0.63, 1.25, 0.75, 0.025, 6)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 9.4, 0.27, 3.3, 0.08, 0.04)
        m.add_box(MAT_LED, 0, 7.55, 0.24, 3.1, 0.85, 0.05)
        m.add_cylinder(MAT_STEEL, 0, 12.4, 0, 0.08, 1.4, 6)
    else:
        m.add_box(MAT_NEON, 0, 12.2, 0.22, 3.4, 0.12, 0.04)
    return m


def strip_marquee(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 12.0, 4.8, 3.2)
        return m
    m.add_box(MAT_PAINT, 0, 5.4, 0, 11.4, 1.8, 1.6)
    m.add_box(MAT_FACE, 0, 5.35, 0.84, 10.8, 1.45, 0.08)
    m.add_box(MAT_GOLD, 0, 6.4, 0.1, 11.7, 0.16, 1.85)
    m.add_box(MAT_CONCRETE, -5.2, 2.3, 0, 0.45, 4.6, 0.45)
    m.add_box(MAT_CONCRETE, 5.2, 2.3, 0, 0.45, 4.6, 0.45)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 5.35, 0.9, 10.9, 1.55, 0.045, 8)
        for i in range(-5, 6):
            m.add_cylinder(MAT_LED, i * 0.9, 4.55, 0.7, 0.05, 0.08, 6)
        m.add_box(MAT_BRONZE, 0, 6.55, 0.7, 8.4, 0.08, 0.08)
        for x in (-4.6, -2.3, 0.0, 2.3, 4.6):
            m.add_box(MAT_STEEL, x, 6.15, -0.7, 0.08, 0.08, 0.7)
        _bolts(m, (-5.2, 5.2), (4.4, 6.2), 0.28)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 6.15, 0.88, 10.8, 0.08, 0.04)
    return m


def casino_led(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 8.4, 5.2, 2.4)
        return m
    m.add_box(MAT_STEEL, 0, 5.0, 0, 8.2, 4.8, 0.38)
    m.add_box(MAT_LED, 0, 5.0, 0.22, 7.8, 4.4, 0.06)
    m.add_box(MAT_PAINT, 0, 2.4, 0, 0.35, 4.8, 0.35)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 5.0, 0.27, 8.0, 4.6, 0.03, 8)
        for x in (-3.6, 3.6):
            m.add_box(MAT_STEEL, x, 5.0, -0.28, 0.12, 4.6, 0.18)
        _bolts(m, (-3.7, 3.7), (3.0, 7.0), 0.24)
        m.add_box(MAT_BRONZE, 0, 7.5, 0.05, 8.3, 0.12, 0.42)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 7.35, 0.22, 7.8, 0.08, 0.04)
    return m


def fremont_blade(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 1.4, 7.6, 2.8)
        return m
    m.add_box(MAT_PAINT, 0, 6.4, 0, 0.28, 6.8, 1.35)
    m.add_box(MAT_FACE, 0.16, 6.4, 0, 0.06, 6.4, 1.18)
    m.add_box(MAT_FACE, -0.16, 6.4, 0, 0.06, 6.4, 1.18)
    m.add_box(MAT_STEEL, 0, 3.1, -0.85, 0.12, 0.12, 1.5)
    m.add_box(MAT_STEEL, 0, 9.5, -0.85, 0.12, 0.12, 1.5)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0.2, 6.4, 0, 0.04, 6.5, 0.03, 6)
        # neon frame is XY; add vertical tubes on the blade faces
        m.add_tube_y(MAT_NEON, 0.2, 3.2, 9.6, 0.55, 0.03, 6)
        m.add_tube_y(MAT_NEON, 0.2, 3.2, 9.6, -0.55, 0.03, 6)
        m.add_tube_y(MAT_NEON, -0.2, 3.2, 9.6, 0.55, 0.03, 6)
        m.add_tube_y(MAT_NEON, -0.2, 3.2, 9.6, -0.55, 0.03, 6)
        m.add_cylinder(MAT_NEON, 0, 9.85, 0, 0.22, 0.55, 10)
        m.add_box(MAT_GOLD, 0, 10.5, 0, 0.7, 0.18, 0.7)
        _bolts(m, (0.0,), (3.2, 9.4), -1.5)
    elif lod == 1:
        m.add_box(MAT_NEON, 0.2, 6.4, 0.58, 0.04, 6.3, 0.04)
    return m


def downtown_vintage(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 6.8, 9.4)
        return m
    m.add_box(MAT_CONCRETE, 0, 0.22, 0, 3.2, 0.44, 1.4)
    m.add_cylinder(MAT_STEEL, -1.1, 0.44, 0, 0.12, 4.2, 8 if lod == 0 else 6)
    m.add_cylinder(MAT_STEEL, 1.1, 0.44, 0, 0.12, 4.2, 8 if lod == 0 else 6)
    m.add_box(MAT_PAINT, 0, 6.6, 0, 6.4, 4.2, 0.38)
    m.add_box(MAT_FACE, 0, 6.6, 0.22, 6.0, 3.8, 0.06)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 6.6, 0.28, 6.15, 3.95, 0.04, 8)
        m.add_box(MAT_GOLD, 0, 8.85, 0, 6.7, 0.28, 0.5)
        m.add_cylinder(MAT_NEON, 0, 9.05, 0, 0.55, 0.7, 12)
        for i in range(7):
            m.add_box(MAT_LED, -2.4 + i * 0.8, 4.7, 0.24, 0.18, 0.18, 0.04)
        m.add_box(MAT_BRONZE, 0, 5.15, 0.24, 5.6, 0.35, 0.04)
        _bolts(m, (-2.8, 2.8), (4.8, 8.4), 0.22)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 8.6, 0.24, 6.1, 0.1, 0.04)
        m.add_cylinder(MAT_NEON, 0, 9.05, 0, 0.5, 0.55, 8)
    return m


def billboard(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 14.0, 8.5)
        return m
    m.add_box(MAT_CONCRETE, -4.2, 0.3, 0, 1.1, 0.6, 1.1)
    m.add_box(MAT_CONCRETE, 4.2, 0.3, 0, 1.1, 0.6, 1.1)
    m.add_cylinder(MAT_STEEL, -4.2, 0.6, 0, 0.18, 6.4, 8 if lod == 0 else 6)
    m.add_cylinder(MAT_STEEL, 4.2, 0.6, 0, 0.18, 6.4, 8 if lod == 0 else 6)
    m.add_box(MAT_PAINT, 0, 8.6, 0, 13.6, 4.6, 0.32)
    m.add_box(MAT_FACE, 0, 8.6, 0.18, 13.2, 4.2, 0.05)
    if lod == 0:
        m.add_box(MAT_STEEL, 0, 6.2, -0.05, 13.4, 0.12, 0.5)
        m.add_box(MAT_STEEL, 0, 11.0, -0.05, 13.4, 0.12, 0.5)
        for x in (-5.5, -2.75, 0, 2.75, 5.5):
            m.add_box(MAT_STEEL, x, 8.6, -0.22, 0.08, 4.4, 0.08)
        m.add_neon_frame(MAT_NEON, 0, 8.6, 0.22, 13.3, 4.35, 0.03, 6)
        _bolts(m, (-6.4, 6.4), (6.6, 10.6), 0.2)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 10.8, 0.2, 13.2, 0.08, 0.04)
    return m


def storefront(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 3.4, 1.15, 2.7)
        return m
    m.add_box(MAT_PAINT, 0, 3.35, 0.08, 3.3, 0.95, 0.16)
    m.add_box(MAT_FACE, 0, 3.35, 0.18, 3.05, 0.75, 0.04)
    m.add_box(MAT_STEEL, -1.45, 3.35, -0.08, 0.08, 0.08, 0.28)
    m.add_box(MAT_STEEL, 1.45, 3.35, -0.08, 0.08, 0.08, 0.28)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 3.35, 0.22, 3.12, 0.82, 0.022, 6)
        m.add_box(MAT_BRONZE, 0, 3.82, 0.12, 3.3, 0.06, 0.18)
        _bolts(m, (-1.5, 1.5), (3.05, 3.65), 0.18, 0.012)
        m.add_box(MAT_LED, 1.15, 3.35, 0.21, 0.45, 0.45, 0.03)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 3.78, 0.2, 3.05, 0.05, 0.03)
    return m


def street_name(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 1.3, 3.4)
        return m
    segs = 8 if lod == 0 else 6
    m.add_cylinder(MAT_STEEL, 0, 0, 0, 0.045, 3.15, segs)
    m.add_box(MAT_STREET, 0, 2.95, 0, 1.15, 0.22, 0.04)
    m.add_box(MAT_STREET, 0, 2.68, 0, 0.04, 0.22, 1.15)
    if lod == 0:
        m.add_box(MAT_PAINT, 0, 3.12, 0, 0.12, 0.08, 0.12)
        m.add_cylinder(MAT_STEEL, 0, 3.15, 0, 0.06, 0.08, 8)
        _bolts(m, (0.0,), (2.95, 2.68), 0.03, 0.01)
    return m


def wayfinding(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 0.9, 2.6)
        return m
    m.add_box(MAT_CONCRETE, 0, 0.08, 0, 0.45, 0.16, 0.45)
    m.add_box(MAT_BRONZE, 0, 1.25, 0, 0.12, 2.2, 0.12)
    m.add_box(MAT_PAINT, 0, 2.15, 0.08, 0.72, 0.95, 0.06)
    m.add_box(MAT_FACE, 0, 2.15, 0.12, 0.64, 0.85, 0.02)
    if lod == 0:
        m.add_box(MAT_GOLD, 0, 2.68, 0.08, 0.76, 0.06, 0.08)
        m.add_neon_frame(MAT_NEON, 0, 2.15, 0.14, 0.66, 0.88, 0.015, 6)
    return m


def welcome_gateway(lod: int) -> MeshBuf:
    """Welcome to Fabulous Las Vegas–style gateway, original geometry."""
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 8.4, 7.6)
        return m
    segs = 12 if lod == 0 else 8
    m.add_box(MAT_CONCRETE, 0, 0.2, 0, 8.2, 0.4, 2.2)
    m.add_cylinder(MAT_STEEL, -3.3, 0.4, 0, 0.16, 3.4, segs)
    m.add_cylinder(MAT_STEEL, 3.3, 0.4, 0, 0.16, 3.4, segs)
    # diamond cabinet
    m.add_box(MAT_PAINT, 0, 4.7, 0, 6.6, 3.4, 0.38)
    m.add_box(MAT_FACE, 0, 4.7, 0.22, 6.15, 3.0, 0.06)
    m.add_box(MAT_GOLD, 0, 6.55, 0, 1.4, 1.4, 0.42)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 4.7, 0.28, 6.25, 3.1, 0.045, 8)
        m.add_neon_frame(MAT_NEON, 0, 6.55, 0.28, 1.15, 1.15, 0.03, 8)
        for i in range(9):
            m.add_cylinder(MAT_LED, -2.8 + i * 0.7, 3.15, 0.24, 0.06, 0.1, 6)
        m.add_box(MAT_BRONZE, 0, 2.95, 0.1, 6.8, 0.18, 0.5)
        _bolts(m, (-3.0, 3.0), (3.3, 6.1), 0.22)
        m.add_cylinder(MAT_NEON, -3.3, 3.85, 0, 0.2, 0.35, 10)
        m.add_cylinder(MAT_NEON, 3.3, 3.85, 0, 0.2, 0.35, 10)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 6.3, 0.24, 6.2, 0.1, 0.04)
    return m


def wedding_chapel(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 2.6, 3.8, 2.2)
        return m
    m.add_box(MAT_PAINT, 0, 3.6, 0.1, 2.4, 1.6, 0.18)
    m.add_box(MAT_FACE, 0, 3.55, 0.21, 2.15, 1.3, 0.04)
    m.add_box(MAT_GOLD, 0, 4.5, 0.1, 0.7, 0.7, 0.2)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 3.55, 0.25, 2.2, 1.38, 0.025, 6)
        m.add_tube_y(MAT_NEON, 0, 4.2, 4.85, 0.22, 0.025, 6)
        m.add_tube_x(MAT_NEON, -0.28, 0.28, 4.55, 0.22, 0.025, 6)
        m.add_box(MAT_STEEL, -1.05, 3.6, -0.08, 0.08, 0.08, 0.3)
        m.add_box(MAT_STEEL, 1.05, 3.6, -0.08, 0.08, 0.08, 0.3)
    return m


def pawn_shop(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 2.8, 1.4, 2.6)
        return m
    m.add_box(MAT_PAINT, 0, 3.4, 0.08, 2.7, 1.15, 0.16)
    m.add_box(MAT_FACE, 0, 3.4, 0.18, 2.45, 0.92, 0.04)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, 0, 3.4, 0.22, 2.5, 0.98, 0.025, 6)
        # three spheres suggestion
        for x in (-0.7, 0.0, 0.7):
            m.add_cylinder(MAT_GOLD, x, 4.05, 0.12, 0.16, 0.12, 8)
        m.add_box(MAT_STEEL, -1.2, 3.4, -0.08, 0.08, 0.08, 0.28)
        m.add_box(MAT_STEEL, 1.2, 3.4, -0.08, 0.08, 0.08, 0.28)
    elif lod == 1:
        m.add_box(MAT_NEON, 0, 3.9, 0.2, 2.4, 0.06, 0.03)
    return m


def neon_boneyard(lod: int) -> MeshBuf:
    m = MeshBuf()
    if lod >= 3:
        m.add_impostor(MAT_IMPOSTOR, 3.2, 5.5)
        return m
    m.add_box(MAT_CONCRETE, 0, 0.15, 0, 2.4, 0.3, 1.2)
    m.add_box(MAT_PAINT, -0.6, 2.6, 0, 1.4, 4.4, 0.22)
    m.add_box(MAT_FACE, -0.6, 2.6, 0.13, 1.2, 4.1, 0.04)
    m.add_box(MAT_PAINT, 0.85, 1.8, 0.1, 1.1, 2.6, 0.2)
    if lod == 0:
        m.add_neon_frame(MAT_NEON, -0.6, 2.6, 0.17, 1.25, 4.15, 0.03, 6)
        m.add_neon_frame(MAT_NEON, 0.85, 1.8, 0.22, 0.95, 2.4, 0.025, 6)
        m.add_cylinder(MAT_STEEL, 0.85, 0.3, 0.1, 0.06, 1.5, 6)
    return m


KITS = {
    "strip_pylon": {
        "prefab": "Sign_StripPylon",
        "builder": strip_pylon,
        "footprint": (2.4, 1.6),
        "height": 16.5,
        "collider": ((0.0, 4.0, 0.0), (0.5, 8.0, 0.5)),
        "wall": False,
    },
    "strip_marquee": {
        "prefab": "Sign_StripMarquee",
        "builder": strip_marquee,
        "footprint": (11.7, 1.85),
        "height": 6.6,
        "collider": ((0.0, 5.4, 0.0), (11.4, 1.8, 1.6)),
        "wall": True,
    },
    "casino_led": {
        "prefab": "Sign_CasinoLedBoard",
        "builder": casino_led,
        "footprint": (8.2, 0.5),
        "height": 7.6,
        "collider": ((0.0, 5.0, 0.0), (8.2, 4.8, 0.4)),
        "wall": True,
    },
    "fremont_blade": {
        "prefab": "Sign_FremontBlade",
        "builder": fremont_blade,
        "footprint": (0.4, 1.5),
        "height": 10.6,
        "collider": ((0.0, 6.4, 0.0), (0.35, 6.8, 1.35)),
        "wall": True,
    },
    "downtown_vintage": {
        "prefab": "Sign_DowntownVintage",
        "builder": downtown_vintage,
        "footprint": (3.2, 1.4),
        "height": 9.8,
        "collider": ((0.0, 3.4, 0.0), (0.4, 6.8, 0.4)),
        "wall": False,
    },
    "billboard": {
        "prefab": "Sign_Billboard",
        "builder": billboard,
        "footprint": (13.6, 1.2),
        "height": 11.0,
        "collider": ((0.0, 4.0, 0.0), (0.5, 8.0, 0.5)),
        "wall": False,
    },
    "storefront": {
        "prefab": "Sign_StorefrontFascia",
        "builder": storefront,
        "footprint": (3.3, 0.35),
        "height": 3.9,
        "collider": None,
        "wall": True,
    },
    "street_name": {
        "prefab": "Sign_StreetName",
        "builder": street_name,
        "footprint": (0.2, 0.2),
        "height": 3.3,
        "collider": ((0.0, 1.6, 0.0), (0.12, 3.2, 0.12)),
        "wall": False,
    },
    "wayfinding": {
        "prefab": "Sign_Wayfinding",
        "builder": wayfinding,
        "footprint": (0.5, 0.5),
        "height": 2.7,
        "collider": ((0.0, 1.2, 0.0), (0.16, 2.4, 0.16)),
        "wall": False,
    },
    "welcome_gateway": {
        "prefab": "Sign_WelcomeGateway",
        "builder": welcome_gateway,
        "footprint": (8.2, 2.2),
        "height": 7.4,
        "collider": ((0.0, 2.4, 0.0), (0.4, 4.8, 0.4)),
        "wall": False,
    },
    "wedding_chapel": {
        "prefab": "Sign_WeddingChapel",
        "builder": wedding_chapel,
        "footprint": (2.4, 0.4),
        "height": 4.9,
        "collider": None,
        "wall": True,
    },
    "pawn_shop": {
        "prefab": "Sign_PawnShop",
        "builder": pawn_shop,
        "footprint": (2.7, 0.35),
        "height": 4.2,
        "collider": None,
        "wall": True,
    },
    "neon_boneyard": {
        "prefab": "Sign_NeonBoneyard",
        "builder": neon_boneyard,
        "footprint": (2.4, 1.2),
        "height": 5.0,
        "collider": ((0.0, 1.6, 0.0), (0.3, 3.2, 0.3)),
        "wall": False,
    },
}
