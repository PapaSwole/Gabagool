#!/usr/bin/env python3
"""Storefront door anchors and LAStorefrontInteriorSlot records.

Contract: Assets/_Project/Interiors/LA/Docs/README.md
Component: Gabagool.Interiors.LA.LAStorefrontInteriorSlot
Registry: Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset
"""

from __future__ import annotations

import hashlib
import math

SLOT_SCRIPT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
REGISTRY_GUID = "3b2fa8e7aaa14c85cd77da39f098a1bf"
REGISTRY_PATH = "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset"

CATEGORY_INDEX = {
    "Bank": 0,
    "SyndicateBackroom": 1,
    "Nightclub": 2,
    "Bar": 3,
    "Restaurant": 4,
    "Retail": 5,
    "Office": 6,
    "Warehouse": 7,
    "SupplyHub": 8,
    # Names reserved for the interiors squad. Enum integers are assigned when
    # those categories land in LAInteriorCategory. Do not emit a guessed index.
    "Casino": None,
    "Showroom": None,
    "Buffet": None,
    "WeddingChapel": None,
    "PawnShop": None,
}

KEY_CATEGORY = {
    "$": "Bank",
    "!": "SyndicateBackroom",
    "N": "Nightclub",
    "W": "Warehouse",
    "B": "Retail",
}

RESIDENTIAL = {
    "house",
    "residential",
    "apartments",
    "detached",
    "terrace",
    "bungalow",
    "dormitory",
    "semidetached_house",
}


def stable_seed(building_id: str) -> int:
    digest = hashlib.sha1(building_id.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) & 0x7FFFFFFF


def category_from_key(key: str, subtitle: str = "") -> str | None:
    text = (subtitle or "").lower()
    if key == "$":
        return "Bank"
    if key == "!":
        return "SyndicateBackroom"
    if key == "N":
        if "bar" in text and "club" not in text and "night" not in text:
            return "Bar"
        return "Nightclub"
    if key == "W":
        if "supply" in text or "logistic" in text or "freight" in text or "cargo" in text:
            return "SupplyHub"
        return "Warehouse"
    if key == "B":
        if any(word in text for word in ("dining", "restaurant", "bbq", "cafe", "taco", "food")):
            return "Restaurant"
        if any(word in text for word in ("office", "tower", "corporate", "studio")):
            return "Office"
        return "Retail"
    return None


def category_from_tags(tags: dict) -> str | None:
    amenity = (tags.get("amenity") or "").lower()
    shop = (tags.get("shop") or "").lower()
    building = (tags.get("building") or "").lower()
    if amenity == "bank" or shop == "bank":
        return "Bank"
    if amenity == "nightclub":
        return "Nightclub"
    if amenity in {"bar", "pub"}:
        return "Bar"
    if amenity in {"restaurant", "cafe", "fast_food"}:
        return "Restaurant"
    if building in {"warehouse", "industrial"}:
        return "Warehouse"
    if building == "office" or tags.get("office"):
        return "Office"
    if shop or amenity or building in {"commercial", "retail", "supermarket", "kiosk"}:
        return "Retail"
    if building in RESIDENTIAL:
        return None
    return None


def is_residential(tags: dict) -> bool:
    building = (tags.get("building") or "").lower()
    return building in RESIDENTIAL


def footprint_size(footprint: list[dict]) -> tuple[float, float]:
    xs = [p["x"] for p in footprint]
    zs = [p["z"] for p in footprint]
    width = max(xs) - min(xs)
    depth = max(zs) - min(zs)
    # Leave a thin wall so the kit sits inside the shell.
    return max(0.0, width - 0.4), max(0.0, depth - 0.4)


def available_footprint(building: dict) -> dict:
    width, depth = footprint_size(building["footprint"])
    height = max(3.6, float(building.get("height") or 3.6))
    return {"x": round(width, 3), "y": round(height, 3), "z": round(depth, 3)}


def can_hold_small_kit(building: dict) -> bool:
    fp = available_footprint(building)
    # Size S is 6 x 8, and Pick may swap axes.
    return (fp["x"] >= 6.0 and fp["z"] >= 8.0) or (fp["x"] >= 8.0 and fp["z"] >= 6.0)


def nearest_road_point(cx: float, cz: float, roads: list[dict]) -> tuple[float, float] | None:
    best = None
    best_d = 1e18
    for road in roads:
        pts = road.get("points") or []
        for i in range(len(pts) - 1):
            ax, az = pts[i]["x"], pts[i]["z"]
            bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
            dx, dz = bx - ax, bz - az
            length2 = dx * dx + dz * dz
            if length2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((cx - ax) * dx + (cz - az) * dz) / length2))
            px, pz = ax + t * dx, az + t * dz
            dist = (px - cx) ** 2 + (pz - cz) ** 2
            if dist < best_d:
                best_d = dist
                best = (px, pz)
    return best


def door_anchor(building: dict, roads: list[dict]) -> dict:
    """Floor-center of the street opening. +Z / forward points into the building."""
    cx, cz = building["centerX"], building["centerZ"]
    target = nearest_road_point(cx, cz, roads) or (cx, cz - 8.0)
    ring = building["footprint"]
    best = None
    best_d = 1e18
    for i in range(len(ring) - 1):
        ax, az = ring[i]["x"], ring[i]["z"]
        bx, bz = ring[i + 1]["x"], ring[i + 1]["z"]
        dx, dz = bx - ax, bz - az
        length2 = dx * dx + dz * dz
        if length2 < 1e-6:
            continue
        t = max(0.0, min(1.0, ((target[0] - ax) * dx + (target[1] - az) * dz) / length2))
        px, pz = ax + t * dx, az + t * dz
        dist = (px - target[0]) ** 2 + (pz - target[1]) ** 2
        if dist < best_d:
            best_d = dist
            best = (px, pz)
    if best is None:
        best = (cx, cz)
    # Forward points from the door into the building.
    fx, fz = cx - best[0], cz - best[1]
    if abs(fx) < 1e-4 and abs(fz) < 1e-4:
        fx, fz = 0.0, 1.0
    yaw = math.degrees(math.atan2(fx, fz))
    return {
        "x": round(best[0], 3),
        "y": 0.0,
        "z": round(best[1], 3),
        "yawDeg": round(yaw, 3),
        "forward": "intoBuilding",
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "clearZoneMeters": 1.5,
    }


def yaw_quat(yaw_deg: float) -> tuple[float, float, float, float]:
    half = math.radians(yaw_deg) * 0.5
    return 0.0, math.sin(half), 0.0, math.cos(half)


def slot_record(building: dict) -> dict:
    category = building["interiorCategory"]
    return {
        "stableId": building["id"],
        "component": "Gabagool.Interiors.LA.LAStorefrontInteriorSlot",
        "scriptGuid": SLOT_SCRIPT_GUID,
        "registry": REGISTRY_PATH,
        "registryGuid": REGISTRY_GUID,
        "category": category,
        "categoryIndex": CATEGORY_INDEX.get(category),
        "categoryPendingEnum": CATEGORY_INDEX.get(category) is None,
        "availableFootprint": building["availableFootprint"],
        "seed": building["interiorSeed"],
        "doorAnchor": building["doorAnchor"],
        "snapOnLoad": True,
    }
