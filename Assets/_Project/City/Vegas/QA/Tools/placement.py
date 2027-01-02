#!/usr/bin/env python3
"""Place a WGS84 point into the Vegas local tangent plane.

Reads vegas.json / config/cities/vegas.json when present. Falls back to the
pipeline branch, then to the Strip anchor only if no config exists.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from georef import load_city_config, project  # noqa: E402

ROOT = Path(__file__).resolve().parents[6]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lat", type=float, required=True)
    parser.add_argument("--lon", type=float, required=True)
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    cfg = load_city_config(Path(args.root), allow_pipeline=True)
    x, z = project(args.lat, args.lon, cfg["originLat"], cfg["originLon"])
    print(
        json.dumps(
            {
                "lat": args.lat,
                "lon": args.lon,
                "x": round(x, 3),
                "z": round(z, 3),
                "originLat": cfg["originLat"],
                "originLon": cfg["originLon"],
                "configPath": cfg.get("configPath"),
                "usedFallback": cfg.get("usedFallback"),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
