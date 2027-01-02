#!/usr/bin/env python3
"""Validate LA nightlife interior kits: doorway, clear zone, sockets, walk paths, GUID refs."""
from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..", ".."))
NIGHTLIFE = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Nightlife")
PREFAB_DIR = os.path.join(NIGHTLIFE, "Prefabs")
ASSETS = os.path.join(ROOT, "Assets")

DOOR_W = 2.4
DOOR_H = 2.8
CLEAR_W = 2.4
CLEAR_D = 1.5
WALK = 1.2
SIZES = {"S": (6.0, 8.0), "M": (10.0, 14.0), "L": (16.0, 24.0)}

GUID_RE = re.compile(r"guid: ([0-9a-f]{32})")
FILEID_GUID_RE = re.compile(r"guid: ([0-9a-f]{32})")


def load_project_guids() -> Dict[str, str]:
    found = {}
    for dirpath, _, files in os.walk(ASSETS):
        for name in files:
            if not name.endswith(".meta"):
                continue
            path = os.path.join(dirpath, name)
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.startswith("guid:"):
                            found[line.split(":", 1)[1].strip()] = path
                            break
            except OSError:
                continue
    # Built-in Unity assets
    found["0000000000000000e000000000000000"] = "builtin"
    found["0000000000000000f000000000000000"] = "builtin-extra"
    return found


def parse_prefab(path: str) -> dict:
    text = open(path, encoding="utf-8").read()
    objects = {}
    current = None
    kind = None
    buf: List[str] = []

    def flush():
        if current is None:
            return
        objects[current] = {"kind": kind, "text": "\n".join(buf)}

    for line in text.splitlines():
        m = re.match(r"--- !u!(\d+) &(-?\d+)", line)
        if m:
            flush()
            kind = int(m.group(1))
            current = int(m.group(2))
            buf = [line]
        elif current is not None:
            buf.append(line)
    flush()
    return {"text": text, "objects": objects}


def field_vec3(block: str, key: str) -> Optional[Tuple[float, float, float]]:
    m = re.search(rf"{key}: \{{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}}", block)
    if not m:
        return None
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def field_file(block: str, key: str) -> Optional[int]:
    m = re.search(rf"{key}: \{{fileID: (-?\d+)", block)
    return int(m.group(1)) if m else None


def children_of(block: str) -> List[int]:
    if "m_Children: []" in block:
        return []
    ids = []
    in_children = False
    for line in block.splitlines():
        if line.startswith("  m_Children:"):
            in_children = True
            continue
        if in_children:
            m = re.match(r"  - \{fileID: (-?\d+)\}", line)
            if m:
                ids.append(int(m.group(1)))
            else:
                break
    return ids


def go_name(objects, go_id: int) -> str:
    obj = objects.get(go_id)
    if not obj:
        return "?"
    m = re.search(r"m_Name: (.*)", obj["text"])
    return m.group(1).strip() if m else "?"


def collect_nodes(parsed: dict) -> List[dict]:
    objects = parsed["objects"]
    transforms = {i: o for i, o in objects.items() if o["kind"] == 4}
    # map transform -> gameobject
    nodes = []
    parent = {}
    local = {}
    names = {}
    scales = {}
    yaws = {}
    for tid, obj in transforms.items():
        text = obj["text"]
        if "stripped" in text.splitlines()[0]:
            continue
        go = field_file(text, "m_GameObject")
        father = field_file(text, "m_Father") or 0
        pos = field_vec3(text, "m_LocalPosition") or (0, 0, 0)
        scl = field_vec3(text, "m_LocalScale") or (1, 1, 1)
        parent[tid] = father
        local[tid] = pos
        scales[tid] = scl
        names[tid] = go_name(objects, go) if go else "?"
        ym = re.search(r"m_LocalEulerAnglesHint: \{x: [-\d.]+, y: ([-\d.]+)", text)
        yaws[tid] = float(ym.group(1)) if ym else 0.0
        nodes.append(tid)

    def world(tid: int) -> Tuple[float, float, float]:
        x = y = z = 0.0
        yaw = 0.0
        chain = []
        cur = tid
        seen = set()
        while cur and cur in local and cur not in seen:
            seen.add(cur)
            chain.append(cur)
            cur = parent.get(cur, 0)
        for c in reversed(chain):
            px, py, pz = local[c]
            rad = yaw * 3.141592653589793 / 180.0
            import math
            wx = px * math.cos(rad) + pz * math.sin(rad)
            wz = -px * math.sin(rad) + pz * math.cos(rad)
            x += wx
            y += py
            z += wz
            yaw += yaws.get(c, 0.0)
        return x, y, z

    result = []
    colliders = {field_file(o["text"], "m_GameObject") for o in objects.values() if o["kind"] == 65}
    for tid in nodes:
        go = field_file(transforms[tid]["text"], "m_GameObject")
        wx, wy, wz = world(tid)
        sx, sy, sz = scales[tid]
        result.append(
            {
                "name": names[tid],
                "tid": tid,
                "go": go,
                "pos": (wx, wy, wz),
                "scale": (sx, sy, sz),
                "collider": go in colliders,
                "yaw": yaws.get(tid, 0.0),
            }
        )
    return result


def aabb_of(node: dict) -> Tuple[float, float, float, float, float, float]:
    x, y, z = node["pos"]
    sx, sy, sz = node["scale"]
    yaw = abs(node.get("yaw", 0.0)) % 180.0
    if 45.0 < yaw < 135.0:
        sx, sz = sz, sx
    hx, hy, hz = abs(sx) * 0.5, abs(sy) * 0.5, abs(sz) * 0.5
    return x - hx, x + hx, y - hy, y + hy, z - hz, z + hz


def overlaps_clear(node: dict) -> bool:
    if not node["collider"]:
        return False
    if node["name"] == "Floor":
        return False
    minx, maxx, miny, maxy, minz, maxz = aabb_of(node)
    # Clear zone inside main door: x [-1.2,1.2], z [0,1.5], y [0.12, 2.8]
    eps = 0.03
    if maxx <= -CLEAR_W * 0.5 + eps or minx >= CLEAR_W * 0.5 - eps:
        return False
    if maxz <= 0.0 + eps or minz >= CLEAR_D - eps:
        return False
    if maxy < 0.12 or miny > DOOR_H:
        return False
    return True


def overlaps_back_clear(node: dict, back_x: float, depth: float) -> bool:
    if not node["collider"] or node["name"] == "Floor":
        return False
    minx, maxx, miny, maxy, minz, maxz = aabb_of(node)
    eps = 0.03
    if maxx <= back_x - CLEAR_W * 0.5 + eps or minx >= back_x + CLEAR_W * 0.5 - eps:
        return False
    if maxz <= depth - CLEAR_D + eps or minz >= depth - eps:
        return False
    if maxy < 0.12 or miny > DOOR_H:
        return False
    return True


def walk_grid(nodes: List[dict], w: float, d: float, cell: float = 0.2):
    nx = int(w / cell) + 1
    nz = int(d / cell) + 1
    blocked = [[False] * nz for _ in range(nx)]
    inflate = WALK * 0.5

    def mark(minx, maxx, minz, maxz):
        x0 = max(0, int((minx - inflate + w * 0.5) / cell))
        x1 = min(nx - 1, int((maxx + inflate + w * 0.5) / cell))
        z0 = max(0, int((minz - inflate) / cell))
        z1 = min(nz - 1, int((maxz + inflate) / cell))
        for ix in range(x0, x1 + 1):
            for iz in range(z0, z1 + 1):
                blocked[ix][iz] = True

    for n in nodes:
        if not n["collider"] or n["name"] == "Floor":
            continue
        # Ignore high mezzanine / ceiling-ish colliders
        minx, maxx, miny, maxy, minz, maxz = aabb_of(n)
        if miny > 2.2:
            continue
        mark(minx, maxx, minz, maxz)
    return blocked, cell, nx, nz


def cell_of(x, z, w, cell, nx, nz):
    ix = int((x + w * 0.5) / cell)
    iz = int(z / cell)
    ix = max(0, min(nx - 1, ix))
    iz = max(0, min(nz - 1, iz))
    return ix, iz


def reachable(blocked, start, goal) -> bool:
    from collections import deque

    nx, nz = len(blocked), len(blocked[0])
    sx, sz = start
    gx, gz = goal
    if blocked[sx][sz]:
        # allow start if nearby free
        found = False
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                x, z = sx + dx, sz + dz
                if 0 <= x < nx and 0 <= z < nz and not blocked[x][z]:
                    sx, sz = x, z
                    found = True
                    break
            if found:
                break
        if not found:
            return False
    q = deque([(sx, sz)])
    seen = {(sx, sz)}
    while q:
        x, z = q.popleft()
        if abs(x - gx) <= 2 and abs(z - gz) <= 2:
            return True
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx_, nz_ = x + dx, z + dz
            if 0 <= nx_ < nx and 0 <= nz_ < nz and not blocked[nx_][nz_] and (nx_, nz_) not in seen:
                seen.add((nx_, nz_))
                q.append((nx_, nz_))
    return False


def straight_clear(nodes: List[dict], start, goal) -> bool:
    ax, _, az = start
    bx, _, bz = goal
    dx, dz = bx - ax, bz - az
    dist = (dx * dx + dz * dz) ** 0.5
    if dist < 0.01:
        return True
    dirx, dirz = dx / dist, dz / dist
    rx, rz = -dirz, dirx
    samples = max(2, int(dist / 0.25) + 1)
    blockers = []
    for n in nodes:
        if not n["collider"]:
            continue
        nm = n["name"].lower()
        if "floor" in nm or "threshold" in nm or "carpet" in nm:
            continue
        blockers.append(n)
    for s in range(1, samples):
        t = s / float(samples)
        px, pz = ax + dx * t, az + dz * t
        for ox, oz in ((0.0, 0.0), (rx * 0.6, rz * 0.6), (-rx * 0.6, -rz * 0.6)):
            x, z = px + ox, pz + oz
            for n in blockers:
                minx, maxx, miny, maxy, minz, maxz = aabb_of(n)
                if minx <= x <= maxx and minz <= z <= maxz and miny <= 0.9 <= maxy:
                    return False
    return True


def validate_prefab(path: str, guids: Dict[str, str], core_required: bool) -> List[str]:
    errors = []
    name = os.path.splitext(os.path.basename(path))[0]
    parsed = parse_prefab(path)
    text = parsed["text"]

    refs = set(GUID_RE.findall(text))
    missing = [g for g in refs if g not in guids]
    if missing:
        errors.append(f"{name}: missing GUID refs {missing[:8]}")

    if "m_Name: DoorSocket\n" not in text and "m_Name: DoorSocket\r" not in text:
        # YAML uses m_Name: DoorSocket
        if not re.search(r"m_Name: DoorSocket$", text, re.M):
            errors.append(f"{name}: missing child named DoorSocket")
    if not re.search(r"m_Name: DoorSocket_Back$", text, re.M):
        errors.append(f"{name}: missing secondary DoorSocket_Back")

    if core_required:
        if "LAInteriorDoorSocket" not in text and "openingSize:" not in text:
            errors.append(f"{name}: DoorSocket component missing")
        if "openingSize: {x: 2.4, y: 2.8}" not in text:
            errors.append(f"{name}: openingSize is not 2.4 x 2.8")
        if "isMainEntrance: 1" not in text:
            errors.append(f"{name}: main entrance socket missing")
        if "LAInteriorOwnershipHook" not in text and "leasePerDay:" not in text:
            errors.append(f"{name}: LAInteriorOwnershipHook missing")

    # Size from name
    m = re.search(r"_(S|M|L)_", name)
    if not m:
        errors.append(f"{name}: cannot parse size")
        return errors
    size = m.group(1)
    w, d = SIZES[size]
    back_x = 0.0

    nodes = collect_nodes(parsed)
    names = {n["name"] for n in nodes}
    if "DoorSocket" not in names:
        errors.append(f"{name}: DoorSocket transform missing")
    else:
        sock = next(n for n in nodes if n["name"] == "DoorSocket")
        if abs(sock["pos"][0]) > 0.01 or abs(sock["pos"][1]) > 0.01 or abs(sock["pos"][2]) > 0.01:
            errors.append(f"{name}: DoorSocket not at floor-center of doorway {sock['pos']}")

    # Front opening: Wall_Front_L/R inner faces should leave 2.4 m
    front_l = next((n for n in nodes if n["name"] == "Wall_Front_L"), None)
    front_r = next((n for n in nodes if n["name"] == "Wall_Front_R"), None)
    header = next((n for n in nodes if n["name"] == "Wall_Front_Header"), None)
    if not front_l or not front_r or not header:
        errors.append(f"{name}: front doorway wall pieces missing")
    else:
        gap = (front_r["pos"][0] - front_r["scale"][0] * 0.5) - (front_l["pos"][0] + front_l["scale"][0] * 0.5)
        if abs(gap - DOOR_W) > 0.05:
            errors.append(f"{name}: doorway width {gap:.3f} != 2.4")
        header_bottom = header["pos"][1] - header["scale"][1] * 0.5
        if abs(header_bottom - DOOR_H) > 0.08:
            errors.append(f"{name}: doorway height {header_bottom:.3f} != 2.8")

    for n in nodes:
        if overlaps_clear(n):
            errors.append(f"{name}: collider '{n['name']}' enters main clear zone")
        if overlaps_back_clear(n, back_x, d):
            errors.append(f"{name}: collider '{n['name']}' enters back-door clear zone")

    blocked, cell, nx, nz = walk_grid(nodes, w, d)
    start = cell_of(0.0, 0.75, w, cell, nx, nz)
    # main room / counter targets
    if "Nightclub" in name:
        goals = [
            ("bar", cell_of(0.0, 3.2, w, cell, nx, nz)),
            ("dance", cell_of(0.0, d * 0.55, w, cell, nx, nz)),
            ("back", cell_of(back_x, d - 0.75, w, cell, nx, nz)),
        ]
        required = ["DanceFloor", "DJ_Booth", "CoatCheck_Counter", "Bar_Body", "Restroom_Sign", "CounterAnchor"]
    else:
        goals = [
            ("bar", cell_of(0.0, 3.2, w, cell, nx, nz)),
            ("pool", cell_of(0.7, {"S": 5.55, "M": 9.2, "L": 15.2}[size] - 1.4, w, cell, nx, nz)),
            ("back", cell_of(back_x, d - 0.75, w, cell, nx, nz)),
        ]
        required = ["LongBar_Body", "PoolTable", "Jukebox", "Office_Desk", "CounterAnchor"]
        if "Fremont" in name:
            required.append("CanopyVault")
        if "Sports" in name:
            required.append("TV_Wall_A")
    for req in required:
        if req not in names:
            errors.append(f"{name}: missing required prop {req}")
    if "Nightclub" in name and size == "L" and "Mezzanine_Floor_L" not in names:
        errors.append(f"{name}: L nightclub missing mezzanine")
    if "Nightclub" in name and size == "L" and "DayclubPool" not in names:
        errors.append(f"{name}: L nightclub missing dayclub pool terrace")
    for label, goal in goals:
        if not reachable(blocked, start, goal):
            errors.append(f"{name}: no 1.2 m walk path from door to {label}")

    # Core validator uses a straight 1.2 m corridor, not a bent path.
    main = next((n for n in nodes if n["name"] == "DoorSocket"), None)
    back = next((n for n in nodes if n["name"] == "DoorSocket_Back"), None)
    counter = next((n for n in nodes if n["name"] == "CounterAnchor"), None)
    if main and back and not straight_clear(nodes, main["pos"], back["pos"]):
        errors.append(f"{name}: Core straight path from DoorSocket to DoorSocket_Back is blocked")
    if main and counter and not straight_clear(nodes, main["pos"], counter["pos"]):
        errors.append(f"{name}: Core straight path from DoorSocket to CounterAnchor is blocked")

    # Realtime light cap
    realtime = len(re.findall(r"m_Lightmapping: 4", text))
    if realtime > 4:
        errors.append(f"{name}: {realtime} realtime lights exceeds cap of 4")
    if "LODGroup:" not in text:
        errors.append(f"{name}: no LOD groups on props")
    if "ReflectionProbe:" not in text:
        errors.append(f"{name}: missing ReflectionProbe")
    if "LightProbeGroup:" not in text:
        errors.append(f"{name}: missing LightProbeGroup")
    if "Baseboard_L" not in names or "Crown_L" not in names:
        errors.append(f"{name}: missing architectural trim")
    for req in ("Look_0", "Look_1", "Look_2", "WindowCard", "StreetMarquee", "HostStand", "StreetSignText"):
        if req not in names:
            errors.append(f"{name}: missing quality-pass node {req}")
    if "LANightlifeLookRandomizer" not in text:
        errors.append(f"{name}: missing LANightlifeLookRandomizer")
    if "TextMesh:" not in text:
        errors.append(f"{name}: missing street signage TextMesh")
    if "m_StaticEditorFlags: 23" not in text:
        errors.append(f"{name}: static batching flags missing")
    return errors


def validate_kits(core_required: bool) -> List[str]:
    errors = []
    kit_dir = os.path.join(NIGHTLIFE, "Kits")
    expected = []
    for size in ("S", "M", "L"):
        for variant in ("Strip", "Mega"):
            expected.append(f"LA_Nightclub_{size}_{variant}")
        for variant in ("Fremont", "Lounge", "Sports"):
            expected.append(f"LA_Bar_{size}_{variant}")
    for name in expected:
        prefab = os.path.join(PREFAB_DIR, name + ".prefab")
        kit = os.path.join(kit_dir, name + ".asset")
        if not os.path.isfile(prefab):
            errors.append(f"missing prefab {name}")
        if not os.path.isfile(kit):
            errors.append(f"missing kit asset {name}")
        elif core_required:
            body = open(kit, encoding="utf-8").read()
            if "guid: 00000000000000000000000000000000" in body:
                errors.append(f"{name}: kit asset still has placeholder Core script GUID")
            if "mapMarkers:" not in body or "- N" not in body:
                errors.append(f"{name}: kit missing N map marker")
    return errors


def main() -> int:
    core_kit = os.path.join(ROOT, "Assets/_Project/Interiors/LA/Core/LAInteriorKit.cs")
    core_required = os.path.isfile(core_kit)
    guids = load_project_guids()
    errors: List[str] = []
    errors.extend(validate_kits(core_required))
    if os.path.isdir(PREFAB_DIR):
        for fn in sorted(os.listdir(PREFAB_DIR)):
            if fn.endswith(".prefab"):
                errors.extend(validate_prefab(os.path.join(PREFAB_DIR, fn), guids, core_required))
    else:
        errors.append("prefab folder missing")

    if errors:
        print("NIGHTLIFE VALIDATION FAILED")
        for e in errors:
            print(" -", e)
        return 1
    print("NIGHTLIFE VALIDATION PASSED")
    print(f" core_required={core_required} prefabs={len([f for f in os.listdir(PREFAB_DIR) if f.endswith('.prefab')])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
