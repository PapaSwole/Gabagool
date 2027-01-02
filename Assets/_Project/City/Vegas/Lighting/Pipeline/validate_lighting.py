#!/usr/bin/env python3
"""Validate Vegas lighting placement, budget files, and road clearance."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from georef import ROOT, active_projection  # noqa: E402

DATA = ROOT / "Assets/_Project/City/Data/vegas/lighting"
LIGHTING = ROOT / "Assets/_Project/City/Vegas/Lighting"


def check(cond: bool, message: str, failures: list[str]) -> None:
    status = "PASS" if cond else "FAIL"
    print(f"{status}: {message}")
    if not cond:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    proj, meta = active_projection()
    check(abs(meta["originLat"] - 36.17005) < 1e-4, "origin lat is Fremont 36.17005", failures)
    check(abs(meta["originLon"] + 115.14155) < 1e-4, "origin lon is Fremont -115.14155", failures)
    sx, sz = proj.to_local(36.1147, -115.1728)
    check(abs(sx + 2811.556) < 8.0, f"strip fallback x near -2811.556 (got {sx:.3f})", failures)
    check(abs(sz + 6141.754) < 8.0, f"strip fallback z near -6141.754 (got {sz:.3f})", failures)

    required = [
        DATA / "probe_layout.json",
        DATA / "light_budget.json",
        DATA / "day_night_presets.json",
        DATA / "lod_impostor_manifest.json",
        DATA / "mesh_combine_manifest.json",
        DATA / "occlusion_setup.json",
        DATA / "memory_budget_report.json",
        DATA / "performance_budget_report.md",
        LIGHTING / "Hdri/syferfontein_1d_clear_puresky_2k.hdr",
        LIGHTING / "Hdri/qwantani_night_puresky_2k.hdr",
        LIGHTING / "Runtime/VegasLightingRig.cs",
        LIGHTING / "Runtime/VegasValleyLoader.cs",
        LIGHTING / "VISUAL_CHECKLIST.md",
        LIGHTING / "CREDITS.md",
        LIGHTING / "FOR_FABIO.md",
    ]
    for path in required:
        check(path.exists(), f"exists {path.relative_to(ROOT)}", failures)

    probes = json.loads((DATA / "probe_layout.json").read_text())
    check(len(probes["reflectionProbes"]) >= 16, "at least 16 Strip/downtown reflection probes", failures)
    check(400 <= probes["lightBudget"]["lightProbeCount"] <= 12000, "light probe count stays inside a bakeable budget", failures)
    check(probes.get("noColliders") is True, "lighting placements declare no colliders", failures)
    for probe in probes["reflectionProbes"]:
        check(probe["y"] >= 8.0, f"probe {probe['id']} sits above the roadway", failures)

    budget = json.loads((DATA / "memory_budget_report.json").read_text())
    check(budget["streaming"] is False, "streaming stays off", failures)
    check(budget["loadMode"] == "upFront", "load mode is up front", failures)
    loader = (LIGHTING / "Runtime/VegasValleyLoader.cs").read_text()
    check("UsedStreamerPath" in loader, "valley loader defers to CityCellStreamer", failures)
    check("LoadSceneAsync" in loader, "valley loader keeps a fallback load path", failures)
    fabio = LIGHTING / "FOR_FABIO.md"
    check(fabio.exists() and "For Fabio" in fabio.read_text(), "For Fabio note is present", failures)
    check("trianglesDrawnTypical" in budget["measuredBudget"], "report includes triangles", failures)
    check("drawCallsTypical" in budget["measuredBudget"], "report includes draw calls", failures)
    check("residentMemoryGB" in budget["measuredBudget"], "report includes memory", failures)

    cs_files = list((LIGHTING / "Runtime").glob("*.cs")) + list((LIGHTING / "Editor").glob("*.cs"))
    for path in cs_files:
        text = path.read_text()
        check("GetInstanceID(" not in text, f"{path.name} does not call GetInstanceID", failures)
        check("KeyCode.F7" not in text and "KeyCode.F9" not in text, f"{path.name} does not bind F7/F9", failures)

    print("failures", len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
