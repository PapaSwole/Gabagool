#!/usr/bin/env python3
"""Pick a Vegas Homes Set A prefab for an Eastside house.

Uses MeatYourMaker's catalog when it is on disk. Neighborhood, price tier, and
seed choose the style. Does not place the sample catalog coordinates.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CATALOG = ROOT / "Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json"

# Eastside neighborhoods mapped onto the Set A area ids that exist today.
def neighborhood_for(x: float, z: float) -> str:
    # Fremont frame: Maryland / UNLV sit near x=-1000..400, z=-7000..-2000.
    if x < 400:
        return "downtown_huntridge"
    if z < -7000:
        return "enterprise"
    return "spring_valley"


def price_tier(area: float, height: float) -> str:
    if area >= 220 or height >= 7.5:
        return "high"
    if area >= 140:
        return "mid"
    return "low"


def load_catalog() -> dict | None:
    if not CATALOG.exists():
        return None
    return json.loads(CATALOG.read_text())


def pick_home(building: dict, catalog: dict | None = None) -> dict:
    catalog = catalog if catalog is not None else load_catalog()
    area_id = neighborhood_for(float(building["centerX"]), float(building["centerZ"]))
    tier = price_tier(float(building.get("area") or 120), float(building.get("height") or 5))
    seed = int(building.get("seed") or 1)
    choice = {
        "neighborhood": area_id,
        "priceTier": tier,
        "seed": seed,
        "catalog": "Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json",
        "prefab": None,
        "style": "mid_century_ranch",
    }
    if not catalog:
        return choice
    prefabs = catalog.get("prefabs") or []
    matched = [p for p in prefabs if area_id in (p.get("areas") or [])]
    if not matched:
        matched = [p for p in prefabs if p.get("style") == "mid_century_ranch"] or prefabs
    if tier == "high":
        matched = sorted(matched, key=lambda p: -int(p.get("suggestedBuyPrice") or 0))
    elif tier == "low":
        matched = sorted(matched, key=lambda p: int(p.get("suggestedBuyPrice") or 0))
    picked = matched[seed % len(matched)]
    choice["prefab"] = picked.get("prefab")
    choice["style"] = picked.get("style")
    choice["prefabId"] = picked.get("id")
    choice["suggestedBuyPrice"] = picked.get("suggestedBuyPrice")
    choice["suggestedMonthlyRent"] = picked.get("suggestedMonthlyRent")
    return choice
