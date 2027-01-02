#!/usr/bin/env python3
"""Offline builder for Vegas landmarks Set B.

Writes OBJ meshes, URP materials, prefab YAML, metas, and the placement manifest.
Used when the Unity Editor cannot be licensed. C# placement/validation remain
the in-editor path.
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
MAT = SETB / "Materials"
TEX = SETB / "Textures"

SLOTS = [
    "concrete", "white", "blackglass", "gold", "sand", "asphalt", "grass", "metal",
    "glass", "neon_pink", "neon_cyan", "neon_gold", "red", "dark", "marble", "beam",
]
PALETTE = [
    (0.70, 0.68, 0.64), (0.93, 0.92, 0.88), (0.08, 0.09, 0.12), (0.82, 0.68, 0.28),
    (0.78, 0.68, 0.48), (0.16, 0.16, 0.17), (0.25, 0.42, 0.22), (0.55, 0.57, 0.60),
    (0.35, 0.55, 0.68), (0.95, 0.25, 0.55), (0.20, 0.85, 0.95), (0.98, 0.78, 0.20),
    (0.72, 0.12, 0.14), (0.10, 0.10, 0.11), (0.86, 0.84, 0.78), (0.75, 0.90, 1.00),
]


def guid_for(rel: str) -> str:
    return hashlib.md5(f"gabagool-vegas-setb:{rel}".encode()).hexdigest()


def rel_of(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


class Mesh:
    def __init__(self) -> None:
        self.groups = {s: {"v": [], "n": [], "uv": [], "f": []} for s in SLOTS}

    def _uv(self, slot: str):
        i = SLOTS.index(slot)
        return ((i % 4) + 0.5) / 4.0, ((i // 4) + 0.5) / 4.0

    def tri(self, slot, a, b, c) -> None:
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

    def pyramid(self, slot, base, height) -> None:
        h = base * 0.5
        apex = (0.0, height, 0.0)
        corners = [(-h, 0.0, -h), (h, 0.0, -h), (h, 0.0, h), (-h, 0.0, h)]
        for i in range(4):
            self.tri(slot, corners[i], corners[(i + 1) % 4], apex)
        self.quad(slot, corners[0], corners[3], corners[2], corners[1])

    def tri_count(self) -> int:
        return sum(len(g["f"]) for g in self.groups.values())

    def used(self) -> list[str]:
        return [s for s in SLOTS if self.groups[s]["f"]]

    def write_obj(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = ["# Vegas Set B mesh, 1 unit = 1 meter, Y-up\n", f"mtllib {path.stem}.mtl\n"]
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
        mtl = []
        for slot in self.used():
            r, g, b = PALETTE[SLOTS.index(slot)]
            mtl.append(f"newmtl {slot}\nKd {r:.3f} {g:.3f} {b:.3f}\n")
        path.with_suffix(".mtl").write_text("".join(mtl))


def build_luxor(lod: int) -> Mesh:
    m = Mesh()
    # Pyramid: 196.9 m base, 109 m to the apex. Sphinx faces local +Z (Strip).
    m.pyramid("blackglass", 196.9, 109.0)
    if lod < 2:
        # Floor bands
        steps = 8 if lod == 0 else 4
        for i in range(1, steps):
            t = i / steps
            y = 109.0 * t
            half = 98.45 * (1.0 - t)
            m.box("gold", 0, y, 0, half * 2.0, 0.35, half * 2.0)
    # Sphinx in front of the pyramid, facing +Z.
    sz = 118.0
    m.box("sand", 0, 8, sz, 24, 16, 70)
    m.box("sand", 0, 22, sz + 28, 18, 16, 16)
    m.box("gold", 0, 31, sz + 28, 16, 3, 14)
    if lod == 0:
        m.box("sand", -8, 4, sz + 38, 6, 8, 18)
        m.box("sand", 8, 4, sz + 38, 6, 8, 18)
        m.cylinder("gold", 0, 0, sz + 52, 2.2, 42, 8)
    # Sky beam: cheap emissive cone, no realtime light.
    beam_h = 420.0 if lod == 0 else 220.0 if lod == 1 else 80.0
    m.cone("beam", 0, 109.0, 0, 6.0 if lod == 0 else 4.0, beam_h, 8 if lod == 0 else 5)
    # Casino podium behind / beside, kept off the Strip roadway.
    m.box("concrete", 0, 6, -20, 120, 12, 80)
    return m


def build_nyny(lod: int) -> Mesh:
    m = Mesh()
    # Skyline facade along local X, Strip face toward +Z.
    towers = [
        (-70, 18, 28, 90),
        (-42, 22, 32, 120),
        (-12, 26, 36, 161),  # Empire State replica 529 ft
        (22, 20, 30, 110),
        (52, 16, 26, 78),
        (78, 14, 22, 64),
    ]
    if lod == 2:
        towers = [(-40, 30, 40, 100), (10, 34, 44, 161), (55, 24, 30, 80)]
    for x, w, d, h in towers:
        m.box("concrete", x, h * 0.5, 0, w, h, d)
        if lod == 0:
            m.box("glass", x, h * 0.55, d * 0.5 + 0.1, w * 0.7, h * 0.7, 0.2)
            m.box("neon_gold", x, h + 1.2, 0, 2.0, 2.4, 2.0)
    # Statue of Liberty replica ~46 m at the corner.
    m.cylinder("sand", 95, 0, 28, 6, 8, 8)
    m.box("sand", 95, 28, 28, 6, 32, 6)
    m.cone("sand", 95, 44, 28, 3.5, 8, 6)
    # Brooklyn Bridge hint along the Strip face.
    m.box("metal", 0, 8, 32, 91, 2, 6)
    if lod < 2:
        m.box("metal", -40, 16, 32, 2, 16, 2)
        m.box("metal", 40, 16, 32, 2, 16, 2)
    # Roller coaster: simplified track loop around the towers, 62 m high.
    segs = 28 if lod == 0 else 14 if lod == 1 else 8
    for i in range(segs):
        t = i / segs
        a = t * math.tau
        x = math.cos(a) * 70
        z = math.sin(a) * 36
        y = 18 + 44 * (0.5 + 0.5 * math.sin(a * 2.0))
        m.box("red", x, y, z, 2.2, 0.6, 2.2)
        if lod == 0:
            m.cylinder("metal", x, 0, z, 0.35, y, 5)
    return m


def build_fremont(lod: int) -> Mesh:
    m = Mesh()
    # Canopy 419 m long, 27.4 m wide, peak 27.4 m. Pedestrian mall stays clear.
    length, width, peak = 419.0, 27.4, 27.4
    segs = 24 if lod == 0 else 12 if lod == 1 else 6
    for i in range(segs):
        z0 = -length * 0.5 + i * (length / segs)
        z1 = z0 + length / segs
        # Barrel vault approximated by three strips.
        m.box("neon_cyan", 0, peak, (z0 + z1) * 0.5, width * 0.55, 0.35, length / segs + 0.2)
        m.box("neon_pink", -width * 0.38, peak - 4.5, (z0 + z1) * 0.5, width * 0.28, 0.3, length / segs + 0.2)
        m.box("neon_gold", width * 0.38, peak - 4.5, (z0 + z1) * 0.5, width * 0.28, 0.3, length / segs + 0.2)
    # Columns at the edges only, 16 total, outside the walkway.
    cols = 16 if lod < 2 else 8
    for i in range(cols):
        z = -length * 0.5 + 8 + i * ((length - 16) / max(1, cols - 1))
        m.cylinder("metal", -width * 0.5 - 1.2, 0, z, 0.7, peak - 2.0, 6)
        m.cylinder("metal", width * 0.5 + 1.2, 0, z, 0.7, peak - 2.0, 6)
    # Casino frontage markers sit behind the columns; simple facades.
    if lod < 2:
        for i in range(8):
            z = -180 + i * 50
            m.box("dark", -22, 8, z, 8, 16, 18)
            m.box("neon_pink", -17.8, 12, z, 0.2, 3, 10)
            m.box("dark", 22, 8, z, 8, 16, 18)
            m.box("neon_cyan", 17.8, 12, z, 0.2, 3, 10)
    return m


def build_allegiant(lod: int) -> Mesh:
    m = Mesh()
    # Domed stadium, field long axis local +Z. Height ~69 m to ETFE roof.
    sides = 28 if lod == 0 else 16 if lod == 1 else 10
    rx, rz = 128.0, 143.0
    for i in range(sides):
        a0 = i / sides * math.tau
        a1 = (i + 1) / sides * math.tau
        p0 = (math.cos(a0) * rx, 0.0, math.sin(a0) * rz)
        p1 = (math.cos(a1) * rx, 0.0, math.sin(a1) * rz)
        m.quad("dark", p0, p1, (p1[0], 48.0, p1[2]), (p0[0], 48.0, p0[2]))
        m.quad("metal", (p0[0] * 0.92, 48.0, p0[2] * 0.92), (p1[0] * 0.92, 48.0, p1[2] * 0.92),
               (p1[0] * 0.55, 69.0, p1[2] * 0.55), (p0[0] * 0.55, 69.0, p0[2] * 0.55))
    m.box("grass", 0, 0.1, 0, 110, 0.2, 55)
    # Strip-facing curtain wall opening.
    m.box("glass", 0, 22, rz * 0.72, 60, 36, 1.2)
    if lod == 0:
        m.cylinder("gold", 90, 0, -40, 3.0, 28.3, 8)  # Al Davis torch 93 ft
        m.box("neon_gold", 0, 40, -rz * 0.95, 84, 8, 0.4)  # media mesh hint
    # Seating bands
    if lod < 2:
        rows = 6 if lod == 0 else 3
        for r in range(rows):
            m.box("red", 0, 4 + r * 3.2, 40 + r * 2.0, 100 - r * 4, 1.2, 3.0)
            m.box("red", 0, 4 + r * 3.2, -40 - r * 2.0, 100 - r * 4, 1.2, 3.0)
    return m


def build_neon_museum(lod: int) -> Mesh:
    m = Mesh()
    m.box("sand", 0, 0.05, 0, 96, 0.1, 120)
    m.box("concrete", 0, 3.5, -48, 28, 7, 16)  # La Concha lobby hint
    signs = 18 if lod == 0 else 10 if lod == 1 else 6
    colors = ["neon_pink", "neon_cyan", "neon_gold", "red", "gold"]
    for i in range(signs):
        x = -36 + (i % 6) * 14
        z = -30 + (i // 6) * 28
        h = 6 + (i % 4) * 2.5
        slot = colors[i % len(colors)]
        m.box("metal", x, h * 0.45, z, 0.25, h * 0.9, 0.25)
        m.box(slot, x, h, z, 8.0, 3.2, 0.35, yaw=(i * 17) % 40 - 20)
        if lod == 0:
            m.box(slot, x, h + 2.2, z, 5.0, 1.2, 0.25, yaw=(i * 17) % 40 - 20)
    return m


def build_caesars(lod: int) -> Mesh:
    m = Mesh()
    # Frontage faces local +Z toward the Strip. Roadway stays beyond +Z ~40.
    m.box("marble", 0, 14, -18, 160, 28, 36)
    if lod < 2:
        cols = 12 if lod == 0 else 6
        for i in range(cols):
            x = -70 + i * (140 / max(1, cols - 1))
            m.cylinder("white", x, 0, 4, 1.1, 16, 8)
            m.box("gold", x, 16.4, 4, 2.6, 0.8, 2.6)
    # Fountains in the forecourt, not in the boulevard.
    pools = 3 if lod < 2 else 1
    for i in range(pools):
        x = -40 + i * 40
        m.box("glass", x, 0.4, 22, 28, 0.8, 16)
        if lod == 0:
            m.cone("glass", x, 0.8, 22, 1.2, 8, 6)
    # Statues
    if lod == 0:
        m.box("marble", -18, 3.0, 18, 2.2, 6.1, 2.2)
        m.box("marble", 18, 2.4, 18, 2.0, 4.8, 2.0)
        for i in range(8):
            m.cylinder("sand", -80 + i * 22, 0, 34, 0.4, 9, 6)
    m.box("neon_gold", 0, 22, 0.2, 40, 4, 0.4)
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
    guid = guid_for(rel_of(path) if path.exists() or True else rel_of(path))
    # guid_for needs a repo-relative path; folders may not exist yet.
    try:
        guid = guid_for(rel_of(path))
    except ValueError:
        guid = guid_for(str(path))
    if kind == "folder":
        Path(str(path) + ".meta").write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "folderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
        )
        return
    meta = Path(str(path) + ".meta")
    if kind == "script":
        body = f"fileFormatVersion: 2\nguid: {guid}\nMonoImporter:\n  externalObjects: {{}}\n  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {{instanceID: 0}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    elif kind == "mat":
        body = f"fileFormatVersion: 2\nguid: {guid}\nNativeFormatImporter:\n  externalObjects: {{}}\n  mainObjectFileID: 2100000\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    elif kind == "prefab":
        body = f"fileFormatVersion: 2\nguid: {guid}\nPrefabImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    elif kind == "obj":
        body = f"fileFormatVersion: 2\nguid: {guid}\nModelImporter:\n  serializedVersion: 22200\n  materials:\n    materialImportMode: 0\n  meshes:\n    globalScale: 1\n    addColliders: 0\n  importAnimation: 0\n  animationType: 0\n"
    elif kind == "tex":
        body = f"fileFormatVersion: 2\nguid: {guid}\nTextureImporter:\n  mipmaps:\n    enableMipMap: 1\n    sRGBTexture: 1\n  maxTextureSize: 256\n  streamingMipmaps: 1\n"
    else:
        body = f"fileFormatVersion: 2\nguid: {guid}\nTextScriptImporter:\n  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    meta.write_text(body)


def write_material(path: Path, color, metallic, smoothness, atlas_guid, emission=False) -> None:
    tex = f"{{fileID: 2800000, guid: {atlas_guid}, type: 3}}" if atlas_guid else "{fileID: 0}"
    path.write_text(
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n"
        "  serializedVersion: 8\n"
        f"  m_Name: {path.stem}\n"
        "  m_Shader: {fileID: 4800000, guid: 933532a4fcc9baf4fa0491de14d08ed7, type: 3}\n"
        "  m_EnableInstancingVariants: 1\n"
        "  m_SavedProperties:\n    serializedVersion: 3\n    m_TexEnvs:\n    - _BaseMap:\n"
        f"        m_Texture: {tex}\n        m_Scale: {{x: 1, y: 1}}\n        m_Offset: {{x: 0, y: 0}}\n"
        "    m_Floats:\n"
        f"    - _Metallic: {metallic}\n    - _Smoothness: {smoothness}\n"
        "    m_Colors:\n"
        f"    - _BaseColor: {{r: {color[0]}, g: {color[1]}, b: {color[2]}, a: 1}}\n"
        f"    - _EmissionColor: {{r: {1.4 if emission else 0}, g: {0.8 if emission else 0}, b: {1.2 if emission else 0}, a: 1}}\n"
    )
    write_meta(path, "mat")


def go_block(fid, name, comps, static=127) -> str:
    comps_s = "".join(f"  - component: {{fileID: {c}}}\n" for c in comps)
    return (
        f"--- !u!1 &{fid}\nGameObject:\n  serializedVersion: 6\n  m_Component:\n{comps_s}"
        f"  m_Layer: 0\n  m_Name: {name}\n  m_TagString: Untagged\n  m_StaticEditorFlags: {static}\n  m_IsActive: 1\n"
    )


def tr_block(fid, go, children, father, pos=(0, 0, 0)) -> str:
    kids = "  m_Children: []\n" if not children else "  m_Children:\n" + "".join(f"  - {{fileID: {c}}}\n" for c in children)
    return (
        f"--- !u!4 &{fid}\nTransform:\n  m_GameObject: {{fileID: {go}}}\n  serializedVersion: 2\n"
        "  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}\n"
        f"  m_LocalPosition: {{x: {pos[0]}, y: {pos[1]}, z: {pos[2]}}}\n"
        "  m_LocalScale: {x: 1, y: 1, z: 1}\n"
        f"{kids}  m_Father: {{fileID: {father}}}\n"
    )


def write_prefab(path, name, mesh_guids, mat_lods, colliders, slots, identity, footprint, scripts, pulse=False) -> None:
    parts = []
    root_go, root_tr = 100001, 100002
    id_comp, fp_comp, lod_comp = 100010, 100011, 100012
    col_ids = [100020 + i for i in range(len(colliders))]
    child_trs = []
    lod_renderers = []
    lod_parts = []
    next_local = 200000
    for lod in range(3):
        go, tr, mf, mr = next_local, next_local + 1, next_local + 2, next_local + 3
        next_local += 10
        child_trs.append(tr)
        lod_renderers.append(mr)
        comps = [tr, mf, mr]
        pulse_id = None
        if pulse and lod == 0:
            pulse_id = next_local
            next_local += 1
            comps.append(pulse_id)
        lod_parts.append(go_block(go, f"LOD{lod}", comps))
        lod_parts.append(tr_block(tr, go, [], root_tr))
        lod_parts.append(
            f"--- !u!33 &{mf}\nMeshFilter:\n  m_GameObject: {{fileID: {go}}}\n  m_Mesh: {{fileID: 4300000, guid: {mesh_guids[lod]}, type: 3}}\n"
        )
        mats = "".join(f"  - {{fileID: 2100000, guid: {g}, type: 2}}\n" for g in mat_lods[lod])
        lod_parts.append(
            f"--- !u!23 &{mr}\nMeshRenderer:\n  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n  m_CastShadows: 1\n  m_ReceiveShadows: 1\n  m_Materials:\n{mats}"
        )
        if pulse_id:
            lod_parts.append(
                f"--- !u!114 &{pulse_id}\nMonoBehaviour:\n  m_GameObject: {{fileID: {go}}}\n  m_Enabled: 1\n"
                f"  m_Script: {{fileID: 11500000, guid: {scripts['pulse']}, type: 3}}\n"
                f"  target: {{fileID: {mr}}}\n  speed: 0.35\n  intensity: 2.2\n"
            )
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
            f"--- !u!114 &{marker}\nMonoBehaviour:\n  m_GameObject: {{fileID: {sgo}}}\n  m_Enabled: 1\n"
            f"  m_Script: {{fileID: 11500000, guid: {scripts['slot']}, type: 3}}\n"
            f"  slotId: {slot['id']}\n  displayName: {slot['name']}\n  landmarkId: {identity['id']}\n"
            f"  slotKind: {slot.get('kind', 'casino')}\n  leasable: 1\n  purchasable: 1\n"
            f"  doorway: {{fileID: {dtr}}}\n  registerPoint: {{fileID: {rtr}}}\n"
        )
        slot_parts.append(go_block(dgo, "Doorway", [dtr], static=0))
        slot_parts.append(tr_block(dtr, dgo, [], str_))
        slot_parts.append(go_block(rgo, "RegisterPoint", [rtr], static=0))
        slot_parts.append(tr_block(rtr, rgo, [], str_, (0, 0, 1.5)))

    parts.append(go_block(root_go, name, [root_tr, id_comp, fp_comp, lod_comp] + col_ids))
    parts.append(tr_block(root_tr, root_go, child_trs, 0))
    parts.append(
        f"--- !u!114 &{id_comp}\nMonoBehaviour:\n  m_GameObject: {{fileID: {root_go}}}\n  m_Enabled: 1\n"
        f"  m_Script: {{fileID: 11500000, guid: {scripts['identity']}, type: 3}}\n"
        f"  landmarkId: {identity['id']}\n  displayName: {identity['name']}\n"
        f"  latitude: {identity['lat']}\n  longitude: {identity['lon']}\n  headingDeg: {identity['heading']}\n"
        f"  footprintMeters: {{x: {identity['fx']}, y: {identity['fz']}}}\n  heightMeters: {identity['height']}\n"
    )
    poly = "".join(f"  - {{x: {p[0]}, y: {p[1]}}}\n" for p in footprint)
    parts.append(
        f"--- !u!114 &{fp_comp}\nMonoBehaviour:\n  m_GameObject: {{fileID: {root_go}}}\n  m_Enabled: 1\n"
        f"  m_Script: {{fileID: 11500000, guid: {scripts['footprint']}, type: 3}}\n  localPolygonXZ:\n{poly}  roadClearanceMeters: 2\n"
    )
    parts.append(
        f"--- !u!205 &{lod_comp}\nLODGroup:\n  m_GameObject: {{fileID: {root_go}}}\n  serializedVersion: 2\n"
        "  m_FadeMode: 1\n  m_AnimateCrossFading: 1\n  m_LODs:\n"
        f"  - screenRelativeHeight: 0.28\n    renderers:\n    - renderer: {{fileID: {lod_renderers[0]}}}\n"
        f"  - screenRelativeHeight: 0.1\n    renderers:\n    - renderer: {{fileID: {lod_renderers[1]}}}\n"
        f"  - screenRelativeHeight: 0.02\n    renderers:\n    - renderer: {{fileID: {lod_renderers[2]}}}\n  m_Enabled: 1\n"
    )
    for i, col in enumerate(colliders):
        parts.append(
            f"--- !u!65 &{col_ids[i]}\nBoxCollider:\n  m_GameObject: {{fileID: {root_go}}}\n  m_Enabled: 1\n"
            f"  serializedVersion: 3\n  m_Size: {{x: {col[1][0]}, y: {col[1][1]}, z: {col[1][2]}}}\n"
            f"  m_Center: {{x: {col[0][0]}, y: {col[0][1]}, z: {col[0][2]}}}\n"
        )
    parts.extend(lod_parts)
    parts.extend(slot_parts)
    path.write_text("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n" + "".join(parts))
    write_meta(path, "prefab")


def rect(hx, hz):
    return [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)]


def main() -> None:
    for folder in (SETB, MESH, PREFAB, MAT, TEX, SETB / "Editor", SETB / "Runtime"):
        folder.mkdir(parents=True, exist_ok=True)
        write_meta(folder, "folder")

    atlas = TEX / "T_Vegas_SetB_Atlas.png"
    write_png(atlas)
    write_meta(atlas, "tex")
    atlas_guid = guid_for(rel_of(atlas))
    write_material(MAT / "M_Vegas_SetB_Atlas.mat", (1, 1, 1), 0.05, 0.3, atlas_guid)
    write_material(MAT / "M_Vegas_SetB_Glass.mat", (0.35, 0.55, 0.68), 0.05, 0.85, None)
    write_material(MAT / "M_Vegas_SetB_Neon.mat", (0.95, 0.35, 0.7), 0.0, 0.4, None, emission=True)
    write_material(MAT / "M_Vegas_SetB_Beam.mat", (0.75, 0.9, 1.0), 0.0, 0.2, None, emission=True)
    atlas_mat = guid_for(rel_of(MAT / "M_Vegas_SetB_Atlas.mat"))
    glass_mat = guid_for(rel_of(MAT / "M_Vegas_SetB_Glass.mat"))
    neon_mat = guid_for(rel_of(MAT / "M_Vegas_SetB_Neon.mat"))
    beam_mat = guid_for(rel_of(MAT / "M_Vegas_SetB_Beam.mat"))

    scripts = {
        "slot": guid_for("Assets/_Project/Landmarks/Vegas/SetB/Runtime/VegasBusinessSlotMarker.cs"),
        "identity": guid_for("Assets/_Project/Landmarks/Vegas/SetB/Runtime/VegasLandmarkIdentity.cs"),
        "footprint": guid_for("Assets/_Project/Landmarks/Vegas/SetB/Runtime/VegasClearFootprint.cs"),
        "pulse": guid_for("Assets/_Project/Landmarks/Vegas/SetB/Runtime/VegasEmissivePulse.cs"),
    }
    for script in (SETB / "Runtime").glob("*.cs"):
        write_meta(script, "script")

    def mats_for(mesh: Mesh):
        out = []
        for slot in mesh.used():
            if slot == "glass":
                out.append(glass_mat)
            elif slot == "beam":
                out.append(beam_mat)
            elif slot.startswith("neon"):
                out.append(neon_mat)
            else:
                out.append(atlas_mat)
        return out or [atlas_mat]

    landmarks = [
        dict(id="luxor", name="Luxor Pyramid and Sphinx", prefab="VG_Luxor",
             lat=36.095469, lon=-115.176004, heading=90.0, fx=200, fz=280, height=109.0,
             builder=build_luxor, poly=rect(100, 140), pulse=True,
             colliders=[((0, 20, 0), (140, 40, 140)), ((0, 12, 118), (28, 24, 80))],
             slots=[{"id": "luxor_casino", "name": "Luxor Casino", "pos": (0, 0, 150), "kind": "casino"},
                    {"id": "luxor_hotel", "name": "Luxor Hotel Lobby", "pos": (0, 0, -40), "kind": "hotel"}]),
        dict(id="new_york_new_york", name="New York-New York", prefab="VG_NewYorkNewYork",
             lat=36.102012, lon=-115.174403, heading=89.3, fx=210, fz=160, height=161.0,
             builder=build_nyny, poly=rect(105, 70), pulse=False,
             colliders=[((0, 40, 0), (190, 80, 80))],
             slots=[{"id": "nyny_casino", "name": "New York-New York Casino", "pos": (0, 0, 40), "kind": "casino"},
                    {"id": "nyny_hotel", "name": "New York-New York Hotel", "pos": (-12, 0, -20), "kind": "hotel"}]),
        dict(id="fremont_street_experience", name="Fremont Street Experience Canopy", prefab="VG_FremontCanopy",
             lat=36.170507, lon=-115.143077, heading=115.1, fx=50, fz=419, height=27.4,
             builder=build_fremont, poly=rect(16, 209.5), pulse=True,
             # Columns only. Center walkway stays clear.
             colliders=[((-15.0, 13, 0), (1.6, 26, 419)), ((15.0, 13, 0), (1.6, 26, 419))],
             slots=[{"id": f"fremont_casino_{i}", "name": f"Fremont Casino Frontage {i+1}", "pos": (-22 if i < 4 else 22, 0, -120 + (i % 4) * 70), "kind": "casino"} for i in range(8)]),
        dict(id="allegiant_stadium", name="Allegiant Stadium", prefab="VG_AllegiantStadium",
             lat=36.090659, lon=-115.183068, heading=26.0, fx=256, fz=286, height=69.0,
             builder=build_allegiant, poly=rect(128, 143), pulse=False,
             colliders=[((0, 24, 0), (250, 48, 280))],
             slots=[{"id": "allegiant_concession", "name": "Allegiant Concession", "pos": (0, 0, 150), "kind": "retail"}]),
        dict(id="neon_museum_boneyard", name="Neon Museum Boneyard", prefab="VG_NeonMuseum",
             lat=36.176810, lon=-115.135290, heading=353.3, fx=96, fz=120, height=16.0,
             builder=build_neon_museum, poly=rect(48, 60), pulse=True,
             colliders=[((0, 0.1, 0), (96, 0.2, 120))],
             slots=[{"id": "neon_museum_visit", "name": "Neon Museum Visitor Center", "pos": (0, 0, -48), "kind": "retail"}]),
        dict(id="caesars_palace_frontage", name="Caesars Palace Frontage", prefab="VG_CaesarsFrontage",
             lat=36.117243, lon=-115.174200, heading=90.0, fx=180, fz=90, height=28.0,
             builder=build_caesars, poly=rect(90, 40), pulse=False,
             colliders=[((0, 14, -18), (160, 28, 36))],
             slots=[{"id": "caesars_casino", "name": "Caesars Palace Casino", "pos": (0, 0, -8), "kind": "casino"},
                    {"id": "caesars_hotel", "name": "Caesars Palace Hotel", "pos": (0, 0, -28), "kind": "hotel"},
                    {"id": "caesars_forum", "name": "Forum Shops Frontage", "pos": (50, 0, -10), "kind": "retail"}]),
    ]

    manifest_landmarks = []
    for lm in landmarks:
        mesh_guids, mat_lods, tris = [], [], []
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
        write_prefab(
            prefab_path, lm["prefab"], mesh_guids, mat_lods, lm["colliders"], lm["slots"],
            {"id": lm["id"], "name": lm["name"], "lat": lm["lat"], "lon": lm["lon"], "heading": lm["heading"],
             "fx": lm["fx"], "fz": lm["fz"], "height": lm["height"]},
            lm["poly"], scripts, pulse=lm["pulse"],
        )
        manifest_landmarks.append({
            "id": lm["id"], "name": lm["name"], "prefab": rel_of(prefab_path),
            "lat": lm["lat"], "lon": lm["lon"], "heading_deg": lm["heading"], "heading": lm["heading"],
            "footprint_m": {"x": lm["fx"], "z": lm["fz"]},
            "height_m": lm["height"],
            "lod_tris": {"lod0": tris[0], "lod1": tris[1], "lod2": tris[2]},
            "clear_footprint_xz": [[round(p[0], 2), round(p[1], 2)] for p in lm["poly"]],
        })

    manifest = {
        "schema": "gabagool.vegas.landmarks.v1",
        "set": "B",
        "units": "meters",
        "pivot": "ground_center",
        "heading_convention": "compass_degrees_clockwise_from_north_of_local_+Z",
        "georeference": {
            "vegas_json": "Tools/CityPipeline/city/vegas.json",
            "origin_name": "Fremont Street / Downtown Las Vegas geographic anchor",
            "origin_lat": 36.17005,
            "origin_lon": -115.14155,
            "preferred_origin_lat": 36.17005,
            "preferred_origin_lon": -115.14155,
            "sanity_check": {
                "lat": 36.1147,
                "lon": -115.1728,
                "world_x": -2811.556,
                "world_z": -6141.754,
                "note": "Former Strip point. It is not the world origin.",
            },
            "axis": "+X east, +Y up, +Z north",
            "meters_per_unit": 1,
            "projection": "equirectangular_local_tangent",
            "coordinator_branch": "cursor/la-city-pipeline",
        },
        "landmarks": manifest_landmarks,
    }
    man = SETB / "vegas_landmarks_setB.json"
    man.write_text(json.dumps(manifest, indent=2) + "\n")
    write_meta(man, "text")
    for extra in list((SETB / "Editor").glob("*.py")) + list((SETB / "Editor").glob("*.cs")) + list(SETB.glob("*.md")):
        write_meta(extra, "script" if extra.suffix == ".cs" else "text")
    print("Wrote", man)


if __name__ == "__main__":
    main()
