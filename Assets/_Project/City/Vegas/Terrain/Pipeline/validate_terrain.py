#!/usr/bin/env python3
"""Validate Vegas terrain height, flatten zone, meshes, and road clearance."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from georef import LocalFrame, load_georef  # noqa: E402
from height_sampler import HeightSampler  # noqa: E402

ROOT = Path(__file__).resolve().parents[6]
DATA = ROOT / "Assets/_Project/City/Data/vegas/terrain"
TERRAIN = ROOT / "Assets/_Project/City/Vegas/Terrain"


def fail(msg: str, errors: list[str]) -> None:
    errors.append(msg)
    print("FAIL", msg)


def main() -> int:
    errors: list[str] = []
    georef = load_georef()
    frame = LocalFrame(georef)
    sampler = HeightSampler()

    y0 = sampler.sample_xz(0.0, 0.0)
    if abs(y0) > 0.35:
        fail(f"origin height {y0:.3f} is not near 0", errors)
    else:
        print(f"OK origin height {y0:.3f}")

    flatten = json.loads((DATA / "ring_offset_report.json").read_text())
    if flatten["maxAbsHeightInFlattenMeters"] > 0.75:
        fail(f"flatten zone residual {flatten['maxAbsHeightInFlattenMeters']:.3f} m", errors)
    else:
        print(f"OK flatten residual {flatten['maxAbsHeightInFlattenMeters']:.3f} m")

    # Strip sits south-west of Fremont; after flatten blend it may rise.
    sx, sz = frame.to_local(36.1147, -115.1728)
    ys = sampler.sample_xz(sx, sz)
    print(f"OK strip sample x={sx:.1f} z={sz:.1f} y={ys:.2f}")

    tiles = list((TERRAIN / "Meshes/Tiles").glob("*_LOD0.obj"))
    if len(tiles) < 20:
        fail(f"expected valley tiles, found {len(tiles)}", errors)
    else:
        print(f"OK lod0 tiles {len(tiles)}")

    for backdrop in ("spring_mountains", "red_rock", "sunrise_mountain", "frenchman_mountain"):
        path = TERRAIN / f"Meshes/Backdrop/{backdrop}_LOD0.obj"
        if not path.exists():
            fail(f"missing backdrop {path.name}", errors)
        else:
            print(f"OK backdrop {backdrop}")

    for mat in ("M_Vegas_Desert", "M_Vegas_Gravel", "M_Vegas_Lawn", "M_Vegas_Wash", "M_Vegas_RedRock", "M_Vegas_Mountain"):
        if not (TERRAIN / f"Materials/{mat}.mat").exists():
            fail(f"missing material {mat}", errors)

    scene = TERRAIN / "Scenes/Vegas_Terrain.unity"
    if not scene.exists():
        fail("missing Vegas_Terrain.unity", errors)
    else:
        text = scene.read_text()
        if "m_Fog: 1" not in text:
            fail("terrain scene fog is off", errors)
        print("OK terrain scene")

    # Existing road layouts must sit on sampled terrain without a >2 m gap in rings 0-2.
    road_hits = 0
    max_gap = 0.0
    for layout_path in [
        ROOT / "Assets/_Project/City/Data/ring00_layout.json",
        ROOT / "Assets/_Project/City/Data/ring01_layout.json",
    ]:
        if not layout_path.exists():
            continue
        layout = json.loads(layout_path.read_text())
        for road in layout.get("roads") or []:
            pts = road.get("points") or road.get("polyline") or []
            for pt in pts[:: max(1, len(pts) // 4 or 1)]:
                if isinstance(pt, dict):
                    x = float(pt.get("x", 0))
                    z = float(pt.get("z", 0))
                elif isinstance(pt, (list, tuple)) and len(pt) >= 2:
                    x = float(pt[0])
                    z = float(pt[1])
                else:
                    continue
                gap = abs(sampler.sample_xz(x, z))
                max_gap = max(max_gap, gap)
                if gap > 2.0:
                    road_hits += 1
    if road_hits:
        fail(f"{road_hits} ring 0-1 road samples float more than 2 m (max {max_gap:.2f})", errors)
    else:
        print(f"OK ring 0-1 roads sit on terrain (max gap {max_gap:.3f} m)")

    report = {
        "ok": not errors,
        "errors": errors,
        "originY": y0,
        "stripY": ys,
        "tileLod0": len(tiles),
        "maxRoadGap": max_gap,
    }
    (DATA / "validation_report.json").write_text(json.dumps(report, indent=2) + "\n")
    if errors:
        print("VALIDATION FAILED")
        return 1
    print("VALIDATION PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
