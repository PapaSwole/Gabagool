#!/usr/bin/env python3
"""Fetch OSM and LARIAC footprints for one LA region and clip them to the polygon."""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, mapping, shape

CITY = Path(__file__).resolve().parent
ROOT = CITY.parents[2]
sys.path.insert(0, str(CITY))

from config import load_city, region_bbox, region_feature, region_polygon  # noqa: E402

USER_AGENT = "GabagoolCityPipeline/1.0 (la region fetch)"
OVERPASS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
LARIAC = [
    "https://maps.lacity.org/arcgis/rest/services/Mapping/NavigateLA/MapServer/393/query",
    "https://dpw.gis.lacounty.gov/dpw/rest/services/buildingfootprints/MapServer/0/query",
]


def request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def overpass_query(bbox: dict) -> str:
    s, w, n, e = bbox["south"], bbox["west"], bbox["north"], bbox["east"]
    return f"""
[out:json][timeout:180];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
  way["highway"]({s},{w},{n},{e});
  node["highway"="traffic_signals"]({s},{w},{n},{e});
  node["highway"="stop"]({s},{w},{n},{e});
  node["highway"="crossing"]({s},{w},{n},{e});
  node["amenity"]({s},{w},{n},{e});
  node["shop"]({s},{w},{n},{e});
);
out geom;
""".strip()


def fetch_overpass(bbox: dict) -> dict:
    body = urllib.parse.urlencode({"data": overpass_query(bbox)}).encode()
    last = None
    for endpoint in OVERPASS:
        for attempt in range(3):
            try:
                parsed = json.loads(request(endpoint, data=body).decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    return parsed
                last = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last = exc
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Overpass fetch failed: {last}")


def fetch_lariac(bbox: dict) -> dict:
    last = None
    for url in LARIAC:
        features = []
        offset = 0
        try:
            while True:
                params = {
                    "where": "1=1",
                    "geometry": f"{bbox['west']},{bbox['south']},{bbox['east']},{bbox['north']}",
                    "geometryType": "esriGeometryEnvelope",
                    "inSR": "4326",
                    "spatialRel": "esriSpatialRelIntersects",
                    "outFields": "*",
                    "returnGeometry": "true",
                    "outSR": "4326",
                    "f": "geojson",
                    "resultRecordCount": "2000",
                    "resultOffset": str(offset),
                }
                parsed = json.loads(request(url + "?" + urllib.parse.urlencode(params)).decode())
                batch = parsed.get("features") or []
                features.extend(batch)
                if len(batch) < 2000:
                    break
                offset += len(batch)
                if offset > 250000:
                    break
                time.sleep(0.1)
            if features:
                return {"type": "FeatureCollection", "source": url, "features": features, "heightUnits": "feet"}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, KeyError) as exc:
            last = exc
    raise RuntimeError(f"LARIAC fetch failed: {last}")


def way_shape(el: dict):
    geom = el.get("geometry") or []
    if len(geom) < 2:
        return None
    coords = [(p["lon"], p["lat"]) for p in geom]
    tags = el.get("tags") or {}
    if tags.get("building") and coords[0] == coords[-1] and len(coords) >= 4:
        return Polygon(coords)
    return LineString(coords)


def clip_osm(osm: dict, poly, freeways: bool) -> dict:
    kept = []
    for el in osm.get("elements") or []:
        tags = el.get("tags") or {}
        highway = tags.get("highway")
        if highway in {"motorway", "motorway_link"} and not freeways:
            continue
        if el.get("type") == "node":
            if poly.intersects(Point(el["lon"], el["lat"])):
                kept.append(el)
            continue
        geom = way_shape(el)
        if geom is None:
            continue
        if geom.intersects(poly):
            kept.append(el)
    return {"elements": kept, "source": osm.get("_endpoint")}


def clip_lariac(fc: dict, poly) -> dict:
    kept = []
    for feat in fc.get("features") or []:
        geom = feat.get("geometry")
        if not geom:
            continue
        shp = shape(geom)
        if shp.intersects(poly):
            kept.append(feat)
    return {
        "type": "FeatureCollection",
        "source": fc.get("source"),
        "heightUnits": "feet",
        "features": kept,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="la")
    parser.add_argument("--region", required=True)
    parser.add_argument("--skip-fetch", action="store_true")
    args = parser.parse_args()

    cfg = load_city(args.city)
    feat = region_feature(cfg, args.region)
    poly = region_polygon(cfg, args.region)
    bbox = region_bbox(cfg, args.region)
    folder = feat["properties"]["dataRoot"]
    out = ROOT / folder
    out.mkdir(parents=True, exist_ok=True)
    cache = ROOT / "Tools/CityPipeline/.cache" / args.city / args.region.lower()
    cache.mkdir(parents=True, exist_ok=True)

    osm_path = cache / "osm.json"
    lariac_path = cache / "lariac.geojson"
    if args.skip_fetch and osm_path.exists() and lariac_path.exists():
        osm = json.loads(osm_path.read_text())
        lariac = json.loads(lariac_path.read_text())
    else:
        osm = fetch_overpass(bbox)
        osm_path.write_text(json.dumps(osm))
        lariac = fetch_lariac(bbox)
        lariac_path.write_text(json.dumps(lariac))

    clipped_osm = clip_osm(osm, poly, freeways=False)
    clipped_lariac = clip_lariac(lariac, poly)
    (out / "osm_clipped.json").write_text(json.dumps(clipped_osm))
    (out / "lariac_clipped.geojson").write_text(json.dumps(clipped_lariac))
    (out / "fetch_bbox.json").write_text(json.dumps({"region": args.region, "bbox": bbox, "polygon": mapping(poly)}, indent=2) + "\n")
    print(
        f"{args.region}: osm {len(clipped_osm['elements'])} lariac {len(clipped_lariac['features'])} -> {out}"
    )


if __name__ == "__main__":
    main()
