#!/usr/bin/env python3
"""Read the Vegas georeference from coordinator files, with a Strip fallback."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

# Coordinator files, in the order helpers should prefer them.
CONFIG_CANDIDATES = (
    "config/cities/vegas.json",
    "Tools/CityPipeline/city/vegas.json",
    "Tools/CityPipeline/vegas/config.json",
    "Assets/_Project/City/Data/vegas_manifest.json",
)
GEOREF_CANDIDATES = (
    "Assets/_Project/City/Data/vegas/vegas_georeference.json",
)
REGIONS_CANDIDATES = (
    "Assets/_Project/City/Data/vegas/vegas_regions.geojson",
)
POI_CANDIDATES = (
    "Assets/_Project/City/Data/vegas/vegas_poi_manifest.json",
)

# Swarm fallback if vegas.json has not landed yet. Coordinator later published
# the Fremont origin already used by Ring 0-2; keep that origin when present.
STRIP_FALLBACK = {
    "originLat": 36.1147,
    "originLon": -115.1728,
    "originName": "Las Vegas Strip fallback",
    "source": "fallback-strip",
}

PIPELINE_REF = "origin/cursor/la-city-pipeline"


def _read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def _git_show(root: Path, ref: str, rel: str) -> dict | None:
    try:
        raw = subprocess.check_output(
            ["git", "-C", str(root), "show", f"{ref}:{rel}"],
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def first_existing(root: Path, candidates: tuple[str, ...]) -> tuple[str | None, dict | None]:
    for rel in candidates:
        data = _read_json(root / rel)
        if data is not None:
            return rel, data
    return None, None


def first_pipeline(root: Path, candidates: tuple[str, ...]) -> tuple[str | None, dict | None]:
    for rel in candidates:
        data = _git_show(root, PIPELINE_REF, rel)
        if data is not None:
            return f"{PIPELINE_REF}:{rel}", data
    return None, None


def load_city_config(root: Path, allow_pipeline: bool = True) -> dict:
    rel, data = first_existing(root, CONFIG_CANDIDATES)
    source = rel
    if data is None and allow_pipeline:
        rel, data = first_pipeline(root, CONFIG_CANDIDATES)
        source = rel
    if data is None:
        cfg = dict(STRIP_FALLBACK)
        cfg["usedFallback"] = True
        cfg["configPath"] = None
        return cfg

    origin_lat = data.get("originLat")
    origin_lon = data.get("originLon")
    if origin_lat is None and isinstance(data.get("worldOrigin"), dict):
        origin_lat = data["worldOrigin"].get("lat")
        origin_lon = data["worldOrigin"].get("lon")
    if origin_lat is None:
        origin_lat = STRIP_FALLBACK["originLat"]
        origin_lon = STRIP_FALLBACK["originLon"]
        used_fallback = True
    else:
        used_fallback = False

    return {
        "originLat": float(origin_lat),
        "originLon": float(origin_lon),
        "originName": data.get("originName") or data.get("displayName") or "vegas",
        "south": data.get("south") or (data.get("valleyBbox") or {}).get("south"),
        "west": data.get("west") or (data.get("valleyBbox") or {}).get("west"),
        "north": data.get("north") or (data.get("valleyBbox") or {}).get("north"),
        "east": data.get("east") or (data.get("valleyBbox") or {}).get("east"),
        "cellSizeMeters": data.get("cellSizeMeters", 128),
        "doorWidth": data.get("doorWidth", 2.4),
        "doorHeight": data.get("doorHeight", 2.8),
        "interiorClearZoneMeters": data.get("interiorClearZoneMeters", 1.5),
        "sidewalkWidthDefault": data.get("sidewalkWidthDefault", 3.0),
        "regionsFile": data.get("regionsFile") or REGIONS_CANDIDATES[0],
        "poiManifest": data.get("poiManifest") or POI_CANDIDATES[0],
        "georeference": data.get("georeference") or GEOREF_CANDIDATES[0],
        "load": data.get("load") or {},
        "configPath": source,
        "usedFallback": used_fallback,
        "raw": data,
    }


def load_optional_json(root: Path, candidates: tuple[str, ...], allow_pipeline: bool = True) -> tuple[str | None, dict | None]:
    rel, data = first_existing(root, candidates)
    if data is not None:
        return rel, data
    if allow_pipeline:
        return first_pipeline(root, candidates)
    return None, None


def meters_per_degree(lat: float) -> tuple[float, float]:
    lat_m = 111132.92 - 559.82 * math.cos(2 * math.radians(lat)) + 1.175 * math.cos(4 * math.radians(lat))
    lon_m = 111412.84 * math.cos(math.radians(lat)) - 93.5 * math.cos(3 * math.radians(lat))
    return lat_m, lon_m


def project(lat: float, lon: float, origin_lat: float, origin_lon: float) -> tuple[float, float]:
    """Equirectangular local tangent plane. +X east, +Z north, 1 unit = 1 m."""
    lat_m, lon_m = meters_per_degree(origin_lat)
    x = (lon - origin_lon) * lon_m
    z = (lat - origin_lat) * lat_m
    return x, z


def unproject(x: float, z: float, origin_lat: float, origin_lon: float) -> tuple[float, float]:
    lat_m, lon_m = meters_per_degree(origin_lat)
    lat = origin_lat + z / lat_m
    lon = origin_lon + x / lon_m
    return lat, lon


def load_bundle(root: Path, allow_pipeline: bool = True) -> dict:
    cfg = load_city_config(root, allow_pipeline=allow_pipeline)
    georef_path, georef = load_optional_json(root, GEOREF_CANDIDATES, allow_pipeline)
    regions_path, regions = load_optional_json(root, REGIONS_CANDIDATES, allow_pipeline)
    poi_path, pois = load_optional_json(root, POI_CANDIDATES, allow_pipeline)
    return {
        "config": cfg,
        "georeferencePath": georef_path,
        "georeference": georef,
        "regionsPath": regions_path,
        "regions": regions,
        "poiPath": poi_path,
        "pois": pois,
    }
