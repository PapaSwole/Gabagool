#!/usr/bin/env python3
"""Validate one LA region layout: polygon clip, landmark clearance, overlaps."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from shapely.geometry import Polygon, box
from shapely.strtree import STRtree

CITY = Path(__file__).resolve().parent
ROOT = CITY.parents[2]
sys.path.insert(0, str(CITY))
sys.path.insert(0, str(CITY.parent / "vegas"))

from config import load_city, region_feature, region_polygon  # noqa: E402
from projection import LocalTangentPlane  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="la")
    parser.add_argument("--region", required=True)
    args = parser.parse_args()

    cfg = load_city(args.city)
    feat = region_feature(cfg, args.region)
    layout = json.loads((ROOT / feat["properties"]["dataRoot"] / "layout.json").read_text())
    proj = LocalTangentPlane(cfg["originLat"], cfg["originLon"])
    poly = region_polygon(cfg, args.region)
    manifest = json.loads((ROOT / cfg["poiManifest"]).read_text())

    errors = []
    footprints = []
    for b in layout["buildings"]:
        fp = Polygon([(p["x"], p["z"]) for p in b["footprint"]])
        if not fp.is_valid:
            fp = fp.buffer(0)
        footprints.append(fp)
        lat, lon = proj.to_wgs84(b["centerX"], b["centerZ"])
        from shapely.geometry import Point

        if not poly.buffer(1e-6).contains(Point(lon, lat)):
            errors.append(f"outside region {b['id']}")

    for item in manifest.get("landmarkReservations") or []:
        if item.get("region") != args.region:
            continue
        x, z = proj.to_local(item["lat"], item["lon"])
        w = item["footprintMeters"]["width"]
        d = item["footprintMeters"]["depth"]
        reserved = box(x - w / 2, z - d / 2, x + w / 2, z + d / 2)
        for b, fp in zip(layout["buildings"], footprints):
            if fp.intersects(reserved):
                errors.append(f"landmark {item['id']} hits {b['id']}")

    tree = STRtree(footprints) if footprints else None
    if tree is not None:
        for i, fp in enumerate(footprints):
            for j in tree.query(fp):
                j = int(j)
                if j <= i:
                    continue
                if fp.intersection(footprints[j]).area > 1.0:
                    errors.append(f"overlap {layout['buildings'][i]['id']} {layout['buildings'][j]['id']}")

    slots_path = ROOT / feat["properties"]["dataRoot"] / "interior_slots.json"
    if slots_path.exists():
        slots = json.loads(slots_path.read_text()).get("slots") or []
        by_id = {b["id"]: b for b in layout["buildings"]}
        for slot in slots:
            building = by_id.get(slot["stableId"])
            if building is None:
                errors.append(f"slot missing building {slot['stableId']}")
                continue
            anchor = slot["doorAnchor"]
            yaw = math.radians(anchor["yawDeg"])
            fx, fz = math.sin(yaw), math.cos(yaw)
            ix = building["centerX"] - anchor["x"]
            iz = building["centerZ"] - anchor["z"]
            if fx * ix + fz * iz <= 0:
                errors.append(f"door forward does not point into {slot['stableId']}")
            if slot.get("category") not in {
                "Bank",
                "SyndicateBackroom",
                "Nightclub",
                "Bar",
                "Restaurant",
                "Retail",
                "Office",
                "Warehouse",
                "SupplyHub",
            }:
                errors.append(f"bad interior category {slot['stableId']}")
        for b in layout["buildings"]:
            if b.get("storefront") and not any(s["stableId"] == b["id"] for s in slots):
                errors.append(f"storefront missing slot {b['id']}")

    if errors:
        print(f"{args.region}: FAIL {len(errors)}")
        for err in errors[:40]:
            print(" ", err)
        raise SystemExit(1)
    print(f"{args.region}: PASS buildings {len(footprints)}")


if __name__ == "__main__":
    main()
