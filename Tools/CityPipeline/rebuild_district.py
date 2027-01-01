#!/usr/bin/env python3
"""Fetch GIS, write city_layout JSON, emit Unity YAML, and validate a district."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fetch_district import fetch_district  # noqa: E402
from build_layout import build_layout  # noqa: E402
from emit_unity import emit_district  # noqa: E402
from validate_district import validate_district  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild a Gabagool city district from GIS.")
    parser.add_argument("--district", default="fremont")
    parser.add_argument("--skip-fetch", action="store_true", help="Reuse cached Overpass/city downloads.")
    parser.add_argument("--skip-emit", action="store_true")
    parser.add_argument("--from-layout", action="store_true", help="Reuse committed layout JSON; skip GIS fetch.")
    args = parser.parse_args()

    cfg_layout = None
    if args.from_layout:
        from fetch_district import load_district

        cfg_layout = ROOT / load_district(args.district)["layoutPath"]
        layout_path = cfg_layout
        print(f"Reusing layout {layout_path}")
    else:
        cache = fetch_district(args.district, skip_fetch=args.skip_fetch)
        layout_path = build_layout(args.district, cache)
        print(f"Wrote layout {layout_path}")
    if not args.skip_emit:
        emit_district(args.district, layout_path)
    report = validate_district(args.district)
    print(report)
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
