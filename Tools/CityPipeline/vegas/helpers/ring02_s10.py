#!/usr/bin/env python3
"""Ring 2 sector 10 thin shim. Shared pipeline owns fetch, build, emit, and validate."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sector_pipeline import main_for_sector  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main_for_sector(10, "ring02"))
