#!/usr/bin/env python3
"""Residential cell building-type selection for Fabio-bot-17.

Keeps gameplay archetypes unchanged. Adds residentialStyle used by the
runtime dresser: spanish_colonial, midcentury, or skip.
"""

from __future__ import annotations

MAX_HOUSE_HEIGHT = 14.0
MAX_HOUSE_STORIES = 4
MIN_HOUSE_SPAN = 4.5
MAX_HOUSE_SPAN = 48.0


def _downtown_claimed(building: dict, ring_id: str) -> bool:
    if ring_id != "ring00":
        return False
    try:
        from fabio_bot_15_downtown.select import downtown_style
    except ImportError:
        import sys
        from pathlib import Path

        pipeline = Path(__file__).resolve().parents[1]
        if str(pipeline) not in sys.path:
            sys.path.insert(0, str(pipeline))
        from fabio_bot_15_downtown.select import downtown_style
    return downtown_style(building, "ring00") != "skip"


def residential_style(building: dict, ring_id: str = "") -> str:
    """Return spanish_colonial, midcentury, or skip for a residential building."""
    if bool(building.get("enterable")):
        return "skip"
    if str(building.get("archetype") or "") != "residential":
        return "skip"
    name = str(building.get("name") or "").lower()
    if "parking" in name:
        return "skip"
    height = float(building.get("height") or 0.0)
    stories = int(building.get("stories") or 0)
    width = float(building.get("width") or 0.0)
    depth = float(building.get("depth") or 0.0)
    if height > MAX_HOUSE_HEIGHT or stories >= MAX_HOUSE_STORIES + 1:
        return "skip"
    if min(width, depth) < MIN_HOUSE_SPAN:
        return "skip"
    if max(width, depth) > MAX_HOUSE_SPAN:
        return "skip"
    if _downtown_claimed(building, ring_id or str(building.get("ringId") or "")):
        return "skip"

    seed = int(building.get("seed") or 0)
    ranch = stories <= 1 and max(width, depth) >= 13.0 and min(width, depth) >= 7.5
    if ranch and (seed % 100) < 58:
        return "midcentury"
    if (seed % 100) < 32:
        return "midcentury"
    return "spanish_colonial"


def tag_building(building: dict, ring_id: str = "") -> dict:
    building["residentialStyle"] = residential_style(building, ring_id)
    return building


def tag_buildings(buildings: list, ring_id: str = "") -> dict:
    counts = {"spanish_colonial": 0, "midcentury": 0, "skip": 0}
    for building in buildings:
        style = residential_style(building, ring_id)
        building["residentialStyle"] = style
        counts[style] = counts.get(style, 0) + 1
    return counts
