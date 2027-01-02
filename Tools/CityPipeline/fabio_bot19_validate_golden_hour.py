#!/usr/bin/env python3
"""Validate Fabio-bot-19 golden-hour lighting assets and scene wiring."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset"
PROFILE_META = ROOT / "Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset.meta"
BOOTSTRAP = ROOT / "Assets/_Project/City/City_Bootstrap.unity"
PLAY = ROOT / "Assets/_Project/Scenes/Block01_Play.unity"
PC_RP = ROOT / "Assets/Settings/PC_RPAsset.asset"
GRAPHICS = ROOT / "ProjectSettings/GraphicsSettings.asset"
DAY = ROOT / "Assets/_Project/City/Lighting/City_DayProfile.asset"
NIGHT = ROOT / "Assets/_Project/City/Lighting/City_NightProfile.asset"
CLOCK = ROOT / "Assets/_Project/Scripts/World/TimeOfDayManager.cs"
DAYNIGHT = ROOT / "Assets/_Project/Scripts/World/DayNightLightingController.cs"
NIGHT_VOLUME = ROOT / "Assets/_Project/Scripts/World/VegasNightVolume.cs"
LIGHTING_CS = ROOT / "Assets/_Project/City/Lighting/FabioBot19/FabioBot19GoldenHourLighting.cs"
BOOT_CS = ROOT / "Assets/_Project/City/Lighting/FabioBot19/FabioBot19GoldenHourBootstrap.cs"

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


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-city:{path}".encode()).hexdigest()


def main() -> int:
    profile_guid = guid_for("Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset")
    check(PROFILE.exists(), "golden hour volume profile exists")
    check(PROFILE_META.exists() and profile_guid in PROFILE_META.read_text(), "golden hour profile meta GUID")
    text = PROFILE.read_text() if PROFILE.exists() else ""
    check("m_Name: FabioBot19_GoldenHourProfile" in text, "profile asset name")
    check("m_Name: Tonemapping" in text and "m_Value: 2" in text, "ACES tonemapping enabled")
    check("m_Name: Bloom" in text, "bloom override present")
    check("m_Name: SplitToning" in text, "cool shadow / warm highlight split toning")
    check("m_Value: 0.95" in text and "m_Value: 0.28" in text, "bloom tuned for glass and neon")

    check(LIGHTING_CS.exists(), "runtime golden hour lighting script")
    check(BOOT_CS.exists(), "runtime golden hour bootstrap")
    lighting = LIGHTING_CS.read_text() if LIGHTING_CS.exists() else ""
    check("DefaultExecutionOrder(80)" in lighting, "runs after day/night lighting")
    check("IsNightHour" in lighting and "VegasNightVolume" in lighting, "night mode hands off to existing night volume")
    check("AmbientMode.Trilight" in lighting, "trilight ambient fill")
    check("FogMode.ExponentialSquared" in lighting, "atmospheric distance haze")

    boot = BOOTSTRAP.read_text() if BOOTSTRAP.exists() else ""
    check("m_Fog: 1" in boot, "bootstrap fog enabled")
    check("m_FogDensity: 0.0024" in boot, "bootstrap desert haze density")
    check("m_AmbientSkyColor: {r: 0.38, g: 0.52, b: 0.78, a: 1}" in boot, "bootstrap cool sky fill")
    check("m_LocalEulerAnglesHint: {x: 14, y: -32, z: 0}" in boot, "bootstrap low-angle sun")
    check("m_ColorTemperature: 3400" in boot, "bootstrap warm sun temperature")
    check(profile_guid in boot, "bootstrap global volume uses golden hour profile")
    check("m_Name: Directional Light" in boot and "m_Name: Global Volume" in boot, "bootstrap keeps lighting singletons")

    play = PLAY.read_text() if PLAY.exists() else ""
    check(profile_guid in play, "Block01_Play global volume uses golden hour profile")
    check("m_LocalEulerAnglesHint: {x: 14, y: -32, z: 0}" in play, "Block01_Play low-angle sun")
    check("startHour: 18" in play, "play session still starts at 6 PM golden hour")
    check("VegasNightVolume" in play, "Block01_Play still has night volume")
    check("DayNightLightingController" in play, "Block01_Play still has day/night lighting")

    urp = PC_RP.read_text() if PC_RP.exists() else ""
    check("m_SoftShadowsSupported: 1" in urp, "PC URP soft shadows")
    check("m_SoftShadowQuality: 3" in urp, "PC URP high soft-shadow quality")
    check("m_ShadowCascadeCount: 4" in urp, "PC URP 4 shadow cascades")
    check("m_ShadowDistance: 90" in urp, "PC URP 90 m shadow distance kept")
    check("m_LightFalloffMode: 0" in urp, "physically based inverse-square falloff")
    check("m_SupportsHDR: 1" in urp, "HDR lighting")
    check("m_ColorGradingMode: 1" in urp, "HDR color grading for ACES")
    check("m_MainLightShadowmapResolution: 4096" in urp, "PC 4096 sun shadow map")

    gfx = GRAPHICS.read_text() if GRAPHICS.exists() else ""
    check("m_LightsUseLinearIntensity: 1" in gfx, "linear light intensity")
    check("m_LightsUseColorTemperature: 1" in gfx, "physical color temperature")

    check(DAY.exists(), "day lighting profile kept")
    check(NIGHT.exists(), "night lighting profile kept")
    clock = CLOCK.read_text() if CLOCK.exists() else ""
    check("DefaultStartHour = 18f" in clock, "day/night default start remains 6 PM")
    check("NightStartHour = 19f" in clock, "night still starts at 7 PM")
    check(DAYNIGHT.exists(), "DayNightLightingController kept")
    check(NIGHT_VOLUME.exists(), "VegasNightVolume kept")

    print("\n".join(lines))
    print(f"{failed} check(s) failed, {passed} passed." if failed else f"All checks passed ({passed}).")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
