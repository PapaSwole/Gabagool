#!/usr/bin/env python3
"""Validate Vegas-valley home interior kits against the Core snap contract."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
HOMES = ROOT / "Assets/_Project/Interiors/LA/Homes"
CORE_VALIDATOR = ROOT / "Assets/_Project/Interiors/LA/Tools/validate_la_interiors.py"
STYLES = ("StripCondo", "DesertModern", "SpanishTrailEstate")
SIZES = ("S", "M", "L")
FORBIDDEN = ("Craftsman", "MidCentury", "HillsModern", "BeverlyMansion", "Hollywood", "StuccoRanch", "Summerlin", "Henderson")


def load_core():
    spec = importlib.util.spec_from_file_location("validate_la_interiors", CORE_VALIDATOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    catalog = json.loads((HOMES / "Catalog" / "home_kits.json").read_text())
    kits = catalog["kits"]
    errors = []
    if len(kits) != 18:
        errors.append(f"expected 18 kits, found {len(kits)}")
    names = " ".join(k["name"] for k in kits)
    for bad in FORBIDDEN:
        if bad.lower() in names.lower():
            errors.append(f"kit list duplicates a reserved style {bad}")
    if "LA_Home_Spanish_" in names or "Home_Spanish_A" in names:
        errors.append("kit list duplicates Set A Spanish Colonial prefabs")
    for style in STYLES:
        for size in SIZES:
            found = [k for k in kits if k["style"] == style and k["size"] == size]
            if len(found) < 2:
                errors.append(f"{style} {size} has {len(found)} variants")
    for kit in kits:
        if kit["style"] == "SpanishTrailEstate" and kit["size"] == "L":
            text = (ROOT / kit["prefab"]).read_text()
            if "PoolWater" not in text or "DeckFloor" not in text:
                errors.append(f"{kit['name']} missing pool deck")

    core = load_core()
    guid_index = core.load_guid_index()
    for kit in kits:
        prefab = ROOT / kit["prefab"]
        if not prefab.exists():
            errors.append(f"missing prefab {kit['prefab']}")
            continue
        errors.extend(core.validate_prefab(prefab, guid_index))
        text = prefab.read_text()
        for room in ("Room_Living", "Room_Kitchen", "Room_Bedroom", "Room_Bath"):
            if f"m_Name: {room}" not in text:
                errors.append(f"{kit['name']}: missing {room}")
        if "leasable: 1" not in text or "purchasable: 1" not in text:
            errors.append(f"{kit['name']}: home must be rentable and buyable")
        if "GetInstanceID" in text:
            errors.append(f"{kit['name']}: GetInstanceID is forbidden")
        for marker in ("Look_0", "Look_1", "Look_2", "WindowCard", "FrontGlass_L", "HeroConsole"):
            if marker not in text:
                errors.append(f"{kit['name']}: missing {marker}")
        if "ReflectionProbe:" not in text or "LightProbeGroup:" not in text:
            errors.append(f"{kit['name']}: missing reflection or light probes")

    enum_text = (ROOT / "Assets/_Project/Interiors/LA/Core/LAInteriorCategory.cs").read_text()
    if "Home" not in enum_text:
        errors.append("LAInteriorCategory is missing Home")
    elif enum_text.find("PawnShop") > enum_text.find("Home"):
        errors.append("Home was not appended after PawnShop")

    registry = (ROOT / "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset").read_text()
    resources = (ROOT / "Assets/_Project/Interiors/LA/Core/Resources/LAInteriorRegistry.asset").read_text()
    for kit in kits:
        if kit["kitGuid"] not in registry:
            errors.append(f"{kit['name']} missing from LAInteriorRegistry.asset")
        if kit["kitGuid"] not in resources:
            errors.append(f"{kit['name']} missing from Resources registry")

    for mat in (HOMES / "Materials").glob("*.mat"):
        if "m_EnableInstancingVariants: 1" not in mat.read_text():
            errors.append(f"{mat.name}: GPU instancing off")

    if errors:
        print(f"FAILED {len(errors)}")
        for e in errors[:80]:
            print(" -", e)
        return 1
    print(f"OK validated {len(kits)} Vegas home kits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
