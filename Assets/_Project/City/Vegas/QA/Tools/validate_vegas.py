#!/usr/bin/env python3
"""Aggregate Vegas QA validator for one checkout."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from checks import (  # noqa: E402
    check_business_ids,
    check_door_clear_zones,
    check_navmesh,
    check_overlap_62,
    check_performance,
    check_poi_coverage,
    check_buildings_audit,
    check_interior_registries,
    check_quality,
    check_region_overlaps,
    check_road_blockage,
    summarize,
)
from georef import load_bundle  # noqa: E402

ROOT = Path(__file__).resolve().parents[6]


def validate_tree(root: Path, allow_pipeline: bool = True) -> dict:
    bundle = load_bundle(root, allow_pipeline=allow_pipeline)
    checks = [
        check_overlap_62(root),
        check_road_blockage(root),
        check_region_overlaps(root, bundle),
        check_poi_coverage(root, bundle),
        check_door_clear_zones(root),
        check_business_ids(root),
        check_navmesh(root),
        check_quality(root),
        check_performance(root),
        check_interior_registries(root),
        check_buildings_audit(root),
    ]
    findings = []
    for check in checks:
        findings.extend(check.get("findings") or [])
    summary = summarize(findings)
    cfg = bundle["config"]
    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "georef": {
            "configPath": cfg.get("configPath"),
            "originLat": cfg.get("originLat"),
            "originLon": cfg.get("originLon"),
            "originName": cfg.get("originName"),
            "usedFallback": cfg.get("usedFallback"),
            "regionsPath": bundle.get("regionsPath"),
            "poiPath": bundle.get("poiPath"),
            "georeferencePath": bundle.get("georeferencePath"),
        },
        "summary": summary,
        "checks": checks,
        "findings": findings,
    }


def print_report(report: dict) -> None:
    geo = report["georef"]
    print("vegas QA validation")
    print(f"root: {report['root']}")
    print(
        f"georef: {geo.get('configPath')} origin {geo.get('originLat')}, {geo.get('originLon')} "
        f"fallback={geo.get('usedFallback')}"
    )
    print(f"regions: {geo.get('regionsPath')}  pois: {geo.get('poiPath')}")
    for item in report["findings"]:
        print(f"{item['severity']}: [{item['check']}] {item['message']}")
    summary = report["summary"]
    print(
        f"{summary['status']}: "
        f"{summary['counts'].get('FAIL', 0)} fail, "
        f"{summary['counts'].get('WARN', 0)} warn, "
        f"{summary['counts'].get('PASS', 0)} pass"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Vegas QA aggregate validator.")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--json-out")
    parser.add_argument("--no-pipeline", action="store_true")
    parser.add_argument("--strict", action="store_true", help="exit 1 on FAIL findings")
    args = parser.parse_args()
    report = validate_tree(Path(args.root).resolve(), allow_pipeline=not args.no_pipeline)
    print_report(report)
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        slim = dict(report)
        for check in slim["checks"]:
            check.pop("raw", None)
        out.write_text(json.dumps(slim, indent=2) + "\n")
    if args.strict and report["summary"]["status"] == "FAIL":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
