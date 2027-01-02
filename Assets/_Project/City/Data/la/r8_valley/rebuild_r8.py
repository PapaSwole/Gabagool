#!/usr/bin/env python3
"""Rebuild the R8 Valley region from cached GIS."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(script: str) -> None:
    subprocess.check_call([sys.executable, str(HERE / script)])


def main() -> None:
    run("fetch_r8.py")
    run("build_r8.py")
    run("emit_r8.py")
    run("validate_r8.py")


if __name__ == "__main__":
    main()
