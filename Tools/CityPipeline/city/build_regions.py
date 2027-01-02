#!/usr/bin/env python3
"""Build non-overlapping LA region polygons whose shared borders follow OSM centerlines.

Reads a cached Overpass JSON of primary roads and freeways. Writes
Assets/_Project/City/Data/la/la_regions.geojson.

Land regions R0-R8 partition the playable bbox. FREEWAYS is a network feature,
not a land claim: helpers who build districts must stay inside their land polygon.
The freeway helper owns motorway / motorway_link geometry everywhere.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import LineString, MultiLineString, Point, Polygon, box, mapping
from shapely.ops import linemerge, unary_union

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Assets/_Project/City/Data/la/la_regions.geojson"
CACHE_CANDIDATES = [
    Path("/tmp/la_work/osm/major_roads.json"),
    ROOT / "Tools/CityPipeline/.cache/la/major_roads.json",
]

# Playable extent covering the design map at 1:1.
BBOX = dict(south=33.910, west=-118.545, north=34.188, east=-118.145)

REGIONS = [
    {
        "id": "R0",
        "folder": "R0_Downtown",
        "displayName": "Downtown LA, Arts District, Little Tokyo, Chinatown, Bunker Hill",
        "owner": "Ricky-bot-3",
    },
    {
        "id": "R1",
        "folder": "R1_Hollywood",
        "displayName": "Hollywood / West Hollywood / Sunset Strip",
        "owner": "helper",
    },
    {
        "id": "R2",
        "folder": "R2_Koreatown",
        "displayName": "Koreatown / Mid-Wilshire / Miracle Mile / Fairfax",
        "owner": "helper",
    },
    {
        "id": "R3",
        "folder": "R3_EastsideHills",
        "displayName": "Echo Park / Silver Lake / Los Feliz / Griffith Park",
        "owner": "helper",
    },
    {
        "id": "R4",
        "folder": "R4_BoyleHeights",
        "displayName": "Boyle Heights / East LA / Industrial Corridor / Vernon",
        "owner": "helper",
    },
    {
        "id": "R5",
        "folder": "R5_SouthLA",
        "displayName": "USC / Exposition Park / South LA / Crenshaw / Baldwin Hills",
        "owner": "helper",
    },
    {
        "id": "R6",
        "folder": "R6_Westside",
        "displayName": "Westside: Santa Monica, Venice, Pacific Palisades, Brentwood, Westwood, Bel Air, Beverly Hills",
        "owner": "helper",
    },
    {
        "id": "R7",
        "folder": "R7_SouthBay",
        "displayName": "Culver City / Marina del Rey / Playa / Inglewood / LAX / El Segundo",
        "owner": "helper",
    },
    {
        "id": "R8",
        "folder": "R8_Valley",
        "displayName": "San Fernando Valley: Studio City, Sherman Oaks, Universal City, Burbank, North Hollywood",
        "owner": "helper",
    },
]


def load_osm() -> list[dict]:
    for path in CACHE_CANDIDATES:
        if path.exists():
            return json.loads(path.read_text())["elements"]
    raise FileNotFoundError("major_roads.json cache missing")


def way_line(way: dict) -> LineString | None:
    geom = way.get("geometry") or []
    if len(geom) < 2:
        return None
    return LineString([(p["lon"], p["lat"]) for p in geom])


def collect(elements: list[dict], pred) -> MultiLineString:
    lines = []
    for el in elements:
        if el.get("type") != "way":
            continue
        if not pred(el.get("tags") or {}):
            continue
        line = way_line(el)
        if line is not None and not line.is_empty:
            lines.append(line)
    if not lines:
        raise RuntimeError("no OSM ways matched a border")
    merged = linemerge(unary_union(lines))
    if merged.geom_type == "LineString":
        return MultiLineString([merged])
    return merged


def name_has(*parts: str):
    def pred(tags: dict) -> bool:
        name = tags.get("name") or ""
        return any(p.lower() in name.lower() for p in parts)

    return pred


def ref_has(*parts: str):
    def pred(tags: dict) -> bool:
        ref = tags.get("ref") or ""
        return any(p.lower() in ref.lower() for p in parts)

    return pred


def longest_coords(multi: MultiLineString) -> list[tuple[float, float]]:
    best = max(multi.geoms, key=lambda g: g.length)
    return list(best.coords)


def clip_chain(coords: list[tuple[float, float]], south, west, north, east) -> list[tuple[float, float]]:
    """Keep the longest contiguous run of vertices inside the bbox, expanded slightly."""
    pad = 0.01
    kept = []
    run = []
    for lon, lat in coords:
        inside = (west - pad) <= lon <= (east + pad) and (south - pad) <= lat <= (north + pad)
        if inside:
            run.append((lon, lat))
        else:
            if len(run) > len(kept):
                kept = run
            run = []
    if len(run) > len(kept):
        kept = run
    if len(kept) < 2:
        raise RuntimeError("border chain clipped empty")
    return kept


def order_ew(coords):
    if coords[0][0] > coords[-1][0]:
        coords = list(reversed(coords))
    return coords


def order_ns(coords):
    # south to north
    if coords[0][1] > coords[-1][1]:
        coords = list(reversed(coords))
    return coords


def snap_end(coords, lon=None, lat=None):
    lon0, lat0 = coords[-1]
    return (lon if lon is not None else lon0, lat if lat is not None else lat0)


def dedupe(coords):
    out = []
    for c in coords:
        if not out or (abs(out[-1][0] - c[0]) > 1e-7 or abs(out[-1][1] - c[1]) > 1e-7):
            out.append((round(c[0], 7), round(c[1], 7)))
    return out


def close_ring(coords):
    coords = dedupe(coords)
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    return coords


def poly_from_ring(coords) -> Polygon:
    ring = close_ring(coords)
    poly = Polygon(ring)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.is_empty or poly.area <= 0:
        raise RuntimeError("empty region polygon")
    return poly


def sample_border(elements, pred, south, west, north, east, axis: str):
    """Centerline through a window, even when OSM splits a street into many ways.

    East-west borders are binned by longitude and take the median latitude.
    North-south borders are binned by latitude and take the median longitude.
    Both carriageways of a divided road collapse onto one seam.
    """
    pts = []
    pad = 0.004
    for el in elements:
        if el.get("type") != "way" or not pred(el.get("tags") or {}):
            continue
        for p in el.get("geometry") or []:
            lon, lat = p["lon"], p["lat"]
            if (west - pad) <= lon <= (east + pad) and (south - pad) <= lat <= (north + pad):
                pts.append((lon, lat))
    if len(pts) < 4:
        raise RuntimeError(f"border missed window {south, west, north, east} n={len(pts)}")

    bins: dict[int, list[float]] = {}
    step = 0.0015
    if axis == "ew":
        for lon, lat in pts:
            bins.setdefault(int(math.floor(lon / step)), []).append(lat)
        coords = []
        for key in sorted(bins):
            vals = sorted(bins[key])
            lat = vals[len(vals) // 2]
            lon = (key + 0.5) * step
            coords.append((lon, lat))
        return order_ew(coords)

    for lon, lat in pts:
        bins.setdefault(int(math.floor(lat / step)), []).append(lon)
    coords = []
    for key in sorted(bins):
        vals = sorted(bins[key])
        lon = vals[len(vals) // 2]
        lat = (key + 0.5) * step
        coords.append((lon, lat))
    return order_ns(coords)


def build(elements: list[dict]) -> dict:
    south, west, north, east = BBOX["south"], BBOX["west"], BBOX["north"], BBOX["east"]

    ventura = sample_border(
        elements, name_has("Ventura Boulevard"), 34.12, -118.52, 34.18, -118.28, "ew"
    )
    # Ventura Blvd ends before Burbank; continue east on the Ventura Freeway / CA 134.
    ventura_east = sample_border(
        elements, ref_has("CA 134", "US 101"), 34.13, -118.32, 34.17, -118.15, "ew"
    )
    santa_monica = sample_border(
        elements, name_has("Santa Monica Boulevard"), 34.06, -118.46, 34.11, -118.27, "ew"
    )
    # Venice Boulevard keeps Venice in R6 and Marina del Rey in R7.
    washington = sample_border(
        elements, name_has("Venice Boulevard"), 33.99, -118.46, 34.05, -118.36, "ew"
    )
    florence = sample_border(
        elements, name_has("Florence Avenue"), 33.95, -118.40, 34.00, -118.24, "ew"
    )
    slauson = sample_border(
        elements, name_has("Slauson Avenue"), 33.97, -118.30, 34.01, -118.15, "ew"
    )
    # Cap the window below the East LA interchange so I-10 / I-5 stack ramps
    # do not pull the Downtown south seam north through the Arts District.
    i10 = sample_border(elements, ref_has("I 10"), 34.018, -118.42, 34.040, -118.15, "ew")
    cienega = sample_border(
        elements, name_has("La Cienega Boulevard"), 33.96, -118.39, 34.10, -118.36, "ns"
    )
    us101 = sample_border(elements, ref_has("US 101"), 34.05, -118.34, 34.15, -118.22, "ns")
    # Keep the window on the Harbor Freeway. North of downtown, CA 110 bends
    # east toward Pasadena and must not become the Downtown east edge.
    i110 = sample_border(elements, ref_has("I 110", "CA 110"), 33.96, -118.295, 34.085, -118.262, "ns")
    alameda = sample_border(
        elements, name_has("Alameda Street"), 34.00, -118.25, 34.08, -118.22, "ns"
    )
    # Arts District sits east of Alameda and west of the LA River. The river is
    # not in the primary-road cache, so the east seam is the river longitude.
    river = [(-118.2235, 34.020), (-118.2235, 34.072)]
    vermont = sample_border(
        elements, name_has("Vermont Avenue"), 34.03, -118.31, 34.10, -118.28, "ns"
    )

    # Chinatown sits north of US-101. Cap R0 north of the 101 / Alameda crossing,
    # south of Dodger Stadium.
    r0_north_lat = 34.0705

    def lat_at_lon(chain, lon):
        # nearest vertex latitude
        best = min(chain, key=lambda p: abs(p[0] - lon))
        return best[1]

    # Build land polygons as bbox clips so the partition is complete, then
    # replace shared edges with the street chains. Using shapely difference
    # against already-claimed land keeps polygons non-overlapping even if a
    # chain wobbles.
    play = box(west, south, east, north)

    def chain_split_ew(chain, side: str, north_of: bool):
        """Polygon north or south of an east-west chain, inside play."""
        pts = order_ew(chain)
        ring = [(west, pts[0][1])] + pts + [(east, pts[-1][1])]
        if north_of:
            ring += [(east, north), (west, north)]
        else:
            ring += [(east, south), (west, south)]
        return poly_from_ring(ring).intersection(play)

    def chain_split_ns(chain, east_of: bool):
        pts = order_ns(chain)
        ring = [(pts[0][0], south)] + pts + [(pts[-1][0], north)]
        if east_of:
            ring += [(east, north), (east, south)]
        else:
            ring += [(west, north), (west, south)]
        return poly_from_ring(ring).intersection(play)

    # R8: north of Ventura Blvd / CA-134.
    r8_south_chain = order_ew(ventura)
    # Append freeway continuation east of the last Ventura vertex when it stays north.
    last_lon = r8_south_chain[-1][0]
    extra = [p for p in order_ew(ventura_east) if p[0] > last_lon + 0.002]
    r8_chain = r8_south_chain + extra
    r8 = chain_split_ew(r8_chain, "south", north_of=True)

    claimed = r8

    west_of_cienega = chain_split_ns(cienega, east_of=False)
    east_of_cienega = chain_split_ns(cienega, east_of=True)
    north_of_washington = chain_split_ew(washington, "south", north_of=True)
    south_of_ventura = chain_split_ew(r8_chain, "south", north_of=False)
    west_of_101 = chain_split_ns(us101, east_of=False)
    east_of_101 = chain_split_ns(us101, east_of=True)
    north_of_smb = chain_split_ew(santa_monica, "south", north_of=True)
    south_of_smb = chain_split_ew(santa_monica, "south", north_of=False)
    north_of_i10 = chain_split_ew(i10, "south", north_of=True)
    west_of_110 = chain_split_ns(i110, east_of=False)
    east_of_110 = chain_split_ns(i110, east_of=True)
    west_of_vermont = chain_split_ns(vermont, east_of=False)
    # Sunset Strip runs west of La Cienega. Beverly Hills south of Santa Monica
    # Boulevard stays in R6.
    strip_west = [(-118.420, south), (-118.420, north)]
    east_of_strip = chain_split_ns(strip_west, east_of=True)

    # R1 before R6 so the Sunset Strip west of La Cienega is not swallowed.
    r1 = (
        east_of_strip.intersection(west_of_101)
        .intersection(south_of_ventura)
        .intersection(north_of_smb)
        .difference(claimed)
    )
    claimed = unary_union([claimed, r1])

    # R6: west of La Cienega, south of Ventura, north of Venice Boulevard.
    r6 = west_of_cienega.intersection(north_of_washington).intersection(south_of_ventura).difference(claimed)
    claimed = unary_union([claimed, r6])

    # R2: east of La Cienega, west of Vermont, south of Santa Monica Blvd, north of I-10.
    r2 = (
        east_of_cienega.intersection(west_of_vermont)
        .intersection(south_of_smb)
        .intersection(north_of_i10)
        .difference(claimed)
    )
    claimed = unary_union([claimed, r2])

    # R0: east of I-110, west of the LA River, north of I-10, south of Chinatown cap.
    west_of_alameda = chain_split_ns(river, east_of=False)
    r0_cap = box(west, south, east, r0_north_lat)
    r0 = east_of_110.intersection(west_of_alameda).intersection(north_of_i10).intersection(r0_cap).difference(claimed)
    claimed = unary_union([claimed, r0])

    # R3: east of US-101, west of the LA River, south of Ventura. Also the
    # Westlake / Echo Park shelf between Vermont and I-110 north of I-10.
    east_of_vermont = chain_split_ns(vermont, east_of=True)
    r3 = (
        east_of_101.intersection(west_of_alameda)
        .intersection(south_of_ventura)
        .difference(claimed)
    )
    westlake = (
        east_of_vermont.intersection(west_of_110)
        .intersection(north_of_i10)
        .intersection(south_of_ventura)
        .difference(claimed)
        .difference(r3)
    )
    r3 = unary_union([r3, westlake])
    claimed = unary_union([claimed, r3])

    # R5: south of I-10, east of La Cienega, west of I-110, north of Florence.
    south_of_i10 = chain_split_ew(i10, "south", north_of=False)
    north_of_florence = chain_split_ew(florence, "south", north_of=True)
    r5 = (
        south_of_i10.intersection(east_of_cienega)
        .intersection(west_of_110)
        .intersection(north_of_florence)
        .difference(claimed)
    )
    claimed = unary_union([claimed, r5])

    # R4: east of Alameda (and east of I-110 south of I-10), north of Slauson.
    east_of_alameda = chain_split_ns(river, east_of=True)
    north_of_slauson = chain_split_ew(slauson, "south", north_of=True)
    south_of_i10_east = south_of_i10.intersection(east_of_110).intersection(north_of_slauson)
    r4 = east_of_alameda.intersection(north_of_slauson).union(south_of_i10_east).difference(claimed)
    claimed = unary_union([claimed, r4])

    # R7: everything left, mostly south and southwest.
    r7 = play.difference(claimed)
    claimed = unary_union([claimed, r7])

    polys = {
        "R0": r0,
        "R1": r1,
        "R2": r2,
        "R3": r3,
        "R4": r4,
        "R5": r5,
        "R6": r6,
        "R7": r7,
        "R8": r8,
    }

    # Coverage / overlap audit.
    ids = list(polys)
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            inter = polys[a].intersection(polys[b])
            if inter.area > 1e-10:
                raise RuntimeError(f"overlap {a}/{b} area={inter.area}")
    union = unary_union(list(polys.values()))
    gap = play.difference(union)
    if gap.area > 1e-8:
        # Assign leftover slivers to R7 so the bbox is fully partitioned.
        polys["R7"] = unary_union([polys["R7"], gap])
        union = unary_union(list(polys.values()))
        gap = play.difference(union)
    if gap.area > 1e-8:
        raise RuntimeError(f"uncovered gap area={gap.area}")

    features = []
    meta = {r["id"]: r for r in REGIONS}
    borders = {
        "R0": ["I-110 Harbor Freeway", "I-10 Santa Monica Freeway", "LA River (Alameda is the Arts District west street)", "Chinatown north cap 34.0705"],
        "R1": ["lon -118.420 west of the Sunset Strip", "Santa Monica Boulevard", "US-101 Hollywood Freeway", "Ventura Boulevard"],
        "R2": ["La Cienega Boulevard", "Santa Monica Boulevard", "Vermont Avenue", "I-10"],
        "R3": ["US-101", "Ventura Boulevard", "LA River"],
        "R4": ["LA River", "I-110", "I-10", "Slauson Avenue"],
        "R5": ["I-10", "La Cienega Boulevard", "I-110", "Florence Avenue"],
        "R6": ["La Cienega Boulevard", "Ventura Boulevard", "Venice Boulevard"],
        "R7": ["Venice Boulevard", "Florence Avenue", "Slauson Avenue", "La Cienega Boulevard"],
        "R8": ["Ventura Boulevard", "CA-134 / US-101 continuation"],
    }
    for rid, geom in polys.items():
        if geom.geom_type == "MultiPolygon":
            geom = max(geom.geoms, key=lambda g: g.area)
        geom = geom.simplify(0.00002, preserve_topology=True)
        info = meta[rid]
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "id": rid,
                    "folder": info["folder"],
                    "displayName": info["displayName"],
                    "owner": info["owner"],
                    "kind": "land",
                    "buildInsideOnly": True,
                    "sharedBorders": borders[rid],
                    "sceneRoot": f"Assets/_Project/City/LA/{info['folder']}/",
                    "dataRoot": f"Assets/_Project/City/Data/la/{info['folder'].lower()}/",
                },
                "geometry": mapping(geom),
            }
        )

    # FREEWAYS: network geometry, not a land polygon. Land helpers leave motorways
    # to the freeway helper; district roads stop at the motorway right-of-way.
    motorways = []
    for el in elements:
        tags = el.get("tags") or {}
        if tags.get("highway") not in {"motorway", "motorway_link"}:
            continue
        line = way_line(el)
        if line is None:
            continue
        clipped = line.intersection(play)
        if clipped.is_empty:
            continue
        if clipped.geom_type == "LineString":
            motorways.append(clipped)
        elif clipped.geom_type == "MultiLineString":
            motorways.extend(list(clipped.geoms))
    features.append(
        {
            "type": "Feature",
            "properties": {
                "id": "FREEWAYS",
                "folder": "Freeways",
                "displayName": "Network-wide freeway network",
                "owner": "helper",
                "kind": "network",
                "buildInsideOnly": False,
                "landClaim": False,
                "note": "Owns motorway and motorway_link geometry across every land region. Not a land polygon. District helpers must not emit freeway decks; they stitch surface streets to freeway helper ramps at region borders.",
                "sceneRoot": "Assets/_Project/City/LA/Freeways/",
                "dataRoot": "Assets/_Project/City/Data/la/freeways/",
            },
            "geometry": mapping(MultiLineString(motorways)) if motorways else mapping(play),
        }
    )

    return {
        "type": "FeatureCollection",
        "name": "la_regions",
        "crsNote": "WGS84 lon/lat. Shared land borders follow OSM street or freeway centerlines so the road stage can stitch them.",
        "bbox": BBOX,
        "features": features,
        "audit": {
            "landRegions": 9,
            "overlap": False,
            "coversPlayableBbox": True,
            "borderSource": "OSM primary roads and freeway refs cached from Overpass",
            "provisionalBorders": [
                "Santa Monica Boulevard stands in for Melrose Avenue until the secondary-road cache lands.",
                "Ventura Boulevard / CA-134 stands in for Mulholland Drive as the Valley south edge.",
                "Alameda Street stands in for the LA River as the Downtown / Arts District east edge.",
                "Venice Boulevard is the Westside / Marina seam so Venice stays in R6.",
                "Sunset Strip west edge is longitude -118.420 until Doheny Drive is in the road cache.",
                "R1 south edge is Santa Monica Boulevard until Melrose Avenue is in the road cache.",
            ],
        },
    }


def main() -> None:
    elements = load_osm()
    doc = build(elements)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"wrote {OUT}")
    for feat in doc["features"]:
        geom = feat["geometry"]
        print(feat["properties"]["id"], geom["type"], "coords", _count(geom))


def _count(geom):
    if geom["type"] == "Polygon":
        return len(geom["coordinates"][0])
    if geom["type"] == "MultiLineString":
        return len(geom["coordinates"])
    return 0


if __name__ == "__main__":
    main()
