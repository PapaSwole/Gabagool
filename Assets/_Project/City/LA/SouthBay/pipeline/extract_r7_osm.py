#!/usr/bin/env python3
"""Extract R7 OSM features from a local PBF into Overpass-like JSON."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import osmium

ROOT = Path(__file__).resolve().parents[6]
CACHE = ROOT / "Tools/CityPipeline/.cache/la/r7_southbay"
BBOX = json.loads((CACHE / "bbox.json").read_text()) if (CACHE / "bbox.json").exists() else {
    "south": 33.905,
    "west": -118.480,
    "north": 34.045,
    "east": -118.300,
}

KEEP_WAY_KEYS = (
    "building",
    "highway",
    "railway",
    "waterway",
    "natural",
    "landuse",
    "leisure",
    "aeroway",
    "amenity",
    "shop",
    "tourism",
)
KEEP_NODE_KEYS = (
    "amenity",
    "shop",
    "tourism",
    "leisure",
    "highway",
    "railway",
    "public_transport",
    "aeroway",
)


def in_bbox(lat: float, lon: float) -> bool:
    return BBOX["south"] <= lat <= BBOX["north"] and BBOX["west"] <= lon <= BBOX["east"]


class Handler(osmium.SimpleHandler):
    def __init__(self) -> None:
        super().__init__()
        self.elements: list[dict] = []

    def node(self, n: osmium.osm.Node) -> None:
        if not n.location.valid():
            return
        if not in_bbox(n.location.lat, n.location.lon):
            return
        tags = {t.k: t.v for t in n.tags}
        if not any(k in tags for k in KEEP_NODE_KEYS):
            return
        self.elements.append(
            {
                "type": "node",
                "id": n.id,
                "lat": n.location.lat,
                "lon": n.location.lon,
                "tags": tags,
            }
        )

    def way(self, w: osmium.osm.Way) -> None:
        tags = {t.k: t.v for t in w.tags}
        if not any(k in tags for k in KEEP_WAY_KEYS):
            return
        geom = []
        nodes = []
        hit = False
        for nd in w.nodes:
            if not nd.location.valid():
                continue
            lat, lon = nd.location.lat, nd.location.lon
            geom.append({"lat": lat, "lon": lon})
            nodes.append(nd.ref)
            if in_bbox(lat, lon):
                hit = True
        if not hit or len(geom) < 2:
            return
        self.elements.append(
            {
                "type": "way",
                "id": w.id,
                "nodes": nodes,
                "geometry": geom,
                "tags": tags,
            }
        )


def main() -> int:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else CACHE / "los-angeles.osm.pbf"
    if not src.exists():
        raise SystemExit(f"missing pbf {src}")
    handler = Handler()
    handler.apply_file(str(src), locations=True)
    kinds: dict[str, int] = {}
    for el in handler.elements:
        tags = el.get("tags") or {}
        for key in ("highway", "building", "landuse", "aeroway", "amenity", "shop", "leisure"):
            if key in tags:
                kinds[key] = kinds.get(key, 0) + 1
    out = {
        "version": 0.6,
        "generator": "r7 pbf extract",
        "source": str(src),
        "bbox": BBOX,
        "elements": handler.elements,
    }
    dest = CACHE / "r7_osm.json"
    dest.write_text(json.dumps(out))
    summary = {"elements": len(handler.elements), "kinds": kinds, "path": str(dest)}
    (CACHE / "r7_osm_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
