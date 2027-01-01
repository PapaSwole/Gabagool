#!/usr/bin/env python3
"""Fetch, build, emit, and validate one Vegas ring or a single cell rebuild."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from fetch_ring import fetch_ring  # noqa: E402
from validate_ring import validate_ring  # noqa: E402
from validate_spawn import validate_spawn  # noqa: E402
from ring_cells import parse_cells_arg  # noqa: E402

from build_streaming_catalog import main as build_streaming_catalog  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild a Gabagool Vegas 1:1 ring.")
    parser.add_argument("--ring", default="ring00")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--skip-emit", action="store_true")
    parser.add_argument("--from-layout", action="store_true", help="Reuse committed layout JSON and skip GIS fetch/build.")
    parser.add_argument("--plaza-only", action="store_true", help="Refresh spawn plaza, district shell, manifest, and bootstrap camera.")
    parser.add_argument("--cells", default="", help="Optional cell subset as x,z;x,z")
    parser.add_argument("--no-manifest", action="store_true", help="Do not rewrite vegas_manifest.json.")
    parser.add_argument("--skip-shell", action="store_true", help="Do not rewrite the district shell scene.")
    args = parser.parse_args()
    cells = parse_cells_arg(args.cells)
    layout_path = Path(__file__).resolve().parents[3] / "Assets/_Project/City/Data" / f"{args.ring}_layout.json"
    if args.from_layout or args.plaza_only:
        if not layout_path.exists():
            raise SystemExit(f"Missing layout {layout_path}")
        layout = layout_path
        if args.ring == "ring00":
            from emit_plaza import ensure_layout_plaza
            ensure_layout_plaza(layout_path)
    else:
        fetch_ring(args.ring, skip_fetch=args.skip_fetch)
        from build_ring import build_ring
        layout = build_ring(args.ring, cells=cells)
        print(f"Wrote layout {layout}")
    if not args.skip_emit:
        if args.plaza_only:
            from emit_plaza import emit_district_shell, patch_bootstrap_camera, patch_manifest, write_load_config
            payload = __import__("json").loads(layout_path.read_text())
            plaza = emit_district_shell(payload)
            patch_manifest(payload, plaza)
            write_load_config(plaza)
            patch_bootstrap_camera(plaza)
        else:
            from emit_ring import emit_ring
            emit_ring(
                args.ring,
                layout,
                cells=cells,
                write_manifest=not args.no_manifest,
                emit_shell=not args.skip_shell and not cells,
            )
    report = validate_ring(args.ring, cells=cells)
    print(report)
    spawn_report = validate_spawn() if args.ring == "ring00" else ""
    if spawn_report:
        print(spawn_report)
    if not args.no_manifest:
        build_streaming_catalog()
    failed = "FAIL:" in report or "FAIL:" in spawn_report
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
