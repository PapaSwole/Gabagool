#!/usr/bin/env python3
"""Blender CLI look-board of CC0 Vegas PBR maps used by the quality checks."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
OUT = ROOT / "Assets/_Project/City/Vegas/QA/Previews"
SCRIPT = Path(__file__).resolve().parent / "_blender_lookboard.py"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    blender = "blender"
    cmd = [
        blender,
        "--background",
        "--python",
        str(SCRIPT),
        "--",
        str(ROOT),
        str(OUT / "vegas_qa_pbr_lookboard.png"),
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
