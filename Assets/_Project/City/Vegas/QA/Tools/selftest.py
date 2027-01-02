#!/usr/bin/env python3
"""Fast self-test for georef projection and SAT overlap."""

from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from geom import obb_corners, sat_overlap  # noqa: E402
from georef import STRIP_FALLBACK, load_city_config, project  # noqa: E402

ROOT = Path(__file__).resolve().parents[6]


def main() -> int:
    cfg = load_city_config(ROOT, allow_pipeline=True)
    assert cfg["originLat"] is not None
    x, z = project(cfg["originLat"], cfg["originLon"], cfg["originLat"], cfg["originLon"])
    assert abs(x) < 1e-6 and abs(z) < 1e-6, (x, z)

    # Strip fallback sits southwest of the Fremont origin.
    sx, sz = project(STRIP_FALLBACK["originLat"], STRIP_FALLBACK["originLon"], 36.17005, -115.14155)
    assert sx < -2000 and sz < -5000, (sx, sz)

    a = obb_corners(0, 0, 10, 10, 0)
    b = obb_corners(4, 0, 10, 10, 0)
    c = obb_corners(20, 0, 10, 10, 0)
    assert sat_overlap(a, b)
    assert not sat_overlap(a, c)
    print("PASS: vegas QA selftest")
    print(f"config {cfg.get('configPath')} origin {cfg['originLat']}, {cfg['originLon']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
