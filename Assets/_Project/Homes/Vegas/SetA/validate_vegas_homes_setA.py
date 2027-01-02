#!/usr/bin/env python3
"""Offline validator for Vegas Homes Set A."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "vegas_homes_catalog_setA.json"
REQUIRED = [
    "Home_Summerlin_A",
    "Home_Summerlin_B",
    "Home_Summerlin_C",
    "Home_Henderson_A",
    "Home_Henderson_B",
    "Home_Ranch_A",
    "Home_Ranch_B",
]
AREAS = [
    "summerlin",
    "henderson",
    "green_valley",
    "downtown_huntridge",
    "spring_valley",
    "enterprise",
    "north_las_vegas",
]
ORIGIN_LAT = 36.17005
ORIGIN_LON = -115.14155
STRIP_LAT = 36.1147
STRIP_LON = -115.1728
STRIP_X = -2811.556
STRIP_Z = -6141.754


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = 111132.92 - 559.82 * math.cos(2 * lat) + 1.175 * math.cos(4 * lat)
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


def lat_lon_to_world(origin_lat: float, origin_lon: float, lat: float, lon: float) -> tuple[float, float]:
    m_lat, m_lon = meters_per_degree(origin_lat)
    return (lon - origin_lon) * m_lon, (lat - origin_lat) * m_lat


def main() -> int:
    fails = passes = 0

    def check(ok: bool, msg: str) -> None:
        nonlocal fails, passes
        if ok:
            passes += 1
            print("PASS", msg)
        else:
            fails += 1
            print("FAIL", msg)

    check(CATALOG.is_file(), "catalog exists")
    data = json.loads(CATALOG.read_text()) if CATALOG.is_file() else {}
    styles = data.get("styles", {})
    check(len(styles.get("summerlin_tract", {}).get("prefabs", [])) >= 3, "Summerlin has 3+ variants")
    check(len(styles.get("henderson_mediterranean", {}).get("prefabs", [])) >= 2, "Henderson has 2+ variants")
    check(len(styles.get("mid_century_ranch", {}).get("prefabs", [])) >= 2, "ranch has 2+ variants")
    for area in AREAS:
        check(area in data.get("areas", {}), f"area {area}")
    geo = data.get("georeference", {})
    check(geo.get("vegasJson") == "Tools/CityPipeline/city/vegas.json", "catalog points at vegas.json")
    check(abs(float(geo.get("originLat", geo.get("fallbackLat", 0))) - ORIGIN_LAT) < 1e-6, "Fremont origin lat")
    check(abs(float(geo.get("originLon", geo.get("fallbackLon", 0))) - ORIGIN_LON) < 1e-6, "Fremont origin lon")
    check(abs(float(geo.get("fallbackLat", 0)) - ORIGIN_LAT) < 1e-6, "fallback lat is Fremont Street")
    check(abs(float(geo.get("fallbackLon", 0)) - ORIGIN_LON) < 1e-6, "fallback lon is Fremont Street")
    check("Strip" not in str(geo.get("fallbackName", "")), "fallback is not the Strip anchor")
    check_point = geo.get("checkPoint", {})
    check(abs(float(check_point.get("lat", 0)) - STRIP_LAT) < 1e-6, "catalog Strip check lat")
    check(abs(float(check_point.get("lon", 0)) - STRIP_LON) < 1e-6, "catalog Strip check lon")
    check(abs(float(check_point.get("worldX", 0)) - STRIP_X) < 1e-3, "catalog Strip check worldX")
    check(abs(float(check_point.get("worldZ", 0)) - STRIP_Z) < 1e-3, "catalog Strip check worldZ")
    strip_x, strip_z = lat_lon_to_world(ORIGIN_LAT, ORIGIN_LON, STRIP_LAT, STRIP_LON)
    check(abs(strip_x - STRIP_X) < 0.01, f"Strip check x {strip_x:.3f} ~= {STRIP_X}")
    check(abs(strip_z - STRIP_Z) < 0.01, f"Strip check z {strip_z:.3f} ~= {STRIP_Z}")
    vegas_json = ROOT.parents[4] / "Tools" / "CityPipeline" / "city" / "vegas.json"
    if vegas_json.is_file():
        vegas = json.loads(vegas_json.read_text())
        check(abs(float(vegas.get("originLat", 0)) - ORIGIN_LAT) < 1e-6, "vegas.json origin lat")
        check(abs(float(vegas.get("originLon", 0)) - ORIGIN_LON) < 1e-6, "vegas.json origin lon")
        vx, vz = lat_lon_to_world(float(vegas["originLat"]), float(vegas["originLon"]), STRIP_LAT, STRIP_LON)
        check(abs(vx - STRIP_X) < 0.01 and abs(vz - STRIP_Z) < 0.01, "vegas.json Strip check point")
    geo_cs = (ROOT / "Runtime" / "VegasHomeGeoreference.cs").read_text()
    check("36.17005" in geo_cs and "-115.14155" in geo_cs, "georeference fallback is Fremont Street")
    check("36.1147" in geo_cs and "-2811.556" in geo_cs, "georeference asserts Strip check point")
    check("FallbackLat = 36.1147" not in geo_cs, "georeference no longer falls back to Strip origin")
    ids = {p.get("id") for p in data.get("prefabs", [])}
    for pid in REQUIRED:
        check(pid in ids, f"catalog prefab {pid}")
        prefab = ROOT / "Prefabs" / f"{pid}.prefab"
        check(prefab.is_file(), f"prefab file {pid}")
        if prefab.is_file():
            text = prefab.read_text(errors="replace")
            check("VegasHomeInstance" in text, f"{pid} VegasHomeInstance")
            check("LaHomeInteriorCuller" in text, f"{pid} reuses LA Core culler")
            check("LaHomeEntryMarker" in text, f"{pid} reuses LA Core entry")
            check("MeshCollider" not in text, f"{pid} no MeshCollider")
            check("m_IsActive: 0" in text, f"{pid} interior starts disabled")
        for lod in ("LOD0", "LOD1", "LOD2", "Interior"):
            mesh = ROOT / "Meshes" / f"{pid}_{lod}.obj"
            check(mesh.is_file(), f"mesh {pid}_{lod}")
            if mesh.is_file():
                tris = sum(1 for line in mesh.read_text().splitlines() if line.startswith("f "))
                budget = {"LOD0": 5000, "LOD1": 2000, "LOD2": 500, "Interior": 3000}[lod]
                check(0 < tris <= budget, f"{pid}_{lod} tris {tris} <= {budget}")
        check((ROOT / "Definitions" / f"{pid}.asset").is_file(), f"definition {pid}")

    for place in data.get("placements", []):
        for key in ("id", "name", "prefab", "lat", "lon", "heading_deg", "footprint_m", "height_m", "clear_footprint"):
            check(key in place, f"{place.get('id')} has {key}")
        check(place.get("blocksRoads") is False, f"{place.get('id')} does not block roads")
        check(len(place.get("clear_footprint", [])) >= 3, f"{place.get('id')} clear polygon")

    check((ROOT / "CREDITS.md").is_file(), "CREDITS.md")
    check((ROOT / "Runtime" / "VegasHomeGeoreference.cs").is_file(), "georeference utility")
    # LA core must remain present and unedited by this validator's scope
    la_core = ROOT.parents[1] / "LA" / "Core" / "LaHomeInteriorCuller.cs"
    check(la_core.is_file(), "LA Core still present")

    print(f"RESULT {passes} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
