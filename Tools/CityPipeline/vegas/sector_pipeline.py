#!/usr/bin/env python3
"""Shared Ring sector helper. Wrappers pass a ring id and sector number."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from ring_cells import parse_cells_arg, sector_cells  # noqa: E402
from validate_ring import validate_ring  # noqa: E402


def main_for_sector(sector: int, ring_id: str = "ring01") -> int:
    parser = argparse.ArgumentParser(description=f"Validate or rebuild {ring_id} sector {sector:02d}.")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--skip-emit", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild this sector through the shared pipeline.")
    parser.add_argument("--cells", default="")
    args = parser.parse_args()
    cells = parse_cells_arg(args.cells) or sector_cells(ring_id, sector)
    layout = Path(__file__).resolve().parents[3] / "Assets/_Project/City/Data" / ring_id / f"s{sector:02d}_layout.json"
    if args.rebuild and not args.validate_only:
        from rebuild_vegas import main as rebuild_main
        argv = [
            "rebuild_vegas.py",
            "--ring", ring_id,
            "--cells", ";".join(f"{x},{z}" for x, z in cells),
            "--no-manifest",
            "--skip-shell",
        ]
        if args.skip_fetch:
            argv.append("--skip-fetch")
        if args.skip_emit:
            argv.append("--skip-emit")
        sys.argv = argv
        rebuild_main()
    report = validate_ring(ring_id, layout_path=layout if layout.exists() else None, cells=cells, fragment=True)
    print(report)
    return 0 if "FAIL:" not in report else 1
