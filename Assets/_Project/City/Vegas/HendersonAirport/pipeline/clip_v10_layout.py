#!/usr/bin/env python3
"""Clip the Henderson layout to the coordinator V10 polygon and attach home picks."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[6]
SRC = ROOT / "Assets/_Project/City/Data/vegas/henderson_airport/layout.json"
OUT = ROOT / "Assets/_Project/City/Data/vegas/henderson/layout.json"
REGIONS = ROOT / "Assets/_Project/City/Data/vegas/vegas_regions.geojson"

ORIGIN_LAT = 36.17005
ORIGIN_LON = -115.14155


def meters():
    lat = math.radians(ORIGIN_LAT)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


def lonlat(x, z, m_lat, m_lon):
    return ORIGIN_LON + x / m_lon, ORIGIN_LAT + z / m_lat


def home_pick(building: dict, lon: float, lat: float) -> dict:
    seed = int(hashlib.md5(building["id"].encode()).hexdigest()[:8], 16)
    if -115.12 <= lon <= -115.05 and 36.00 <= lat <= 36.05:
        area, tier, styles = "green_valley", 1.18, ["Home_Henderson_A", "Home_Henderson_B"]
    elif lon > -115.08:
        area, tier, styles = "henderson", 1.10, ["Home_Henderson_A", "Home_Henderson_B"]
    elif lat >= 36.05:
        area, tier, styles = "spring_valley", 1.05, ["Home_Summerlin_A", "Home_Henderson_B"]
    else:
        area, tier, styles = "enterprise", 0.95, ["Home_Summerlin_C", "Home_Henderson_A"]
    prefab = styles[seed % len(styles)]
    return {
        "catalog": "Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json",
        "neighborhood": area,
        "priceTier": tier,
        "seed": seed,
        "prefab": f"Assets/_Project/Homes/Vegas/SetA/Prefabs/{prefab}.prefab",
        "buyable": True,
        "rentable": True,
        "picker": "MeatYourMaker Set A; catalog is on cursor/vegas-homes-seta-53dd until it lands",
    }


def main() -> None:
    m_lat, m_lon = meters()
    regions = json.loads(REGIONS.read_text())
    v10 = next(shape(f["geometry"]) for f in regions["features"] if f["properties"].get("id") == "V10")
    layout = json.loads(SRC.read_text())
    buildings = []
    for building in layout["buildings"]:
        lon, lat = lonlat(building["centerX"], building["centerZ"], m_lat, m_lon)
        if not v10.contains(Point(lon, lat)):
            continue
        if building.get("archetype") == "residential":
            building["homePick"] = home_pick(building, lon, lat)
        buildings.append(building)
    roads = []
    for road in layout["roads"]:
        pts = []
        for p in road["points"]:
            lon, lat = lonlat(p["x"], p["z"], m_lat, m_lon)
            if v10.contains(Point(lon, lat)):
                pts.append(p)
        if len(pts) >= 2:
            road = dict(road)
            road["points"] = pts
            roads.append(road)
    businesses = sum(
        1
        for b in buildings
        if b.get("archetype") in {"commercial", "resort", "tower"}
        or (b.get("enterable") and b.get("archetype") not in {"residential", "solid"})
    )
    homes = sum(1 for b in buildings if b.get("archetype") == "residential")
    out = {
        "regionId": "V10",
        "displayName": "Henderson, Green Valley, Harry Reid airport, south valley",
        "originLat": ORIGIN_LAT,
        "originLon": ORIGIN_LON,
        "cellSizeMeters": 128,
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "buildingCount": len(buildings),
        "businessCandidates": businesses,
        "homeCandidates": homes,
        "roadCount": len(roads),
        "buildings": buildings,
        "roads": roads,
        "heroes": layout.get("heroes") or [],
        "attribution": layout.get("attribution"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out))
    summary = {k: out[k] for k in ("regionId", "buildingCount", "businessCandidates", "homeCandidates", "roadCount")}
    (OUT.parent / "layout_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
