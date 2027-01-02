#!/usr/bin/env python3
"""Build the Las Vegas valley freeway network as grade-separated cell meshes.

Owns motorway / motorway_link geometry for I-15, US-95, I-11/I-515, CC-215,
Summerlin Parkway, and the Airport Connector. Surface-street helpers stitch to
the ramp terminals recorded in the layout. Does not edit shared pipeline code
or existing Ring 0-2 scenes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CACHE_SRC = Path("/tmp/vegas_freeways_cache")
CACHE = ROOT / "Tools/CityPipeline/.cache/vegas_freeways"
DATA = ROOT / "Assets/_Project/City/Data/vegas/freeways"
ASSET = ROOT / "Assets/_Project/City/Vegas/Freeways"
MESH = ASSET / "Meshes"
CELLS = ASSET / "Cells"
BUILD = ROOT / "ProjectSettings/EditorBuildSettings.asset"

ORIGIN_LAT = 36.17005
ORIGIN_LON = -115.14155
CELL = 128.0
SNAP = 0.001
BBOX = dict(south=36.0, west=-115.38, north=36.34, east=-115.02)

MAT = {
    # Existing CC0 PBR library (ambientCG / Poly Haven), not flat city colors.
    "asphalt": "78d58754d4ec5ee34f1e13bcdf6ff8e0",  # M_Pbr_Asphalt_Aged
    "lane": "23dd943000ea96bdabb2a695d3308975",  # M_FW_LanePaint
    "concrete": "d6aca95499b87df9fc4f09ea1faa517e",  # M_Pbr_Concrete_Board
    "metal": "da605d16e45a63e06e2d91ba52a8c310",  # M_Pbr_Aluminum_Brushed
    "sign": "7408ff83bce05f4f7b2b0b2e4c49355d",  # M_FW_Shield
}

LAYER_STEP = 7.0
DECK_T = 0.55
BARRIER_H = 0.95
SAMPLE = 8.0
WALKABLE = 127


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


M_LAT, M_LON = meters_per_degree(ORIGIN_LAT)


def to_local(lat: float, lon: float) -> tuple[float, float]:
    return (lon - ORIGIN_LON) * M_LON, (lat - ORIGIN_LAT) * M_LAT


def snap(v: float) -> float:
    return round(v / SNAP) * SNAP


def guid_for(rel: str) -> str:
    return hashlib.md5(f"gabagool-city:{rel}".encode()).hexdigest()


def write_folder_meta(rel: str) -> None:
    path = ROOT / (rel + ".meta")
    if path.exists():
        return
    path.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_text_meta(rel: str) -> None:
    path = ROOT / (rel + ".meta")
    if path.exists():
        return
    path.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_model_meta(rel: str) -> None:
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "ModelImporter:\n"
        "  serializedVersion: 22200\n"
        "  materials:\n"
        "    materialImportMode: 0\n"
        "  meshes:\n"
        "    globalScale: 1\n"
        "    meshCompression: 1\n"
        "    isReadable: 1\n"
        "    optimizeMeshForGPU: 1\n"
        "    weldVertices: 1\n"
        "    indexFormat: 0\n"
        "  tangentSpace:\n"
        "    normalSmoothAngle: 60\n"
        "  importAnimation: 0\n"
    )


def write_scene_meta(rel: str) -> None:
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def ensure_cache() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for name in (
        "osm_motorways.json",
        "osm_motorway_junctions.json",
        "osm_ped_bridges.json",
        "osm_airport_tunnels.json",
    ):
        src = CACHE_SRC / name
        dst = CACHE / name
        if src.exists():
            shutil.copy2(src, dst)
        if not dst.exists():
            raise FileNotFoundError(dst)


def parse_layer(tags: dict) -> int:
    raw = tags.get("layer")
    if raw is None or raw == "":
        if tags.get("tunnel") not in (None, "no"):
            return -1
        if tags.get("bridge") not in (None, "no"):
            return 1
        return 0
    try:
        return int(float(str(raw).split(";")[0]))
    except ValueError:
        return 0


def target_y(tags: dict) -> float:
    layer = parse_layer(tags)
    if tags.get("tunnel") not in (None, "no") or layer < 0:
        return layer * 6.0 if layer < 0 else -6.0
    if tags.get("bridge") not in (None, "no") or layer > 0:
        return max(layer, 1) * LAYER_STEP
    return 0.04


def road_width(tags: dict) -> float:
    highway = tags.get("highway") or tags.get("construction") or ""
    lanes_raw = tags.get("lanes")
    lanes = None
    if lanes_raw:
        try:
            lanes = float(str(lanes_raw).split(";")[0])
        except ValueError:
            lanes = None
    if "link" in highway or highway == "construction":
        base = (lanes or 1.0) * 3.7 + 1.6
        return max(7.4, min(base, 16.0))
    if lanes:
        return max(14.0, lanes * 3.7 + 3.2)
    if highway == "motorway":
        return 22.0
    return 16.0


def way_kind(tags: dict) -> str:
    hw = tags.get("highway") or ""
    if hw == "construction":
        return tags.get("construction") or "motorway_link"
    return hw


def in_bbox_local(x: float, z: float, pad: float = 80.0) -> bool:
    west, south = to_local(BBOX["south"], BBOX["west"])
    east, north = to_local(BBOX["north"], BBOX["east"])
    return (west - pad) <= x <= (east + pad) and (south - pad) <= z <= (north + pad)


class MeshBuf:
    def __init__(self) -> None:
        self.v: list[tuple[float, float, float]] = []
        self.vt: list[tuple[float, float]] = []
        self.f: list[tuple[int, int, int]] = []

    def add_tri(self, a, b, c) -> None:
        i = len(self.v) + 1
        for p in (a, b, c):
            self.v.append(p)
            self.vt.append((p[0] / 2.0, p[2] / 2.0))
        self.f.append((i, i + 1, i + 2))

    def add_quad(self, a, b, c, d) -> None:
        self.add_tri(a, b, c)
        self.add_tri(a, c, d)

    def extend(self, other: "MeshBuf") -> None:
        if not other.v:
            return
        base = len(self.v)
        self.v.extend(other.v)
        self.vt.extend(other.vt)
        self.f.extend((a + base, b + base, c + base) for a, b, c in other.f)

    @property
    def tris(self) -> int:
        return len(self.f)


def clip_poly(poly: list[tuple[float, float, float]], axis: int, bound: float, keep_ge: bool):
    if not poly:
        return []
    out = []
    prev = poly[-1]
    prev_in = (prev[axis] >= bound) if keep_ge else (prev[axis] <= bound)
    for cur in poly:
        cur_in = (cur[axis] >= bound) if keep_ge else (cur[axis] <= bound)
        if cur_in != prev_in:
            denom = cur[axis] - prev[axis]
            t = 0.0 if abs(denom) < 1e-12 else (bound - prev[axis]) / denom
            hit = (
                prev[0] + (cur[0] - prev[0]) * t,
                prev[1] + (cur[1] - prev[1]) * t,
                prev[2] + (cur[2] - prev[2]) * t,
            )
            out.append(hit)
        if cur_in:
            out.append(cur)
        prev, prev_in = cur, cur_in
    return out


def clip_tri_cell(tri, cx: int, cz: int):
    minx, maxx = cx * CELL, (cx + 1) * CELL
    minz, maxz = cz * CELL, (cz + 1) * CELL
    poly = list(tri)
    poly = clip_poly(poly, 0, minx, True)
    poly = clip_poly(poly, 0, maxx, False)
    poly = clip_poly(poly, 2, minz, True)
    poly = clip_poly(poly, 2, maxz, False)
    if len(poly) < 3:
        return []
    snapped = []
    for x, y, z in poly:
        if abs(x - minx) < 0.002:
            x = minx
        elif abs(x - maxx) < 0.002:
            x = maxx
        if abs(z - minz) < 0.002:
            z = minz
        elif abs(z - maxz) < 0.002:
            z = maxz
        snapped.append((snap(x), snap(y), snap(z)))
    tris = []
    for i in range(1, len(snapped) - 1):
        a, b, c = snapped[0], snapped[i], snapped[i + 1]
        if area2(a, b, c) > 1e-8:
            tris.append((a, b, c))
    return tris


def area2(a, b, c) -> float:
    return abs((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2]))


def cells_for_tri(tri) -> set[tuple[int, int]]:
    xs = [p[0] for p in tri]
    zs = [p[2] for p in tri]
    cx0, cx1 = math.floor(min(xs) / CELL), math.floor(max(xs) / CELL)
    cz0, cz1 = math.floor(min(zs) / CELL), math.floor(max(zs) / CELL)
    # A vertex exactly on the max edge belongs to the next cell as well only if
    # the triangle extends past it; floor(max) already handles interior.
    out = set()
    for cx in range(cx0, cx1 + 1):
        for cz in range(cz0, cz1 + 1):
            out.add((cx, cz))
    return out


def densify(points: list[tuple[float, float, float]], step: float) -> list[tuple[float, float, float]]:
    if len(points) < 2:
        return points
    out = [points[0]]
    for i in range(len(points) - 1):
        x0, y0, z0 = points[i]
        x1, y1, z1 = points[i + 1]
        dist = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(dist / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t))
    return out


def offset_pair(p, q, half: float):
    dx, dz = q[0] - p[0], q[2] - p[2]
    length = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / length * half, dx / length * half
    left = (p[0] + nx, p[1], p[2] + nz)
    right = (p[0] - nx, p[1], p[2] - nz)
    return left, right


def build_ways() -> tuple[list[dict], dict]:
    raw = load_json(CACHE / "osm_motorways.json")["elements"]
    tunnels = load_json(CACHE / "osm_airport_tunnels.json")["elements"]
    ways = []
    seen = set()
    for el in raw + tunnels:
        if el.get("type") != "way" or el["id"] in seen:
            continue
        tags = el.get("tags") or {}
        name = tags.get("name") or ""
        hw = tags.get("highway")
        keep = hw in {"motorway", "motorway_link", "construction"} or name == "Airport Connector"
        if not keep:
            continue
        geom = el.get("geometry") or []
        nodes = el.get("nodes") or []
        if len(geom) < 2:
            continue
        pts = []
        for g in geom:
            x, z = to_local(g["lat"], g["lon"])
            pts.append((x, z))
        if not any(in_bbox_local(x, z) for x, z in pts):
            continue
        seen.add(el["id"])
        ways.append(
            {
                "id": el["id"],
                "tags": tags,
                "nodes": nodes,
                "xz": pts,
                "kind": way_kind(tags),
                "width": road_width(tags),
                "y": target_y(tags),
                "layer": parse_layer(tags),
                "name": name,
                "ref": tags.get("ref") or "",
                "oneway": tags.get("oneway") != "no",
            }
        )
    return ways, {"sourceWays": len(ways)}


def assign_elevations(ways: list[dict]) -> None:
    node_ways: dict[int, list[int]] = defaultdict(list)
    for i, way in enumerate(ways):
        for nid in way["nodes"]:
            node_ways[nid].append(i)

    def node_surface(nid: int) -> bool:
        return any(ways[i]["y"] <= 0.2 for i in node_ways[nid])

    def node_elevated_only(nid: int) -> bool:
        ys = [ways[i]["y"] for i in node_ways[nid]]
        return bool(ys) and min(ys) > 0.2

    for way in ways:
        nodes = way["nodes"]
        xz = way["xz"]
        n = min(len(nodes), len(xz))
        ys = [way["y"]] * n
        if n >= 2 and way["y"] > 0.2:
            # Slope onto a grade connection; stay high if the joint is elevated-only.
            if nodes and node_surface(nodes[0]):
                ys[0] = 0.04
            elif nodes and node_elevated_only(nodes[0]):
                ys[0] = max(ways[i]["y"] for i in node_ways[nodes[0]])
                ys[0] = min(ys[0], way["y"]) if way["kind"].endswith("link") else way["y"]
            if nodes and node_surface(nodes[-1]):
                ys[-1] = 0.04
            elif nodes and node_elevated_only(nodes[-1]):
                ys[-1] = way["y"]
        if n >= 2 and way["y"] < -0.5:
            # Tunnel stays low; portals rise if the end node also touches grade.
            if nodes and node_surface(nodes[0]):
                ys[0] = 0.04
            if nodes and node_surface(nodes[-1]):
                ys[-1] = 0.04
        # Link terminals that do not continue on the freeway meet the street.
        if way["kind"].endswith("link") and nodes:
            if len(node_ways[nodes[0]]) == 1:
                ys[0] = 0.15
            if len(node_ways[nodes[-1]]) == 1:
                ys[-1] = 0.15
        # Interpolate Y along original vertices by chainage.
        chain = [0.0]
        for i in range(1, n):
            chain.append(chain[-1] + math.hypot(xz[i][0] - xz[i - 1][0], xz[i][1] - xz[i - 1][1]))
        total = chain[-1] or 1.0
        # Ease the first/last 55 m when endpoints differ from deck height.
        pts3 = []
        for i in range(n):
            y = way["y"]
            if abs(ys[0] - way["y"]) > 0.3:
                t = min(1.0, chain[i] / min(55.0, total))
                y = ys[0] + (way["y"] - ys[0]) * t
            if abs(ys[-1] - way["y"]) > 0.3:
                t = min(1.0, (total - chain[i]) / min(55.0, total))
                y_end = ys[-1] + (way["y"] - ys[-1]) * t
                y = min(y, y_end) if way["y"] > 0 else max(y, y_end)
            pts3.append((xz[i][0], y, xz[i][1]))
        way["pts"] = densify(pts3, SAMPLE)
        way["length"] = total


def add_deck_strip(buf: MeshBuf, pts, half: float, y_off: float = 0.0, flip: bool = False) -> None:
    for i in range(len(pts) - 1):
        p = (pts[i][0], pts[i][1] + y_off, pts[i][2])
        q = (pts[i + 1][0], pts[i + 1][1] + y_off, pts[i + 1][2])
        l0, r0 = offset_pair(p, q, half)
        # offset_pair uses p->q, so recompute q offsets with same normal
        dx, dz = q[0] - p[0], q[2] - p[2]
        length = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / length * half, dx / length * half
        l1 = (q[0] + nx, q[1], q[2] + nz)
        r1 = (q[0] - nx, q[1], q[2] - nz)
        if flip:
            buf.add_quad(l0, l1, r1, r0)
        else:
            buf.add_quad(l0, r0, r1, l1)


def add_barrier(buf: MeshBuf, pts, half: float) -> None:
    """Jersey barrier: wide foot, battered face, narrow cap. Not a flat card."""
    profile = (
        (0.00, 0.00),
        (0.30, 0.00),
        (0.22, 0.28),
        (0.12, BARRIER_H),
        (-0.12, BARRIER_H),
        (-0.22, 0.28),
        (-0.30, 0.00),
    )
    for side in (-1.0, 1.0):
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            dx, dz = q[0] - p[0], q[2] - p[2]
            length = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / length, dx / length
            cx0, cz0 = p[0] + nx * half * side, p[2] + nz * half * side
            cx1, cz1 = q[0] + nx * half * side, q[2] + nz * half * side
            ring0 = [(cx0 + nx * ox * side, p[1] + oy, cz0 + nz * ox * side) for ox, oy in profile]
            ring1 = [(cx1 + nx * ox * side, q[1] + oy, cz1 + nz * ox * side) for ox, oy in profile]
            for k in range(len(profile) - 1):
                buf.add_quad(ring0[k], ring1[k], ring1[k + 1], ring0[k + 1])


def add_markings(buf: MeshBuf, pts, width: float) -> None:
    half = 0.08
    # dashed center / lane line
    dist = 0.0
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        seg = math.hypot(q[0] - p[0], q[2] - p[2])
        if seg < 0.2:
            continue
        # 3 m dash, 5 m gap
        if int(dist / 8.0) % 2 == 0:
            add_deck_strip(buf, [(p[0], p[1] + 0.02, p[2]), (q[0], q[1] + 0.02, q[2])], half)
        dist += seg
        _ = width


def add_piers(buf: MeshBuf, pts) -> None:
    dist = 0.0
    next_at = 14.0
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        seg = math.hypot(q[0] - p[0], q[2] - p[2])
        while next_at <= dist + seg:
            t = 0.0 if seg < 1e-6 else (next_at - dist) / seg
            x = p[0] + (q[0] - p[0]) * t
            y = p[1] + (q[1] - p[1]) * t
            z = p[2] + (q[2] - p[2]) * t
            if y >= 2.4:
                add_box(buf, x, z, 1.3, 1.3, 0.0, y - DECK_T)
            next_at += 28.0
        dist += seg


def add_box(buf: MeshBuf, x: float, z: float, sx: float, sz: float, y0: float, y1: float) -> None:
    hx, hz = sx * 0.5, sz * 0.5
    b = [
        (x - hx, y0, z - hz),
        (x + hx, y0, z - hz),
        (x + hx, y0, z + hz),
        (x - hx, y0, z + hz),
    ]
    t = [(p[0], y1, p[2]) for p in b]
    buf.add_quad(t[0], t[1], t[2], t[3])
    buf.add_quad(b[0], b[3], b[2], b[1])
    buf.add_quad(b[0], b[1], t[1], t[0])
    buf.add_quad(b[1], b[2], t[2], t[1])
    buf.add_quad(b[2], b[3], t[3], t[2])
    buf.add_quad(b[3], b[0], t[0], t[3])


def add_tunnel_shell(concrete: MeshBuf, pts, half: float) -> None:
    add_barrier(concrete, pts, half + 0.4)
    # ceiling
    add_deck_strip(concrete, pts, half + 0.4, y_off=5.2, flip=True)


def add_sign(sign: MeshBuf, metal: MeshBuf, pts, ref: str, name: str) -> None:
    if len(pts) < 2:
        return
    # one shield near the middle of longer mainline pieces
    mid = pts[len(pts) // 2]
    if mid[1] < -1:
        return
    x, y, z = mid
    # post
    add_box(metal, x + 6.5, z, 0.18, 0.18, y, y + 4.2)
    # board facing roughly +Z; readable mesh is a simple plate
    y0, y1 = y + 3.1, y + 4.5
    board = [
        (x + 5.6, y0, z),
        (x + 7.4, y0, z),
        (x + 7.4, y1, z),
        (x + 5.6, y1, z),
    ]
    sign.add_quad(board[0], board[1], board[2], board[3])
    _ = (ref, name)


def distribute(mesh: MeshBuf, buckets: dict) -> None:
    for a, b, c in mesh.f:
        tri = (mesh.v[a - 1], mesh.v[b - 1], mesh.v[c - 1])
        for cell in cells_for_tri(tri):
            clipped = clip_tri_cell(tri, cell[0], cell[1])
            dest = buckets[cell]
            for ca, cb, cc in clipped:
                dest.add_tri(ca, cb, cc)


def write_obj(path: Path, mesh: MeshBuf, label: str) -> None:
    lines = [f"# {label} 1 unit = 1 meter, Y-up", "vn 0 1 0"]
    for x, y, z in mesh.v:
        lines.append(f"v {x:.3f} {y:.3f} {z:.3f}")
    for u, v in mesh.vt:
        lines.append(f"vt {u:.4f} {v:.4f}")
    for a, b, c in mesh.f:
        lines.append(f"f {a}/{a}/1 {b}/{b}/1 {c}/{c}/1")
    path.write_text("\n".join(lines) + "\n")


SCENE_HEADER = """%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!29 &1
OcclusionCullingSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 2
  m_OcclusionBakeSettings:
    smallestOccluder: 5
    smallestHole: 0.25
    backfaceThreshold: 100
  m_SceneGUID: 00000000000000000000000000000000
  m_OcclusionCullingData: {fileID: 0}
--- !u!104 &2
RenderSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 10
  m_Fog: 0
  m_FogColor: {r: 0.5, g: 0.5, b: 0.5, a: 1}
  m_FogMode: 3
  m_FogDensity: 0.01
  m_LinearFogStart: 0
  m_LinearFogEnd: 300
  m_AmbientSkyColor: {r: 0.55, g: 0.58, b: 0.62, a: 1}
  m_AmbientEquatorColor: {r: 0.42, g: 0.42, b: 0.4, a: 1}
  m_AmbientGroundColor: {r: 0.22, g: 0.21, b: 0.19, a: 1}
  m_AmbientIntensity: 1
  m_AmbientMode: 1
  m_SubtractiveShadowColor: {r: 0.42, g: 0.478, b: 0.627, a: 1}
  m_SkyboxMaterial: {fileID: 10304, guid: 0000000000000000f000000000000000, type: 0}
  m_HaloStrength: 0.5
  m_FlareStrength: 1
  m_FlareFadeSpeed: 3
  m_HaloTexture: {fileID: 0}
  m_SpotCookie: {fileID: 10001, guid: 0000000000000000e000000000000000, type: 0}
  m_DefaultReflectionMode: 0
  m_DefaultReflectionResolution: 128
  m_ReflectionBounces: 1
  m_ReflectionIntensity: 1
  m_CustomReflection: {fileID: 0}
  m_Sun: {fileID: 0}
  m_IndirectSpecularColor: {r: 0.18028378, g: 0.22571412, b: 0.30692285, a: 1}
  m_UseRadianceAmbientProbe: 0
--- !u!157 &3
LightmapSettings:
  m_ObjectHideFlags: 0
  serializedVersion: 12
  m_GISettings:
    serializedVersion: 2
    m_BounceScale: 1
    m_IndirectOutputScale: 1
    m_AlbedoBoost: 1
    m_EnvironmentLightingMode: 0
    m_EnableBakedLightmaps: 0
    m_EnableRealtimeLightmaps: 0
  m_LightmapEditorSettings:
    serializedVersion: 12
    m_Resolution: 2
    m_BakeResolution: 40
    m_AtlasSize: 1024
    m_AO: 0
    m_AOMaxDistance: 1
    m_CompAOExponent: 1
    m_CompAOExponentDirect: 0
    m_ExtractAmbientOcclusion: 0
    m_Padding: 2
    m_LightmapParameters: {fileID: 0}
    m_LightmapsBakeMode: 1
    m_TextureCompression: 1
    m_ReflectionCompression: 2
    m_MixedBakeMode: 2
    m_BakeBackend: 1
    m_PVRSampling: 1
    m_PVRDirectSampleCount: 32
    m_PVRSampleCount: 512
    m_PVRBounces: 2
    m_PVREnvironmentSampleCount: 256
    m_PVREnvironmentReferencePointCount: 2048
    m_PVRFilteringMode: 1
    m_PVRDenoiserTypeDirect: 1
    m_PVRDenoiserTypeIndirect: 1
    m_PVRDenoiserTypeAO: 1
    m_PVRFilterTypeDirect: 0
    m_PVRFilterTypeIndirect: 0
    m_PVRFilterTypeAO: 2
    m_PVREnvironmentMIS: 1
    m_PVRCulling: 1
    m_PVRFilteringGaussRadiusDirect: 0.5
    m_PVRFilteringGaussRadiusIndirect: 5
    m_PVRFilteringGaussRadiusAO: 2
    m_ExportTrainingData: 0
    m_TrainingDataDestination: TrainingData
    m_LightProbeSampleCountMultiplier: 4
  m_LightingDataAsset: {fileID: 20201, guid: 0000000000000000f000000000000000, type: 0}
  m_LightingSettings: {fileID: 0}
--- !u!196 &4
NavMeshSettings:
  serializedVersion: 2
  m_ObjectHideFlags: 0
  m_BuildSettings:
    serializedVersion: 3
    agentTypeID: 0
    agentRadius: 0.5
    agentHeight: 2
    agentSlope: 45
    agentClimb: 0.4
    ledgeDropHeight: 0
    maxJumpAcrossDistance: 0
    minRegionArea: 2
    manualCellSize: 0
    cellSize: 0.16666667
    manualTileSize: 0
    tileSize: 256
    buildHeightMesh: 0
    maxJobWorkers: 0
    preserveTilesOutsideBounds: 0
    debug:
      m_Flags: 0
  m_NavMeshData: {fileID: 0}
"""


def mesh_object(fid: int, name: str, mesh_guid: str, mat_guid: str, parent: int, collider: bool) -> str:
    comps = [fid + 1, fid + 2, fid + 3]
    if collider:
        comps.append(fid + 4)
    comp_lines = "\n".join(f"  - component: {{fileID: {c}}}" for c in comps)
    collider_yaml = ""
    if collider:
        collider_yaml = f"""--- !u!64 &{fid + 4}
MeshCollider:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {fid}}}
  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 5
  m_Convex: 0
  m_CookingOptions: 30
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 3}}
"""
    return f"""--- !u!1 &{fid}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
{comp_lines}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: {WALKABLE}
  m_IsActive: 1
--- !u!4 &{fid + 1}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {fid}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {parent}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &{fid + 2}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {fid}}}
  m_Mesh: {{fileID: 4300000, guid: {mesh_guid}, type: 3}}
--- !u!23 &{fid + 3}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {fid}}}
  m_Enabled: 1
  m_CastShadows: 1
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 1
  m_ReflectionProbeUsage: 1
  m_RayTracingMode: 2
  m_RayTraceProcedural: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
  - {{fileID: 2100000, guid: {mat_guid}, type: 2}}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 0
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 1
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
{collider_yaml}"""


def empty_object(fid: int, name: str, parent: int, children: list[int]) -> str:
    child_lines = "\n".join(f"  - {{fileID: {c}}}" for c in children) if children else "  []"
    if children:
        child_block = "  m_Children:\n" + "\n".join(f"  - {{fileID: {c}}}" for c in children)
    else:
        child_block = "  m_Children: []"
    father = 0 if parent == 0 else parent
    return f"""--- !u!1 &{fid}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {fid + 1}}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &{fid + 1}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {fid}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
{child_block}
  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""


def lod_group(fid: int, go: int, renderers: list[tuple[int, float]]) -> str:
    lods = []
    for rend, height in renderers:
        lods.append(
            "  - screenRelativeHeight: {h}\n"
            "    fadeTransitionWidth: 0.1\n"
            "    renderers:\n"
            "    - renderer: {{fileID: {r}}}".format(h=height, r=rend)
        )
    return f"""--- !u!205 &{fid}
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: 180
  m_FadeMode: 1
  m_AnimateCrossFading: 1
  m_LastLODIsBillboard: 0
  m_LODs:
{chr(10).join(lods)}
  m_Enabled: 1
"""


def emit_cell(cx: int, cz: int, parts: dict[str, MeshBuf]) -> dict:
    name = f"Vegas_FW_Cell_{cx}_{cz}"
    written = []
    guids = {}
    for key, mesh in parts.items():
        if mesh.tris == 0:
            continue
        rel = f"Assets/_Project/City/Vegas/Freeways/Meshes/{name}_{key}.obj"
        write_obj(ROOT / rel, mesh, f"{name} {key}")
        write_model_meta(rel)
        guids[key] = guid_for(rel)
        written.append(key)

    # LOD0: deck, barrier, mark, pier, sign
    # LOD1: deck, barrier
    # LOD2: deck
    body = [SCENE_HEADER]
    fid = 200001
    root_go, root_tr = fid, fid + 1
    fid = 200010
    groups = {}
    child_transforms = []
    objects = []

    def add_group(label: str) -> int:
        nonlocal fid
        go = fid
        tr = fid + 1
        groups[label] = (go, tr)
        fid += 10
        child_transforms.append(tr)
        return tr

    roads_tr = add_group("Roads")
    lod_tr = add_group("LOD")
    dress_tr = add_group("Dressing")

    mesh_children = {"Roads": [], "LOD": [], "Dressing": []}
    renderer_ids = {}

    def add_mesh(group: str, key: str, mat: str, collider: bool) -> None:
        nonlocal fid
        if key not in guids:
            return
        go = fid
        objects.append(mesh_object(go, f"{name}_{key}", guids[key], MAT[mat], groups[group][1], collider))
        mesh_children[group].append(go + 1)
        renderer_ids[key] = go + 3
        fid += 10

    add_mesh("Roads", "deck", "asphalt", True)
    add_mesh("Roads", "barrier", "concrete", True)
    add_mesh("Roads", "mark", "lane", False)
    add_mesh("Dressing", "pier", "concrete", True)
    add_mesh("Dressing", "sign", "sign", False)
    add_mesh("Dressing", "metal", "metal", False)
    add_mesh("LOD", "lod1", "asphalt", False)
    add_mesh("LOD", "lod2", "asphalt", False)

    # root
    body.append(empty_object(root_go, name, 0, child_transforms))
    body.append(empty_object(groups["Roads"][0], "Roads", root_tr, mesh_children["Roads"]))
    body.append(empty_object(groups["LOD"][0], "LOD", root_tr, mesh_children["LOD"]))
    body.append(empty_object(groups["Dressing"][0], "Dressing", root_tr, mesh_children["Dressing"]))
    body.extend(objects)

    # LODGroup on root if lod meshes exist
    lods = []
    if "deck" in renderer_ids:
        lods.append((renderer_ids["deck"], 0.28))
    if "lod1" in renderer_ids:
        lods.append((renderer_ids["lod1"], 0.10))
    if "lod2" in renderer_ids:
        lods.append((renderer_ids["lod2"], 0.02))
    if len(lods) >= 2:
        # attach LODGroup onto root GO by rewriting is hard; add as extra component via separate object
        lod_go = fid
        body.append(
            f"""--- !u!1 &{lod_go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {lod_go + 1}}}
  - component: {{fileID: {lod_go + 2}}}
  m_Layer: 0
  m_Name: FreewayLOD
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
--- !u!4 &{lod_go + 1}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {lod_go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {root_tr}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
        )
        body.append(lod_group(lod_go + 2, lod_go, lods))
        # parent the LOD holder
        # root children already listed; append by rewriting last root block is messy.
        # Add transform to root children list by regenerating root.
        child_transforms.append(lod_go + 1)
        body[1] = empty_object(root_go, name, 0, child_transforms)

    body.append(
        "--- !u!1660057539 &9223372036854775807\nSceneRoots:\n  m_ObjectHideFlags: 0\n  m_Roots:\n  - {fileID: %d}\n"
        % root_tr
    )
    rel = f"Assets/_Project/City/Vegas/Freeways/Cells/{name}.unity"
    (ROOT / rel).write_text("".join(body))
    write_scene_meta(rel)
    return {"cell": [cx, cz], "scene": rel, "meshes": written, "tris": {k: parts[k].tris for k in written}}


def ped_bridges() -> list[dict]:
    els = load_json(CACHE / "osm_ped_bridges.json")["elements"]
    out = []
    for el in els:
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        if tags.get("highway") == "steps":
            continue
        geom = el.get("geometry") or []
        if len(geom) < 2:
            continue
        pts = []
        for g in geom:
            x, z = to_local(g["lat"], g["lon"])
            pts.append((x, 5.8, z))
        out.append({"id": el["id"], "name": tags.get("name") or "Strip pedestrian bridge", "pts": densify(pts, 4.0)})
    return out


def ramp_terminals(ways: list[dict]) -> list[dict]:
    node_ways: dict[int, list[int]] = defaultdict(list)
    for i, way in enumerate(ways):
        for nid in way["nodes"]:
            node_ways[nid].append(i)
    terminals = []
    for way in ways:
        if not way["kind"].endswith("link"):
            continue
        for end, nid in ((0, way["nodes"][0]), (-1, way["nodes"][-1])):
            if len(node_ways[nid]) != 1:
                continue
            pt = way["pts"][0] if end == 0 else way["pts"][-1]
            terminals.append(
                {
                    "id": f"vegas.freeways.ramp.{way['id']}.{nid}",
                    "way": way["id"],
                    "node": nid,
                    "x": round(pt[0], 3),
                    "y": round(pt[1], 3),
                    "z": round(pt[2], 3),
                    "width": way["width"],
                    "name": way["name"],
                    "ref": way["ref"],
                }
            )
    return terminals


def update_build_settings(scene_rels: list[str]) -> int:
    text = BUILD.read_text()
    added = 0
    block = []
    for rel in scene_rels:
        if rel in text:
            continue
        block.append(f"  - enabled: 1\n    path: {rel}\n    guid: {guid_for(rel)}\n")
        added += 1
    if block:
        BUILD.write_text(text.rstrip() + "\n" + "".join(block))
    return added


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="debug: only first N ways")
    args = parser.parse_args()

    ensure_cache()
    for rel in (
        "Assets/_Project/City/Vegas/Freeways",
        "Assets/_Project/City/Vegas/Freeways/Meshes",
        "Assets/_Project/City/Vegas/Freeways/Cells",
        "Assets/_Project/City/Data/vegas",
        "Assets/_Project/City/Data/vegas/freeways",
        "config",
        "config/cities",
    ):
        (ROOT / rel).mkdir(parents=True, exist_ok=True)
        write_folder_meta(rel)

    ways, meta = build_ways()
    if args.limit:
        ways = ways[: args.limit]
    assign_elevations(ways)
    bridges = ped_bridges()

    buckets: dict[tuple[int, int], dict[str, MeshBuf]] = defaultdict(
        lambda: {k: MeshBuf() for k in ("deck", "barrier", "mark", "pier", "sign", "metal", "lod1", "lod2")}
    )

    length_m = 0.0
    sign_count = 0
    for way in ways:
        pts = way["pts"]
        if len(pts) < 2:
            continue
        length_m += way["length"]
        half = way["width"] * 0.5
        deck, barrier, mark, pier, sign, metal = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
        add_deck_strip(deck, pts, half)
        if way["y"] > 1.0 or way["layer"] > 0:
            add_deck_strip(deck, pts, half, y_off=-DECK_T, flip=True)
            add_piers(pier, pts)
        if way["y"] < -1.0 or way["layer"] < 0:
            add_tunnel_shell(barrier, pts, half)
        else:
            add_barrier(barrier, pts, half + 0.15)
        add_markings(mark, pts, way["width"])
        if way["kind"] == "motorway" and way["length"] > 180:
            add_sign(sign, metal, pts, way["ref"], way["name"])
            sign_count += 1
        lod1, lod2 = MeshBuf(), MeshBuf()
        add_deck_strip(lod1, pts, half)
        add_deck_strip(lod2, pts[::2] if len(pts) > 4 else pts, half)
        local = {
            "deck": deck,
            "barrier": barrier,
            "mark": mark,
            "pier": pier,
            "sign": sign,
            "metal": metal,
            "lod1": lod1,
            "lod2": lod2,
        }
        # distribute each mesh
        for key, mesh in local.items():
            tmp: dict = defaultdict(MeshBuf)
            distribute(mesh, tmp)
            for cell, clipped in tmp.items():
                buckets[cell][key].extend(clipped)

    for br in bridges:
        deck, barrier, pier = MeshBuf(), MeshBuf(), MeshBuf()
        add_deck_strip(deck, br["pts"], 2.4)
        add_barrier(barrier, br["pts"], 2.5)
        add_piers(pier, br["pts"])
        # stairs at both ends
        for end in (br["pts"][0], br["pts"][-1]):
            steps = []
            for s in range(8):
                t = s / 7
                steps.append((end[0], 5.8 * (1 - t) + 0.15 * t, end[2] + s * 0.45))
            add_deck_strip(deck, steps, 1.6)
        for key, mesh in (("deck", deck), ("barrier", barrier), ("pier", pier), ("lod1", deck), ("lod2", deck)):
            tmp = defaultdict(MeshBuf)
            distribute(mesh, tmp)
            for cell, clipped in tmp.items():
                buckets[cell][key].extend(clipped)

    # clear previous generated cells/meshes
    if MESH.exists():
        for p in MESH.glob("Vegas_FW_Cell_*"):
            p.unlink()
    if CELLS.exists():
        for p in CELLS.glob("Vegas_FW_Cell_*"):
            p.unlink()
    MESH.mkdir(parents=True, exist_ok=True)
    CELLS.mkdir(parents=True, exist_ok=True)

    cell_records = []
    total_tris = 0
    for (cx, cz), parts in sorted(buckets.items()):
        if parts["deck"].tris == 0:
            continue
        rec = emit_cell(cx, cz, parts)
        cell_records.append(rec)
        total_tris += sum(rec["tris"].values())

    terminals = ramp_terminals(ways)
    junctions = load_json(CACHE / "osm_motorway_junctions.json")["elements"]
    junc_out = []
    for node in junctions:
        if node.get("type") != "node":
            continue
        x, z = to_local(node["lat"], node["lon"])
        tags = node.get("tags") or {}
        junc_out.append(
            {
                "id": node["id"],
                "ref": tags.get("ref") or "",
                "name": tags.get("name") or "",
                "x": round(x, 3),
                "z": round(z, 3),
            }
        )

    refs = defaultdict(int)
    for way in ways:
        refs[way["ref"] or "(none)"] += 1

    layout = {
        "id": "vegas.freeways",
        "owner": "Ricky-bot-12",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": CELL,
        "bbox": BBOX,
        "wayCount": len(ways),
        "lengthKm": round(length_m / 1000.0, 3),
        "cellCount": len(cell_records),
        "rampTerminals": terminals,
        "rampTerminalCount": len(terminals),
        "junctions": junc_out,
        "junctionCount": len(junc_out),
        "pedestrianBridges": [{"id": b["id"], "name": b["name"]} for b in bridges],
        "signCount": sign_count,
        "triangleCount": total_tris,
        "refs": dict(refs),
        "ways": [
            {
                "id": f"vegas.freeways.way.{w['id']}",
                "osm": w["id"],
                "name": w["name"],
                "ref": w["ref"],
                "kind": w["kind"],
                "layer": w["layer"],
                "width": w["width"],
                "y": w["y"],
                "length": round(w["length"], 2),
            }
            for w in ways
        ],
        "cells": cell_records,
        "notes": "Grade-separated decks. Ramp terminals are stitch points for surface-street helpers. Existing Ring 0-2 flat motorway cubes are left in place.",
    }
    DATA.mkdir(parents=True, exist_ok=True)
    layout_path = DATA / "freeways_layout.json"
    layout_path.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    write_text_meta("Assets/_Project/City/Data/vegas/freeways/freeways_layout.json")

    summary = {
        "cells": len(cell_records),
        "ways": len(ways),
        "lengthKm": layout["lengthKm"],
        "triangles": total_tris,
        "rampTerminals": len(terminals),
        "junctions": len(junc_out),
        "pedestrianBridges": len(bridges),
        "signs": sign_count,
        "drawCallsLod0Estimate": len(cell_records) * 4,
        "memoryMbEstimate": round(total_tris * 32 / (1024 * 1024) * 3.2, 1),
    }
    (DATA / "freeways_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    write_text_meta("Assets/_Project/City/Data/vegas/freeways/freeways_summary.json")

    added = update_build_settings([c["scene"] for c in cell_records])
    summary["buildSettingsAdded"] = added
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
