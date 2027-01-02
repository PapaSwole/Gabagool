#!/usr/bin/env python3
"""Validate the wardrobe pack without Unity."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "Resources" / "GabagoolWardrobe" / "wardrobe_registry.json"
FACTORY = ROOT / "Scripts" / "WardrobeMeshFactory.cs"
SLOTS = {"Hair", "Top", "Bottom", "Shoes", "Hat", "Eyewear", "Accessory", "FullBody"}
BONES = {
    "Head", "Chest", "Hips", "Neck", "Torso", "Foot.L", "Foot.R",
        "Hand.L", "Hand.R", "Pinky2.L", "Pinky1.L", "LowerArm.L", "LowerArm.R",
        "LeftFoot", "RightFoot", "LeftHand", "RightHand", "LeftLowerArm",
}


def main() -> int:
    errors: list[str] = []
    if not REGISTRY.exists():
        print("missing registry", REGISTRY)
        return 1
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    items = data.get("items") or []
    factory = FACTORY.read_text(encoding="utf-8")
    mesh_ids = set(re.findall(r'case "(.*?)"', factory))

    ids = []
    wearables = 0
    hair = 0
    for item in items:
        iid = item.get("id")
        ids.append(iid)
        slot = item.get("slot")
        if slot not in SLOTS:
            errors.append(f"{iid}: bad slot {slot}")
        if slot == "Hair":
            hair += 1
        else:
            wearables += 1
        if not item.get("displayName"):
            errors.append(f"{iid}: missing displayName")
        if not isinstance(item.get("price"), int) or item["price"] < 0:
            errors.append(f"{iid}: bad price")
        mesh = item.get("meshId")
        if mesh not in mesh_ids:
            errors.append(f"{iid}: meshId {mesh} not in factory")
        obj = ROOT / "Meshes" / f"{mesh}.obj"
        if not obj.exists():
            errors.append(f"{iid}: missing OBJ {obj.name}")
        bone = item.get("attachBone")
        if bone not in BONES:
            errors.append(f"{iid}: unexpected bone {bone}")
        tints = item.get("tintChannels") or []
        if not tints:
            errors.append(f"{iid}: no tint channels")
        item_json = ROOT / "Data" / "items" / f"{iid}.json"
        if not item_json.exists():
            errors.append(f"{iid}: missing item json")

    if len(ids) != len(set(ids)):
        errors.append("duplicate item ids")
    if wearables < 40:
        errors.append(f"need 40+ wearables, got {wearables}")
    if hair < 12:
        errors.append(f"need 12+ hair styles, got {hair}")

    required_scripts = [
        "WardrobeItem.cs",
        "WardrobeRegistry.cs",
        "WardrobeMeshFactory.cs",
        "WardrobeDresser.cs",
    ]
    for name in required_scripts:
        if not (ROOT / "Scripts" / name).exists():
            errors.append(f"missing script {name}")

    # Stay inside the assigned folder.
    for path in ROOT.rglob("*"):
        if path.is_file() and "Wardrobe/Items" not in str(path).replace("\\", "/"):
            errors.append(f"file escaped Items folder: {path}")

    if errors:
        print("FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print(f"OK items={len(items)} wearables={wearables} hair={hair} meshes={len(mesh_ids)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
