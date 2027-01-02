#!/usr/bin/env python3
"""Cache OSM, LARIAC footprints, and Microsoft footprints for LA region R7.

Writes only under Tools/CityPipeline/.cache/la/r7_southbay/ (gitignored).
Does not touch the shared city pipeline.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r7_southbay"
USER_AGENT = "GabagoolCityPipeline/1.0 (la r7 southbay cache)"

# Generous R7 envelope until the coordinator polygon lands.
# Covers Culver City, Marina del Rey, Playa Vista, Westchester, LAX,
# El Segundo, Inglewood, SoFi/Forum, and a small seam margin.
BBOX = {
    "south": 33.905,
    "west": -118.480,
    "north": 34.045,
    "east": -118.300,
}

OVERPASS_ENDPOINTS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.nextgis.com/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

LARIAC_URLS = [
    "https://dpw.gis.lacounty.gov/dpw/rest/services/buildingfootprints/MapServer/0/query",
    "https://arcgis.gis.lacounty.gov/public/rest/services/LACounty_Dynamic/LARIAC_Buildings_2020/MapServer/0/query",
]

MS_LINKS = [
    "https://bfppub.blob.core.windows.net/$web/2026-07-24/dataset-links.csv",
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
]


def log(msg: str) -> None:
    print(msg, flush=True)


def request(url: str, data: bytes | None = None, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def tiles(bbox: dict, rows: int = 6, cols: int = 6) -> list[dict]:
    out = []
    dlat = (bbox["north"] - bbox["south"]) / rows
    dlon = (bbox["east"] - bbox["west"]) / cols
    for r in range(rows):
        for c in range(cols):
            out.append(
                {
                    "id": f"t{r}{c}",
                    "south": bbox["south"] + r * dlat,
                    "north": bbox["south"] + (r + 1) * dlat,
                    "west": bbox["west"] + c * dlon,
                    "east": bbox["west"] + (c + 1) * dlon,
                }
            )
    return out


def overpass_query(tile: dict) -> str:
    s, w, n, e = tile["south"], tile["west"], tile["north"], tile["east"]
    return f"""
[out:json][timeout:90];
(
  way["building"]({s},{w},{n},{e});
  relation["building"]({s},{w},{n},{e});
  way["highway"]({s},{w},{n},{e});
  way["railway"]({s},{w},{n},{e});
  way["waterway"]({s},{w},{n},{e});
  way["natural"="water"]({s},{w},{n},{e});
  relation["natural"="water"]({s},{w},{n},{e});
  way["landuse"]({s},{w},{n},{e});
  relation["landuse"]({s},{w},{n},{e});
  way["leisure"]({s},{w},{n},{e});
  relation["leisure"]({s},{w},{n},{e});
  way["aeroway"]({s},{w},{n},{e});
  relation["aeroway"]({s},{w},{n},{e});
  way["amenity"]({s},{w},{n},{e});
  node["amenity"]({s},{w},{n},{e});
  node["shop"]({s},{w},{n},{e});
  node["tourism"]({s},{w},{n},{e});
  node["leisure"]({s},{w},{n},{e});
  node["highway"="traffic_signals"]({s},{w},{n},{e});
  node["highway"="stop"]({s},{w},{n},{e});
  node["highway"="crossing"]({s},{w},{n},{e});
  node["highway"="bus_stop"]({s},{w},{n},{e});
  node["railway"="station"]({s},{w},{n},{e});
  node["railway"="halt"]({s},{w},{n},{e});
  node["public_transport"="station"]({s},{w},{n},{e});
  node["aeroway"]({s},{w},{n},{e});
);
out geom;
""".strip()


def fetch_overpass_tile(tile: dict) -> dict:
    dest = CACHE / "osm" / f"{tile['id']}.json"
    if dest.exists() and dest.stat().st_size > 64:
        parsed = json.loads(dest.read_text())
        log(f"OSM {tile['id']} cached ({len(parsed.get('elements', []))} elements)")
        return parsed
    body = urllib.parse.urlencode({"data": overpass_query(tile)}).encode()
    last_error = None
    for endpoint in OVERPASS_ENDPOINTS:
        for attempt in range(4):
            try:
                raw = request(endpoint, data=body, timeout=200)
                parsed = json.loads(raw.decode())
                if "elements" in parsed:
                    parsed["_endpoint"] = endpoint
                    parsed["_tile"] = tile
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(json.dumps(parsed))
                    log(
                        f"OSM {tile['id']} {len(parsed['elements'])} elements via {endpoint}"
                    )
                    return parsed
                last_error = parsed
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                log(f"OSM {tile['id']} {endpoint} attempt {attempt + 1} failed: {exc}")
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Overpass tile {tile['id']} failed: {last_error}")


def merge_osm(parts: list[dict]) -> dict:
    seen = set()
    elements = []
    for part in parts:
        for el in part.get("elements", []):
            key = (el.get("type"), el.get("id"))
            if key in seen:
                continue
            seen.add(key)
            elements.append(el)
    return {
        "version": 0.6,
        "generator": "r7 fetch merge",
        "bbox": BBOX,
        "elements": elements,
    }


def fetch_lariac(bbox: dict) -> dict:
    dest = CACHE / "lariac_buildings.geojson"
    if dest.exists() and dest.stat().st_size > 64:
        data = json.loads(dest.read_text())
        log(f"LARIAC cached ({len(data.get('features', []))} features)")
        return data
    last_error = None
    for url in LARIAC_URLS:
        try:
            features = []
            offset = 0
            page = 1000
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
                    "resultRecordCount": str(page),
                    "resultOffset": str(offset),
                }
                raw = request(url + "?" + urllib.parse.urlencode(params), timeout=180)
                parsed = json.loads(raw.decode())
                if parsed.get("error"):
                    raise RuntimeError(parsed["error"])
                batch = parsed.get("features") or []
                features.extend(batch)
                log(f"LARIAC {url.split('/')[2]} offset {offset} +{len(batch)} (total {len(features)})")
                if len(batch) < page:
                    break
                offset += len(batch)
                if offset > 400000:
                    break
                time.sleep(0.12)
            data = {
                "type": "FeatureCollection",
                "source": url,
                "bbox": bbox,
                "features": features,
            }
            dest.write_text(json.dumps(data))
            log(f"LARIAC wrote {len(features)} footprints from {url}")
            return data
        except Exception as exc:  # noqa: BLE001 — try the next public endpoint
            last_error = exc
            log(f"LARIAC endpoint failed ({url}): {exc}")
    raise RuntimeError(f"LARIAC fetch failed: {last_error}")


def quadkey(lat: float, lon: float, level: int = 9) -> str:
    n = 2**level
    x = int((lon + 180.0) / 360.0 * n)
    lat = max(min(lat, 85.05112878), -85.05112878)
    y = int(
        (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi)
        / 2.0
        * n
    )
    key = []
    for i in range(level, 0, -1):
        digit = 0
        mask = 1 << (i - 1)
        if x & mask:
            digit += 1
        if y & mask:
            digit += 2
        key.append(str(digit))
    return "".join(key)


def covering_quadkeys(bbox: dict) -> set[str]:
    keys = set()
    lat = bbox["south"]
    while lat <= bbox["north"] + 1e-9:
        lon = bbox["west"]
        while lon <= bbox["east"] + 1e-9:
            keys.add(quadkey(lat, lon, 9))
            lon += 0.01
        lat += 0.01
    for lat, lon in (
        (bbox["north"], bbox["east"]),
        (bbox["south"], bbox["west"]),
        (bbox["north"], bbox["west"]),
        (bbox["south"], bbox["east"]),
    ):
        keys.add(quadkey(lat, lon, 9))
    return keys


def fetch_ms_tiles(bbox: dict) -> list[str]:
    wanted = covering_quadkeys(bbox)
    log(f"Microsoft quadkeys wanted: {sorted(wanted)}")
    links_text = None
    last_error = None
    for url in MS_LINKS:
        try:
            links_text = request(url, timeout=180).decode()
            (CACHE / "ms_dataset_links.csv").write_text(links_text)
            break
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            log(f"Microsoft links failed {url}: {exc}")
    if not links_text:
        raise RuntimeError(f"Microsoft dataset-links fetch failed: {last_error}")
    rows = list(csv.DictReader(io.StringIO(links_text)))
    # The 2026 links list repeats a quadkey per region. Prefer UnitedStates
    # and the largest part so a tiny regional stub is not cached.
    best: dict[str, dict] = {}
    for row in rows:
        qk = (row.get("QuadKey") or "").strip()
        if qk not in wanted:
            continue
        loc = (row.get("Location") or "").strip()
        size = (row.get("Size") or "").strip().upper()
        score = 0.0
        if size.endswith("MB"):
            score = float(size[:-2] or 0) * 1024
        elif size.endswith("KB"):
            score = float(size[:-2] or 0)
        elif size.endswith("B"):
            score = float(size[:-1] or 0) / 1024
        if loc == "UnitedStates":
            score += 1_000_000
        prev = best.get(qk)
        if prev is None or score > prev["_score"]:
            row = dict(row)
            row["_score"] = score
            best[qk] = row
    written = []
    ms_dir = CACHE / "ms"
    ms_dir.mkdir(parents=True, exist_ok=True)
    for qk, row in best.items():
        dest = ms_dir / f"ms_{qk}.csv.gz"
        if dest.exists() and dest.stat().st_size > 100_000:
            written.append(qk)
            continue
        tile_url = (row.get("Url") or "").strip()
        if not tile_url:
            continue
        dest.write_bytes(request(tile_url, timeout=300))
        written.append(qk)
        log(f"Microsoft tile {qk} {row.get('Location')} ({dest.stat().st_size} bytes)")
    if not written:
        log("WARNING: no Microsoft tiles matched the R7 bbox")
    return written


def count_ms(bbox: dict) -> int:
    ms_dir = CACHE / "ms"
    if not ms_dir.exists():
        return 0
    total = 0
    for path in ms_dir.glob("ms_*.csv.gz"):
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                total += 1
    return total


def main() -> int:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "bbox.json").write_text(json.dumps(BBOX, indent=2) + "\n")
    status = {"bbox": BBOX, "started": time.time()}
    (CACHE / "status.json").write_text(json.dumps(status, indent=2) + "\n")

    parts = []
    for tile in tiles(BBOX):
        parts.append(fetch_overpass_tile(tile))
        time.sleep(1.0)
    merged = merge_osm(parts)
    (CACHE / "r7_osm.json").write_text(json.dumps(merged))
    kinds: dict[str, int] = {}
    for el in merged["elements"]:
        tags = el.get("tags") or {}
        if "highway" in tags:
            kinds["highway"] = kinds.get("highway", 0) + 1
        if "building" in tags:
            kinds["building"] = kinds.get("building", 0) + 1
        if "landuse" in tags:
            kinds["landuse"] = kinds.get("landuse", 0) + 1
        if "aeroway" in tags:
            kinds["aeroway"] = kinds.get("aeroway", 0) + 1
        if "amenity" in tags or "shop" in tags:
            kinds["poi"] = kinds.get("poi", 0) + 1
    log(f"OSM merged elements {len(merged['elements'])} kinds {kinds}")
    status["osm"] = {"elements": len(merged["elements"]), "kinds": kinds}

    try:
        lariac = fetch_lariac(BBOX)
        status["lariac"] = {"features": len(lariac.get("features", [])), "source": lariac.get("source")}
    except Exception as exc:  # noqa: BLE001
        log(f"LARIAC failed: {exc}")
        status["lariac"] = {"error": str(exc)}

    try:
        tiles_written = fetch_ms_tiles(BBOX)
        status["microsoft"] = {"tiles": tiles_written, "lines": count_ms(BBOX)}
    except Exception as exc:  # noqa: BLE001
        log(f"Microsoft failed: {exc}")
        status["microsoft"] = {"error": str(exc)}

    status["finished"] = time.time()
    (CACHE / "status.json").write_text(json.dumps(status, indent=2) + "\n")
    log("R7 cache complete")
    log(json.dumps(status, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
