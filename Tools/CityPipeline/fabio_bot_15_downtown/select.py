#!/usr/bin/env python3
"""Downtown cell building-type selection for Fabio-bot-15.

Keeps gameplay archetypes unchanged. Adds a downtownStyle used by the
runtime dresser: deco_midrise, glass_tower, or skip.
"""

from __future__ import annotations

HALL_IDS = {"relation_18772105"}
HALL_SCENE_NAMES = {"Bld_relation_18772105"}

# Fremont casino blocks dressed by DowntownCasinoNeonDresser, plus the
# remaining parody casino footprints in Ring 0. Leave those buildings as-is.
CASINO_IDS = {
    "way_206151453",
    "way_316174415",
    "way_316174413",
    "way_316174408",
    "way_544016653",
    "way_206291994",
    "way_206291995",
    "way_699874292",
    "way_257865725",
    "way_316174410",
    "way_902340300",
    "way_204346639",
    "way_227014225",
    "ms_ms_023013100.csv_301",
    "way_33967431",
    "way_132157010",
    "way_544016661",
    "way_206128520",
    "way_106228873",
    "relation_7774302",
    "way_106086432",
    "way_204714494",
    "way_204714499",
    "way_207127674",
    "way_544016654",
}

CASINO_NAMES = {
    "gilded nugget",
    "four jacks",
    "benny's hall",
    "fremont lodge",
    "circle resort",
    "piazza hotel",
    "golden arch hotel",
    "golden arch",
    "californian hotel",
    "californian",
    "downtown grande",
    "the ace downtown",
    "the ace",
    "gold nail",
    "depot station",
    "el cortejo",
    "neon plaza",
}

MIN_DECO_HEIGHT = 7.0
TOWER_HEIGHT = 28.0
TOWER_STORIES = 8


def _norm_name(name: str | None) -> str:
    return (name or "").strip().lower()


def is_protected(building: dict) -> bool:
    bid = str(building.get("id") or "")
    if bid in HALL_IDS or bid in CASINO_IDS:
        return True
    name = _norm_name(building.get("name"))
    if name in CASINO_NAMES:
        return True
    if "parking" in name:
        return True
    return False


def downtown_style(building: dict, ring_id: str = "ring00") -> str:
    """Return deco_midrise, glass_tower, or skip for a downtown-cell building."""
    if ring_id != "ring00":
        return "skip"
    if is_protected(building):
        return "skip"
    height = float(building.get("height") or 0.0)
    stories = int(building.get("stories") or 0)
    archetype = str(building.get("archetype") or "")
    if height >= TOWER_HEIGHT or stories >= TOWER_STORIES or archetype == "tower":
        return "glass_tower"
    if height >= MIN_DECO_HEIGHT or stories >= 3:
        # Low houses stay with the residential slice.
        if archetype == "residential" and stories < 3 and height < 9.5:
            return "skip"
        return "deco_midrise"
    return "skip"


def tag_building(building: dict, ring_id: str = "ring00") -> dict:
    building["downtownStyle"] = downtown_style(building, ring_id)
    return building


def tag_buildings(buildings: list, ring_id: str = "ring00") -> dict:
    counts = {"deco_midrise": 0, "glass_tower": 0, "skip": 0}
    for building in buildings:
        style = downtown_style(building, ring_id)
        building["downtownStyle"] = style
        counts[style] = counts.get(style, 0) + 1
    return counts
