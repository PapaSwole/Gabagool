#!/usr/bin/env python3
"""Classify Vegas buildings and assign parody names, heights, and enterable flags."""

from __future__ import annotations

SKIP_BUILDING = {"roof", "bridge", "carport", "ruins", "construction"}
RESIDENTIAL_BUILDING = {
    "apartments", "residential", "house", "detached", "semidetached_house",
    "terrace", "dormitory", "bungalow",
}
COMMERCIAL_BUILDING = {"commercial", "retail", "office", "supermarket", "kiosk", "warehouse"}
HOTEL_BUILDING = {"hotel", "motel"}
SOLID_BUILDING = {"garage", "parking", "church", "service", "transportation", "annexe"}

PARODY = {
    "golden nugget las vegas": "Gilded Nugget",
    "golden nugget": "Gilded Nugget",
    "four queens": "Four Jacks",
    "binion's gambling hall and hotel": "Benny's Hall",
    "binion's": "Benny's Hall",
    "fremont hotel & casino las vegas": "Fremont Lodge",
    "fremont hotel & casino": "Fremont Lodge",
    "el cortez hotel & casino": "El Cortejo",
    "el cortez hotel and casino": "El Cortejo",
    "circa resort & casino": "Circle Resort",
    "plaza hotel & casino": "Piazza Hotel",
    "golden gate hotel and casino": "Golden Arch Hotel",
    "california hotel and casino": "Californian Hotel",
    "downtown grand": "Downtown Grande",
    "the d las vegas": "The Ace Downtown",
    "gold spike": "Gold Nail",
    "main street station": "Depot Station",
    "neonopolis": "Neon Plaza",
    "slotzilla launch tower": "Slotcannon Launch Tower",
    "stratosphere": "Sky Needle",
    "the strat": "Sky Needle",
    "circus circus": "Carnival Carnival",
    "sahara las vegas": "Sahara Lodge",
    "resorts world": "World Resort",
    "wynn las vegas": "Win Resort",
    "encore": "Encorella",
    "venetian": "Veneto",
    "palazzo": "Palazzo Grande",
    "treasure island": "Treasure Isle",
    "mirage": "Desert Mirage",
    "caesars palace": "Kaiser Palace",
    "bellagio": "Bella Vista",
    "paris las vegas": "Seine Casino",
    "planet hollywood": "Planet Cinema",
    "cosmopolitan": "Metropolitan",
    "aria": "Aura",
    "vdara": "Vedara",
    "park mgm": "Park Metro",
    "mgm grand": "Metro Grand",
    "new york-new york": "Gotham Gotham",
    "new york new york": "Gotham Gotham",
    "excalibur": "Excelsior",
    "luxor": "Luxar",
    "mandalay bay": "Mandala Bay",
    "luxor hotel": "Luxar",
    "flamingo": "Flamenco",
    "linq": "Link Promenade",
    "harrah's": "Harris",
    "horseshoe": "Lucky Shoe",
    "cromwell": "Cromwell House",
    "rio all-suite": "Rio Grande Suites",
    "palms casino": "Oasis Palms",
}

BANNED = tuple(PARODY.keys()) + (
    "golden nugget", "four queens", "binion", "el cortez", "circa resort",
    "gold spike", "caesars", "bellagio", "mgm", "venetian", "wynn", "luxor",
    "excalibur", "mandalay", "stratosphere",
)


def parody_name(name: str | None) -> str:
    if not name:
        return ""
    key = name.strip().lower()
    if key in PARODY:
        return PARODY[key]
    for real, fake in PARODY.items():
        if real in key:
            return fake
    if any(b in key for b in BANNED):
        return "Valley Property"
    return name


def parse_height(tags: dict, city_stories, city_height_ft, ms_height, archetype: str, seed: int) -> tuple[int, float, bool, str]:
    stories = 0
    height = None
    source = "estimated"
    estimated = True
    if "building:levels" in tags:
        try:
            stories = max(1, int(float(str(tags["building:levels"]).split(";")[0])))
            source = "osm:building:levels"
            estimated = False
        except ValueError:
            pass
    if "height" in tags:
        raw = str(tags["height"]).lower().replace("m", "").strip()
        try:
            height = float(raw.split(";")[0].replace("'", "").replace("ft", ""))
            if "ft" in str(tags["height"]).lower() or "'" in str(tags["height"]):
                height *= 0.3048
            source = "osm:height"
            estimated = False
        except ValueError:
            height = None
    if height is None and city_height_ft:
        try:
            height = float(city_height_ft) * 0.3048
            source = "city:HEIGHT"
            estimated = False
        except (TypeError, ValueError):
            pass
    if stories <= 0 and city_stories:
        try:
            stories = max(1, int(float(city_stories)))
            if source == "estimated":
                source = "city:STORIES"
                estimated = False
        except (TypeError, ValueError):
            pass
    if height is None and ms_height not in (None, "", -1) and float(ms_height) >= 2.0:
        height = float(ms_height)
        source = "microsoft:height"
        estimated = False
    if stories <= 0:
        if archetype == "tower":
            stories = 8 + (seed % 8)
        elif archetype == "resort":
            stories = 6 + (seed % 10)
        elif archetype == "residential":
            stories = 1 + (seed % 2)
        else:
            stories = 1 + (seed % 2)
        if source == "estimated":
            estimated = True
    if height is None:
        height = max(4.0, stories * 3.4)
        if source == "estimated":
            estimated = True
    return stories, round(float(height), 2), estimated, source


def classify(tags: dict, lucode: int | None, stories: int, height: float) -> str:
    building = (tags.get("building") or "yes").lower()
    amenity = (tags.get("amenity") or "").lower()
    tourism = (tags.get("tourism") or "").lower()
    name = (tags.get("name") or "").lower()
    if building in SKIP_BUILDING:
        return "skip"
    if building in SOLID_BUILDING or amenity == "parking" or "parking" in name:
        return "solid"
    food_or_shop = amenity in {
        "restaurant", "bar", "cafe", "fast_food", "nightclub", "bank", "pharmacy", "marketplace",
    } or bool(tags.get("shop"))
    if food_or_shop and building not in HOTEL_BUILDING and amenity != "casino":
        return "commercial"
    if (
        amenity == "casino"
        or building in HOTEL_BUILDING
        or tourism in ("hotel", "motel")
        or (lucode is not None and lucode in (310, 311, 312, 320, 321, 325))
    ):
        return "resort"
    if building in RESIDENTIAL_BUILDING:
        return "tower" if stories >= 8 or height >= 28 else "residential"
    if stories >= 8 or height >= 28 or building == "tower":
        return "tower"
    if (
        building in COMMERCIAL_BUILDING
        or amenity in {"restaurant", "bar", "cafe", "fast_food", "nightclub", "bank", "pharmacy", "marketplace"}
        or tags.get("shop")
        or tourism in {"gallery", "museum"}
        or (lucode is not None and 300 <= lucode < 400)
    ):
        return "commercial"
    if lucode is not None and 100 <= lucode < 200:
        return "tower" if stories >= 8 or height >= 28 else "residential"
    if lucode is not None and lucode >= 400:
        return "solid"
    if building in {"yes", "commercial"}:
        return "commercial"
    return "solid"


def road_width(tags: dict) -> float:
    if tags.get("width"):
        raw = str(tags["width"]).lower().replace("m", "").strip()
        try:
            value = float(raw.split(";")[0])
            if value > 0:
                return value
        except ValueError:
            pass
    if tags.get("lanes"):
        try:
            lanes = float(str(tags["lanes"]).split(";")[0])
            if lanes > 0:
                return max(6.0, lanes * 3.5)
        except ValueError:
            pass
    defaults = {
        "motorway": 22.0, "motorway_link": 10.0, "primary": 16.0, "primary_link": 10.0,
        "secondary": 14.0, "secondary_link": 9.0, "tertiary": 12.0, "tertiary_link": 8.0,
        "unclassified": 11.0, "residential": 10.0, "living_street": 8.0, "pedestrian": 12.0,
        "service": 6.0, "busway": 8.0, "footway": 2.4, "path": 2.0, "cycleway": 2.4,
    }
    return defaults.get(tags.get("highway") or "", 10.0)


def sidewalk_width(tags: dict, default: float) -> float:
    if tags.get("sidewalk:width"):
        try:
            return float(str(tags["sidewalk:width"]).replace("m", "").strip())
        except ValueError:
            pass
    highway = tags.get("highway")
    if highway in {"primary", "secondary"}:
        return 3.5
    if highway in {"pedestrian"}:
        return 4.0
    return default
