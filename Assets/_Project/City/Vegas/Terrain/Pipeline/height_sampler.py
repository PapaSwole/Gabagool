#!/usr/bin/env python3
"""Sample Vegas terrain height in the Fremont local frame.

Usage:
  python3 height_sampler.py --x 0 --z 0
  python3 height_sampler.py --lat 36.17005 --lon -115.14155
"""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

from georef import LocalFrame, load_georef

ROOT = Path(__file__).resolve().parents[6]
DATA = ROOT / "Assets/_Project/City/Data/vegas/terrain"
HEADER = DATA / "height_grid.json"
GRID = DATA / "height_grid.f32"


class HeightSampler:
    def __init__(self) -> None:
        self.header = json.loads(HEADER.read_text())
        raw = GRID.read_bytes()
        self.cols = int(self.header["cols"])
        self.rows = int(self.header["rows"])
        expected = self.cols * self.rows * 4
        if len(raw) != expected:
            raise RuntimeError(f"height grid size {len(raw)} != {expected}")
        self.heights = struct.unpack("<" + "f" * (self.cols * self.rows), raw)
        self.min_x = float(self.header["minX"])
        self.min_z = float(self.header["minZ"])
        self.spacing = float(self.header["spacingMeters"])
        self.frame = LocalFrame(load_georef())

    def sample_xz(self, x: float, z: float) -> float:
        u = (x - self.min_x) / self.spacing
        v = (z - self.min_z) / self.spacing
        if u < 0 or v < 0 or u > self.cols - 1 or v > self.rows - 1:
            return 0.0
        x0 = int(u)
        z0 = int(v)
        x1 = min(x0 + 1, self.cols - 1)
        z1 = min(z0 + 1, self.rows - 1)
        tx = u - x0
        tz = v - z0
        h00 = self.heights[z0 * self.cols + x0]
        h10 = self.heights[z0 * self.cols + x1]
        h01 = self.heights[z1 * self.cols + x0]
        h11 = self.heights[z1 * self.cols + x1]
        return (h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz

    def sample_latlon(self, lat: float, lon: float) -> float:
        x, z = self.frame.to_local(lat, lon)
        return self.sample_xz(x, z)


def SampleHeight(x: float, z: float) -> float:
    return HeightSampler().sample_xz(x, z)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--x", type=float)
    parser.add_argument("--z", type=float)
    parser.add_argument("--lat", type=float)
    parser.add_argument("--lon", type=float)
    args = parser.parse_args()
    sampler = HeightSampler()
    if args.lat is not None and args.lon is not None:
        h = sampler.sample_latlon(args.lat, args.lon)
        x, z = sampler.frame.to_local(args.lat, args.lon)
        print(json.dumps({"lat": args.lat, "lon": args.lon, "x": x, "z": z, "y": h}))
        return
    if args.x is None or args.z is None:
        raise SystemExit("provide --x/--z or --lat/--lon")
    print(json.dumps({"x": args.x, "z": args.z, "y": sampler.sample_xz(args.x, args.z)}))


if __name__ == "__main__":
    main()
