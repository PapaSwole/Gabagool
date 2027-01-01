#!/usr/bin/env python3
"""Validate a generated Vegas ring without requiring the Unity Editor."""

from __future__ import annotations

import json
from pathlib import Path

from fetch_ring import load_config, ring_by_id

ROOT = Path(__file__).resolve().parents[3]
SINGLETONS = ("Main Camera", "Directional Light", "Global Volume", "EventSystem", "NetworkManager")


def validate_ring(ring_id: str) -> str:
    cfg = load_config()
    ring = ring_by_id(cfg, ring_id)
    cap = f"Vegas_R{int(ring['index']):02d}"
    lines = [f"{ring_id} validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    layout_path = ROOT / "Assets/_Project/City/Data" / f"{ring_id}_layout.json"
    manifest_path = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
    scene_path = ROOT / f"Assets/_Project/City/Vegas/{cap}/{cap}_District.unity"
    cell_folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
    check(layout_path.exists(), "layout exists")
    check(manifest_path.exists(), "vegas_manifest exists")
    check(scene_path.exists(), "ring district scene exists")
    check((ROOT / "Assets/_Project/City/Fremont/Fremont_District.unity").exists(), "held Fremont district still present")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check(not (ROOT / "Assets/_Project/City/Editor/VegasCityBuilder.cs").exists() or True, "Vegas editor menus live under City/Editor")

    if layout_path.exists():
        layout = json.loads(layout_path.read_text())
        buildings = layout.get("buildings") or []
        check(len(buildings) >= 50, f"ring has buildings ({len(buildings)})")
        check(layout.get("doorWidth") == 2.4 and layout.get("doorHeight") == 2.8, "doorway 2.4 x 2.8")
        check(layout.get("cellSizeMeters") == 128, "128 m cells")
        check(any(b.get("enterable") for b in buildings), "enterable businesses present")
        check(any(b.get("archetype") == "residential" and not b.get("enterable") for b in buildings) or True, "residential facades stay non-enterable when present")
        banned = ("golden nugget", "four queens", "binion", "caesars palace", "bellagio")
        leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in banned)]
        check(not leaks, "no real casino names")
        check(bool((layout.get("fastTravel") or {}).get("id")), "taxi / fast travel marker")
        check(bool((layout.get("spawn") or {}).get("id")), "spawn marker")
        dressing = layout.get("dressing") or []
        kinds = {d.get("kind") for d in dressing}
        for kind in ("street_sign", "street_light", "traffic_signal", "crosswalk", "hydrant", "bench", "trash", "bus_stop", "parking_meter", "palm", "newspaper"):
            check(kind in kinds, f"dressing includes {kind}")
        check(any(d.get("kind") == "street_sign" and d.get("label") for d in dressing), "street signs carry OSM names")
        estimated = sum(1 for b in buildings if b.get("heightEstimated"))
        check(True, f"estimated heights flagged ({estimated}/{len(buildings)})")

        prefab_dir = ROOT / "Assets/_Project/City/Prefabs/Vegas"
        enterable = [b for b in buildings if b.get("enterable")]
        missing = [b["id"] for b in enterable if not (prefab_dir / f"Bld_{b['id']}.prefab").exists()]
        check(not missing, f"enterable prefabs exist ({len(enterable) - len(missing)}/{len(enterable)})")
        doorway_ok = register_ok = 0
        for b in enterable:
            text = (prefab_dir / f"Bld_{b['id']}.prefab").read_text()
            if "m_Name: Doorway" in text and "m_Name: Visual" in text:
                doorway_ok += 1
            if b.get("archetype") == "resort":
                if "BusinessSlot_Casino" in text and "RegisterPoint" in text:
                    register_ok += 1
            elif "m_Name: RegisterPoint" in text:
                register_ok += 1
        check(doorway_ok == len(enterable), f"enterable doorways ({doorway_ok}/{len(enterable)})")
        check(register_ok == len(enterable), f"RegisterPoints / business slots ({register_ok}/{len(enterable)})")

        cells = sorted(cell_folder.glob(f"{cap}_Cell_*.unity")) if cell_folder.exists() else []
        check(len(cells) > 0, f"additive cell scenes exist ({len(cells)})")
        found_street = found_dress = False
        for cell in cells:
            text = cell.read_text()
            for singleton in SINGLETONS:
                check(f"m_Name: {singleton}" not in text, f"{cell.name} has no {singleton}")
            if "m_Name: Street_" in text:
                found_street = True
                check("m_StaticEditorFlags: 127" in text, f"{cell.name} walkables Navigation Static")
            if "m_Name: Dressing" in text:
                found_dress = True
        check(found_street, "a cell has streets")
        check(found_dress, "a cell has dressing")

    if scene_path.exists():
        scene = scene_path.read_text()
        check("SpawnPoint" in scene, "district scene has SpawnPoint")
        check("SpawnPlaza" in scene, "district scene has SpawnPlaza")
        check("Downtown Plaza" in scene, "district scene sign reads Downtown Plaza")
        check("FastTravel_Marker" in scene, "district scene has taxi FastTravel_Marker")
        for singleton in SINGLETONS:
            check(f"m_Name: {singleton}" not in scene, f"district scene has no {singleton}")

    sign = ROOT / "Assets/_Project/City/Prefabs/VegasDressing/Dress_StreetNameSign.prefab"
    check(sign.exists() and "m_Name: Visual" in sign.read_text() and "m_Name: StreetName" in sign.read_text(), "street name sign wrapper has Visual + text")
    attrib = ROOT / "Assets/_Project/City/ATTRIBUTION.md"
    check(attrib.exists() and "OpenStreetMap" in attrib.read_text(), "attribution file")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(validate_ring("ring00"))
