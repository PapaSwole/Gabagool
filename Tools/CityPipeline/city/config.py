#!/usr/bin/env python3
"""Load a city config and its LA region polygons."""

from __future__ import annotations

import json
from pathlib import Path

from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[3]
CITY = Path(__file__).resolve().parent


def load_city(city_id: str) -> dict:
    candidates = [
        ROOT / "config" / "cities" / f"{city_id}.json",
        CITY / f"{city_id}.json",
    ]
    for path in candidates:
        if path.exists():
            return json.loads(path.read_text())
    raise FileNotFoundError(candidates[0])


def load_regions(cfg: dict) -> dict:
    path = ROOT / cfg["regionsFile"]
    return json.loads(path.read_text())


def region_feature(cfg: dict, region_id: str) -> dict:
    doc = load_regions(cfg)
    for feat in doc["features"]:
        if feat["properties"]["id"] == region_id:
            return feat
    raise KeyError(region_id)


def region_polygon(cfg: dict, region_id: str):
    feat = region_feature(cfg, region_id)
    if feat["properties"].get("kind") != "land":
        raise ValueError(f"{region_id} is not a land region")
    return shape(feat["geometry"])


def region_bbox(cfg: dict, region_id: str, pad: float = 0.002) -> dict:
    poly = region_polygon(cfg, region_id)
    west, south, east, north = poly.bounds
    return {
        "south": south - pad,
        "west": west - pad,
        "north": north + pad,
        "east": east + pad,
    }
