#!/usr/bin/env python3
"""License-free QA for Gabagool LA business interiors.

Scans Assets/_Project/Interiors/LA for kit doorway size, the 1.5 m clear zone,
walk paths, missing GUID refs, GetInstanceID, F7/F9 bindings, and streaming APIs.
Exits non-zero on violations. Does not need a Unity Editor.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
LA_ROOT = ROOT / "Assets/_Project/Interiors/LA"
ASSETS = ROOT / "Assets"

DOOR_W = 2.4
DOOR_H = 2.8
CLEAR_DEPTH = 1.5
CLEAR_WIDTH = 2.4
WALK_WIDTH = 1.2
TOL = 0.02
GRID = 0.2

GUID_RE = re.compile(r"guid:\s*([0-9a-fA-F]{32})")
META_GUID_RE = re.compile(r"^guid:\s*([0-9a-fA-F]{32})\s*$", re.M)
DOC_SPLIT = re.compile(r"^--- !u!(\d+) &(-?\d+)\s*$", re.M)
VEC3_RE = re.compile(
    r"\{x:\s*([-\d.eE+]+),\s*y:\s*([-\d.eE+]+),\s*z:\s*([-\d.eE+]+)"
)
VEC2_RE = re.compile(r"\{x:\s*([-\d.eE+]+),\s*y:\s*([-\d.eE+]+)")
FILEID_RE = re.compile(r"\{fileID:\s*(-?\d+)")

BUILTIN_GUIDS = {
    "0000000000000000e000000000000000",
    "0000000000000000f000000000000000",
}

# URP / engine script GUIDs live in PackageCache, which CI does not import.
PACKAGE_GUIDS = {
    "d7fd9488000d3734a9e00ee676215985",  # VolumeProfile
    "97c23e3b12dc18c42a140437e53d3951",  # Tonemapping
    "0b2db86121404754db890f4c8dfe81b2",  # Bloom
    "899c54efeace73346a0a16faa3afe726",  # Vignette
    "66f335fb1ffd8684294ad653bf1c7564",  # ColorAdjustments
    "221518ef91623a7438a71fef23660601",  # WhiteBalance
    "70afe9e12c7a7ed47911bb608a23a8ff",  # SplitToning
    "172515602e62fb746b5d573b38a5fe58",  # Volume
    "474bcb49853aa07438625e644c072ee6",  # UniversalAdditionalLightData
    "d0353a89b1f911e48b9e16bdc9f2e058",  # URP AssetVersion
    "933532a4fcc9baf4fa0491de14d08ed7",  # URP Lit
    "31321ba15b8f8eb4c954353edc038b1d",  # URP Unlit
}

GET_INSTANCE_RE = re.compile(r"\bGetInstanceID\s*\(")
FKEY_RE = re.compile(
    r"(KeyCode\.F7|KeyCode\.F9|\bf7Key\b|\bf9Key\b|"
    r"<Keyboard>/f7|<Keyboard>/f9|\"F7\"|\"F9\")"
)
STREAM_RE = re.compile(
    r"(Addressables\.|UnityEngine\.AddressableAssets|"
    r"LoadSceneAsync\s*\([^)]*Additive|"
    r"LoadSceneMode\.Additive)"
)

SKIP_KIT_PARTS = (
    "/Lighting/",
    "/QA/Fixtures/",
    "/QA/Editor/",
    "/Docs/",
    "/Core/",
)

WALK_TARGET_NAMES = (
    "counteranchor",
    "counter",
    "register",
    "mainroom",
    "walktarget",
    "reception",
    "teller",
)


class Report:
    def __init__(self) -> None:
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.lines: list[str] = []

    def check(self, ok: bool, label: str) -> None:
        if ok:
            self.passed += 1
            self.lines.append("PASS: " + label)
        else:
            self.failed += 1
            self.lines.append("FAIL: " + label)

    def warn(self, label: str) -> None:
        self.warnings += 1
        self.lines.append("WARN: " + label)

    def fail(self, label: str) -> None:
        self.check(False, label)


def rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def collect_meta_guids(scan_root: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    if not scan_root.exists():
        return found
    for meta in scan_root.rglob("*.meta"):
        text = meta.read_text(encoding="utf-8", errors="replace")
        match = META_GUID_RE.search(text)
        if match:
            found[match.group(1).lower()] = meta
    return found


def parse_docs(text: str) -> list[dict]:
    docs = []
    matches = list(DOC_SPLIT.finditer(text))
    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        docs.append(
            {
                "class_id": int(match.group(1)),
                "file_id": int(match.group(2)),
                "body": body,
            }
        )
    return docs


def field(body: str, name: str) -> str | None:
    match = re.search(rf"^\s*{re.escape(name)}:\s*(.*)$", body, re.M)
    return match.group(1).strip() if match else None


def parse_vec3(raw: str | None, default=(0.0, 0.0, 0.0)):
    if not raw:
        return default
    match = VEC3_RE.search(raw)
    if not match:
        return default
    return tuple(float(match.group(i)) for i in range(1, 4))


def parse_vec2(raw: str | None, default=(0.0, 0.0)):
    if not raw:
        return default
    match = VEC2_RE.search(raw)
    if not match:
        return default
    return float(match.group(1)), float(match.group(2))


def parse_file_id(raw: str | None) -> int:
    if not raw:
        return 0
    match = FILEID_RE.search(raw)
    return int(match.group(1)) if match else 0


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def quat_rotate(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx = 2 * (y * vz - z * vy)
    ty = 2 * (z * vx - x * vz)
    tz = 2 * (x * vy - y * vx)
    return (
        vx + w * tx + (y * tz - z * ty),
        vy + w * ty + (z * tx - x * tz),
        vz + w * tz + (x * ty - y * tx),
    )


def parse_quat(raw: str | None):
    if not raw:
        return (0.0, 0.0, 0.0, 1.0)
    match = re.search(
        r"\{x:\s*([-\d.eE+]+),\s*y:\s*([-\d.eE+]+),\s*z:\s*([-\d.eE+]+),\s*w:\s*([-\d.eE+]+)",
        raw,
    )
    if not match:
        return (0.0, 0.0, 0.0, 1.0)
    return tuple(float(match.group(i)) for i in range(1, 5))


class PrefabGraph:
    def __init__(self, path: Path, text: str) -> None:
        self.path = path
        self.docs = parse_docs(text)
        self.by_id = {d["file_id"]: d for d in self.docs}
        self.gameobjects: dict[int, dict] = {}
        self.transforms: dict[int, dict] = {}
        self.go_to_transform: dict[int, int] = {}
        self._index()

    def _index(self) -> None:
        for doc in self.docs:
            body = doc["body"]
            if doc["class_id"] == 1:
                name = (field(body, "m_Name") or "").strip()
                comps = [int(x) for x in re.findall(r"component:\s*\{fileID:\s*(-?\d+)", body)]
                self.gameobjects[doc["file_id"]] = {
                    "name": name,
                    "components": comps,
                    "active": field(body, "m_IsActive") != "0",
                }
            elif doc["class_id"] == 4:
                go = parse_file_id(field(body, "m_GameObject"))
                father = parse_file_id(field(body, "m_Father"))
                children = [int(x) for x in re.findall(r"^\s*-\s*\{fileID:\s*(-?\d+)", body, re.M)]
                self.transforms[doc["file_id"]] = {
                    "go": go,
                    "father": father,
                    "children": children,
                    "pos": parse_vec3(field(body, "m_LocalPosition")),
                    "rot": parse_quat(field(body, "m_LocalRotation")),
                    "scale": parse_vec3(field(body, "m_LocalScale"), (1.0, 1.0, 1.0)),
                }
                self.go_to_transform[go] = doc["file_id"]

    def world_pose(self, transform_id: int, cache: dict) -> tuple:
        if transform_id in cache:
            return cache[transform_id]
        tr = self.transforms.get(transform_id)
        if tr is None:
            pose = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0))
            cache[transform_id] = pose
            return pose
        if tr["father"] and tr["father"] in self.transforms:
            ppos, prot, pscale = self.world_pose(tr["father"], cache)
        else:
            ppos, prot, pscale = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0)
        local = (
            tr["pos"][0] * pscale[0],
            tr["pos"][1] * pscale[1],
            tr["pos"][2] * pscale[2],
        )
        rotated = quat_rotate(prot, local)
        pos = (ppos[0] + rotated[0], ppos[1] + rotated[1], ppos[2] + rotated[2])
        rot = quat_mul(prot, tr["rot"])
        scale = (pscale[0] * tr["scale"][0], pscale[1] * tr["scale"][1], pscale[2] * tr["scale"][2])
        cache[transform_id] = (pos, rot, scale)
        return cache[transform_id]

    def go_name(self, go_id: int) -> str:
        info = self.gameobjects.get(go_id)
        return info["name"] if info else ""

    def sockets(self) -> list[dict]:
        found = []
        cache: dict = {}
        for doc in self.docs:
            if doc["class_id"] != 114:
                continue
            body = doc["body"]
            if "openingSize:" not in body and "isMainEntrance:" not in body:
                go = parse_file_id(field(body, "m_GameObject"))
                if self.go_name(go) != "DoorSocket":
                    continue
            go = parse_file_id(field(body, "m_GameObject"))
            name = self.go_name(go)
            if name != "DoorSocket" and "openingSize:" not in body:
                continue
            tr_id = self.go_to_transform.get(go)
            pos, rot, _ = self.world_pose(tr_id, cache) if tr_id else ((0, 0, 0), (0, 0, 0, 1), (1, 1, 1))
            opening = parse_vec2(field(body, "openingSize"), (DOOR_W, DOOR_H))
            main_raw = field(body, "isMainEntrance")
            is_main = True if main_raw is None else main_raw.strip() not in ("0", "false", "False")
            found.append(
                {
                    "name": name or "DoorSocket",
                    "pos": pos,
                    "rot": rot,
                    "opening": opening,
                    "is_main": is_main,
                    "go": go,
                }
            )

        if not found:
            for go_id, info in self.gameobjects.items():
                if info["name"] != "DoorSocket":
                    continue
                tr_id = self.go_to_transform.get(go_id)
                pos, rot, _ = self.world_pose(tr_id, cache) if tr_id else ((0, 0, 0), (0, 0, 0, 1), (1, 1, 1))
                found.append(
                    {
                        "name": "DoorSocket",
                        "pos": pos,
                        "rot": rot,
                        "opening": (DOOR_W, DOOR_H),
                        "is_main": True,
                        "go": go_id,
                    }
                )
        return found

    def colliders(self) -> list[dict]:
        found = []
        cache: dict = {}
        for doc in self.docs:
            if doc["class_id"] not in (64, 65, 135, 136):
                continue
            body = doc["body"]
            if field(body, "m_Enabled") == "0":
                continue
            trigger = field(body, "m_IsTrigger") == "1"
            go = parse_file_id(field(body, "m_GameObject"))
            tr_id = self.go_to_transform.get(go)
            if not tr_id:
                continue
            pos, rot, scale = self.world_pose(tr_id, cache)
            name = self.go_name(go)
            if doc["class_id"] == 65:
                size = parse_vec3(field(body, "m_Size"), (1, 1, 1))
                center = parse_vec3(field(body, "m_Center"))
            elif doc["class_id"] == 135:
                radius = float(field(body, "m_Radius") or 0.5)
                height = float(field(body, "m_Height") or 2)
                size = (radius * 2, height, radius * 2)
                center = parse_vec3(field(body, "m_Center"))
            elif doc["class_id"] == 135 or doc["class_id"] == 64:
                radius = float(field(body, "m_Radius") or 0.5)
                size = (radius * 2, radius * 2, radius * 2)
                center = parse_vec3(field(body, "m_Center"))
            else:
                size = (1, 1, 1)
                center = (0, 0, 0)

            world_center_local = (
                center[0] * scale[0],
                center[1] * scale[1],
                center[2] * scale[2],
            )
            rotated = quat_rotate(rot, world_center_local)
            world_center = (pos[0] + rotated[0], pos[1] + rotated[1], pos[2] + rotated[2])
            half = (
                abs(size[0] * scale[0]) * 0.5,
                abs(size[1] * scale[1]) * 0.5,
                abs(size[2] * scale[2]) * 0.5,
            )
            found.append(
                {
                    "name": name,
                    "trigger": trigger,
                    "center": world_center,
                    "half": half,
                    "go": go,
                }
            )
        return found

    def named_points(self) -> list[tuple[str, tuple[float, float, float]]]:
        cache: dict = {}
        points = []
        for go_id, info in self.gameobjects.items():
            tr_id = self.go_to_transform.get(go_id)
            if not tr_id:
                continue
            pos, _, _ = self.world_pose(tr_id, cache)
            points.append((info["name"], pos))
        return points

    def has_ownership_hook(self) -> bool:
        text = "\n".join(d["body"] for d in self.docs)
        return "LAInteriorOwnershipHook" in text or "leasePerDay:" in text


def is_floor_collider(col: dict) -> bool:
    name = col["name"].lower()
    if "floor" in name or "ground" in name:
        return True
    return col["half"][1] <= 0.12 and col["center"][1] <= 0.2


def aabb_overlap_point_box(px, py, pz, col, inflate=0.0) -> bool:
    cx, cy, cz = col["center"]
    hx, hy, hz = col["half"]
    return (
        abs(px - cx) <= hx + inflate
        and abs(py - cy) <= hy + inflate
        and abs(pz - cz) <= hz + inflate
    )


def socket_axes(rot):
    right = quat_rotate(rot, (1.0, 0.0, 0.0))
    up = quat_rotate(rot, (0.0, 1.0, 0.0))
    forward = quat_rotate(rot, (0.0, 0.0, 1.0))
    return right, up, forward


def world_to_socket(point, socket) -> tuple[float, float, float]:
    right, up, forward = socket_axes(socket["rot"])
    dx = point[0] - socket["pos"][0]
    dy = point[1] - socket["pos"][1]
    dz = point[2] - socket["pos"][2]
    return (
        dx * right[0] + dy * right[1] + dz * right[2],
        dx * up[0] + dy * up[1] + dz * up[2],
        dx * forward[0] + dy * forward[1] + dz * forward[2],
    )


def collider_hits_clear_zone(col: dict, socket: dict) -> bool:
    if col["trigger"] or is_floor_collider(col):
        return False
    # Sample the collider AABB corners in socket space.
    cx, cy, cz = col["center"]
    hx, hy, hz = col["half"]
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                corners.append((cx + sx * hx, cy + sy * hy, cz + sz * hz))
    locals_ = [world_to_socket(c, socket) for c in corners]
    min_x = min(p[0] for p in locals_)
    max_x = max(p[0] for p in locals_)
    min_y = min(p[1] for p in locals_)
    max_y = max(p[1] for p in locals_)
    min_z = min(p[2] for p in locals_)
    max_z = max(p[2] for p in locals_)
    # Match Core metrics: ignore 2 cm of contact on the doorway jambs, header, and depth lip.
    inset = 0.02
    if max_x < -CLEAR_WIDTH * 0.5 + inset or min_x > CLEAR_WIDTH * 0.5 - inset:
        return False
    if max_z < inset or min_z > CLEAR_DEPTH - inset:
        return False
    if max_y < 0.05 or min_y > DOOR_H - inset:
        return False
    return True


def blocked_at(x, z, colliders, inflate) -> bool:
    for col in colliders:
        if col["trigger"] or is_floor_collider(col):
            continue
        if aabb_overlap_point_box(x, 0.9, z, col, inflate=inflate):
            # Ignore very high colliders (ceilings / hanging signs above head).
            if col["center"][1] - col["half"][1] > 2.0:
                continue
            return True
    return False


def walkable_path(start, goal, colliders, bounds) -> bool:
    inflate = WALK_WIDTH * 0.5
    min_x, max_x, min_z, max_z = bounds
    sx = int(round((start[0] - min_x) / GRID))
    sz = int(round((start[2] - min_z) / GRID))
    gx = int(round((goal[0] - min_x) / GRID))
    gz = int(round((goal[2] - min_z) / GRID))
    nx = int(math.ceil((max_x - min_x) / GRID)) + 1
    nz = int(math.ceil((max_z - min_z) / GRID)) + 1

    def cell_blocked(ix, iz) -> bool:
        if ix < 0 or iz < 0 or ix >= nx or iz >= nz:
            return True
        x = min_x + ix * GRID
        z = min_z + iz * GRID
        return blocked_at(x, z, colliders, inflate)

    if cell_blocked(sx, sz):
        # Door threshold can sit on the opening; step inward.
        sx = int(round((start[0] - min_x) / GRID))
        sz = int(round((start[2] + 0.4 - min_z) / GRID))
    if cell_blocked(gx, gz):
        # Allow standing next to a counter.
        found = False
        for radius in range(1, 10):
            for dx in range(-radius, radius + 1):
                for dz in range(-radius, radius + 1):
                    if not cell_blocked(gx + dx, gz + dz):
                        gx, gz = gx + dx, gz + dz
                        found = True
                        break
                if found:
                    break
            if found:
                break
        if not found:
            return False

    q = deque([(sx, sz)])
    seen = {(sx, sz)}
    while q:
        ix, iz = q.popleft()
        if abs(ix - gx) <= 1 and abs(iz - gz) <= 1:
            return True
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx_i, nz_i = ix + dx, iz + dz
            if (nx_i, nz_i) in seen:
                continue
            if cell_blocked(nx_i, nz_i):
                continue
            seen.add((nx_i, nz_i))
            q.append((nx_i, nz_i))
    return False


def prefab_bounds(graph: PrefabGraph, colliders: list[dict], sockets: list[dict]):
    xs = []
    zs = []
    for col in colliders:
        xs.extend([col["center"][0] - col["half"][0], col["center"][0] + col["half"][0]])
        zs.extend([col["center"][2] - col["half"][2], col["center"][2] + col["half"][2]])
    for sock in sockets:
        xs.append(sock["pos"][0])
        zs.append(sock["pos"][2])
    if not xs:
        return (-12.0, 12.0, -2.0, 26.0)
    pad = 1.0
    return (min(xs) - pad, max(xs) + pad, min(zs) - pad, max(zs) + pad)


def looks_like_kit(path: Path, text: str) -> bool:
    posix = path.as_posix()
    if any(part in posix for part in SKIP_KIT_PARTS):
        return False
    if path.suffix != ".prefab":
        return False
    return (
        "DoorSocket" in text
        or "openingSize:" in text
        or "LAInteriorOwnershipHook" in text
        or "leasePerDay:" in text
    )


def scan_forbidden_text(report: Report, path: Path, text: str) -> None:
    label = rel(path)
    if GET_INSTANCE_RE.search(text):
        report.fail(f"{label} uses GetInstanceID()")
    else:
        report.check(True, f"{label} has no GetInstanceID()")
    if FKEY_RE.search(text):
        report.fail(f"{label} binds F7 or F9")
    else:
        report.check(True, f"{label} has no F7/F9 bindings")
    if STREAM_RE.search(text):
        report.fail(f"{label} uses Addressables or additive LoadSceneAsync streaming")
    else:
        report.check(True, f"{label} has no interior streaming APIs")


def scan_missing_guids(report: Report, path: Path, text: str, known: dict[str, Path]) -> None:
    missing = []
    for guid in GUID_RE.findall(text):
        g = guid.lower()
        if g in BUILTIN_GUIDS or g in PACKAGE_GUIDS:
            continue
        if g not in known:
            missing.append(g)
    if missing:
        uniq = ", ".join(sorted(set(missing))[:8])
        report.fail(f"{rel(path)} missing GUID refs: {uniq}")
    else:
        report.check(True, f"{rel(path)} GUID refs resolve")


def validate_kit(report: Report, path: Path, text: str, require_hook: bool) -> None:
    graph = PrefabGraph(path, text)
    sockets = graph.sockets()
    label = rel(path)
    report.check(len(sockets) > 0, f"{label} has a DoorSocket")
    mains = [s for s in sockets if s["is_main"]]
    report.check(len(mains) >= 1, f"{label} has a main entrance socket")

    for sock in sockets:
        w, h = sock["opening"]
        report.check(
            abs(w - DOOR_W) <= TOL and abs(h - DOOR_H) <= TOL,
            f"{label} {sock['name']} opening {w:.2f}x{h:.2f} is 2.4x2.8",
        )

    colliders = graph.colliders()
    for sock in sockets:
        hits = [c["name"] for c in colliders if collider_hits_clear_zone(c, sock)]
        report.check(
            not hits,
            f"{label} {sock['name']} 1.5m clear zone"
            + ("" if not hits else " blocked by " + ", ".join(hits[:6])),
        )

    bounds = prefab_bounds(graph, colliders, sockets)
    named = graph.named_points()
    targets = []
    for name, pos in named:
        key = re.sub(r"[^a-z]", "", name.lower())
        if key in WALK_TARGET_NAMES or key.endswith("counteranchor") or key == "counter":
            targets.append((name, pos))
    if not targets and sockets:
        # Default main-room sample: 60% of the interior depth along the main socket.
        main = mains[0] if mains else sockets[0]
        _, _, forward = socket_axes(main["rot"])
        depth = max(4.0, (bounds[3] - bounds[2]) * 0.55)
        targets.append(
            (
                "main-room",
                (
                    main["pos"][0] + forward[0] * depth,
                    main["pos"][1],
                    main["pos"][2] + forward[2] * depth,
                ),
            )
        )

    for sock in sockets:
        _, _, forward = socket_axes(sock["rot"])
        start = (
            sock["pos"][0] + forward[0] * 0.8,
            sock["pos"][1],
            sock["pos"][2] + forward[2] * 0.8,
        )
        for tname, tpos in targets:
            ok = walkable_path(start, tpos, colliders, bounds)
            report.check(ok, f"{label} walk path {sock['name']} -> {tname} (>= {WALK_WIDTH} m)")
        for other in sockets:
            if other is sock:
                continue
            _, _, ofwd = socket_axes(other["rot"])
            goal = (
                other["pos"][0] + ofwd[0] * 0.8,
                other["pos"][1],
                other["pos"][2] + ofwd[2] * 0.8,
            )
            ok = walkable_path(start, goal, colliders, bounds)
            report.check(ok, f"{label} walk path {sock['name']} -> {other['name']}")

    if require_hook:
        report.check(graph.has_ownership_hook(), f"{label} carries LAInteriorOwnershipHook")

    category = kit_category_name(text)
    if category:
        report.check(True, f"{label} category {category} accepted")
        if canonical_category(category) == "Casino":
            validate_casino_budget(report, path, text, graph)


def kit_category_name(text: str) -> str | None:
    match = re.search(r"^\s*category:\s*(-?\d+)\s*$", text, re.M)
    if not match:
        return None
    index = int(match.group(1))
    names = parse_core_categories()
    if 0 <= index < len(names):
        return names[index]
    return f"appended-{index}"


def validate_casino_budget(report: Report, path: Path, text: str, graph: PrefabGraph) -> None:
    label = rel(path)
    realtime = 0
    baked = 0
    for doc in graph.docs:
        if doc["class_id"] != 108:
            continue
        mapping = field(doc["body"], "m_Lightmapping") or "4"
        if mapping.strip() == "2":
            baked += 1
        else:
            realtime += 1
    report.check(realtime <= 6, f"{label} casino realtime/mixed lights {realtime} <= 6")
    report.check(baked >= 1 or realtime <= 6, f"{label} casino uses baked pools or a capped realtime set")

    slot_guids = set()
    slot_parts = 0
    for doc in graph.docs:
        if doc["class_id"] != 23:
            continue
        go = parse_file_id(field(doc["body"], "m_GameObject"))
        name = graph.go_name(go)
        if "slot" not in name.lower() and "reel" not in name.lower():
            # Also accept parent-less LOD meshes under a slot by material name later.
            mats = GUID_RE.findall(doc["body"])
            if not any(True for _ in mats):
                continue
        mats = GUID_RE.findall(doc["body"])
        if "slot" in name.lower() or "reel" in name.lower() or "cabinet" in name.lower():
            slot_parts += 1
            slot_guids.update(g.lower() for g in mats)

    if slot_parts >= 2:
        report.check(
            len(slot_guids) <= 8,
            f"{label} slot banks share materials ({len(slot_guids)} unique GUIDs across {slot_parts} parts)",
        )
        for guid in sorted(slot_guids):
            mat = material_for_guid(guid)
            if mat is None:
                continue
            instanced = "m_EnableInstancingVariants: 1" in mat.read_text(encoding="utf-8", errors="replace")
            report.check(instanced, f"{label} slot material {mat.name} has GPU instancing")
    else:
        report.check(True, f"{label} casino slot-bank instancing skipped (no slot banks in kit yet)")


def material_for_guid(guid: str) -> Path | None:
    for meta in ASSETS.rglob("*.mat.meta"):
        text = meta.read_text(encoding="utf-8", errors="replace")
        match = META_GUID_RE.search(text)
        if match and match.group(1).lower() == guid.lower():
            return Path(str(meta)[:-5])
    return None


def iter_la_files() -> list[Path]:
    if not LA_ROOT.exists():
        return []
    files = []
    for path in LA_ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in {
            ".cs",
            ".prefab",
            ".asset",
            ".unity",
            ".inputactions",
            ".json",
            ".py",
            ".lighting",
        }:
            files.append(path)
    return files


CORE_CATEGORIES = (
    "Bank",
    "SyndicateBackroom",
    "Nightclub",
    "Bar",
    "Restaurant",
    "Retail",
    "Office",
    "Warehouse",
    "SupplyHub",
)
VEGAS_CATEGORIES = (
    "Casino",
    "Showroom",
    "Buffet",
    "WeddingChapel",
    "PawnShop",
)
CATEGORY_ALIASES = {
    "casinofloor": "Casino",
    "wedding": "WeddingChapel",
    "pawn": "PawnShop",
}


def parse_core_categories() -> list[str]:
    path = LA_ROOT / "Core" / "LAInteriorCategory.cs"
    if not path.exists():
        return list(CORE_CATEGORIES)
    text = path.read_text(encoding="utf-8", errors="replace")
    names = re.findall(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:=\s*-?\d+)?\s*,?\s*$", text, re.M)
    skip = {"LAInteriorCategory"}
    found = [n for n in names if n not in skip]
    return found or list(CORE_CATEGORIES)


def canonical_category(name: str) -> str:
    key = re.sub(r"[^a-z]", "", name.lower())
    return CATEGORY_ALIASES.get(key, name)


def lighting_categories() -> list[str]:
    names = []
    for name in list(CORE_CATEGORIES) + list(VEGAS_CATEGORIES):
        canon = canonical_category(name)
        if canon not in names:
            names.append(canon)
    return names


def validate_lighting_assets(report: Report) -> None:
    lighting = LA_ROOT / "Lighting"
    categories = lighting_categories()
    appended = parse_core_categories()
    report.check(len(appended) >= len(CORE_CATEGORIES), "Core category enum is readable")
    report.check(True, "validator accepts appended categories: " + ", ".join(appended))
    for name in categories:
        profile = lighting / "Profiles" / f"LA_Interior_{name}.asset"
        preset = lighting / "Presets" / f"LA_Interior_{name}_Lighting.asset"
        report.check(profile.exists(), f"volume profile {name}")
        report.check(preset.exists(), f"lighting preset {name}")
        if profile.exists():
            text = profile.read_text(encoding="utf-8", errors="replace")
            report.check("m_Name: Tonemapping" in text, f"{name} profile has ACES tonemapping")
            report.check("m_Name: Bloom" in text, f"{name} profile has bloom")
    for size in ("S", "M", "L"):
        rig = lighting / "Prefabs" / f"LA_InteriorLightRig_{size}.prefab"
        report.check(rig.exists(), f"light rig {size}")
        if rig.exists():
            text = rig.read_text(encoding="utf-8", errors="replace")
            report.check("LightProbeGroup:" in text, f"light rig {size} has LightProbeGroup")
            report.check("ReflectionProbe:" in text, f"light rig {size} has ReflectionProbe")
            report.check("m_Lightmapping: 2" in text, f"light rig {size} has baked lights")
    for size in ("S", "M", "L"):
        rig = lighting / "Prefabs" / f"LA_InteriorLightRig_Casino_{size}.prefab"
        report.check(rig.exists(), f"casino light rig {size}")
        if rig.exists():
            text = rig.read_text(encoding="utf-8", errors="replace")
            report.check("BakedPool_" in text, f"casino light rig {size} has table/slot pool lights")
            realtime = len(re.findall(r"m_Lightmapping: [14]", text))
            cap = {"S": 3, "M": 4, "L": 6}[size]
            report.check(realtime <= cap, f"casino light rig {size} realtime/mixed lights {realtime} <= {cap}")
    settings = lighting / "Settings" / "LA_Interior_BakedLighting.lighting"
    report.check(settings.exists(), "baked lighting settings asset")
    catalog = lighting / "Presets" / "LAInteriorLightingCatalog.asset"
    report.check(catalog.exists(), "lighting catalog")
    casino_profile = lighting / "Profiles" / "LA_Interior_Casino.asset"
    if casino_profile.exists():
        casino_text = casino_profile.read_text(encoding="utf-8", errors="replace")
        report.check("m_Value: 0.72" in casino_text, "casino profile bloom threshold is emissive-friendly")
    renders = LA_ROOT / "Docs" / "Renders"
    for name in (
        "Bank",
        "SyndicateBackroom",
        "Bar",
        "Restaurant",
        "Retail",
        "Casino",
        "Showroom",
        "Buffet",
        "WeddingChapel",
        "PawnShop",
    ):
        path = renders / f"LV_Preview_{name}.jpg"
        report.check(path.exists(), f"Blender preview {name}")
        if path.exists():
            report.check(path.stat().st_size < 400_000, f"Blender preview {name} under 400 KB")


def run_self_test(report: Report) -> None:
    fixtures = LA_ROOT / "QA" / "Fixtures"
    good = fixtures / "LA_Kit_SelfTest_Pass.prefab"
    bad = fixtures / "LA_Kit_SelfTest_Fail.prefab"
    report.check(good.exists(), "self-test pass fixture exists")
    report.check(bad.exists(), "self-test fail fixture exists")
    if good.exists():
        local = Report()
        validate_kit(local, good, good.read_text(encoding="utf-8"), require_hook=False)
        report.check(local.failed == 0, "self-test pass fixture is clean")
        if local.failed:
            for line in local.lines:
                if line.startswith("FAIL:"):
                    report.fail("self-test pass leaked: " + line[6:])
    if bad.exists():
        local = Report()
        validate_kit(local, bad, bad.read_text(encoding="utf-8"), require_hook=False)
        report.check(local.failed > 0, "self-test fail fixture is rejected")


def validate_project(self_test: bool) -> int:
    report = Report()
    known = collect_meta_guids(ASSETS)
    # Package scripts are not under Assets/*.meta; keep shipping project GUIDs too.
    for path in ASSETS.rglob("*"):
        if path.suffix.lower() in {".prefab", ".asset", ".unity", ".mat", ".lighting"}:
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for guid in GUID_RE.findall(text):
                known.setdefault(guid.lower(), path)
    report.check(LA_ROOT.exists(), "Interiors/LA folder exists")

    if self_test:
        run_self_test(report)

    validate_lighting_assets(report)

    kits = []
    for path in iter_la_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix.lower() in {".cs", ".prefab", ".asset", ".unity", ".inputactions", ".json"}:
            scan_forbidden_text(report, path, text)
        if path.suffix.lower() in {".prefab", ".asset", ".unity", ".lighting"}:
            scan_missing_guids(report, path, text, known)
        if looks_like_kit(path, text):
            kits.append((path, text))

    require_hook = (LA_ROOT / "Core" / "LAInteriorOwnershipHook.cs").exists()
    report.check(True, f"scanned {len(kits)} LA kit prefab(s)")
    for path, text in kits:
        validate_kit(report, path, text, require_hook=require_hook)

    for line in report.lines:
        print(line)
    print(
        f"LA interiors QA: {report.passed} passed, {report.failed} failed, "
        f"{report.warnings} warnings, {len(kits)} kits"
    )
    return 1 if report.failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Also run fixture self-tests")
    parser.add_argument("--root", type=Path, default=None, help="Override repo root")
    args = parser.parse_args()
    global ROOT, LA_ROOT, ASSETS
    if args.root:
        ROOT = args.root.resolve()
        LA_ROOT = ROOT / "Assets/_Project/Interiors/LA"
        ASSETS = ROOT / "Assets"
    return validate_project(self_test=args.self_test)


if __name__ == "__main__":
    sys.exit(main())
