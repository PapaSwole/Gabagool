#!/usr/bin/env python3
"""Validate LA interior kit YAML: doorway, clear zone, sockets, walk path, GUIDs."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
LA = ROOT / "Assets/_Project/Interiors/LA"
ASSETS = ROOT / "Assets"

DOOR_W = 2.4
DOOR_H = 2.8
CLEAR_D = 1.5
CLEAR_W = 2.4
WALK_W = 1.2
EPS = 0.03

GUID_RE = re.compile(r"guid: ([0-9a-f]{32})")


def load_guid_index() -> dict[str, Path]:
    index = {}
    for meta in ASSETS.rglob("*.meta"):
        text = meta.read_text(errors="ignore")
        m = re.search(r"^guid: ([0-9a-f]{32})", text, re.M)
        if m:
            index[m.group(1)] = meta
    return index


def parse_prefab(path: Path) -> dict:
    text = path.read_text()
    objects = {}
    blocks = re.split(r"--- !u!", text)[1:]
    for block in blocks:
        header, _, body = block.partition("\n")
        m = re.match(r"(\d+) &(-?\d+)", header)
        if not m:
            continue
        kind = int(m.group(1))
        fid = int(m.group(2))
        objects[fid] = {"kind": kind, "body": body, "stripped": "stripped" in header}

    gos = {}
    transforms = {}
    colliders = []
    sockets = []
    hooks = []
    names = {}

    for fid, obj in objects.items():
        body = obj["body"]
        if obj["kind"] == 1:
            name_m = re.search(r"m_Name: (.+)", body)
            name = name_m.group(1).strip() if name_m else ""
            comps = [int(x) for x in re.findall(r"component: \{fileID: (-?\d+)\}", body)]
            gos[fid] = {"name": name, "comps": comps}
            names[fid] = name
        elif obj["kind"] == 4 and not obj["stripped"]:
            go = int(re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body).group(1))
            pos = re.search(r"m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}", body)
            rot = re.search(r"m_LocalRotation: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+), w: ([-\d.eE]+)\}", body)
            scale = re.search(r"m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}", body)
            father = int(re.search(r"m_Father: \{fileID: (-?\d+)\}", body).group(1))
            transforms[fid] = {
                "go": go,
                "pos": tuple(float(pos.group(i)) for i in range(1, 4)),
                "rot": tuple(float(rot.group(i)) for i in range(1, 5)),
                "scale": tuple(float(scale.group(i)) for i in range(1, 4)),
                "father": father,
            }
        elif obj["kind"] == 65:
            go = int(re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body).group(1))
            enabled = "m_Enabled: 1" in body
            colliders.append({"go": go, "enabled": enabled})
        elif obj["kind"] == 114:
            go_m = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body)
            go = int(go_m.group(1)) if go_m else 0
            if "openingSize:" in body:
                size = re.search(r"openingSize: \{x: ([-\d.]+), y: ([-\d.]+)\}", body)
                main = re.search(r"isMainEntrance: (\d)", body)
                sockets.append(
                    {
                        "go": go,
                        "size": (float(size.group(1)), float(size.group(2))) if size else (0, 0),
                        "main": main.group(1) == "1" if main else False,
                    }
                )
            if "leasePerDay:" in body:
                hooks.append({"go": go})

    go_to_tr = {tr["go"]: fid for fid, tr in transforms.items()}
    return {
        "text": text,
        "gos": gos,
        "transforms": transforms,
        "go_to_tr": go_to_tr,
        "colliders": colliders,
        "sockets": sockets,
        "hooks": hooks,
        "names": names,
    }


def world_pose(parsed: dict, tr_id: int) -> tuple[tuple[float, float, float], tuple[float, float, float, float], tuple[float, float, float]]:
    chain = []
    current = tr_id
    guard = 0
    while current and current in parsed["transforms"] and guard < 64:
        chain.append(parsed["transforms"][current])
        current = parsed["transforms"][current]["father"]
        guard += 1
    chain.reverse()
    pos = [0.0, 0.0, 0.0]
    rot = (0.0, 0.0, 0.0, 1.0)
    scale = [1.0, 1.0, 1.0]
    for node in chain:
        lp = node["pos"]
        # yaw-only parent rotation is enough for these kits
        yaw = 2.0 * math.atan2(rot[1], rot[3])
        cy, sy = math.cos(yaw), math.sin(yaw)
        wx = pos[0] + (lp[0] * scale[0]) * cy + (lp[2] * scale[2]) * sy
        wz = pos[2] + -(lp[0] * scale[0]) * sy + (lp[2] * scale[2]) * cy
        wy = pos[1] + lp[1] * scale[1]
        pos = [wx, wy, wz]
        rot = quat_mul(rot, node["rot"])
        scale = [scale[0] * node["scale"][0], scale[1] * node["scale"][1], scale[2] * node["scale"][2]]
    return tuple(pos), rot, tuple(scale)


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def collider_aabb(parsed: dict, go: int):
    tr_id = parsed["go_to_tr"].get(go)
    if tr_id is None:
        return None
    pos, rot, scale = world_pose(parsed, tr_id)
    hx, hy, hz = abs(scale[0]) * 0.5, abs(scale[1]) * 0.5, abs(scale[2]) * 0.5
    # Conservative AABB for yawed boxes.
    yaw = 2.0 * math.atan2(rot[1], rot[3])
    c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
    ex = hx * c + hz * s
    ez = hx * s + hz * c
    return {
        "min": (pos[0] - ex, pos[1] - hy, pos[2] - ez),
        "max": (pos[0] + ex, pos[1] + hy, pos[2] + ez),
        "name": parsed["gos"].get(go, {}).get("name", ""),
        "pos": pos,
    }


def is_walk_surface(name: str) -> bool:
    n = name.lower()
    return "floor" in n or "threshold" in n or "carpet" in n or "rug" in n


def overlaps_clear(aabb, socket_pos, forward, right) -> bool:
    corners = []
    mn, mx = aabb["min"], aabb["max"]
    for x in (mn[0], mx[0]):
        for y in (mn[1], mx[1]):
            for z in (mn[2], mx[2]):
                corners.append((x, y, z))
    alongs, sides, ys = [], [], []
    for c in corners:
        d = (c[0] - socket_pos[0], c[1] - socket_pos[1], c[2] - socket_pos[2])
        alongs.append(d[0] * forward[0] + d[1] * forward[1] + d[2] * forward[2])
        sides.append(d[0] * right[0] + d[1] * right[1] + d[2] * right[2])
        ys.append(c[1])
    along_hit = max(alongs) > 0.02 and min(alongs) < CLEAR_D - 0.02
    side_hit = max(sides) > -CLEAR_W * 0.5 + 0.02 and min(sides) < CLEAR_W * 0.5 - 0.02
    height_hit = max(ys) > 0.05 and min(ys) < DOOR_H
    return along_hit and side_hit and height_hit


def socket_axes(rot):
    yaw = 2.0 * math.atan2(rot[1], rot[3])
    forward = (math.sin(yaw), 0.0, math.cos(yaw))
    right = (math.cos(yaw), 0.0, -math.sin(yaw))
    return forward, right


def point_blocked(point, aabbs) -> bool:
    for box in aabbs:
        mn, mx = box["min"], box["max"]
        if mn[0] <= point[0] <= mx[0] and mn[1] <= point[1] <= mx[1] and mn[2] <= point[2] <= mx[2]:
            return True
    return False


def has_walk_path(aabbs, start, end) -> bool:
    dx = end[0] - start[0]
    dz = end[2] - start[2]
    dist = math.hypot(dx, dz)
    if dist < 0.05:
        return True
    dirx, dirz = dx / dist, dz / dist
    rx, rz = dirz, -dirx
    half = WALK_W * 0.5
    samples = max(3, int(dist / 0.25))
    for i in range(1, samples):
        t = i / samples
        px = start[0] + dx * t
        pz = start[2] + dz * t
        py = 0.9
        for ox, oz in ((0.0, 0.0), (rx * half, rz * half), (-rx * half, -rz * half)):
            if point_blocked((px + ox, py, pz + oz), aabbs):
                return False
    return True


def find_named(parsed, name: str):
    for go, info in parsed["gos"].items():
        if info["name"] == name:
            tr = parsed["go_to_tr"].get(go)
            if tr:
                pos, rot, scale = world_pose(parsed, tr)
                return pos
    return None


def validate_prefab(path: Path, guid_index: dict[str, Path]) -> list[str]:
    errors = []
    parsed = parse_prefab(path)
    rel = path.relative_to(ROOT).as_posix()

    if not parsed["hooks"]:
        errors.append(f"{rel}: missing LAInteriorOwnershipHook")
    if not parsed["sockets"]:
        errors.append(f"{rel}: missing DoorSocket")
        return errors

    mains = [s for s in parsed["sockets"] if s["main"]]
    if len(mains) != 1:
        errors.append(f"{rel}: expected 1 main socket, found {len(mains)}")
    for sock in parsed["sockets"]:
        name = parsed["gos"].get(sock["go"], {}).get("name", "?")
        if sock["main"] and name != "DoorSocket":
            errors.append(f"{rel}: main socket must be named DoorSocket, got {name}")
        if abs(sock["size"][0] - DOOR_W) > EPS or abs(sock["size"][1] - DOOR_H) > EPS:
            errors.append(f"{rel}: {name} openingSize {sock['size']} != (2.4, 2.8)")

    aabbs = []
    for col in parsed["colliders"]:
        if not col["enabled"]:
            continue
        box = collider_aabb(parsed, col["go"])
        if box is None:
            continue
        if is_walk_surface(box["name"]):
            continue
        aabbs.append(box)

    socket_world = []
    for sock in parsed["sockets"]:
        tr = parsed["go_to_tr"].get(sock["go"])
        pos, rot, _ = world_pose(parsed, tr)
        forward, right = socket_axes(rot)
        socket_world.append((sock, pos, forward, right))
        for box in aabbs:
            if overlaps_clear(box, pos, forward, right):
                errors.append(f"{rel}: collider '{box['name']}' enters clear zone of {parsed['gos'][sock['go']]['name']}")

    main = next((s for s in socket_world if s[0]["main"]), None)
    counter = find_named(parsed, "CounterAnchor")
    if main and counter:
        if not has_walk_path(aabbs, main[1], counter):
            errors.append(f"{rel}: no 1.2 m walk path from main door to CounterAnchor")
    elif main:
        errors.append(f"{rel}: missing CounterAnchor")

    if main:
        for sock, pos, forward, right in socket_world:
            if sock["main"]:
                continue
            # Path to a point just inside the secondary door.
            target = (pos[0] + forward[0] * 0.8, 0.0, pos[2] + forward[2] * 0.8)
            if not has_walk_path(aabbs, main[1], target):
                errors.append(
                    f"{rel}: no 1.2 m walk path from main door to {parsed['gos'][sock['go']]['name']}"
                )

    for guid in set(GUID_RE.findall(parsed["text"])):
        if guid == "0000000000000000e000000000000000":
            continue
        if guid not in guid_index:
            errors.append(f"{rel}: missing GUID {guid}")

    return errors


def validate_registry(guid_index: dict[str, Path]) -> list[str]:
    errors = []
    path = LA / "Core" / "LAInteriorRegistry.asset"
    if not path.exists():
        return ["Missing Core/LAInteriorRegistry.asset"]
    text = path.read_text()
    kits = re.findall(r"guid: ([0-9a-f]{32})", text)
    kit_guids = [g for g in kits if g != re.search(r"m_Script: \{fileID: 11500000, guid: ([0-9a-f]{32})", text).group(1)]
    if len(kit_guids) < 12:
        errors.append(f"Registry has {len(kit_guids)} kit refs; expected at least 12")
    for guid in kit_guids:
        if guid not in guid_index:
            errors.append(f"Registry references missing kit GUID {guid}")
    return errors


def main() -> int:
    guid_index = load_guid_index()
    errors = []
    errors.extend(validate_registry(guid_index))
    prefabs = sorted((LA / "Bank" / "Prefabs").glob("*.prefab")) + sorted((LA / "Syndicate" / "Prefabs").glob("*.prefab"))
    if len(prefabs) < 12:
        errors.append(f"Expected 12 kit prefabs, found {len(prefabs)}")
    for prefab in prefabs:
        errors.extend(validate_prefab(prefab, guid_index))

    # Coverage
    for category, folder in (("Bank", "Bank"), ("Syndicate", "Syndicate")):
        for size in ("S", "M", "L"):
            variants = list((LA / folder / "Prefabs").glob(f"*_{size}_*.prefab"))
            if len(variants) < 2:
                errors.append(f"{category} {size} has {len(variants)} variants")

    if errors:
        print(f"FAILED {len(errors)} error(s)")
        for e in errors:
            print(" -", e)
        return 1
    print(f"OK validated {len(prefabs)} kit prefabs, registry, GUIDs, sockets, clear zones, walk paths")
    return 0


if __name__ == "__main__":
    sys.exit(main())
