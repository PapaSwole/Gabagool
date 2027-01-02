#!/usr/bin/env python3
"""Validate the Fabio-bot-20 CC0 asset pack and integration hooks."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CC0 = ROOT / "Assets/_Project/Art/CC0"
SHADER = ROOT / "Assets/_Project/Art/FabioPbrWeathered/Shaders/GabagoolWeatheredPbr.shader"
LIGHTING = ROOT / "Assets/_Project/City/Lighting/FabioBot19/FabioBot19GoldenHourLighting.cs"
NEON = ROOT / "Assets/_Project/City/Materials/M_City_Neon.mat"
INTERIOR = ROOT / "Assets/_Project/City/Materials/M_City_Interior.mat"

passed = 0
failed = 0
lines: list[str] = []


def check(ok: bool, label: str) -> None:
    global passed, failed
    if ok:
        passed += 1
        lines.append("PASS: " + label)
    else:
        failed += 1
        lines.append("FAIL: " + label)


def guid_ok(path: Path) -> bool:
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        return False
    return re.search(r"^guid: [0-9a-f]{32}$", meta.read_text(), re.M) is not None


def main() -> int:
    check(CC0.exists(), "CC0 folder exists")
    check((CC0 / "LICENSES.md").exists(), "LICENSES.md exists")
    licenses = (CC0 / "LICENSES.md").read_text() if (CC0 / "LICENSES.md").exists() else ""
    check("CC0" in licenses and "polyhaven.com" in licenses and "ambientcg.com" in licenses, "licenses list CC0 sources")
    check("kenney.nl" in licenses and "quaternius.com" in licenses, "licenses list Kenney and Quaternius")

    required_sets = [
        CC0 / "PolyHaven/white_stucco/white_stucco_Albedo.jpg",
        CC0 / "PolyHaven/painted_plaster_wall/painted_plaster_wall_Albedo.jpg",
        CC0 / "PolyHaven/clay_plaster/clay_plaster_Albedo.jpg",
        CC0 / "PolyHaven/brushed_concrete/brushed_concrete_Albedo.jpg",
        CC0 / "PolyHaven/concrete_pavement/concrete_pavement_Albedo.jpg",
        CC0 / "PolyHaven/worn_asphalt/worn_asphalt_Albedo.jpg",
        CC0 / "PolyHaven/terracotta_floor_tiles/terracotta_floor_tiles_Albedo.jpg",
        CC0 / "PolyHaven/clay_roof_tiles_02/clay_roof_tiles_02_Albedo.jpg",
        CC0 / "PolyHaven/brick_wall_001/brick_wall_001_Albedo.jpg",
        CC0 / "ambientCG/Metal009/Metal009_Albedo.jpg",
        CC0 / "ambientCG/Asphalt025C/Asphalt025C_Albedo.jpg",
        CC0 / "ambientCG/RoofingTiles013A/RoofingTiles013A_Albedo.jpg",
        CC0 / "ambientCG/Bricks085/Bricks085_Albedo.jpg",
        CC0 / "PolyHaven/qwantani_sunset_puresky/qwantani_sunset_puresky_2k.hdr",
        CC0 / "Quaternius/UltimateNaturePack/PalmTree_1.fbx",
        CC0 / "Kenney/city-kit-roads/dumpster.obj",
        CC0 / "Kenney/furniture-kit/bench.obj",
        CC0 / "Kenney/city-kit-industrial/water-tower.obj",
    ]
    for path in required_sets:
        check(path.exists() and path.stat().st_size > 100, f"{path.relative_to(CC0)} present")
        check(guid_ok(path), f"{path.name} meta guid")

    hdri_meta = (CC0 / "PolyHaven/qwantani_sunset_puresky/qwantani_sunset_puresky_2k.hdr.meta").read_text()
    check("sRGBTexture: 0" in hdri_meta, "HDRI imported as linear")
    check("maxTextureSize: 2048" in hdri_meta, "HDRI max size 2K")

    normal_meta = (CC0 / "PolyHaven/white_stucco/white_stucco_Normal.jpg.meta").read_text()
    check("textureType: 1" in normal_meta and "sRGBTexture: 0" in normal_meta, "normal map importer is Normal/linear")
    mask_meta = (CC0 / "PolyHaven/white_stucco/white_stucco_Mask.png.meta").read_text()
    check("sRGBTexture: 0" in mask_meta, "mask map sRGB off")

    shader = SHADER.read_text() if SHADER.exists() else ""
    check("_Cc0Albedo" in shader and "_Cc0Blend" in shader, "weathered PBR shader has optional CC0 maps")
    check("GabagoolApplyWeathering" in shader, "weathered PBR still applies weathering")

    cream = (ROOT / "Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Stucco_Cream.mat").read_text()
    check("_Cc0Albedo:" in cream and "_BaseMap:" in cream, "stucco material keeps procedural fallback and CC0 maps")
    check("_MaskMap:" in cream and "_BumpMap:" in cream, "stucco material still has procedural normal/mask")

    lighting = LIGHTING.read_text() if LIGHTING.exists() else ""
    check("Cc0GoldenHourHdri.ApplyGoldenSky" in lighting, "golden hour lighting applies CC0 HDRI")
    check("Cc0GoldenHourHdri.RestoreNightSky" in lighting, "night restores previous sky")
    check("IsNightHour" in lighting and "VegasNightVolume" in lighting, "night volume handoff kept")

    check((CC0 / "Resources/Cc0PropRegistry.asset").exists(), "prop registry asset exists")
    check((CC0 / "Resources/Cc0LightingLibrary.asset").exists(), "lighting library asset exists")
    check((CC0 / "Runtime/Cc0PropSwapper.cs").exists(), "placeholder swapper exists")
    check((CC0 / "Shaders/GabagoolPanoramicSkybox.shader").exists(), "panoramic skybox shader exists")

    check(NEON.exists() and "933532a4fcc9baf4fa0491de14d08ed7" in NEON.read_text(), "neon material untouched")
    check(INTERIOR.exists() and "933532a4fcc9baf4fa0491de14d08ed7" in INTERIOR.read_text(), "interior material untouched")

    size = sum(p.stat().st_size for p in CC0.rglob("*") if p.is_file())
    check(size < 150 * 1024 * 1024, f"CC0 pack under 150 MB ({size / (1024 * 1024):.1f} MB)")

    # GUID uniqueness inside the new pack
    guids = []
    for meta in CC0.rglob("*.meta"):
        m = re.search(r"^guid: ([0-9a-f]{32})$", meta.read_text(), re.M)
        if m:
            guids.append(m.group(1))
    check(len(guids) == len(set(guids)), "CC0 GUIDs are unique")

    print("\n".join(lines))
    print(f"{failed} check(s) failed, {passed} passed." if failed else f"All checks passed ({passed}).")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
