#!/usr/bin/env python3
"""Vegas parking stage: fetch, layout, emit, validate."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build_layout import build  # noqa: E402
from emit_assets import emit  # noqa: E402
from fetch_osm import main as fetch  # noqa: E402
from validate import main as validate  # noqa: E402


def main() -> int:
    skip_fetch = "--skip-fetch" in sys.argv
    if not skip_fetch:
        fetch()
    build()
    emit()
    return validate()


if __name__ == "__main__":
    raise SystemExit(main())
