#!/usr/bin/env python3
"""Validate Vegas signature kits with the Core YAML checker plus coverage rules."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
VEGAS = ROOT / "Assets/_Project/Interiors/LA/Vegas"
CORE_VALIDATOR = ROOT / "Assets/_Project/Interiors/LA/Tools/validate_la_interiors.py"
CATALOG = Path(__file__).with_name("catalog.json")


def main() -> int:
    if not CATALOG.exists():
        print("FAIL: catalog.json missing")
        return 1
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    spec = importlib.util.spec_from_file_location("vala", CORE_VALIDATOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    guid_index = mod.load_guid_index()

    errors = []
    expected = {
        "casino": {"M", "L", "XL"},
        "showroom": {"S", "M", "L"},
        "buffet": {"S", "M", "L"},
        "chapel": {"S", "M", "L"},
        "pawn": {"S", "M", "L"},
        "fremont_bar": {"S", "M", "L"},
    }
    seen = {}
    for entry in catalog:
        prefab = ROOT / entry["prefab"]
        kit = ROOT / entry["kit"]
        if not prefab.exists():
            errors.append("missing prefab " + entry["prefab"])
            continue
        if not kit.exists():
            errors.append("missing kit " + entry["kit"])
        errors.extend(mod.validate_prefab(prefab, guid_index))
        text = prefab.read_text(encoding="utf-8")
        if "LAInteriorOwnershipHook" not in text:
            errors.append(prefab.name + " missing ownership hook")
        if entry["kind"] == "casino" and text.count("LAInteriorOwnershipHook") < 3:
            errors.append(prefab.name + " needs casino plus inner business slot hooks")
        if entry["kind"] == "pawn" and "DoorSocket_Hidden" not in text:
            errors.append(prefab.name + " missing hidden backroom door")
        seen.setdefault(entry["kind"], {}).setdefault(entry["size"], 0)
        seen[entry["kind"]][entry["size"]] += 1

    for kind, sizes in expected.items():
        for size in sizes:
            count = seen.get(kind, {}).get(size, 0)
            if count < 2:
                errors.append(f"{kind} {size} has {count} variants; need 2")

    if len(catalog) != 36:
        errors.append(f"expected 36 kits, found {len(catalog)}")

    if errors:
        print(f"FAILED {len(errors)} error(s)")
        for e in errors:
            print(" -", e)
        return 1
    print(f"OK validated {len(catalog)} Vegas signature kits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
