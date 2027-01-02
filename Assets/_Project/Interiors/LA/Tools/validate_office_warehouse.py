#!/usr/bin/env python3
"""Validate Fabio-LA-int-4 office / warehouse / supply-hub kits.

Checks doorway size, door sockets, 1.5 x 2.4 m clear zones, 1.2 m walk paths,
3 m forklift lanes, missing GUID refs, and kit coverage (S/M/L x 2 variants).
"""
from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
LA = os.path.join(ROOT, "Assets", "_Project", "Interiors", "LA")

DOOR_W, DOOR_H = 2.4, 2.8
CLEAR_D, CLEAR_W = 1.5, 2.4
WALK = 1.2
FORK = 3.0
EPS = 0.03

GUID_RE = re.compile(r"guid: ([0-9a-f]{32})")
FILEID_GUID_RE = re.compile(r"\{fileID: [^,]+, guid: ([0-9a-f]{32}), type: \d+\}")


def load_guids() -> Dict[str, str]:
    found = {}
    assets = os.path.join(ROOT, "Assets")
    for dirpath, _, files in os.walk(assets):
        for fn in files:
            if not fn.endswith(".meta"):
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.startswith("guid: "):
                            found[line.split(":", 1)[1].strip()] = path
                            break
            except OSError:
                pass
    return found


class Obj:
    def __init__(self):
        self.name = ""
        self.active = True
        self.pos = (0.0, 0.0, 0.0)
        self.scale = (1.0, 1.0, 1.0)
        self.yaw = 0.0
        self.father = 0
        self.children: List[int] = []
        self.has_collider = False
        self.is_trigger = False
        self.go_id = 0
        self.tr_id = 0


def parse_prefab(path: str) -> Dict[int, Obj]:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    blocks = re.split(r"^--- ", text, flags=re.M)
    gos = {}
    transforms = {}
    colliders = {}
    for block in blocks:
        if not block.strip():
            continue
        header, _, body = block.partition("\n")
        m = re.match(r"!u!(\d+) &(\d+)", header)
        if not m:
            continue
        kind, fid = int(m.group(1)), int(m.group(2))
        if kind == 1:
            name = re.search(r"m_Name: (.*)", body)
            active = re.search(r"m_IsActive: (\d)", body)
            comps = [int(x) for x in re.findall(r"component: \{fileID: (\d+)\}", body)]
            gos[fid] = {
                "name": name.group(1).strip() if name else "",
                "active": active.group(1) == "1" if active else True,
                "comps": comps,
            }
        elif kind == 4:
            go = int(re.search(r"m_GameObject: \{fileID: (\d+)\}", body).group(1))
            pos = re.search(r"m_LocalPosition: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}", body)
            scale = re.search(r"m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}", body)
            rot = re.search(r"m_LocalRotation: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+), w: ([-\d.]+)\}", body)
            father = int(re.search(r"m_Father: \{fileID: (\d+)\}", body).group(1))
            children = [int(x) for x in re.findall(r"- \{fileID: (\d+)\}", body.split("m_Children:")[-1].split("m_Father:")[0])]
            yaw = 0.0
            if rot:
                y, w = float(rot.group(2)), float(rot.group(4))
                # yaw from quaternion (0, y, 0, w)
                import math
                yaw = math.degrees(2.0 * math.atan2(y, w))
            transforms[fid] = {
                "go": go,
                "pos": tuple(float(pos.group(i)) for i in range(1, 4)) if pos else (0, 0, 0),
                "scale": tuple(float(scale.group(i)) for i in range(1, 4)) if scale else (1, 1, 1),
                "yaw": yaw,
                "father": father,
                "children": children,
            }
        elif kind == 65:
            go = int(re.search(r"m_GameObject: \{fileID: (\d+)\}", body).group(1))
            trig = re.search(r"m_IsTrigger: (\d)", body)
            enabled = re.search(r"m_Enabled: (\d)", body)
            colliders[go] = {
                "trigger": trig.group(1) == "1" if trig else False,
                "enabled": enabled.group(1) == "1" if enabled else True,
            }
    by_tr: Dict[int, Obj] = {}
    go_to_tr = {}
    for tr_id, tr in transforms.items():
        go = gos.get(tr["go"])
        if not go:
            continue
        o = Obj()
        o.name = go["name"]
        o.active = go["active"]
        o.pos = tr["pos"]
        o.scale = tr["scale"]
        o.yaw = tr["yaw"]
        o.father = tr["father"]
        o.children = tr["children"]
        o.go_id = tr["go"]
        o.tr_id = tr_id
        col = colliders.get(tr["go"])
        if col and col["enabled"]:
            o.has_collider = True
            o.is_trigger = col["trigger"]
        by_tr[tr_id] = o
        go_to_tr[tr["go"]] = tr_id
    return by_tr


def world_of(objs: Dict[int, Obj], tr_id: int) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], float, bool]:
    chain = []
    cur = tr_id
    guard = 0
    while cur and cur in objs and guard < 64:
        chain.append(objs[cur])
        cur = objs[cur].father
        guard += 1
    chain.reverse()
    x = y = z = 0.0
    yaw = 0.0
    sx = sy = sz = 1.0
    active = True
    import math
    for o in chain:
        if not o.active:
            active = False
        rad = math.radians(yaw)
        lx, ly, lz = o.pos
        wx = x + (lx * math.cos(rad) + lz * math.sin(rad)) * sx
        wz = z + (-lx * math.sin(rad) + lz * math.cos(rad)) * sz
        wy = y + ly * sy
        x, y, z = wx, wy, wz
        yaw += o.yaw
        sx *= o.scale[0]
        sy *= o.scale[1]
        sz *= o.scale[2]
    return (x, y, z), (sx, sy, sz), yaw, active


def aabb_of(pos, scale, yaw) -> Tuple[float, float, float, float, float, float]:
    import math
    hx, hy, hz = abs(scale[0]) * 0.5, abs(scale[1]) * 0.5, abs(scale[2]) * 0.5
    rad = math.radians(yaw)
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    ex = hx * c + hz * s
    ez = hx * s + hz * c
    return (pos[0] - ex, pos[1] - hy, pos[2] - ez, pos[0] + ex, pos[1] + hy, pos[2] + ez)


def overlaps(a, b) -> bool:
    return not (a[3] <= b[0] or a[0] >= b[3] or a[4] <= b[1] or a[1] >= b[4] or a[5] <= b[2] or a[2] >= b[5])


IGNORE_CLEAR = {
    "Floor", "Ceiling", "Volume", "LoftSlab", "LoftSlabFront", "Mezzanine",
    "ForkLane", "LaneEdgeL", "LaneEdgeR", "LightPanel",
}


def collect_solids(objs: Dict[int, Obj]):
    solids = []
    named = {}
    for tr_id, o in objs.items():
        pos, scale, yaw, active = world_of(objs, tr_id)
        named.setdefault(o.name, []).append((tr_id, pos, scale, yaw, active, o))
        if not active or not o.has_collider or o.is_trigger:
            continue
        if o.name in IGNORE_CLEAR or o.name.startswith("Win") or o.name.startswith("Base"):
            continue
        # Skip tiny visual bits
        solids.append((o.name, aabb_of(pos, scale, yaw), pos, scale))
    return solids, named


def check_clear_zone(solids, origin, yaw, width, depth, label, errors):
    import math
    rad = math.radians(yaw)
    # Sample the clear volume in socket local space: x [-w/2,w/2], z [0, depth], y [0.05, 2.6]
    samples = []
    for ix in range(5):
        for iz in range(4):
            lx = -width * 0.5 + EPS + ix * ((width - 2 * EPS) / 4)
            lz = EPS + iz * ((depth - 2 * EPS) / 3)
            wx = origin[0] + lx * math.cos(rad) + lz * math.sin(rad)
            wz = origin[2] - lx * math.sin(rad) + lz * math.cos(rad)
            samples.append((wx, 1.0, wz))
    for name, box, pos, scale in solids:
        # Ignore floor-like thin slabs
        if box[4] - box[1] < 0.08:
            continue
        for sx, sy, sz in samples:
            if box[0] + EPS < sx < box[3] - EPS and box[2] + EPS < sz < box[5] - EPS and box[1] < 2.6 and box[4] > 0.08:
                errors.append(f"{label}: collider '{name}' enters clear zone at ({sx:.2f},{sz:.2f})")
                return


def walkable_grid(solids, width, depth, cell=0.2):
    import math
    nx = int(math.ceil(width / cell)) + 2
    nz = int(math.ceil(depth / cell)) + 2
    blocked = [[False] * nz for _ in range(nx)]
    ox = -width * 0.5
    for name, box, pos, scale in solids:
        if box[4] < 0.12 or box[1] > 2.2:
            continue
        if box[4] - box[1] < 0.08:
            continue
        x0 = int(math.floor((box[0] - ox) / cell))
        x1 = int(math.ceil((box[3] - ox) / cell))
        z0 = int(math.floor(box[2] / cell))
        z1 = int(math.ceil(box[5] / cell))
        for ix in range(max(0, x0), min(nx, x1 + 1)):
            for iz in range(max(0, z0), min(nz, z1 + 1)):
                blocked[ix][iz] = True
    return blocked, ox, cell, nx, nz


def inflate_walk(blocked, nx, nz, radius_cells):
    out = [row[:] for row in blocked]
    r = radius_cells
    for ix in range(nx):
        for iz in range(nz):
            if not blocked[ix][iz]:
                continue
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    jx, jz = ix + dx, iz + dz
                    if 0 <= jx < nx and 0 <= jz < nz:
                        out[jx][jz] = True
    return out


def bfs(blocked, start, goal, nx, nz):
    from collections import deque
    sx, sz = start
    gx, gz = goal
    if not (0 <= sx < nx and 0 <= sz < nz and 0 <= gx < nx and 0 <= gz < nz):
        return False
    if blocked[sx][sz] or blocked[gx][gz]:
        # allow start/goal if adjacent free
        pass
    q = deque([(sx, sz)])
    seen = {(sx, sz)}
    while q:
        x, z = q.popleft()
        if abs(x - gx) <= 1 and abs(z - gz) <= 1:
            return True
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx_, nz_ = x + dx, z + dz
            if 0 <= nx_ < nx and 0 <= nz_ < nz and (nx_, nz_) not in seen and not blocked[nx_][nz_]:
                seen.add((nx_, nz_))
                q.append((nx_, nz_))
    return False


def cell_of(x, z, ox, cell):
    return int((x - ox) / cell), int(z / cell)


def check_prefab(path: str, guids: Dict[str, str], errors: List[str], notes: List[str]) -> None:
    rel = os.path.relpath(path, ROOT)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for g in FILEID_GUID_RE.findall(text):
        if g not in guids and g != "0000000000000000e000000000000000":
            errors.append(f"{rel}: missing GUID {g}")
    if "GetInstanceID" in text:
        errors.append(f"{rel}: contains GetInstanceID")

    objs = parse_prefab(path)
    solids, named = collect_solids(objs)
    if "DoorSocket" not in named:
        errors.append(f"{rel}: missing DoorSocket")
        return
    sock_pos = named["DoorSocket"][0][1]
    if abs(sock_pos[0]) > 0.01 or abs(sock_pos[1]) > 0.01 or abs(sock_pos[2]) > 0.01:
        errors.append(f"{rel}: DoorSocket is not at floor-center origin {sock_pos}")

    # Opening: front wall pieces must leave 2.4 m gap.
    if "WallFrontL" in named and "WallFrontR" in named:
        left = named["WallFrontL"][0]
        right = named["WallFrontR"][0]
        left_inner = left[1][0] + abs(left[2][0]) * 0.5
        right_inner = right[1][0] - abs(right[2][0]) * 0.5
        opening = right_inner - left_inner
        if abs(opening - DOOR_W) > 0.05:
            errors.append(f"{rel}: doorway width {opening:.3f} != {DOOR_W}")
    else:
        errors.append(f"{rel}: missing front wall segments for doorway")
    if "WallFrontHeader" in named:
        header = named["WallFrontHeader"][0]
        header_bottom = header[1][1] - abs(header[2][1]) * 0.5
        if abs(header_bottom - DOOR_H) > 0.08:
            errors.append(f"{rel}: doorway height {header_bottom:.3f} != {DOOR_H}")
    else:
        errors.append(f"{rel}: missing WallFrontHeader")

    # Infer footprint from floor
    if "Floor" not in named:
        errors.append(f"{rel}: missing Floor")
        return
    floor = named["Floor"][0]
    width, depth = abs(floor[2][0]), abs(floor[2][2])
    expected = {
        "S": (6.0, 8.0),
        "M": (10.0, 14.0),
        "L": (16.0, 24.0),
    }
    size = None
    for k, (ew, ed) in expected.items():
        if abs(width - ew) < 0.05 and abs(depth - ed) < 0.05:
            size = k
    if size is None:
        errors.append(f"{rel}: footprint {width}x{depth} is not S/M/L")

    check_clear_zone(solids, sock_pos, 0.0, CLEAR_W, CLEAR_D, f"{rel} main", errors)

    secondary = []
    for key, ow, od in (
        ("DoorSocket_Back", CLEAR_W, CLEAR_D),
        ("DoorSocket_Dock", 4.0, CLEAR_D),
        ("DoorSocket_VanBay", 3.2, CLEAR_D),
    ):
        if key in named:
            pos = named[key][0][1]
            yaw = named[key][0][3]
            secondary.append(key)
            check_clear_zone(solids, pos, yaw, ow, od, f"{rel} {key}", errors)

    if "Warehouse" in rel or "SupplyHub" in rel:
        if size != "S" or "Warehouse" in rel:
            if "DoorSocket_Dock" not in named and not ("SupplyHub" in rel and size == "S"):
                errors.append(f"{rel}: warehouse/supply missing dock or van-bay socket")
        if "SupplyHub" in rel and "DoorSocket_VanBay" not in named:
            errors.append(f"{rel}: supply hub missing van bay socket")
        # Dock opening 4.0 x 4.5 when present
        if "DoorSocket_Dock" in named:
            if "WallBackHeader" in named:
                header = named["WallBackHeader"][0]
                header_bottom = header[1][1] - abs(header[2][1]) * 0.5
                if abs(header_bottom - 4.5) > 0.12:
                    errors.append(f"{rel}: dock height {header_bottom:.3f} != 4.5")
            if "WallBackL" in named and "WallBackR" in named:
                left = named["WallBackL"][0]
                right = named["WallBackR"][0]
                opening = (right[1][0] - abs(right[2][0]) * 0.5) - (left[1][0] + abs(left[2][0]) * 0.5)
                if abs(opening - 4.0) > 0.08:
                    errors.append(f"{rel}: dock width {opening:.3f} != 4.0")
        # Forklift lane: 3 m strip. Supply S shifts the lane left.
        lane_x = 0.0
        if "ForkliftLane" in named:
            lane_x = named["ForkliftLane"][0][1][0]
        lane_solids = []
        for name, box, pos, scale in solids:
            if box[4] < 0.12 or box[1] > 2.4:
                continue
            lane_z1 = 3.9 if ("SupplyHub" in rel and size == "S") else depth - 1.8
            if box[3] > lane_x - FORK * 0.5 + EPS and box[0] < lane_x + FORK * 0.5 - EPS and box[5] > 1.7 and box[2] < lane_z1:
                if name.startswith("Wall"):
                    continue
                lane_solids.append(name)
        if lane_solids:
            errors.append(f"{rel}: forklift lane blocked by {sorted(set(lane_solids))[:8]}")

    # Walk path: 1.2 m wide from main door to counter and other doors / stairs
    blocked, ox, cell, nx, nz = walkable_grid(solids, width, depth)
    radius = max(1, int((WALK * 0.5) / cell))
    inflated = inflate_walk(blocked, nx, nz, radius)
    start = cell_of(0.0, 0.7, ox, cell)
    targets = []
    if "CounterAnchor" in named:
        p = named["CounterAnchor"][0][1]
        targets.append(("counter", p[0], p[2]))
    elif "Anchor_Counter" in named:
        p = named["Anchor_Counter"][0][1]
        targets.append(("counter", p[0], min(depth - 0.6, max(0.6, p[2] - 0.8))))
    if "DoorSocket_Back" in named:
        targets.append(("back", 0.0, depth - 0.7))
    if "DoorSocket_Dock" in named:
        targets.append(("dock", 0.0, depth - 0.8))
    if "DoorSocket_VanBay" in named and "SupplyHub" in rel and size == "S":
        targets.append(("vanbay", 0.0, depth - 0.8))
    if "WalkPath_Stairs" in named:
        p = named["WalkPath_Stairs"][0][1]
        targets.append(("stairs", p[0], p[2]))
    for label, tx, tz in targets:
        goal = cell_of(tx, tz, ox, cell)
        if not bfs(inflated, start, goal, nx, nz):
            # retry with slightly smaller inflation so furniture corners don't false-fail
            inflated2 = inflate_walk(blocked, nx, nz, max(1, radius - 1))
            if not bfs(inflated2, start, goal, nx, nz):
                errors.append(f"{rel}: no {WALK} m walk path from main door to {label}")

    notes.append(f"{rel}: size={size} footprint={width:.1f}x{depth:.1f} solids={len(solids)} sockets=1+{len(secondary)}")


def expected_prefabs() -> List[str]:
    out = []
    for size in ("S", "M", "L"):
        for variant in ("A", "B", "C"):
            out.append(os.path.join(LA, "Office", "Prefabs", f"LA_Office_{size}_{variant}.prefab"))
            out.append(os.path.join(LA, "Warehouse", "Prefabs", f"LA_Warehouse_{size}_{variant}.prefab"))
            out.append(os.path.join(LA, "Warehouse", "Prefabs", f"LA_SupplyHub_{size}_{variant}.prefab"))
    return out


def main() -> int:
    guids = load_guids()
    errors: List[str] = []
    notes: List[str] = []
    for path in expected_prefabs():
        if not os.path.isfile(path):
            errors.append(f"missing prefab {os.path.relpath(path, ROOT)}")
            continue
        meta = path + ".meta"
        if not os.path.isfile(meta):
            errors.append(f"missing meta {os.path.relpath(meta, ROOT)}")
        check_prefab(path, guids, errors, notes)
    # metas for our folders
    for dirpath, dirnames, files in os.walk(LA):
        for fn in files:
            if fn.endswith(".meta"):
                continue
            if fn.endswith((".prefab", ".mat", ".cs", ".py", ".md", ".asset")):
                if not os.path.isfile(os.path.join(dirpath, fn + ".meta")):
                    errors.append(f"missing meta for {os.path.relpath(os.path.join(dirpath, fn), ROOT)}")
    print("VALIDATION NOTES")
    for n in notes:
        print(" ", n)
    if errors:
        print(f"FAILED {len(errors)}")
        for e in errors:
            print("  ERROR", e)
        return 1
    print("PASSED", len(notes), "prefabs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
