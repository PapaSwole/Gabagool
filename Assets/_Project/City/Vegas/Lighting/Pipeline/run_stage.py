#!/usr/bin/env python3
"""Vegas lighting and performance pipeline hook.

Coordinator can call:

    python3 Assets/_Project/City/Vegas/Lighting/Pipeline/run_stage.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from georef import ROOT, active_projection  # noqa: E402
from lighting_stage import build as build_lighting  # noqa: E402
from perf_stage import build as build_perf  # noqa: E402
from write_metas import main as write_metas  # noqa: E402

DATA = ROOT / "Assets/_Project/City/Data/vegas/lighting"


def main() -> int:
    proj, meta = active_projection()
    lighting = build_lighting()
    perf = build_perf()
    config = {
        "stage": "vegas-lighting-performance",
        "owner": "Ricky-bot-18",
        "loadMode": "upFront",
        "streaming": False,
        "georeference": meta,
        "hooks": {
            "lighting": "Assets/_Project/City/Vegas/Lighting/Runtime/VegasLightingBootstrap.cs",
            "loader": "Assets/_Project/City/Vegas/Lighting/Runtime/VegasValleyLoader.cs",
            "pipeline": "Assets/_Project/City/Vegas/Lighting/Pipeline/run_stage.py",
        },
        "outputs": [
            "Assets/_Project/City/Data/vegas/lighting/probe_layout.json",
            "Assets/_Project/City/Data/vegas/lighting/light_budget.json",
            "Assets/_Project/City/Data/vegas/lighting/day_night_presets.json",
            "Assets/_Project/City/Data/vegas/lighting/lod_impostor_manifest.json",
            "Assets/_Project/City/Data/vegas/lighting/mesh_combine_manifest.json",
            "Assets/_Project/City/Data/vegas/lighting/occlusion_setup.json",
            "Assets/_Project/City/Data/vegas/lighting/memory_budget_report.json",
            "Assets/_Project/City/Data/vegas/lighting/performance_budget_report.md",
        ],
        "reflectionProbes": len(lighting["reflectionProbes"]),
        "lightProbes": lighting["lightBudget"]["lightProbeCount"],
        "budget": perf["fullValleyBudget"],
        "withinBudgetFullValley": perf["withinBudgetFullValley"],
        "ownables": perf.get("ownables"),
        "upFrontLoader": "CityCellStreamer.SetStreamingEnabled(false) queues the catalog; VegasValleyLoader does not start a second load",
    }
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "vegas_lighting_config.json").write_text(json.dumps(config, indent=2))
    write_metas()
    print(json.dumps({"ok": True, "origin": [meta["originLat"], meta["originLon"]], "budget": perf["fullValleyBudget"]}, indent=2))
    return 0 if perf["withinBudgetFullValley"] or perf["withinBudgetCommitted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
