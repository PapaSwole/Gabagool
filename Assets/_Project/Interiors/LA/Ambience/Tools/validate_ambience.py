#!/usr/bin/env python3
"""Validate LA interior ambience configs, prefabs, clearance, and GUID refs."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
AMB = ROOT / "Assets/_Project/Interiors/LA/Ambience"
LA = ROOT / "Assets/_Project/Interiors/LA"
ASSETS = ROOT / "Assets"

DOOR_W = 2.4
CLEAR_D = 1.5
CLEAR_W = 2.4
WALK_W = 1.2
BODY = 0.38
CATEGORIES = [
    "Bank",
    "SyndicateBackroom",
    "Nightclub",
    "Bar",
    "Restaurant",
    "Retail",
    "Office",
    "Warehouse",
    "SupplyHub",
    "Casino",
    "Showroom",
    "Buffet",
    "WeddingChapel",
    "PawnShop",
]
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
    for block in re.split(r"--- !u!", text)[1:]:
        header, _, body = block.partition("\n")
        m = re.match(r"(\d+) &(-?\d+)", header)
        if not m:
            continue
        objects[int(m.group(2))] = {"kind": int(m.group(1)), "body": body}

    gos, transforms, staff = {}, {}, []
    sockets = []
    for fid, obj in objects.items():
        body = obj["body"]
        if obj["kind"] == 1:
            name_m = re.search(r"m_Name: (.+)", body)
            gos[fid] = name_m.group(1).strip() if name_m else ""
        elif obj["kind"] == 4:
            go_m = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body)
            pos = re.search(
                r"m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
                body,
            )
            father_m = re.search(r"m_Father: \{fileID: (-?\d+)\}", body)
            if not go_m or not pos or not father_m:
                continue
            transforms[fid] = {
                "go": int(go_m.group(1)),
                "pos": tuple(float(pos.group(i)) for i in range(1, 4)),
                "father": int(father_m.group(1)),
            }
        elif obj["kind"] == 114:
            go_m = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body)
            go = int(go_m.group(1)) if go_m else 0
            if "role:" in body and "seedSalt:" in body:
                staff.append({"go": go})
            if "openingSize:" in body or "isMainEntrance:" in body:
                sockets.append({"go": go})
    go_to_tr = {tr["go"]: fid for fid, tr in transforms.items()}
    return {
        "text": text,
        "gos": gos,
        "transforms": transforms,
        "go_to_tr": go_to_tr,
        "staff": staff,
        "sockets": sockets,
    }


def world_pos(parsed: dict, tr_id: int) -> tuple[float, float, float]:
    chain = []
    current = tr_id
    guard = 0
    while current and current in parsed["transforms"] and guard < 64:
        chain.append(parsed["transforms"][current])
        current = parsed["transforms"][current]["father"]
        guard += 1
    chain.reverse()
    pos = [0.0, 0.0, 0.0]
    for node in chain:
        pos[0] += node["pos"][0]
        pos[1] += node["pos"][1]
        pos[2] += node["pos"][2]
    return pos[0], pos[1], pos[2]


def find_named(parsed: dict, name: str) -> list[tuple[float, float, float]]:
    found = []
    for go, go_name in parsed["gos"].items():
        if go_name == name or go_name.startswith(name):
            tr = parsed["go_to_tr"].get(go)
            if tr:
                found.append(world_pos(parsed, tr))
    return found


def forbidden(point, doors, room_center) -> bool:
    px, _, pz = point
    for dx, _, dz in doors:
        along = pz - dz
        side = px - dx
        if -0.05 - BODY <= along <= CLEAR_D + BODY and abs(side) <= CLEAR_W * 0.5 + BODY:
            return True
        path_len = max(CLEAR_D + 0.6, room_center[2] - dz)
        if -0.05 - BODY <= along <= path_len + BODY and abs(side) <= WALK_W * 0.5 + BODY:
            return True
    for i, a in enumerate(doors):
        for b in doors[i + 1 :]:
            vx, vz = b[0] - a[0], b[2] - a[2]
            length = math.hypot(vx, vz)
            if length < 0.4:
                continue
            ix, iz = vx / length, vz / length
            rx, rz = iz, -ix
            dx, dz = px - a[0], pz - a[2]
            along = dx * ix + dz * iz
            side = dx * rx + dz * rz
            if -BODY <= along <= length + BODY and abs(side) <= WALK_W * 0.5 + BODY:
                return True
    return False


def check_guids(path: Path, index: dict[str, Path], errors: list[str]) -> None:
    text = path.read_text()
    for guid in GUID_RE.findall(text):
        if guid == "0000000000000000e000000000000000":
            continue
        if guid not in index:
            errors.append(f"{path.relative_to(ROOT)}: missing GUID {guid}")


def main() -> int:
    errors: list[str] = []
    index = load_guid_index()

    for category in CATEGORIES:
        cfg = AMB / "Resources" / "LAInteriorAmbience" / f"{category}.asset"
        authored = AMB / "Configs" / f"LAInteriorAmbience_{category}.asset"
        if not cfg.exists():
            errors.append(f"missing runtime config {cfg.relative_to(ROOT)}")
        if not authored.exists():
            errors.append(f"missing authored config {authored.relative_to(ROOT)}")
        for path in (cfg, authored):
            if not path.exists():
                continue
            text = path.read_text()
            if "slotsS:" not in text or "slotsM:" not in text or "slotsL:" not in text:
                errors.append(f"{path.name}: missing S/M/L slots")
            if f"categoryName: {category}" not in text:
                errors.append(f"{path.name}: category mismatch")
            if category == "Casino":
                for needle in ("slot_win_jingle", "casino_chips", "casinoFloor: 1"):
                    if needle not in text:
                        errors.append(f"{path.name}: casino floor ambience missing {needle}")
            check_guids(path, index, errors)

    required_prefabs = [
        AMB / "Prefabs" / "LAInterior_CeilingFan.prefab",
        AMB / "Prefabs" / "LAInterior_NeonFlicker.prefab",
        AMB / "Prefabs" / "LAInterior_Register.prefab",
        AMB / "Prefabs" / "LAInterior_StaffPoint.prefab",
        AMB / "Fixtures" / "LAInterior_AmbienceFixture_M.prefab",
    ]
    for prefab in required_prefabs:
        if not prefab.exists():
            errors.append(f"missing prefab {prefab.relative_to(ROOT)}")
            continue
        check_guids(prefab, index, errors)
        if "m_Script: {fileID: 11500000, guid:" not in prefab.read_text() and "StaffPoint" not in prefab.name:
            if "CeilingFan" in prefab.name or "Neon" in prefab.name or "Register" in prefab.name:
                errors.append(f"{prefab.name}: missing animator script ref")

    fixture = AMB / "Fixtures" / "LAInterior_AmbienceFixture_M.prefab"
    if fixture.exists():
        parsed = parse_prefab(fixture)
        doors = find_named(parsed, "DoorSocket")
        if not doors:
            errors.append("fixture missing DoorSocket")
        staff_pts = []
        for item in parsed["staff"]:
            tr = parsed["go_to_tr"].get(item["go"])
            if tr:
                staff_pts.append(world_pos(parsed, tr))
        if len(staff_pts) < 4:
            errors.append("fixture needs staff/patron points")
        room_center = (0.0, 0.0, 7.0)
        for pt in staff_pts:
            if forbidden(pt, doors or [(0.0, 0.0, 0.0)], room_center):
                errors.append(f"fixture staff point {pt} sits in a door clear zone or walk path")

    # Dry-run: existing Bank / Syndicate kits must be readable and sockets present.
    # This squad does not rewrite those prefabs.
    kit_prefabs = []
    for folder in ("Bank", "Syndicate", "Restaurant", "Retail"):
        kit_prefabs.extend((LA / folder / "Prefabs").glob("*.prefab"))
    if not kit_prefabs:
        errors.append("expected Bank/Syndicate kit prefabs on main after Core rebase")
    for prefab in kit_prefabs:
        parsed = parse_prefab(prefab)
        doors = find_named(parsed, "DoorSocket")
        if not doors:
            errors.append(f"{prefab.name}: no DoorSocket for ambience placement")
        # Proposed default UV points for size M/S/L must be nudgeable off the path.
        # We only assert the door exists and the kit YAML GUIDs resolve.
        check_guids(prefab, index, errors)

    for cs in AMB.rglob("*.cs"):
        text = cs.read_text()
        if "GetInstanceID(" in text:
            errors.append(f"{cs.relative_to(ROOT)}: uses GetInstanceID")
        if re.search(r"KeyCode\.F7|Key\.f7Key|F7Key|KeyCode\.F9|f9Key", text):
            errors.append(f"{cs.relative_to(ROOT)}: binds F7 or F9")
        if re.search(r"\bAddComponent<\s*NetworkObject\s*>|\bclass\s+\w+\s*:\s*NetworkObject\b", text):
            errors.append(f"{cs.relative_to(ROOT)}: NetworkObject is not allowed")

    scripts_edit = []
    # Ambience must not live under Scripts/, Characters/, or NPC/.
    for path in AMB.rglob("*"):
        if "Scripts" in path.parts and "_Project" in path.parts and path.suffix == ".cs":
            scripts_edit.append(path)
    if scripts_edit:
        errors.append("ambience scripts leaked outside Ambience")

    renders = ROOT / "Assets/_Project/Interiors/LA/Docs/Renders"
    for category in CATEGORIES:
        jpg = renders / f"ambience_{category}.jpg"
        if not jpg.exists():
            errors.append(f"missing preview render {jpg.relative_to(ROOT)}")
        elif jpg.stat().st_size > 400 * 1024:
            errors.append(f"{jpg.name} is {jpg.stat().st_size} bytes; keep previews under 400 KB")

    metal = AMB / "Materials" / "M_LA_Amb_BrushedMetal.mat"
    if not metal.exists():
        errors.append("missing PBR material M_LA_Amb_BrushedMetal")
    else:
        check_guids(metal, index, errors)

    if errors:
        print("LA ambience validation FAILED:")
        for err in errors:
            print(" -", err)
        return 1

    print(
        f"LA ambience validation passed: {len(CATEGORIES)} category configs, "
        f"{len(required_prefabs)} prefabs, {len(kit_prefabs)} existing kits scanned."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
