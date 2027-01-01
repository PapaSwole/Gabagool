#!/usr/bin/env python3
"""Download OSM (Overpass) and City of Las Vegas building footprints for a district."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent
CACHE = PIPELINE / ".cache"
USER_AGENT = "GabagoolCityPipeline/1.0 (district graybox builder)"

OVERPASS_ENDPOINTS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

CITY_FOOTPRINTS = (
    "https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/"
    "BuildingFoot_Landuse/FeatureServer/294/query"
)


def load_district(district_id: str) -> dict:
    path = PIPELINE / "districts" / f"{district_id}.json"
    with path.open() as f:
        return json.load(f)


def _request(url: str, data: bytes | None = None, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_overpass(cfg: dict) -> dict:
    south, west, north, east = cfg["south"], cfg["west"], cfg["north"], cfg["east"]
    query = f"""
[out:json][timeout:90];
(
  way["building"]({south},{west},{north},{east});
  relation["building"]({south},{west},{north},{east});
  way["highway"]({south},{west},{north},{east});
  node["amenity"="taxi"]({south},{west},{north},{east});
  node["railway"="station"]({south},{west},{north},{east});
  node["public_transport"="station"]({south},{west},{north},{east});
);
out body;
>;
out skel qt;
""".strip()
    body = urllib.parse.urlencode({"data": query}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            raw = _request(endpoint, data=body)
            parsed = json.loads(raw.decode())
            if "elements" in parsed:
                parsed["_endpoint"] = endpoint
                return parsed
            last_error = parsed
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
    raise RuntimeError(f"Overpass fetch failed: {last_error}")


def fetch_city_footprints(cfg: dict) -> dict | None:
    params = {
        "where": "1=1",
        "geometry": f"{cfg['west']},{cfg['south']},{cfg['east']},{cfg['north']}",
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "*",
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
        "resultRecordCount": "2000",
    }
    url = CITY_FOOTPRINTS + "?" + urllib.parse.urlencode(params)
    try:
        raw = _request(url, timeout=60)
        parsed = json.loads(raw.decode())
        if parsed.get("type") == "FeatureCollection":
            return parsed
        print("City footprints query returned unexpected payload; continuing with OSM only.")
        return None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"City footprints unreachable ({exc}); continuing with OSM only.")
        return None


def fetch_district(district_id: str, skip_fetch: bool = False) -> Path:
    cfg = load_district(district_id)
    CACHE.mkdir(parents=True, exist_ok=True)
    osm_path = CACHE / f"{district_id}_osm.json"
    city_path = CACHE / f"{district_id}_city.geojson"

    if skip_fetch and osm_path.exists():
        print(f"Reusing cached OSM {osm_path}")
    else:
        osm = fetch_overpass(cfg)
        osm_path.write_text(json.dumps(osm))
        print(f"Fetched OSM elements: {len(osm.get('elements', []))} via {osm.get('_endpoint')}")

    if skip_fetch and city_path.exists():
        print(f"Reusing cached city footprints {city_path}")
    else:
        city = fetch_city_footprints(cfg)
        if city is None:
            if city_path.exists():
                city_path.unlink()
        else:
            city_path.write_text(json.dumps(city))
            print(f"Fetched city footprints: {len(city.get('features', []))}")

    return CACHE
