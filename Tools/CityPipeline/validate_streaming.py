#!/usr/bin/env python3
"""Validate player-proximity city streaming, spawn gate, and per-cell dressers."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CITY = ROOT / "Assets/_Project/City"
RUNTIME = CITY / "Runtime"
CATALOG = ROOT / "Assets/StreamingAssets/GabagoolCity/streaming_catalog.json"
BUILD = ROOT / "ProjectSettings/EditorBuildSettings.asset"
LOAD = CITY / "Data/city_load_config.json"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def main() -> int:
    lines = ["player-proximity streaming validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    streamer = read(RUNTIME / "CityCellStreamer.cs")
    flags = read(RUNTIME / "CityStreamingFlags.cs")
    gate = read(RUNTIME / "CitySpawnLoadGate.cs")
    dresser = read(RUNTIME / "CityCellDressingCoordinator.cs")
    lod = read(RUNTIME / "CityBuildingLodBudget.cs")
    lights = read(RUNTIME / "CityLightNeonBudget.cs")
    bootstrap = read(RUNTIME / "CityPerformanceBootstrap.cs")
    start = read(RUNTIME / "CityStartLoader.cs")
    weathering = read(ROOT / "Assets/_Project/Art/Weathering/Runtime/WeatheringRuntime.cs")
    pbr = read(ROOT / "Assets/_Project/Art/FabioPbrWeathered/Runtime/FabioPbrWeatheredApplier.cs")
    cc0 = read(ROOT / "Assets/_Project/Art/CC0/Runtime/Cc0PropSwapper.cs")
    facade = read(ROOT / "Assets/_Project/Scripts/World/RealisticFacadeApplier.cs")
    neon = read(RUNTIME / "DowntownCasinoNeonDresser.cs")
    strip = read(CITY / "FabioBot16/Runtime/CommercialStripDresser.cs")
    culler = read(RUNTIME / "CityCellViewCuller.cs")

    check(CATALOG.exists(), "streaming catalog exists")
    catalog = json.loads(CATALOG.read_text()) if CATALOG.exists() else {}
    districts = {d.get("id"): d for d in catalog.get("districts") or []}
    check(catalog.get("cellCount", 0) >= 2000, f"catalog lists the full Vegas cell set ({catalog.get('cellCount')})")
    for ring in ("vegas_r00", "vegas_r01", "vegas_r02"):
        check(ring in districts, f"catalog includes {ring}")
        cells = (districts.get(ring) or {}).get("cells") or []
        check(len(cells) > 0, f"{ring} has cells")

    check((CITY / "Vegas/Vegas_R00/Vegas_R00_District.unity").exists(), "Ring 0 district shell exists")
    check((CITY / "Vegas/Vegas_R00/Cells/Vegas_R00_Cell_-1_-1.unity").exists(), "Downtown Plaza cell exists")
    check("SpawnPlaza" in read(CITY / "Vegas/Vegas_R00/Vegas_R00_District.unity"), "Ring 0 shell still has SpawnPlaza")

    build = read(BUILD)
    check("Vegas_R00_District.unity" in build, "Ring 0 district is in Build Settings")
    check("Vegas_R01_District.unity" in build, "Ring 1 district is in Build Settings")
    check("Vegas_R02_District.unity" in build, "Ring 2 district is in Build Settings")
    check("Vegas_R00_Cell_-1_-1.unity" in build, "plaza cell is in Build Settings")

    load = json.loads(LOAD.read_text()) if LOAD.exists() else {}
    check(load.get("defaultSpawn") == "downtown_plaza", "city start still defaults to Downtown Plaza")
    check(load.get("loadFremontAtStart") is False, "held Fremont stays unloaded at start")

    check("-nostreaming" in flags and "NoStreaming" in flags, "CityStreamingFlags reads -nostreaming")
    check("forwardBias" in streamer and "ForwardBiasMeters" in streamer, "streamer biases loads toward camera view")
    check("hysteresisMeters" in streamer, "streamer keeps load/unload hysteresis")
    check("IsServerOrStandalone" in streamer, "streamer stays multiplayer-aware")
    check("SetSpawnHold" in streamer and "downtownPlaza" in streamer, "streamer pins Downtown Plaza cells until spawn")
    check("QueueEntireCatalog" in streamer and "LoadEntireCatalog" in streamer, "streamer can load the whole map for -nostreaming")
    check("CityStreamingFlags.NoStreaming" in streamer, "streamer honors -nostreaming at boot")

    check("CitySpawnLoadGate" in bootstrap, "performance bootstrap installs the spawn gate")
    check("CityCellDressingCoordinator" in bootstrap, "performance bootstrap installs the per-cell dresser")
    check("CityBuildingLodBudget" in bootstrap, "performance bootstrap installs building LOD/HLOD")
    check("CityLightNeonBudget" in bootstrap, "performance bootstrap installs light/neon distance cull")
    check("IsSpawnReady" in gate and "DowntownPlaza" in gate, "spawn gate waits for plaza ground and cell")
    check("GateOpen" in gate, "spawn gate holds players until the plaza is ready")

    check("foreach (string cell in config.ring0Cells" not in start or "NoStreaming" in start,
          "start loader does not pull every Ring 0 cell unless -nostreaming")
    check("CityCellStreamer" in start, "start loader waits for the streamer")

    check("_doneScenes.Add(scene.name)" in facade, "realistic facade applier caches per cell")
    check("ReapplySceneSoon" in pbr, "PBR applier reapplies only the loaded cell")
    check("_doneScenes.Clear()" not in pbr, "PBR applier no longer clears the city-wide cache")
    check("ReapplySceneSoon" in weathering, "weathering reapplies only the loaded cell")
    check("Invoke(nameof(ApplyAllLoaded)" not in weathering, "weathering no longer rescans every loaded scene")
    check("SwapSceneSoon" in cc0 and "_done.Contains(scene.name)" in cc0, "CC0 swapper caches per cell")
    check("ScanLoadedScenes()" not in neon.split("void Update()")[-1][:400], "casino neon dresser does not rescan every tick")
    check("ReapplyDressedMaterials()" not in strip.split("void LateUpdate()")[-1][:400],
          "commercial strip dresser does not reapply materials every second")

    check("ForceLOD" in lod, "building LOD budget forces distant LODs")
    check("neonDistanceMeters" in lights, "neon drivers disable past a distance")
    check("CullingGroup" in culler, "camera frustum culling stays on loaded cells")

    new_scripts = [
        RUNTIME / "CityStreamingFlags.cs",
        RUNTIME / "CitySpawnLoadGate.cs",
        RUNTIME / "CityCellDressingCoordinator.cs",
        RUNTIME / "CityBuildingLodBudget.cs",
        RUNTIME / "CityLightNeonBudget.cs",
    ]
    guid_re = re.compile(r"^guid: ([0-9a-f]{32})$", re.M)
    guids = []
    missing_meta = []
    instance_id = []
    for script in new_scripts:
        check(script.exists(), f"{script.name} exists")
        meta = Path(str(script) + ".meta")
        if not meta.exists():
            missing_meta.append(meta.name)
        else:
            match = guid_re.search(meta.read_text())
            if match:
                guids.append(match.group(1))
        text = read(script)
        if "GetInstanceID" in text:
            instance_id.append(script.name)
    check(not missing_meta, "new streaming scripts have .meta files")
    check(len(guids) == len(set(guids)) and len(guids) == len(new_scripts), "new streaming GUIDs are unique")
    check(not instance_id, "new streaming scripts do not call GetInstanceID")

    fremont = read(RUNTIME / "FremontStreetCanopy.cs")
    check("FremontStreetCanopy" in fremont, "Fremont canopy runtime stays in the project")
    check((RUNTIME / "FabioBot18/FabioBot18StreetLevelDresser.cs").exists(), "street-level sidewalks stay in the project")
    check((ROOT / "Assets/_Project/Art/CC0/Runtime/Cc0PropSwapper.cs").exists(), "CC0 runtime prop swapper stays in the project")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    print("\n".join(lines))
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
