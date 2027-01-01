#!/usr/bin/env python3
"""Fetch, build, emit, and validate one Vegas ring or a single cell rebuild."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_ring import build_ring  # noqa: E402
from emit_ring import emit_ring  # noqa: E402
from fetch_ring import fetch_ring  # noqa: E402
from validate_ring import validate_ring  # noqa: E402

PIPELINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PIPELINE))
from build_streaming_catalog import main as build_streaming_catalog  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild a Gabagool Vegas 1:1 ring.")
    parser.add_argument("--ring", default="ring00")
    parser.add_argument("--skip-fetch", action="store_true")
    parser.add_argument("--skip-emit", action="store_true")
    args = parser.parse_args()
    fetch_ring(args.ring, skip_fetch=args.skip_fetch)
    layout = build_ring(args.ring)
    print(f"Wrote layout {layout}")
    if not args.skip_emit:
        emit_ring(args.ring, layout)
    report = validate_ring(args.ring)
    print(report)
    build_streaming_catalog()
    return 0 if "FAIL:" not in report else 1


if __name__ == "__main__":
    raise SystemExit(main())
