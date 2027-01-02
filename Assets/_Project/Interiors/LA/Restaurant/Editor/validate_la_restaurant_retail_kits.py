#!/usr/bin/env python3
"""Validate LA restaurant + retail interior kits.

Checks doorway size markers, 1.5 x 2.4 m clear zones, 1.2 m walk paths,
DoorSocket children, ownership hook data, and missing GUID references.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/agent/repos/Gabagool")
LA = ROOT / "Assets/_Project/Interiors/LA"
CATALOG = Path(__file__).with_name("kit_catalog.json")

DOOR_W, DOOR_H = 2.4, 2.8
CLEAR_D, CLEAR_W = 1.5, 2.4
PATH_W = 1.2
SIZES = {"S": (6.0, 8.0), "M": (10.0, 14.0), "L": (16.0, 24.0)}


def load_guid_index():
    index = {}
    for dirpath, _, files in os.walk(ROOT / "Assets"):
        for fn in files:
            if not fn.endswith(".meta"):
                continue
            path = Path(dirpath) / fn
            try:
                text = path.read_text(errors="ignore")
            except OSError:
                continue
            m = re.search(r"^guid: ([0-9a-f]{32})", text, re.M)
            if m:
                index[m.group(1)] = str(path.relative_to(ROOT))
    return index


def parse_prefab(path: Path):
    text = path.read_text()
    gos = {}
    transforms = {}
    colliders = []
    sockets = []
    names = {}
    guid_refs = set(re.findall(r"guid: ([0-9a-f]{32})", text))
    guid_refs.discard("0000000000000000e000000000000000")

    blocks = re.split(r"^--- ", text, flags=re.M)
    go_by_comp = {}
    for block in blocks:
        if not block.strip():
            continue
        header, _, body = block.partition("\n")
        m = re.match(r"!u!(\d+) &(-?\d+)", header.strip())
        if not m:
            continue
        typ, fid = int(m.group(1)), int(m.group(2))
        if typ == 1:
            name = re.search(r"m_Name: (.+)", body)
            gos[fid] = name.group(1).strip() if name else "?"
            for c in re.findall(r"component: \{fileID: (-?\d+)\}", body):
                go_by_comp[int(c)] = fid
        elif typ == 4:
            go = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body)
            pos = re.search(r"m_LocalPosition: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}", body)
            rot = re.search(r"m_LocalRotation: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+), w: ([-\d.]+)\}", body)
            scale = re.search(r"m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}", body)
            father = re.search(r"m_Father: \{fileID: (-?\d+)\}", body)
            children = [int(x) for x in re.findall(r"- \{fileID: (-?\d+)\}", body.split("m_Children:")[-1].split("m_Father:")[0])] if "m_Children:" in body else []
            transforms[fid] = {
                "go": int(go.group(1)) if go else 0,
                "pos": tuple(float(x) for x in pos.groups()) if pos else (0, 0, 0),
                "rot": tuple(float(x) for x in rot.groups()) if rot else (0, 0, 0, 1),
                "scale": tuple(float(x) for x in scale.groups()) if scale else (1, 1, 1),
                "father": int(father.group(1)) if father else 0,
                "children": children,
            }
        elif typ == 65:
            go = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body)
            size = re.search(r"m_Size: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}", body)
            center = re.search(r"m_Center: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}", body)
            enabled = re.search(r"m_Enabled: (\d)", body)
            trigger = re.search(r"m_IsTrigger: (\d)", body)
            if enabled and enabled.group(1) == "0":
                continue
            if trigger and trigger.group(1) == "1":
                continue
            colliders.append({
                "go": int(go.group(1)) if go else 0,
                "size": tuple(float(x) for x in size.groups()) if size else (1, 1, 1),
                "center": tuple(float(x) for x in center.groups()) if center else (0, 0, 0),
            })
        elif typ == 114:
            go = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body)
            opening = re.search(r"openingSize: \{x: ([-\d.]+), y: ([-\d.]+)\}", body)
            main = re.search(r"isMainEntrance: (\d)", body)
            if opening:
                sockets.append({
                    "go": int(go.group(1)) if go else 0,
                    "opening": (float(opening.group(1)), float(opening.group(2))),
                    "main": main.group(1) == "1" if main else False,
                })

    names = gos
    go_to_tr = {t["go"]: fid for fid, t in transforms.items() if t["go"]}
    return {
        "text": text,
        "gos": gos,
        "transforms": transforms,
        "colliders": colliders,
        "sockets": sockets,
        "guid_refs": guid_refs,
        "go_to_tr": go_to_tr,
        "names": names,
    }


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
    # t = 2 * cross(q.xyz, v)
    tx = 2 * (y * vz - z * vy)
    ty = 2 * (z * vx - x * vz)
    tz = 2 * (x * vy - y * vx)
    return (
        vx + w * tx + (y * tz - z * ty),
        vy + w * ty + (z * tx - x * tz),
        vz + w * tz + (x * ty - y * tx),
    )


def world_pose(tr_id, transforms):
    chain = []
    cur = tr_id
    seen = set()
    while cur and cur in transforms and cur not in seen:
        seen.add(cur)
        chain.append(transforms[cur])
        cur = transforms[cur]["father"]
    pos = (0.0, 0.0, 0.0)
    rot = (0.0, 0.0, 0.0, 1.0)
    scale = (1.0, 1.0, 1.0)
    for node in reversed(chain):
        lp = node["pos"]
        ls = node["scale"]
        scaled = (lp[0] * scale[0], lp[1] * scale[1], lp[2] * scale[2])
        rp = quat_rotate(rot, scaled)
        pos = (pos[0] + rp[0], pos[1] + rp[1], pos[2] + rp[2])
        rot = quat_mul(rot, node["rot"])
        scale = (scale[0] * ls[0], scale[1] * ls[1], scale[2] * ls[2])
    return pos, rot, scale


def collider_aabb(col, data):
    tr = data["go_to_tr"].get(col["go"])
    if not tr:
        return None
    pos, rot, scale = world_pose(tr, data["transforms"])
    cx, cy, cz = col["center"]
    sx, sy, sz = col["size"]
    hx, hy, hz = abs(sx * scale[0]) * 0.5, abs(sy * scale[1]) * 0.5, abs(sz * scale[2]) * 0.5
    local_center = (cx * scale[0], cy * scale[1], cz * scale[2])
    wc = quat_rotate(rot, local_center)
    center = (pos[0] + wc[0], pos[1] + wc[1], pos[2] + wc[2])
    # Conservative AABB from rotated extents
    axes = [(hx, 0, 0), (0, hy, 0), (0, 0, hz)]
    corners = []
    for ax in (-1, 1):
        for ay in (-1, 1):
            for az in (-1, 1):
                local = (ax * hx, ay * hy, az * hz)
                r = quat_rotate(rot, local)
                corners.append((center[0] + r[0], center[1] + r[1], center[2] + r[2]))
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    zs = [c[2] for c in corners]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def overlaps_xz(aabb, xmin, xmax, zmin, zmax, ymin=0.05, ymax=2.6):
    if aabb[4] < ymin or aabb[1] > ymax:
        return False
    # Touching a door jamb is allowed; only real overlap counts.
    eps = 0.03
    if aabb[3] <= xmin + eps or aabb[0] >= xmax - eps:
        return False
    if aabb[5] <= zmin + eps or aabb[2] >= zmax - eps:
        return False
    return True


def find_named(data, name):
    for fid, n in data["gos"].items():
        if n == name:
            return fid
    return None


def socket_pose(data, name):
    go = find_named(data, name)
    if go is None:
        return None
    tr = data["go_to_tr"].get(go)
    if not tr:
        return None
    pos, rot, scale = world_pose(tr, data["transforms"])
    forward = quat_rotate(rot, (0, 0, 1))
    return pos, forward


def walkable(aabbs, width, depth, start, goal, radius=0.6):
    step = 0.2
    nx = int(math.ceil(width / step)) + 1
    nz = int(math.ceil(depth / step)) + 1
    blocked = [[False] * nz for _ in range(nx)]
    hw = width * 0.5
    for ix in range(nx):
        for iz in range(nz):
            x = -hw + ix * step
            z = iz * step
            if x < -hw + 0.15 or x > hw - 0.15 or z < 0.05 or z > depth - 0.05:
                blocked[ix][iz] = True
                continue
            for a in aabbs:
                # ignore floor-like thin slabs
                if a[4] - a[1] < 0.12 and a[4] < 0.15:
                    continue
                if a[1] > 2.2:
                    continue
                if overlaps_xz(a, x - radius, x + radius, z - radius, z + radius, 0.08, 2.1):
                    blocked[ix][iz] = True
                    break

    def cell(pt):
        ix = int(round((pt[0] + hw) / step))
        iz = int(round(pt[2] / step))
        ix = max(0, min(nx - 1, ix))
        iz = max(0, min(nz - 1, iz))
        return ix, iz

    s = cell(start)
    g = cell(goal)
    # snap start/goal to nearest free cell
    def nearest_free(c):
        if not blocked[c[0]][c[1]]:
            return c
        for r in range(1, 12):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    x, z = c[0] + dx, c[1] + dz
                    if 0 <= x < nx and 0 <= z < nz and not blocked[x][z]:
                        return (x, z)
        return c

    s = nearest_free(s)
    g = nearest_free(g)
    if blocked[s[0]][s[1]] or blocked[g[0]][g[1]]:
        return False
    from collections import deque
    q = deque([s])
    seen = {s}
    while q:
        x, z = q.popleft()
        if (x, z) == g:
            return True
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx_, nz_ = x + dx, z + dz
            if 0 <= nx_ < nx and 0 <= nz_ < nz and (nx_, nz_) not in seen and not blocked[nx_][nz_]:
                seen.add((nx_, nz_))
                q.append((nx_, nz_))
    return False


def validate_one(info, guid_index, require_core):
    errors = []
    path = ROOT / info["prefab"]
    if not path.exists():
        return [f"missing prefab {info['prefab']}"]
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        errors.append("missing prefab .meta")
    data = parse_prefab(path)
    width, depth = SIZES[info["size"]]

    for g in sorted(data["guid_refs"]):
        if g not in guid_index:
            errors.append(f"missing GUID {g}")

    main = socket_pose(data, "DoorSocket")
    back = socket_pose(data, "DoorSocket_Back")
    if not main:
        errors.append("missing DoorSocket")
    else:
        pos, fwd = main
        if abs(pos[0]) > 0.05 or abs(pos[1]) > 0.05 or abs(pos[2]) > 0.05:
            errors.append(f"main DoorSocket not at floor-center origin: {pos}")
        if fwd[2] < 0.9:
            errors.append(f"main DoorSocket +Z does not point into interior: {fwd}")
    if not back:
        errors.append("missing DoorSocket_Back")
    else:
        pos, fwd = back
        if abs(pos[2] - depth) > 0.08:
            errors.append(f"back DoorSocket not at back wall: {pos}")
        if fwd[2] > -0.9:
            errors.append(f"back DoorSocket +Z does not point into interior: {fwd}")

    if require_core:
        if len(data["sockets"]) < 2:
            errors.append("Core door socket components missing")
        for s in data["sockets"]:
            if abs(s["opening"][0] - DOOR_W) > 0.001 or abs(s["opening"][1] - DOOR_H) > 0.001:
                errors.append(f"opening size {s['opening']} != (2.4, 2.8)")
        if "LAInteriorOwnershipHook" not in data["text"] and "leasePerDay:" not in data["text"]:
            errors.append("ownership hook missing")
        if "businessId:" not in data["text"]:
            errors.append("businessId missing")

    aabbs = []
    named_aabbs = []
    for col in data["colliders"]:
        aabb = collider_aabb(col, data)
        if not aabb:
            continue
        aabbs.append(aabb)
        named_aabbs.append((data["gos"].get(col["go"], "?"), aabb))

    # Clear zones: ignore floor
    def check_clear(label, xmin, xmax, zmin, zmax):
        hits = []
        for name, aabb in named_aabbs:
            if name == "Floor" or name.endswith("Floor"):
                continue
            if aabb[4] - aabb[1] < 0.12 and aabb[4] < 0.15:
                continue
            if overlaps_xz(aabb, xmin, xmax, zmin, zmax):
                hits.append(name)
        if hits:
            errors.append(f"{label} clear zone blocked by {hits[:8]}")

    check_clear("main", -CLEAR_W * 0.5, CLEAR_W * 0.5, 0.0, CLEAR_D)
    check_clear("back", -CLEAR_W * 0.5, CLEAR_W * 0.5, depth - CLEAR_D, depth)

    # Walk paths
    start = (0.0, 0.0, 0.75)
    counter = (0.0, 0.0, min(depth * 0.42, depth - 3.4))
    back_pt = (0.0, 0.0, depth - 0.75)
    if not walkable(aabbs, width, depth, start, counter, PATH_W * 0.5):
        errors.append("no 1.2 m walk path from main door to counter/main room")
    if not walkable(aabbs, width, depth, start, back_pt, PATH_W * 0.5):
        errors.append("no 1.2 m walk path from main door to back door")

    # Footprint sanity: shell walls near expected extents
    if "Wall_Left" not in data["gos"].values() or "Wall_Right" not in data["gos"].values():
        errors.append("shell walls missing")
    return errors


def main():
    require_core = "--require-core" in sys.argv
    if not CATALOG.exists():
        print("catalog missing; run generator first")
        return 2
    catalog = json.loads(CATALOG.read_text())
    guid_index = load_guid_index()
    expected = 36
    failures = 0
    print(f"validating {len(catalog)} kits (require_core={require_core})")
    if len(catalog) != expected:
        print(f"FAIL catalog count {len(catalog)} != {expected}")
        failures += 1
    kinds = defaultdict(int)
    for info in catalog:
        kinds[(info["category"], info["kind"], info["size"])] += 1
        errs = validate_one(info, guid_index, require_core)
        if errs:
            failures += 1
            print(f"FAIL {info['name']}")
            for e in errs:
                print("  -", e)
        else:
            print(f"OK   {info['name']}")
    for key, n in sorted(kinds.items()):
        if n < 2:
            print(f"FAIL {key} has {n} variants")
            failures += 1
    print("RESULT", "PASS" if failures == 0 else f"FAIL ({failures})")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
