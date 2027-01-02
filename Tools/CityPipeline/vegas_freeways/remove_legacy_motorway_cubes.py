#!/usr/bin/env python3
"""Remove legacy flat motorway Street_/Lane_ cubes covered by freeway decks.

Local roads stay. Ring scenes stay in Build Settings. Dressers are unchanged
and remain idempotent because they only read whatever Street_ objects remain.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "Assets/_Project/City/Data"
MESH = ROOT / "Assets/_Project/City/Vegas/Freeways/Meshes"
RINGS = [
    ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells",
    ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells",
    ROOT / "Assets/_Project/City/Vegas/Vegas_R02/Cells",
]
ORIGIN_LAT = 36.17005
ORIGIN_LON = -115.14155
CELL = 128.0

STREET_RE = re.compile(
    r"--- !u!1 &(\d+)\nGameObject:\n(?:.*\n){0,12}?  m_Name: ((?:Street_|Lane_)[^\n]+)\n"
    r"(?:.*\n){0,8}?--- !u!4 &(\d+)\nTransform:\n(?:.*\n){0,8}?"
    r"  m_LocalRotation: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+), w: ([-\d.eE]+)\}\n"
    r"  m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}\n"
    r"  m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
)


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


M_LAT, M_LON = meters_per_degree(ORIGIN_LAT)


def to_local(lat: float, lon: float) -> tuple[float, float]:
    return (lon - ORIGIN_LON) * M_LON, (lat - ORIGIN_LAT) * M_LAT


def yaw_from_quat(y: float, w: float) -> float:
    return math.degrees(2.0 * math.atan2(y, w))


def ang_diff(a: float, b: float) -> float:
    d = abs((a - b + 180.0) % 360.0 - 180.0)
    return min(d, abs(d - 180.0))


def load_motorway_segments() -> list[tuple[float, float, float, float, float, float]]:
    paths = [DATA / "ring00_layout.json", DATA / "ring01_layout.json"]
    paths.extend(sorted((DATA / "ring02").glob("*_layout.json")))
    segs = []
    seen = set()
    for path in paths:
        if not path.exists():
            continue
        layout = json.loads(path.read_text())
        for road in layout.get("roads") or []:
            if road.get("highway") not in {"motorway", "motorway_link"}:
                continue
            rid = road.get("id")
            if rid in seen:
                continue
            seen.add(rid)
            pts = road.get("points") or []
            width = float(road.get("width") or 10.0)
            for i in range(len(pts) - 1):
                p, q = pts[i], pts[i + 1]
                ax, az = float(p["x"]), float(p["z"])
                bx, bz = float(q["x"]), float(q["z"])
                if math.hypot(bx - ax, bz - az) < 0.4:
                    continue
                yaw = math.degrees(math.atan2(bx - ax, bz - az))
                segs.append((ax, az, bx, bz, width, yaw))
    return segs


class SegIndex:
    def __init__(self, segs, cell: float = 32.0):
        self.segs = segs
        self.cell = cell
        self.buckets: dict[tuple[int, int], list[int]] = {}
        for i, (ax, az, bx, bz, _w, _yaw) in enumerate(segs):
            minx, maxx = min(ax, bx) - 8, max(ax, bx) + 8
            minz, maxz = min(az, bz) - 8, max(az, bz) + 8
            for x in range(math.floor(minx / cell), math.floor(maxx / cell) + 1):
                for z in range(math.floor(minz / cell), math.floor(maxz / cell) + 1):
                    self.buckets.setdefault((x, z), []).append(i)

    def nearest(self, x: float, z: float):
        key = (math.floor(x / self.cell), math.floor(z / self.cell))
        best = None
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for i in self.buckets.get((key[0] + dx, key[1] + dz), []):
                    ax, az, bx, bz, width, yaw = self.segs[i]
                    vx, vz = bx - ax, bz - az
                    l2 = vx * vx + vz * vz or 1.0
                    t = max(0.0, min(1.0, ((x - ax) * vx + (z - az) * vz) / l2))
                    dist = math.hypot(x - (ax + t * vx), z - (az + t * vz))
                    if best is None or dist < best[0]:
                        best = (dist, width, yaw)
        return best


def load_deck_coverage() -> dict[tuple[int, int], list[tuple[float, float]]]:
    cover: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for path in MESH.glob("Vegas_FW_Cell_*_deck.obj"):
        text = path.read_text()
        if text.startswith("version https://git-lfs"):
            raise RuntimeError(f"LFS pointer not checked out: {path}")
        pts = []
        for line in text.splitlines():
            if line.startswith("v "):
                _t, x, _y, z = line.split()
                pts.append((float(x), float(z)))
        if not pts:
            continue
        # bucket by freeway cell from filename is unnecessary; hash by 32 m
        for x, z in pts[:: max(1, len(pts) // 40)]:
            key = (math.floor(x / 32.0), math.floor(z / 32.0))
            cover.setdefault(key, []).append((x, z))
    return cover


def covered(x: float, z: float, cover) -> bool:
    key = (math.floor(x / 32.0), math.floor(z / 32.0))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for px, pz in cover.get((key[0] + dx, key[1] + dz), []):
                if math.hypot(x - px, z - pz) <= 18.0:
                    return True
    return False


def is_legacy(name: str, x: float, z: float, yaw: float, index: SegIndex, cover) -> bool:
    hit = index.nearest(x, z)
    if hit is None:
        return False
    dist, width, seg_yaw = hit
    if dist > max(2.2, width * 0.28):
        return False
    if ang_diff(yaw, seg_yaw) > 28.0:
        return False
    return covered(x, z, cover)


def strip_scene(path: Path, index: SegIndex, cover) -> dict:
    text = path.read_text()
    remove_gos: set[int] = set()
    remove_ids: set[int] = set()
    removed_names = []
    for match in STREET_RE.finditer(text):
        go = int(match.group(1))
        name = match.group(2)
        tr = int(match.group(3))
        yaw = yaw_from_quat(float(match.group(5)), float(match.group(7)))
        x = float(match.group(8))
        z = float(match.group(10))
        if not is_legacy(name, x, z, yaw, index, cover):
            continue
        remove_gos.add(go)
        remove_ids.add(tr)
        removed_names.append(name)

    if not remove_gos:
        return {"scene": path.name, "removed": 0}

    # Collect component ids belonging to removed GameObjects.
    for match in re.finditer(r"--- !u!1 &(\d+)\nGameObject:\n(?:.*\n){0,16}?  m_Component:\n((?:  - component: \{fileID: \d+\}\n)+)", text):
        go = int(match.group(1))
        if go not in remove_gos:
            continue
        for cid in re.findall(r"fileID: (\d+)", match.group(2)):
            remove_ids.add(int(cid))
        remove_ids.add(go)

    parts = re.split(r"(?=^--- )", text, flags=re.M)
    kept = []
    for part in parts:
        m = re.match(r"--- !u!\d+ &(\d+)", part)
        if m and int(m.group(1)) in remove_ids:
            continue
        if remove_ids:
            part = re.sub(
                r"  - \{fileID: (\d+)\}\n",
                lambda mm: "" if int(mm.group(1)) in remove_ids else mm.group(0),
                part,
            )
        kept.append(part)
    path.write_text("".join(kept))
    return {"scene": str(path.relative_to(ROOT)), "removed": len(removed_names), "names": removed_names[:8]}


def main() -> None:
    segs = load_motorway_segments()
    index = SegIndex(segs)
    cover = load_deck_coverage()
    reports = []
    total = 0
    scenes = 0
    for folder in RINGS:
        for path in sorted(folder.glob("Vegas_R*_Cell_*.unity")):
            rec = strip_scene(path, index, cover)
            if rec["removed"]:
                scenes += 1
                total += rec["removed"]
                reports.append(rec)
    summary = {
        "motorwaySegments": len(segs),
        "scenesEdited": scenes,
        "objectsRemoved": total,
        "samples": reports[:12],
    }
    out = DATA / "vegas/freeways/legacy_cube_removal.json"
    out.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("motorwaySegments", "scenesEdited", "objectsRemoved")}, indent=2))


if __name__ == "__main__":
    main()
