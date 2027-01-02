#!/usr/bin/env python3
"""Emit stable ownable business and home records for the Vegas valley.

Existing game code and the rival tycoons discover purchasable property through
BusinessProperty. This tool writes the registry those records are built from.
It does not edit Assets/_Project/Scripts/.

Region bots fill a quota with:

  python3 Tools/CityPipeline/city/emit_ownables.py --region V10 --layout path/to/layout.json

The coordinator run with no --region rebuilds Ring 0-2 from the committed layouts
and keeps every previously assigned businessIndex.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "Assets/_Project/City/Data"
REGISTRY = DATA / "vegas/vegas_ownable_registry.json"
STREAM = ROOT / "Assets/StreamingAssets/GabagoolCity/vegas_ownable_registry.json"
MANIFEST = DATA / "vegas/vegas_poi_manifest.json"
REGIONS = DATA / "vegas/vegas_regions.geojson"

ORIGIN_LAT = 36.17005
ORIGIN_LON = -115.14155
INDEX_BASE = 16

BUSINESS_ARCHETYPES = {"commercial", "resort", "tower"}
HOME_ARCHETYPES = {"residential"}


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


M_LAT, M_LON = meters_per_degree(ORIGIN_LAT)


def to_lonlat(x: float, z: float) -> tuple[float, float]:
    return ORIGIN_LON + x / M_LON, ORIGIN_LAT + z / M_LAT


def load_regions() -> dict:
    doc = json.loads(REGIONS.read_text())
    return {
        feat["properties"]["id"]: shape(feat["geometry"])
        for feat in doc["features"]
        if feat["properties"].get("kind") == "land"
    }


def region_of(polys: dict, x: float, z: float) -> str | None:
    lon, lat = to_lonlat(x, z)
    point = Point(lon, lat)
    for rid, poly in polys.items():
        if poly.contains(point):
            return rid
    return None


def load_layouts(paths: list[Path]) -> list[dict]:
    buildings = []
    seen = set()
    for path in paths:
        layout = json.loads(path.read_text())
        for building in layout.get("buildings") or []:
            bid = building.get("id")
            if not bid or bid in seen:
                continue
            seen.add(bid)
            buildings.append(building)
    return buildings


def default_layouts() -> list[Path]:
    paths = [DATA / "ring00_layout.json", DATA / "ring01_layout.json"]
    ring02 = DATA / "ring02"
    if ring02.exists():
        paths.extend(sorted(ring02.glob("*layout*.json")))
    return [p for p in paths if p.exists()]


def price_for(kind: str, building: dict) -> tuple[int, int]:
    area = float(building.get("area") or 80)
    height = float(building.get("height") or 8)
    if kind == "home":
        price = int(max(18000, min(250000, 12000 + area * 45 + height * 400)))
        income = max(40, price // 400)
        return price, income
    archetype = building.get("archetype")
    if archetype == "resort":
        price = int(max(80000, min(900000, 40000 + area * 20)))
        income = max(400, price // 250)
        return price, income
    if archetype == "tower":
        price = int(max(50000, min(600000, 30000 + area * 25 + height * 200)))
        income = max(300, price // 280)
        return price, income
    price = int(max(2500, min(120000, 2000 + area * 35)))
    income = max(80, price // 20)
    return price, income


def display_name(kind: str, building: dict) -> str:
    name = (building.get("name") or "").strip()
    if name:
        return ("Home: " if kind == "home" else "") + name
    label = "Home" if kind == "home" else (building.get("archetype") or "Business").title()
    return f"{label} {building['id']}"


def load_registry() -> dict:
    if REGISTRY.exists():
        return json.loads(REGISTRY.read_text())
    return {"nextIndex": INDEX_BASE, "records": []}


def emit(region: str | None, layout_paths: list[Path]) -> dict:
    manifest = json.loads(MANIFEST.read_text())
    quotas = manifest["regionQuotas"]
    polys = load_regions()
    registry = load_registry()
    by_stable = {rec["stableId"]: rec for rec in registry["records"]}
    buildings = load_layouts(layout_paths)

    buckets: dict[str, dict[str, list]] = {}
    for building in buildings:
        rid = region_of(polys, float(building["centerX"]), float(building["centerZ"]))
        if rid is None:
            continue
        if region and rid != region:
            continue
        archetype = building.get("archetype")
        kind = None
        if archetype in BUSINESS_ARCHETYPES or (building.get("enterable") and archetype not in HOME_ARCHETYPES and archetype != "solid"):
            kind = "business"
        elif archetype in HOME_ARCHETYPES:
            kind = "home"
        if kind is None:
            continue
        buckets.setdefault(rid, {"business": [], "home": []})[kind].append(building)

    for rid, groups in buckets.items():
        quota = quotas[rid]
        for kind, limit_key in (("business", "businesses"), ("home", "homes")):
            chosen = sorted(groups[kind], key=lambda b: b["id"])[: quota[limit_key]]
            for building in chosen:
                stable = f"vegas.{rid.lower()}.{building['id']}"
                if stable in by_stable:
                    rec = by_stable[stable]
                else:
                    idx = int(registry["nextIndex"])
                    registry["nextIndex"] = idx + 1
                    price, income = price_for(kind, building)
                    rec = {
                        "stableId": stable,
                        "businessIndex": idx,
                        "region": rid,
                        "kind": kind,
                        "buildingId": building["id"],
                        "businessName": display_name(kind, building),
                        "purchasePrice": price,
                        "incomePerTick": income,
                        "x": round(float(building["centerX"]), 3),
                        "y": 0.2,
                        "z": round(float(building["centerZ"]), 3),
                        "yawDeg": round(float(building.get("yawDeg") or 0), 3),
                        "component": "Gabagool.Economy.BusinessProperty",
                        "networkObject": True,
                        "buyable": True,
                        "rentable": kind == "home",
                    }
                    by_stable[stable] = rec
                    registry["records"].append(rec)

    registry["records"].sort(key=lambda r: r["businessIndex"])
    registry["component"] = "Gabagool.Economy.BusinessProperty"
    registry["note"] = (
        "Runtime binder Assets/_Project/City/Runtime/VegasOwnableRuntime.cs creates "
        "BusinessProperty + NetworkObject from this registry. businessIndex values are stable. "
        "Rival asking-price sync packs businessIndex in 10 bits; Kota must widen that pack before indices exceed 1023."
    )
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(registry, indent=2) + "\n"
    REGISTRY.write_text(text)
    STREAM.parent.mkdir(parents=True, exist_ok=True)
    STREAM.write_text(text)
    return registry


def counts(registry: dict) -> dict:
    out = {}
    for rec in registry["records"]:
        slot = out.setdefault(rec["region"], {"businesses": 0, "homes": 0})
        if rec["kind"] == "home":
            slot["homes"] += 1
        else:
            slot["businesses"] += 1
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Emit Vegas ownable BusinessProperty records.")
    parser.add_argument("--region", help="Limit emission to one region id, for a region bot.")
    parser.add_argument("--layout", action="append", default=[], help="Layout JSON to read. Repeatable.")
    args = parser.parse_args()
    paths = [Path(p) for p in args.layout] if args.layout else default_layouts()
    registry = emit(args.region, paths)
    tallies = counts(registry)
    businesses = sum(v["businesses"] for v in tallies.values())
    homes = sum(v["homes"] for v in tallies.values())
    print(f"records {len(registry['records'])} businesses {businesses} homes {homes}")
    for rid in sorted(tallies):
        print(f"  {rid} businesses {tallies[rid]['businesses']} homes {tallies[rid]['homes']}")


if __name__ == "__main__":
    main()
