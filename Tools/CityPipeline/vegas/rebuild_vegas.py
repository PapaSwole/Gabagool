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


def write_ring01_fragments(layout_path: Path) -> None:
    import json
    from ring_cells import sector_cells

    layout = json.loads(Path(layout_path).read_text())
    folder = Path(__file__).resolve().parents[3] / "Assets/_Project/City/Data/ring01"
    folder.mkdir(parents=True, exist_ok=True)
    for sector in range(1, 11):
        cells = set(sector_cells("ring01", sector))
        frag = dict(layout)
        frag["sector"] = sector
        frag["displayName"] = f"Ring 1 sector {sector:02d}"
        frag["cells"] = [c for c in layout.get("cells") or [] if (int(c["x"]), int(c["z"])) in cells]
        frag["buildings"] = [b for b in layout.get("buildings") or [] if (int(b["cellX"]), int(b["cellZ"])) in cells]
        frag["dressing"] = [d for d in layout.get("dressing") or [] if (int(d.get("cellX", 0)), int(d.get("cellZ", 0))) in cells]
        frag["roads"] = layout.get("roads") or []
        frag["buildingCount"] = len(frag["buildings"])
        frag["dressingCount"] = len(frag["dressing"])
        frag["enterableCount"] = sum(1 for b in frag["buildings"] if b.get("enterable"))
        frag["cellCount"] = len(frag["cells"])
        (folder / f"s{sector:02d}_layout.json").write_text(json.dumps(frag, separators=(",", ":")) + "\n")
    print("Wrote Ring 1 sector fragments from cleared layout")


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
        if not layout_path.exists() and args.ring == "ring01":
            from overlap import assemble_ring01_layout
            assembled = assemble_ring01_layout()
            layout_path.write_text(__import__("json").dumps(assembled, separators=(",", ":")) + "\n")
        if not layout_path.exists():
            raise SystemExit(f"Missing layout {layout_path}")
        layout = layout_path
        if not args.plaza_only:
            from clearance import apply_clearance
            payload = __import__("json").loads(layout_path.read_text())
            extra = None
            if args.ring != "ring00":
                ring0_path = layout_path.parent / "ring00_layout.json"
                if ring0_path.exists():
                    extra = __import__("json").loads(ring0_path.read_text()).get("buildings") or []
            payload = apply_clearance(payload, extra_obstacles=extra)
            layout_path.write_text(__import__("json").dumps(payload, separators=(",", ":")) + "\n")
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
            # emit_unity imports Tools/CityPipeline/geom.py; build_ring caches vegas/geom.py.
            sys.modules.pop("geom", None)
            if str(PIPELINE) in sys.path:
                sys.path.remove(str(PIPELINE))
            sys.path.insert(0, str(PIPELINE))
            from emit_ring import emit_ring
            emit_ring(
                args.ring,
                layout,
                cells=cells,
                write_manifest=not args.no_manifest,
                emit_shell=not args.skip_shell and not cells,
            )
            if args.ring == "ring01" and not cells:
                write_ring01_fragments(Path(layout) if not isinstance(layout, Path) else layout)
    if not args.no_manifest:
        build_streaming_catalog()
    report = validate_ring(args.ring, cells=cells)
    print(report)
    spawn_report = validate_spawn() if args.ring == "ring00" else ""
    if spawn_report:
        print(spawn_report)
    failed = "FAIL:" in report or "FAIL:" in spawn_report
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
