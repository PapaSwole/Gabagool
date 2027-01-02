#!/usr/bin/env python3
"""Validate the Fabio-bot-14 weathering layer, SSAO, and supporting assets."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    lines = ["weathering / SSAO validation"]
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

    hlsl = ROOT / "Assets/_Project/Art/Weathering/Shaders/GabagoolWeathering.hlsl"
    lit = ROOT / "Assets/_Project/Art/Weathering/Shaders/GabagoolLitWeathering.shader"
    runtime = ROOT / "Assets/_Project/Art/Weathering/Runtime/WeatheringRuntime.cs"
    editor = ROOT / "Assets/_Project/Art/Weathering/Editor/WeatheringSetup.cs"
    keeper = ROOT / "Assets/_Project/Art/Weathering/Resources/M_WeatheringLit.mat"
    facade = ROOT / "Assets/_Project/Art/Realistic/Shaders/GabagoolRealisticFacade.shader"
    weathered_pbr = ROOT / "Assets/_Project/Art/FabioPbrWeathered/Shaders/GabagoolWeatheredPbr.shader"
    pc = ROOT / "Assets/Settings/PC_Renderer.asset"
    day = ROOT / "Assets/_Project/City/Lighting/City_DayProfile.asset"
    night = ROOT / "Assets/_Project/City/Lighting/City_NightProfile.asset"
    golden = ROOT / "Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset"
    default_vol = ROOT / "Assets/Settings/DefaultVolumeProfile.asset"

    check(hlsl.exists(), "weathering HLSL include exists")
    check(lit.exists(), "Lit weathering shader exists")
    check(runtime.exists(), "runtime applier exists")
    check(editor.exists(), "editor setup exists")
    check(keeper.exists(), "Resources material keeps the weathering shader from stripping")

    hlsl_text = hlsl.read_text() if hlsl.exists() else ""
    check("GabagoolApplyWeathering" in hlsl_text, "include exposes GabagoolApplyWeathering")
    check("baseMask" in hlsl_text and "sillMask" in hlsl_text and "roofMask" in hlsl_text, "include has base, sill, and roof masks")
    check("_GabagoolWeatheringEnable" in hlsl_text, "include is driven by shared globals")

    lit_text = lit.read_text() if lit.exists() else ""
    check('Shader "Gabagool/Lit Weathering"' in lit_text, "Lit shader name")
    check("_BaseMap" in lit_text and "_MetallicGlossMap" in lit_text and "_OcclusionMap" in lit_text, "Lit shader keeps URP PBR maps")
    check("GabagoolApplyWeathering" in lit_text, "Lit shader applies the weathering layer")
    check("DepthNormals" in lit_text, "Lit shader writes DepthNormals for SSAO")
    check("#pragma multi_compile_instancing" in lit_text, "Lit shader supports GPU instancing")

    facade_text = facade.read_text() if facade.exists() else ""
    check("GabagoolWeathering.hlsl" in facade_text, "facade shader includes the weathering layer")
    check(facade_text.count("GabagoolApplyWeathering") >= 2, "facade forward and GBuffer passes apply weathering")
    pbr_text = weathered_pbr.read_text() if weathered_pbr.exists() else ""
    check("GabagoolWeathering.hlsl" in pbr_text, "weathered PBR shader includes the weathering layer")
    check("GabagoolApplyWeathering" in pbr_text, "weathered PBR shader applies sidewalk AO and grime")

    runtime_text = runtime.read_text() if runtime.exists() else ""
    check("Gabagool/Lit Weathering" in runtime_text, "runtime swaps Lit materials onto the weathering shader")
    check("CopyPropertiesFromMaterial" in runtime_text, "runtime copies PBR maps from the source Lit material")
    check("sharedMaterials" in runtime_text, "runtime weathers every Lit slot on multi-material LOD meshes")
    check("-noweathering" in runtime_text, "runtime can be disabled with -noweathering")
    check("ScreenSpaceAmbientOcclusionVolumeOverride" in runtime_text, "runtime uses the URP 17 SSAO volume override")
    check("enableInstancing = true" in runtime_text, "weathered material copies keep GPU instancing")

    keeper_text = keeper.read_text() if keeper.exists() else ""
    check("guid: 1ec0108d0ae14dc4b530f274da5dab1d" in keeper_text, "keeper material references the Lit weathering shader")

    pc_text = pc.read_text() if pc.exists() else ""
    check("m_Name: ScreenSpaceAmbientOcclusion" in pc_text, "PC renderer has SSAO feature")
    check(re.search(r"m_Name: ScreenSpaceAmbientOcclusion\n(?:.*\n){0,6}  m_Active: 1", pc_text) is not None, "PC renderer SSAO is active")

    for label, path in (("day", day), ("night", night), ("golden hour", golden), ("default", default_vol)):
        text = path.read_text() if path.exists() else ""
        check("ScreenSpaceAmbientOcclusionVolumeOverride" in text, f"{label} volume profile includes SSAO")
        check(re.search(r"m_Intensity:\n    m_OverrideState: 1\n    m_Value: 0\.[0-9]+", text) is not None, f"{label} SSAO intensity is overridden")

    metas = [
        ROOT / "Assets/_Project/Art/Weathering.meta",
        ROOT / "Assets/_Project/Art/Weathering/Shaders.meta",
        ROOT / "Assets/_Project/Art/Weathering/Shaders/GabagoolWeathering.hlsl.meta",
        ROOT / "Assets/_Project/Art/Weathering/Shaders/GabagoolLitWeathering.shader.meta",
        ROOT / "Assets/_Project/Art/Weathering/Runtime.meta",
        ROOT / "Assets/_Project/Art/Weathering/Runtime/WeatheringRuntime.cs.meta",
        ROOT / "Assets/_Project/Art/Weathering/Editor.meta",
        ROOT / "Assets/_Project/Art/Weathering/Editor/WeatheringSetup.cs.meta",
        ROOT / "Assets/_Project/Art/Weathering/Resources.meta",
        ROOT / "Assets/_Project/Art/Weathering/Resources/M_WeatheringLit.mat.meta",
    ]
    missing = [str(p.relative_to(ROOT)) for p in metas if not p.exists()]
    check(not missing, "weathering .meta files exist" + ("" if not missing else " missing " + ", ".join(missing)))

    guid_re = re.compile(r"^guid: ([0-9a-f]{32})$", re.M)
    guids = []
    for p in metas:
        if p.exists():
            m = guid_re.search(p.read_text())
            if m:
                guids.append(m.group(1))
    check(len(guids) == len(set(guids)) and len(guids) == len(metas), "weathering GUIDs are unique 32-hex values")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    print("\n".join(lines))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
