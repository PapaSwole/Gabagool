#!/usr/bin/env python3
"""Validate committed district layout, prefabs, and scene YAML."""

from __future__ import annotations

import json
import re
from pathlib import Path

from fetch_district import load_district

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "Assets/_Project/Scripts"
SINGLETONS = ("Main Camera", "Directional Light", "Global Volume", "EventSystem", "NetworkManager")


def validate_district(district_id: str) -> str:
    cfg = load_district(district_id)
    lines = [f"{district_id} district validation"]
    fail = 0
    passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    layout_path = ROOT / cfg["layoutPath"]
    scene_path = ROOT / cfg["scenePath"]
    check(layout_path.exists(), f"layout exists at {cfg['layoutPath']}")
    check(scene_path.exists(), f"scene exists at {cfg['scenePath']}")
    check((ROOT / cfg["wrapperFolder"] / "FastTravel_Marker.prefab").exists(), "FastTravel_Marker wrapper prefab")
    check((ROOT / cfg["wrapperFolder"] / "Building_Commercial.prefab").exists(), "Building_Commercial wrapper prefab")
    check((ROOT / cfg["wrapperFolder"] / "Building_Resort.prefab").exists(), "Building_Resort wrapper prefab")
    check((ROOT / "Assets/_Project/City/City_Bootstrap.unity").exists(), "City_Bootstrap scene exists")
    check((ROOT / "Assets/_Project/City/Data/city_manifest.json").exists(), "city_manifest.json exists")

    if layout_path.exists():
        layout = json.loads(layout_path.read_text())
        buildings = layout.get("buildings") or []
        check(len(buildings) >= 20, f"layout has buildings ({len(buildings)})")
        check(layout.get("doorWidth") == 2.4 and layout.get("doorHeight") == 2.8, "layout doorway 2.4 x 2.8 m")
        check(layout.get("cellSizeMeters") == 128, "128 m streaming cells")
        check("worldOffset" in layout, "layout stores worldOffset")
        check(any(b.get("archetype") == "resort" for b in buildings), "at least one resort")
        check(any(b.get("enterable") for b in buildings), "enterable businesses present")
        banned = ("golden nugget", "four queens", "binion", "el cortez", "circa resort", "gold spike")
        leaks = [b.get("name") for b in buildings if any(x in (b.get("name") or "").lower() for x in banned)]
        check(not leaks, "no real casino names in layout")
        ft = layout.get("fastTravel") or {}
        check(bool(ft.get("id")), "fast travel marker in layout")

        prefab_dir = ROOT / cfg["prefabFolder"]
        missing = [b["id"] for b in buildings if not (prefab_dir / f"Bld_{b['id']}.prefab").exists()]
        check(not missing, f"per-building wrapper prefabs exist ({len(buildings) - len(missing)}/{len(buildings)})")

        enterable = [b for b in buildings if b.get("enterable")]
        doorway_ok = 0
        register_ok = 0
        floor_nav_ok = 0
        resort_slots_ok = 0
        visual_ok = 0
        for b in enterable:
            text = (prefab_dir / f"Bld_{b['id']}.prefab").read_text()
            if "m_Name: Visual" in text and "m_Name: ArtSwapPoint" in text:
                visual_ok += 1
            if "m_Name: Doorway" in text and "m_Name: Wall_Front_Header" in text:
                if re.search(r"m_Name: Wall_Front_Header[\s\S]*?m_LocalScale: \{x: 2.4, y: ", text):
                    doorway_ok += 1
            if b.get("archetype") == "resort":
                if all(slot in text for slot in ("BusinessSlot_Casino", "BusinessSlot_HotelDesk", "BusinessSlot_Restaurant", "BusinessSlot_Shop")):
                    resort_slots_ok += 1
                if text.count("m_Name: RegisterPoint") >= 4:
                    register_ok += 1
            else:
                if "m_Name: RegisterPoint" in text and "m_Name: Counter" in text:
                    register_ok += 1
            if re.search(r"m_Name: Floor[\s\S]*?m_StaticEditorFlags: 127", text):
                floor_nav_ok += 1
        check(visual_ok == len(enterable), f"enterable prefabs have Visual + ArtSwapPoint ({visual_ok}/{len(enterable)})")
        check(doorway_ok == len(enterable), f"enterable doorways 2.4 m wide ({doorway_ok}/{len(enterable)})")
        check(register_ok == len(enterable), f"enterable RegisterPoints present ({register_ok}/{len(enterable)})")
        check(floor_nav_ok == len(enterable), f"enterable floors Navigation Static ({floor_nav_ok}/{len(enterable)})")
        resorts = [b for b in enterable if b.get("archetype") == "resort"]
        check(resort_slots_ok == len(resorts), f"resort business slots ({resort_slots_ok}/{len(resorts)})")

        solid = [b for b in buildings if not b.get("enterable")]
        solid_ok = 0
        for b in solid:
            text = (prefab_dir / f"Bld_{b['id']}.prefab").read_text()
            if "m_Name: Doorway" not in text and "m_Name: RegisterPoint" not in text and "m_Name: Body" in text:
                solid_ok += 1
        check(solid_ok == len(solid), f"residential/solid facades are not enterable ({solid_ok}/{len(solid)})")

        cell_folder = ROOT / cfg.get("cellSceneFolder", "Assets/_Project/City/Fremont/Cells")
        cell_scenes = sorted(cell_folder.glob("Fremont_Cell_*.unity")) if cell_folder.exists() else []
        check(len(cell_scenes) > 0, f"additive cell scenes exist ({len(cell_scenes)})")
        found_street = False
        found_building = False
        for cell in cell_scenes:
            text = cell.read_text()
            for singleton in SINGLETONS:
                check(f"m_Name: {singleton}" not in text, f"{cell.name} has no {singleton}")
            if "m_Name: Street_" in text:
                found_street = True
                check("m_StaticEditorFlags: 127" in text, f"{cell.name} has Navigation Static walkables")
            if "PrefabInstance:" in text:
                found_building = True
        check(found_street, "a cell scene contains streets")
        check(found_building, "a cell scene instances building prefabs")

    if scene_path.exists():
        scene = scene_path.read_text()
        check("value: FastTravel_Marker" in scene or "m_Name: FastTravel_Marker" in scene, "district scene instances FastTravel_Marker")
        for singleton in SINGLETONS:
            check(f"m_Name: {singleton}" not in scene, f"district scene has no {singleton}")
        check("m_Name: Ground" in scene, "district scene has Ground")

    bootstrap = ROOT / "Assets/_Project/City/City_Bootstrap.unity"
    if bootstrap.exists():
        text = bootstrap.read_text()
        check("m_Name: Main Camera" in text, "bootstrap has Main Camera")
        check("m_Name: Directional Light" in text, "bootstrap has Directional Light")
        check("m_Name: NetworkManager" not in text, "bootstrap has no NetworkManager")

    ft_text = (ROOT / cfg["wrapperFolder"] / "FastTravel_Marker.prefab").read_text()
    check("m_Name: FastTravelPoint" in ft_text, "fast travel prefab has FastTravelPoint")
    check("m_Name: Visual" in ft_text and "m_Name: ArtSwapPoint" in ft_text, "fast travel prefab has Visual swap point")

    check(SCRIPTS.exists(), "gameplay Scripts folder still present")

    attrib = ROOT / "Assets/_Project/City/ATTRIBUTION.md"
    attrib_text = attrib.read_text() if attrib.exists() else ""
    check(attrib.exists() and "OpenStreetMap" in attrib_text and "ODbL" in attrib_text, "OSM ODbL attribution file")
    check("CC0" in attrib_text and "ambientCG" in attrib_text and "Poly Haven" in attrib_text, "CC0 texture attribution")
    check((ROOT / "Assets/_Project/City/Materials/M_City_Asphalt.mat").exists(), "city asphalt PBR material")
    check((ROOT / "Assets/_Project/City/Materials/M_City_Glass.mat").exists(), "city glass material")
    check((ROOT / "Assets/_Project/City/Lighting/City_DayProfile.asset").exists(), "day lighting profile")
    check((ROOT / "Assets/_Project/City/Lighting/City_NightProfile.asset").exists(), "night lighting profile")
    lod_ok = 0
    if layout_path.exists():
        layout = json.loads(layout_path.read_text())
        prefab_dir = ROOT / cfg["prefabFolder"]
        for b in layout.get("buildings") or []:
            text = (prefab_dir / f"Bld_{b['id']}.prefab").read_text()
            mesh = ROOT / f"Assets/_Project/City/Meshes/Fremont/Bld_{b['id']}_LOD0.obj"
            if "m_Name: LOD0" in text and "LODGroup:" in text and mesh.exists():
                lod_ok += 1
        check(lod_ok == len(layout.get("buildings") or []), f"building LOD0 meshes + LODGroup ({lod_ok})")
    bootstrap = ROOT / "Assets/_Project/City/City_Bootstrap.unity"
    if bootstrap.exists():
        btxt = bootstrap.read_text()
        check("m_Name: ReflectionProbe_0" in btxt, "bootstrap has reflection probes")
        check("m_Name: Global Volume" in btxt, "bootstrap has Global Volume")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(validate_district("fremont"))
