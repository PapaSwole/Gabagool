#!/usr/bin/env python3
"""Headless Blender previews for LA/Vegas interior ambience categories."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
OUT = ROOT / "Assets/_Project/Interiors/LA/Docs/Renders"
SCRIPT = Path(__file__).resolve().parent / "blender_ambience_preview.py"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    blender = os.environ.get("BLENDER", "blender")
    cmd = [
        blender,
        "--background",
        "--python",
        str(SCRIPT),
        "--",
        str(ROOT),
        str(OUT),
    ]
    print(" ".join(cmd))
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
