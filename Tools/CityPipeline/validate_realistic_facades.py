#!/usr/bin/env python3
"""Assert realistic facades survive new geometry, PBR, weathering, and prefab repairs."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CITY = ROOT / "Assets/_Project/City"
INTERIOR = "05728632984428c33e69365fdf3b1bea"

APPLIERS = {
    "pbr": ROOT / "Assets/_Project/Art/FabioPbrWeathered/Runtime/FabioPbrWeatheredApplier.cs",
    "weathering": ROOT / "Assets/_Project/Art/Weathering/Runtime/WeatheringRuntime.cs",
    "facade": ROOT / "Assets/_Project/Scripts/World/RealisticFacadeApplier.cs",
    "downtown": ROOT / "Assets/_Project/City/Runtime/FabioBot15/FabioBot15DowntownDresser.cs",
    "strip": ROOT / "Assets/_Project/City/FabioBot16/Runtime/CommercialStripDresser.cs",
    "modules": ROOT / "Assets/_Project/City/Runtime/FabioBot11_Facade/FacadeModuleSystem.cs",
    "module_install": ROOT / "Assets/_Project/City/Runtime/FabioBot11_Facade/FacadeGeometryInstaller.cs",
    "homes": ROOT / "Assets/_Project/City/Runtime/FabioBot17/FabioBot17ResidentialDresser.cs",
}


def upper_disabled_without_baked(text: str) -> bool:
    if "m_Name: UpperFacade\n" not in text:
        return False
    if "m_Name: LOD0\n" in text:
        return False
    idx = text.find("m_Name: UpperFacade\n")
    chunk = text[idx : idx + 2500]
    match = re.search(r"MeshRenderer:\n(?:.*\n){0,12}?  m_Enabled: (\d)", chunk)
    return bool(match and match.group(1) == "0")


def wall_guid(text: str) -> str | None:
    idx = text.find("m_Name: Wall_Back\n")
    if idx < 0:
        return None
    chunk = text[idx : idx + 1800]
    match = re.search(r"m_Materials:\n  - \{fileID: 2100000, guid: ([0-9a-f]+)", chunk)
    return match.group(1) if match else None


def main() -> int:
    lines = ["realistic facade restore validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    texts = {key: path.read_text() if path.exists() else "" for key, path in APPLIERS.items()}
    check("MAT_RF_" in texts["pbr"] and "Gabagool/Realistic Facade" in texts["pbr"], "PBR applier skips MAT_RF_ / Realistic Facade")
    check("RealisticFacadeApplier.ApplyToScene" in texts["pbr"], "PBR applier runs RealisticFacadeApplier first")
    check("MAT_RF_" in texts["weathering"] and "FacadeShaderName" in texts["weathering"], "weathering wrapper skips MAT_RF_")
    check("CaptureWallMaterial" in texts["facade"] and "AssignWallSlot" in texts["facade"], "facade applier exposes wall capture helpers")
    check("CaptureWallMaterial" in texts["downtown"] and "realisticWall" in texts["downtown"], "downtown dresser carries realistic wall material")
    check("CaptureWallMaterial" in texts["strip"] and "realisticWall" in texts["strip"], "commercial strip dresser carries realistic wall material")
    check("ApplyStripMaterials(building, realisticWall)" in texts["strip"], "strip reapply keeps the restored facade material")
    check("CaptureWallMaterial" in texts["modules"], "facade modules carry realistic wall material")
    check("RealisticFacadeApplier.ApplyToScene" in texts["module_install"], "facade installer runs RealisticFacadeApplier first")
    check("CaptureWallMaterial" in texts["homes"] and "realisticWall" in texts["homes"], "residential dresser carries realistic wall material")

    emit = (ROOT / "Tools/CityPipeline/emit_unity.py").read_text()
    check("render=not baked_facade" in emit, "emit_unity enables UpperFacade when no baked facade is attached")
    check('wall_mat, OBSTACLE)' in emit, "emit_unity uses wall materials on enterable walls")

    repair = (ROOT / "Tools/CityPipeline/vegas/repair_road_buildings.py").read_text()
    check("patch_enterable_prefab" in repair, "road repair patches existing prefab transforms")
    check("build_building_prefab" not in repair, "road repair does not regenerate enterable prefabs")

    disabled = []
    interior_walls = []
    enterable = 0
    for path in CITY.rglob("Bld_*.prefab"):
        text = path.read_text(errors="ignore")
        if "m_Name: Wall_Back\n" not in text and "m_Name: Doorway\n" not in text:
            continue
        enterable += 1
        if upper_disabled_without_baked(text):
            disabled.append(str(path.relative_to(ROOT)))
        guid = wall_guid(text)
        if guid == INTERIOR:
            interior_walls.append(str(path.relative_to(ROOT)))

    check(enterable > 0, f"found enterable prefabs ({enterable})")
    check(not disabled, "no UpperFacade renderer disabled without a baked facade" + ("" if not disabled else f" ({len(disabled)} left, e.g. {disabled[0]})"))
    check(not interior_walls, "enterable walls are not M_City_Interior" + ("" if not interior_walls else f" ({len(interior_walls)} left, e.g. {interior_walls[0]})"))

    for sample in (
        CITY / "Prefabs/Vegas/Bld_city_26663.prefab",
        CITY / "Prefabs/Vegas/Bld_way_132157010.prefab",
    ):
        text = sample.read_text() if sample.exists() else ""
        check(sample.exists() and not upper_disabled_without_baked(text), f"{sample.name} UpperFacade stays visible")

    sidewalk = ROOT / "Assets/_Project/City/Runtime/FabioBot18/FabioBot18StreetLevelDresser.cs"
    check(sidewalk.exists(), "street-level sidewalks, curbs, and alleys stay in the project")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    print("\n".join(lines))
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
