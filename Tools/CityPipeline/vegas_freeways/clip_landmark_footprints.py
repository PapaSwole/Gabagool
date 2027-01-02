#!/usr/bin/env python3
"""Remove freeway mesh triangles that enter reserved Vegas landmark footprints."""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LANDMARKS = ROOT / "Assets/_Project/Landmarks/Vegas/SetB/vegas_landmarks_setB.json"
MESH = ROOT / "Assets/_Project/City/Vegas/Freeways/Meshes"
ORIGIN_LAT = 36.17005
ORIGIN_LON = 115.14155 * -1


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


M_LAT, M_LON = meters_per_degree(ORIGIN_LAT)


def to_local(lat: float, lon: float) -> tuple[float, float]:
    return (lon - ORIGIN_LON) * M_LON, (lat - ORIGIN_LAT) * M_LAT


def rotate(lx: float, lz: float, heading_deg: float) -> tuple[float, float]:
    th = math.radians(heading_deg)
    return lx * math.cos(th) + lz * math.sin(th), -lx * math.sin(th) + lz * math.cos(th)


def load_polygons() -> list[tuple[str, list[tuple[float, float]]]]:
    data = json.loads(LANDMARKS.read_text())
    out = []
    for lm in data["landmarks"]:
        cx, cz = to_local(lm["lat"], lm["lon"])
        poly = []
        for lx, lz in lm["clear_footprint_xz"]:
            dx, dz = rotate(float(lx), float(lz), float(lm["heading_deg"]))
            poly.append((cx + dx, cz + dz))
        out.append((lm["id"], poly))
    return out


def inside(x: float, z: float, poly: list[tuple[float, float]]) -> bool:
    hit = False
    j = len(poly) - 1
    for i, (xi, zi) in enumerate(poly):
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-15) + xi):
            hit = not hit
        j = i
    return hit


def blocked(x: float, z: float, polys) -> bool:
    return any(inside(x, z, poly) for _id, poly in polys)


def clip_obj(path: Path, polys) -> int:
    lines = path.read_text().splitlines()
    verts = []
    faces = []
    other = []
    for line in lines:
        if line.startswith("v "):
            _t, x, y, z = line.split()
            verts.append((float(x), float(y), float(z)))
        elif line.startswith("f "):
            faces.append(line)
        elif line.startswith("vt ") or line.startswith("vn "):
            continue
        else:
            other.append(line)
    kept = []
    removed = 0
    for face in faces:
        idx = [int(tok.split("/")[0]) - 1 for tok in face.split()[1:]]
        pts = [verts[i] for i in idx]
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[2] for p in pts) / len(pts)
        if blocked(cx, cz, polys) or any(blocked(p[0], p[2], polys) for p in pts):
            removed += 1
            continue
        kept.append(pts)
    if removed == 0:
        return 0
    out = other or ["# clipped landmark footprints, 1 unit = 1 meter, Y-up"]
    if not any(line.startswith("#") for line in out):
        out.insert(0, "# clipped landmark footprints, 1 unit = 1 meter, Y-up")
    out.append("vn 0 1 0")
    new_faces = []
    vi = 1
    for pts in kept:
        for x, y, z in pts:
            out.append(f"v {x:.3f} {y:.3f} {z:.3f}")
            out.append(f"vt {x / 2.0:.4f} {z / 2.0:.4f}")
        new_faces.append(f"f {vi}/{vi}/1 {vi+1}/{vi+1}/1 {vi+2}/{vi+2}/1")
        vi += 3
    out.extend(new_faces)
    path.write_text("\n".join(out) + "\n")
    return removed


def main() -> None:
    polys = load_polygons()
    total = 0
    files = 0
    for path in sorted(MESH.glob("Vegas_FW_Cell_*.obj")):
        removed = clip_obj(path, polys)
        if removed:
            files += 1
            total += removed
    print(json.dumps({"filesClipped": files, "trianglesRemoved": total}))


if __name__ == "__main__":
    main()
