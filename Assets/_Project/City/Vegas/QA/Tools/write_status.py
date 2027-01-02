#!/usr/bin/env python3
"""Write Docs/VEGAS_VALIDATION_STATUS.md from the latest QA sweep."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]


def load(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text())


def md_escape(text: str) -> str:
    return (text or "").replace("|", "\\|")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--qa", default=str(ROOT / "Assets/_Project/City/Data/vegas/qa"))
    parser.add_argument("--out", default=str(ROOT / "Docs/VEGAS_VALIDATION_STATUS.md"))
    args = parser.parse_args()
    qa = Path(args.qa)
    sweep = load(qa / "sweep.json") or {"results": []}
    head = load(qa / "last_run.json")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "# Vegas validation status",
        "",
        f"Updated: {now}",
        "",
        "Ricky-bot-19 aggregate QA. This file reports the real checkout state. Other bots' folders were not edited.",
        "",
        "## How to re-run",
        "",
        "```bash",
        "python3 -m pip install shapely",
        "python3 Assets/_Project/City/Vegas/QA/Tools/validate_vegas.py --json-out Assets/_Project/City/Data/vegas/qa/last_run.json",
        "python3 Assets/_Project/City/Vegas/QA/Tools/sweep_branches.py --include-head",
        "python3 Assets/_Project/City/Vegas/QA/Tools/write_status.py",
        "```",
        "",
        "The sweep checks out every `cursor/vegas-*` branch and `cursor/la-city-pipeline`.",
        "",
    ]

    if head:
        geo = head.get("georef") or {}
        summary = head.get("summary") or {}
        lines += [
            "## Current checkout",
            "",
            f"- Status: **{summary.get('status', 'unknown')}**",
            f"- Georef: `{geo.get('configPath')}` origin `{geo.get('originLat')}, {geo.get('originLon')}` fallback=`{geo.get('usedFallback')}`",
            f"- Regions: `{geo.get('regionsPath')}`",
            f"- POIs: `{geo.get('poiPath')}`",
            "",
            "| Check | Severity | Message |",
            "| --- | --- | --- |",
        ]
        for item in head.get("findings") or []:
            lines.append(f"| {item.get('check')} | {item.get('severity')} | {md_escape(item.get('message', ''))} |")
        lines.append("")

        perf = next((c for c in head.get("checks") or [] if c.get("name") == "perf"), None)
        if perf:
            lines += [
                "## Performance snapshot",
                "",
                f"- Cell scenes: {perf.get('cells')}",
                f"- Prefabs scanned: {perf.get('prefabs')}",
                f"- Sampled renderers: {perf.get('sampledRenderers')}",
                f"- Unique materials in sample: {perf.get('uniqueMaterialsSample')}",
                f"- Estimated sample cube tris: {perf.get('estimatedSampleTris')}",
                f"- Estimated draw-call heuristic: {perf.get('estimatedDrawCalls')}",
                f"- City disk: {round((perf.get('cityDiskBytes') or 0) / (1024 ** 2), 1)} MiB",
                "",
                "These are offline YAML heuristics, not a Unity Profiler capture.",
                "",
            ]

    lines += [
        "## Branch sweep",
        "",
        "| Branch | SHA | Status | Fail | Warn | Pass | Dup prefab names | Orphans | Broken GUIDs | Registry | Notes |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for rec in sweep.get("results") or []:
        counts = rec.get("counts") or {}
        notes = "; ".join((rec.get("failMessages") or rec.get("warnMessages") or [])[:2])
        if rec.get("error"):
            notes = rec["error"]
        sha = (rec.get("sha") or "")[:10]
        buildings = rec.get("buildings") or {}
        registry = rec.get("registry") or {}
        registry_status = "n/a"
        if registry.get("findings"):
            registry_status = "FAIL" if any(f.get("severity") == "FAIL" for f in registry["findings"]) else "PASS"
        lines.append(
            f"| `{rec.get('branch')}` | `{sha}` | {rec.get('status')} | "
            f"{counts.get('FAIL', 0)} | {counts.get('WARN', 0)} | {counts.get('PASS', 0)} | "
            f"{buildings.get('duplicatePrefabNames', '')} | {buildings.get('orphans', '')} | "
            f"{buildings.get('brokenGuids', '')} | {registry_status} | {md_escape(notes)} |"
        )
    if not sweep.get("results"):
        lines.append("| _(sweep not run yet)_ |  |  |  |  |  |  |")

    lines += [
        "",
        "## Known coordinator gaps",
        "",
        "- `vegas.json` lives on `cursor/la-city-pipeline` until that branch merges.",
        "- World origin stays Fremont `36.17005, -115.14155`. The Strip point is a fallback only.",
        "- Existing Ring 0 still has one known building overlap: `way_864027291` x `ms_ms_023013100.csv_127`.",
        "",
        "## In-editor checks",
        "",
        "See `Assets/_Project/City/Vegas/QA/Docs/VISUAL_CHECKLIST.md`.",
        "",
    ]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
