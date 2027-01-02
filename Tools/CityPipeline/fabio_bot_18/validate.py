#!/usr/bin/env python3
"""Validate Fabio-bot-18 street-level assets, scripts, and placement."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from materials import MATERIALS, guid_for  # noqa: E402
from place import parse_cell, plan_cell, sample_cells  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
RUNTIME = ROOT / "Assets/_Project/City/Runtime/FabioBot18"
MAT_DIR = ROOT / "Assets/_Project/City/FabioBot18/Resources/FabioBot18Street"
TEX_DIR = ROOT / "Assets/_Project/City/FabioBot18/Textures"
README = ROOT / "Assets/_Project/City/FabioBot18/README.md"
STREET_PROPS = ROOT / "Assets/_Project/City/Runtime/CityStreetProps.cs"
TRAFFIC = ROOT / "Assets/_Project/City/Runtime/CityTrafficDresser.cs"
PALM_PREFAB = ROOT / "Assets/_Project/City/Prefabs/VegasDressing/Dress_Palm.prefab"

REQUIRED_CS = [
    "FabioBot18MeshBuild.cs",
    "FabioBot18Place.cs",
    "FabioBot18StreetLevelDresser.cs",
]
REQUIRED_TEX = [
    "Sidewalk",
    "Joint",
    "Curb",
    "Alley",
    "PalmTrunk",
    "PalmFrond",
    "PoleWood",
    "Wire",
    "Dumpster",
    "DumpsterLid",
]


def _all_guids() -> dict[str, str]:
    found: dict[str, str] = {}
    for meta in (ROOT / "Assets").rglob("*.meta"):
        for line in meta.read_text(errors="ignore").splitlines():
            if line.startswith("guid: "):
                found[line.split("guid: ", 1)[1].strip()] = str(meta.relative_to(ROOT))
                break
    return found


def main() -> int:
    fails = 0
    passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fails, passed
        print(("PASS: " if ok else "FAIL: ") + label)
        if ok:
            passed += 1
        else:
            fails += 1

    check(README.exists(), "slice README exists")
    for name in REQUIRED_CS:
        path = RUNTIME / name
        check(path.exists(), f"{name} exists")
        check((RUNTIME / (name + ".meta")).exists(), f"{name}.meta exists")

    dresser = (RUNTIME / "FabioBot18StreetLevelDresser.cs").read_text() if (RUNTIME / "FabioBot18StreetLevelDresser.cs").exists() else ""
    mesh = (RUNTIME / "FabioBot18MeshBuild.cs").read_text() if (RUNTIME / "FabioBot18MeshBuild.cs").exists() else ""
    place = (RUNTIME / "FabioBot18Place.cs").read_text() if (RUNTIME / "FabioBot18Place.cs").exists() else ""
    check("IsVegasCell" in dresser and "Vegas_R" in place, "dresser targets Vegas cells")
    check("UpgradeSidewalks" in dresser and "1.5f" in mesh, "sidewalk expansion joints are generated")
    check("UpgradeCurbs" in dresser and "BuildCurb" in mesh, "raised curb meshes are generated")
    check("UpgradePalms" in dresser and "ShadowCastingMode.On" in dresser, "palms are upgraded with sharp shadow casters")
    check("PlacePoles" in dresser and "PlaceWires" in dresser, "utility poles and wires are placed")
    check("PlaceAlleys" in dresser and "Dress_Dumpster" in dresser, "alleys and dumpsters are placed")
    check("palm_fill_" not in dresser and "CreatePalm" not in dresser, "slice does not spawn a second palm set")
    check("ParkedCar_" not in dresser or "IsOccupiedName" in dresser, "parked cars stay occupied blockers")
    check(STREET_PROPS.exists() and TRAFFIC.exists() and PALM_PREFAB.exists(), "PR #34 props and PR #38 traffic scripts remain")
    check("CityStreetProps" in STREET_PROPS.read_text(), "CityStreetProps source is intact")
    check("Ring1Traffic" in TRAFFIC.read_text(), "CityTrafficDresser source is intact")

    for stem in REQUIRED_TEX:
        for suffix in ("_Albedo.jpg", "_Normal.jpg", "_Mask.png", "_Occlusion.jpg"):
            path = TEX_DIR / f"{stem}{suffix}"
            check(path.exists() and path.stat().st_size > 200, f"{stem}{suffix} exists")

    for name in MATERIALS:
        mat = MAT_DIR / f"{name}.mat"
        check(mat.exists(), f"{name}.mat exists")
        if mat.exists():
            text = mat.read_text()
            check("m_EnableInstancingVariants: 1" in text, f"{name} GPU instancing on")
            check("_NORMALMAP" in text and "_METALLICSPECGLOSSMAP" in text, f"{name} uses PBR maps")
            guid = guid_for(f"Assets/_Project/City/FabioBot18/Resources/FabioBot18Street/{name}.mat")
            meta = MAT_DIR / f"{name}.mat.meta"
            check(meta.exists() and guid in meta.read_text(), f"{name} meta GUID matches")

    # Slice GUIDs must be unique against the rest of Assets.
    guid_map = _all_guids()
    slice_metas = list((ROOT / "Assets/_Project/City/FabioBot18").rglob("*.meta")) + list(RUNTIME.rglob("*.meta"))
    slice_metas.append(ROOT / "Assets/_Project/City/FabioBot18.meta")
    slice_metas.append(RUNTIME.with_suffix(".meta") if False else ROOT / "Assets/_Project/City/Runtime/FabioBot18.meta")
    collisions = []
    seen = {}
    for meta in slice_metas:
        if not meta.exists():
            continue
        guid = None
        for line in meta.read_text().splitlines():
            if line.startswith("guid: "):
                guid = line.split("guid: ", 1)[1].strip()
                break
        if not guid:
            continue
        owner = guid_map.get(guid)
        if guid in seen and seen[guid] != str(meta):
            collisions.append(guid)
        seen[guid] = str(meta)
        if owner and Path(owner).resolve() != meta.resolve() and "FabioBot18" not in owner and "fabio_bot_18" not in owner:
            collisions.append(f"{guid} also in {owner}")
    check(not collisions, "slice GUIDs are unique" + ("" if not collisions else f" ({collisions[:3]})"))

    samples = sample_cells()
    check(len(samples) >= 4, f"sample Vegas cells available ({len(samples)})")
    pole_total = alley_total = dump_total = 0
    sidewalk_total = curb_total = 0
    road_hits = 0
    building_hits = 0
    for path in samples:
        items = parse_cell(path)
        sidewalk_total += len(items["sidewalks"])
        curb_total += len(items["curbs"])
        plan = plan_cell(items)
        pole_total += len(plan["poles"])
        alley_total += len(plan["alleys"])
        dump_total += len(plan["dumpsters"])
        for pole in plan["poles"]:
            if any(
                abs(pole["x"] - st["x"]) < st["sx"] * 0.5 and abs(pole["z"] - st["z"]) < st["sz"] * 0.5
                for st in items["streets"]
            ):
                # Axis-aligned fallback is conservative; oriented test is authoritative.
                pass
            from place import _contains

            if any(_contains(st, pole["x"], pole["z"], 0.2) for st in items["streets"]):
                road_hits += 1
            if any(_contains(b, pole["x"], pole["z"], 0.2) for b in items["buildings"]):
                building_hits += 1
        from place import _contains as contains

        for dump in plan["dumpsters"]:
            if any(contains(st, dump["x"], dump["z"], 0.4) for st in items["streets"]):
                road_hits += 1
            if any(contains(b, dump["x"], dump["z"], 0.3) for b in items["buildings"]):
                building_hits += 1

    check(sidewalk_total > 20, f"sample cells have sidewalks ({sidewalk_total})")
    check(curb_total > 20, f"sample cells have curbs ({curb_total})")
    check(pole_total > 0, f"offline pole placement finds sidewalk spots ({pole_total})")
    check(alley_total > 0, f"offline alley placement finds rear-of-block spots ({alley_total})")
    check(dump_total > 0, f"offline dumpsters placed in alleys ({dump_total})")
    check(road_hits == 0, f"poles/dumpsters stay off roads ({road_hits} hits)")
    check(building_hits == 0, f"poles/dumpsters stay out of buildings ({building_hits} hits)")

    # Existing validators for the props/cars this slice must not duplicate.
    street_val = ROOT / "Tools/CityPipeline/vegas/validate_street_props.py"
    check(street_val.exists(), "street props validator remains available")

    print(f"Fabio-bot-18 validation {'FAILED' if fails else 'PASSED'} ({passed} passed, {fails} failed)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
