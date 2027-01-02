#!/usr/bin/env python3
"""Build the Vegas neon/signage kit, PBR materials, placement, and sign slots."""

from __future__ import annotations

import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

PIPE = Path(__file__).resolve().parent
ROOT = PIPE.parents[5]
SIGNAGE = PIPE.parent
DATA = ROOT / "Assets/_Project/City/Data/vegas/signage"
MESH = SIGNAGE / "Meshes"
MAT = SIGNAGE / "Materials"
TEX = SIGNAGE / "Textures"
PREFAB = SIGNAGE / "Prefabs"

sys.path.insert(0, str(PIPE))

from kits import FACE_TILE, KITS  # noqa: E402
from unity_emit import (  # noqa: E402
    guid_for,
    write_material,
    write_meta_folder,
    write_meta_mat,
    write_meta_mesh,
    write_meta_prefab,
    write_meta_script,
    write_meta_tex,
    write_meta_text,
    write_prefab,
)

REPO_REL = "Assets/_Project/City/Vegas/Signage"


def rel_of(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def first_existing(paths: list[Path]) -> Path | None:
    for p in paths:
        if p.exists():
            return p
    return None


def load_json(path: Path):
    return json.loads(path.read_text())


def resolve_georef() -> dict:
    candidates = [
        ROOT / "config/cities/vegas.json",
        ROOT / "Tools/CityPipeline/city/vegas.json",
        ROOT / "Assets/_Project/City/Data/vegas/vegas_georeference.json",
        DATA / "inputs/vegas.json",
    ]
    path = first_existing(candidates)
    data = load_json(path) if path else {}
    origin_lat = float(data.get("originLat") or (data.get("worldOrigin") or {}).get("lat") or 36.17005)
    origin_lon = float(data.get("originLon") or (data.get("worldOrigin") or {}).get("lon") or -115.14155)
    source = str(path.relative_to(ROOT)) if path else "fallback-fremont"
    # Coordinator config wins. Strip fallback is only used when no vegas config exists.
    if path is None:
        origin_lat, origin_lon = 36.1147, -115.1728
        source = "fallback-strip"
    m_lat = 111132.92 - 559.82 * math.cos(2 * math.radians(origin_lat)) + 1.175 * math.cos(4 * math.radians(origin_lat))
    m_lon = 111412.84 * math.cos(math.radians(origin_lat)) - 93.5 * math.cos(3 * math.radians(origin_lat))
    return {
        "originLat": origin_lat,
        "originLon": origin_lon,
        "metersPerDegLat": m_lat,
        "metersPerDegLon": m_lon,
        "source": source,
        "path": str(path) if path else "",
    }


def latlon_to_xz(lat: float, lon: float, geo: dict) -> tuple[float, float]:
    x = (lon - geo["originLon"]) * geo["metersPerDegLon"]
    z = (lat - geo["originLat"]) * geo["metersPerDegLat"]
    return x, z


def xz_to_latlon(x: float, z: float, geo: dict) -> tuple[float, float]:
    lat = geo["originLat"] + z / geo["metersPerDegLat"]
    lon = geo["originLon"] + x / geo["metersPerDegLon"]
    return lat, lon


def load_poi() -> dict:
    path = first_existing(
        [
            ROOT / "Assets/_Project/City/Data/vegas/vegas_poi_manifest.json",
            DATA / "inputs/vegas_poi_manifest.json",
        ]
    )
    return load_json(path) if path else {"pois": [], "landmarkReservations": []}


def load_regions() -> dict:
    path = first_existing(
        [
            ROOT / "Assets/_Project/City/Data/vegas/vegas_regions.geojson",
            DATA / "inputs/vegas_regions.geojson",
        ]
    )
    return load_json(path) if path else {"features": []}


def yaw_axes(yaw_deg: float):
    yaw = math.radians(yaw_deg)
    tx, tz = math.sin(yaw), math.cos(yaw)
    rx, rz = tz, -tx
    return rx, rz, tx, tz


def obb_corners(cx, cz, width, depth, yaw_deg):
    rx, rz, tx, tz = yaw_axes(yaw_deg)
    hw, hd = width * 0.5, depth * 0.5
    return [
        (cx + rx * hw * su + tx * hd * sv, cz + rz * hw * su + tz * hd * sv)
        for su, sv in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))
    ]


def _axes(corners):
    out = []
    n = len(corners)
    for i in range(n):
        x1, z1 = corners[i]
        x2, z2 = corners[(i + 1) % n]
        ex, ez = x2 - x1, z2 - z1
        length = math.hypot(ex, ez) or 1.0
        out.append((-ez / length, ex / length))
    return out


def sat_overlap(a, b, eps=0.0) -> bool:
    for ax, az in _axes(a) + _axes(b):
        pa = [x * ax + z * az for x, z in a]
        pb = [x * ax + z * az for x, z in b]
        if max(pa) < min(pb) + eps or max(pb) < min(pa) + eps:
            return False
    return True


class SpatialHash:
    def __init__(self, cell=32.0):
        self.cell = cell
        self.buckets: dict[tuple[int, int], list[int]] = {}

    def _key(self, x, z):
        return int(math.floor(x / self.cell)), int(math.floor(z / self.cell))

    def insert(self, idx, corners):
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        x0, z0 = self._key(min(xs), min(zs))
        x1, z1 = self._key(max(xs), max(zs))
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                self.buckets.setdefault((x, z), []).append(idx)

    def query(self, corners, pad=8.0):
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        x0, z0 = self._key(min(xs) - pad, min(zs) - pad)
        x1, z1 = self._key(max(xs) + pad, max(zs) + pad)
        found = set()
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                found.update(self.buckets.get((x, z), []))
        return found


def layout_files() -> list[Path]:
    data = ROOT / "Assets/_Project/City/Data"
    files = []
    for p in [
        data / "ring00_layout.json",
        data / "ring01_layout.json",
    ]:
        if p.exists():
            files.append(p)
    files.extend(sorted((data / "ring01").glob("s*_layout.json")))
    files.extend(sorted((data / "ring02").glob("*_layout.json")))
    vegas = data / "vegas"
    if vegas.exists():
        files.extend(sorted(vegas.rglob("*layout*.json")))
    return files


def load_city_geom():
    buildings = []
    roads = []
    seen_b = set()
    seen_r = set()
    for path in layout_files():
        try:
            layout = load_json(path)
        except Exception:
            continue
        for b in layout.get("buildings") or []:
            bid = b.get("id")
            if bid in seen_b:
                continue
            seen_b.add(bid)
            buildings.append(b)
        for r in layout.get("roads") or []:
            rid = r.get("id")
            if rid in seen_r:
                continue
            seen_r.add(rid)
            roads.append(r)
    return buildings, roads


def road_segments(roads):
    segs = []
    for road in roads:
        pts = road.get("points") or []
        width = float(road.get("width") or 8.0)
        name = road.get("name") or ""
        highway = road.get("highway") or ""
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            ax, az = float(p["x"]), float(p["z"])
            bx, bz = float(q["x"]), float(q["z"])
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 0.75:
                continue
            yaw = math.degrees(math.atan2(dx, dz))
            segs.append(
                {
                    "name": name,
                    "highway": highway,
                    "centerX": (ax + bx) * 0.5,
                    "centerZ": (az + bz) * 0.5,
                    "width": width,
                    "depth": length,
                    "yawDeg": yaw,
                    "corners": obb_corners((ax + bx) * 0.5, (az + bz) * 0.5, width, length, yaw),
                    "ax": ax,
                    "az": az,
                    "bx": bx,
                    "bz": bz,
                }
            )
    return segs


def copy_tex(src: Path, dest: Path, *, normal=False, srgb=True) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    write_meta_tex(dest, rel_of(dest), normal=normal, srgb=srgb)
    return guid_for(rel_of(dest))


def paint_dust(img: Image.Image, amount=0.18) -> Image.Image:
    dust = Image.new("RGB", img.size, (168, 142, 104))
    return Image.blend(img.convert("RGB"), dust, amount)


def make_atlas(path: Path, tiles: list[tuple[str, tuple[int, int, int]]]) -> None:
    cell = 256
    cols = 4
    rows = math.ceil(len(tiles) / cols)
    img = Image.new("RGB", (cols * cell, rows * cell), (12, 10, 14))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
        small = font
    for i, (label, color) in enumerate(tiles):
        c, r = i % cols, i // cols
        x0, y0 = c * cell, r * cell
        draw.rectangle([x0 + 8, y0 + 8, x0 + cell - 8, y0 + cell - 8], fill=(18, 16, 20), outline=color, width=6)
        draw.rectangle([x0 + 18, y0 + 18, x0 + cell - 18, y0 + cell - 18], outline=tuple(min(255, v + 40) for v in color), width=2)
        draw.text((x0 + 28, y0 + 100), label[:16], fill=color, font=font)
        draw.text((x0 + 28, y0 + 150), "OWNER SLOT", fill=(220, 210, 180), font=small)
    img.save(path)


def make_led(path: Path) -> None:
    img = Image.new("RGB", (1024, 1024), (8, 8, 10))
    px = img.load()
    for y in range(1024):
        for x in range(1024):
            if x % 8 < 6 and y % 8 < 6:
                px[x, y] = (20 + (x * 3) % 40, 18, 28 + (y * 2) % 50)
            else:
                px[x, y] = (4, 4, 6)
    img.save(path)


def make_neon_emit(path: Path, color) -> None:
    img = Image.new("RGB", (512, 512), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([24, 24, 488, 488], radius=28, outline=color, width=18)
    draw.rounded_rectangle([48, 48, 464, 464], radius=20, outline=tuple(min(255, int(c * 0.55)) for c in color), width=6)
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    img.save(path)


def prepare_textures() -> dict:
    TEX.mkdir(parents=True, exist_ok=True)
    city = ROOT / "Assets/_Project/City/Textures"
    cc0 = ROOT / "Assets/_Project/Art/CC0"
    copies = {
        "PaintedMetal_Albedo.jpg": city / "PaintedMetal_Albedo.jpg",
        "PaintedMetal_Normal.jpg": city / "PaintedMetal_Normal.jpg",
        "PaintedMetal_Mask.png": city / "PaintedMetal_Mask.png",
        "PaintedMetal_Occlusion.jpg": city / "PaintedMetal_Occlusion.jpg",
        "Metal_Albedo.jpg": city / "Metal_Albedo.jpg",
        "Metal_Normal.jpg": city / "Metal_Normal.jpg",
        "Metal_Mask.png": city / "Metal_Mask.png",
        "Metal_Occlusion.jpg": city / "Metal_Occlusion.jpg",
        "Concrete_Albedo.jpg": city / "Concrete_Albedo.jpg",
        "Concrete_Normal.jpg": city / "Concrete_Normal.jpg",
        "Concrete_Mask.png": city / "Concrete_Mask.png",
        "Concrete_Occlusion.jpg": city / "Concrete_Occlusion.jpg",
        "Stucco_Albedo.jpg": city / "Stucco_Albedo.jpg",
        "Stucco_Normal.jpg": city / "Stucco_Normal.jpg",
        "Stucco_Mask.png": city / "Stucco_Mask.png",
        "Stucco_Occlusion.jpg": city / "Stucco_Occlusion.jpg",
        "Metal009_Albedo.jpg": cc0 / "ambientCG/Metal009/Metal009_Albedo.jpg",
        "Metal009_Normal.jpg": cc0 / "ambientCG/Metal009/Metal009_Normal.jpg",
        "Metal009_Mask.png": cc0 / "ambientCG/Metal009/Metal009_Mask.png",
        "WhiteStucco_Albedo.jpg": cc0 / "PolyHaven/white_stucco/white_stucco_Albedo.jpg",
    }
    guids = {}
    for name, src in copies.items():
        dest = TEX / name
        if not src.exists():
            raise FileNotFoundError(src)
        normal = "Normal" in name
        srgb = name.endswith(".jpg") and not normal and "Occlusion" not in name and "Mask" not in name
        if name.endswith(".png"):
            srgb = False
        guids[name] = copy_tex(src, dest, normal=normal, srgb=srgb)

    # Desert-dusted variants for housings.
    for base in ("PaintedMetal", "Metal", "Concrete", "Stucco"):
        src = Image.open(TEX / f"{base}_Albedo.jpg")
        dusty = paint_dust(src, 0.16 if base != "Stucco" else 0.22)
        dusty = ImageEnhance.Contrast(dusty).enhance(1.05)
        out = TEX / f"{base}_Dust_Albedo.jpg"
        dusty.save(out, quality=90)
        write_meta_tex(out, rel_of(out), srgb=True)
        guids[out.name] = guid_for(rel_of(out))

    atlas = TEX / "Sign_FaceAtlas.png"
    make_atlas(
        atlas,
        [
            ("STRIP", (255, 196, 64)),
            ("CASINO", (255, 72, 96)),
            ("FREMONT", (80, 220, 255)),
            ("VINTAGE", (255, 168, 48)),
            ("BILLBOARD", (240, 240, 230)),
            ("OPEN", (120, 255, 160)),
            ("CHAPEL", (255, 140, 200)),
            ("PAWN", (180, 255, 90)),
            ("WELCOME", (255, 80, 70)),
            ("STREET", (230, 230, 230)),
            ("WAYFIND", (255, 210, 90)),
            ("LED", (90, 180, 255)),
        ],
    )
    write_meta_tex(atlas, rel_of(atlas), srgb=True)
    guids[atlas.name] = guid_for(rel_of(atlas))

    led = TEX / "Sign_LedPixels.png"
    make_led(led)
    write_meta_tex(led, rel_of(led), srgb=True)
    guids[led.name] = guid_for(rel_of(led))

    neon_cols = {
        "NeonEmit_Pink.png": (255, 64, 160),
        "NeonEmit_Cyan.png": (64, 230, 255),
        "NeonEmit_Gold.png": (255, 196, 64),
        "NeonEmit_Red.png": (255, 56, 48),
        "NeonEmit_Green.png": (80, 255, 120),
    }
    for name, col in neon_cols.items():
        p = TEX / name
        make_neon_emit(p, col)
        write_meta_tex(p, rel_of(p), srgb=True)
        guids[name] = guid_for(rel_of(p))

    impostor = TEX / "Sign_ImpostorAtlas.png"
    make_atlas(
        impostor,
        [
            ("PYLON", (255, 196, 64)),
            ("MARQUEE", (255, 90, 70)),
            ("LED", (80, 180, 255)),
            ("BLADE", (80, 230, 255)),
            ("VINTAGE", (255, 170, 50)),
            ("BOARD", (230, 230, 220)),
            ("FASCIA", (140, 255, 170)),
            ("STREET", (220, 220, 220)),
            ("FIND", (255, 210, 80)),
            ("WELCOME", (255, 70, 70)),
            ("CHAPEL", (255, 150, 210)),
            ("PAWN", (170, 255, 80)),
        ],
    )
    write_meta_tex(impostor, rel_of(impostor), srgb=True)
    guids[impostor.name] = guid_for(rel_of(impostor))
    return guids


MAT_SPECS = [
    ("M_Sign_PaintedMetal", "PaintedMetal_Dust_Albedo.jpg", "PaintedMetal_Normal.jpg", "PaintedMetal_Mask.png", "PaintedMetal_Occlusion.jpg", (0.72, 0.70, 0.66), 0.55, 0.42, None, 1.4),
    ("M_Sign_Steel", "Metal_Dust_Albedo.jpg", "Metal_Normal.jpg", "Metal_Mask.png", "Metal_Occlusion.jpg", (0.70, 0.71, 0.72), 0.88, 0.58, None, 1.2),
    ("M_Sign_Concrete", "Concrete_Dust_Albedo.jpg", "Concrete_Normal.jpg", "Concrete_Mask.png", "Concrete_Occlusion.jpg", (0.62, 0.60, 0.56), 0.04, 0.28, None, 1.0),
    ("M_Sign_Bronze", "Metal009_Albedo.jpg", "Metal009_Normal.jpg", "Metal009_Mask.png", None, (0.55, 0.38, 0.22), 0.82, 0.48, None, 1.6),
    ("M_Sign_Face", "Sign_FaceAtlas.png", "PaintedMetal_Normal.jpg", "PaintedMetal_Mask.png", "PaintedMetal_Occlusion.jpg", (0.95, 0.93, 0.88), 0.08, 0.35, (0.35, 0.28, 0.18), 1.0),
    ("M_Sign_Neon", "NeonEmit_Pink.png", "Metal_Normal.jpg", "Metal_Mask.png", None, (1.0, 0.35, 0.62), 0.05, 0.72, (4.2, 0.7, 2.1), 1.0),
    ("M_Sign_Led", "Sign_LedPixels.png", "Metal_Normal.jpg", "Metal_Mask.png", None, (0.2, 0.25, 0.35), 0.15, 0.55, (1.6, 1.9, 2.4), 2.0),
    ("M_Sign_Stucco", "Stucco_Dust_Albedo.jpg", "Stucco_Normal.jpg", "Stucco_Mask.png", "Stucco_Occlusion.jpg", (0.78, 0.72, 0.62), 0.02, 0.30, None, 1.1),
    ("M_Sign_Impostor", "Sign_ImpostorAtlas.png", "PaintedMetal_Normal.jpg", "PaintedMetal_Mask.png", None, (1, 1, 1), 0.1, 0.4, (1.4, 0.5, 0.8), 1.0),
    ("M_Sign_Street", "Sign_FaceAtlas.png", "PaintedMetal_Normal.jpg", "PaintedMetal_Mask.png", "PaintedMetal_Occlusion.jpg", (0.12, 0.38, 0.22), 0.2, 0.4, None, 1.0),
    ("M_Sign_Gold", "Metal009_Albedo.jpg", "Metal009_Normal.jpg", "Metal009_Mask.png", None, (0.83, 0.68, 0.28), 0.9, 0.7, (0.4, 0.28, 0.08), 1.8),
]


def write_materials(tex_guids: dict) -> list[str]:
    MAT.mkdir(parents=True, exist_ok=True)
    guids = []
    for spec in MAT_SPECS:
        name, albedo, normal, mask, occ, color, metallic, smooth, emission, tiling = spec
        path = MAT / f"{name}.mat"
        write_material(
            path,
            name,
            albedo=tex_guids[albedo],
            normal=tex_guids[normal],
            mask=tex_guids[mask],
            occlusion=tex_guids[occ] if occ else None,
            color=color,
            metallic=metallic,
            smoothness=smooth,
            emission=emission,
            emission_map=tex_guids["NeonEmit_Pink.png"] if name == "M_Sign_Neon" else (tex_guids["Sign_LedPixels.png"] if name == "M_Sign_Led" else None),
            tiling=tiling,
        )
        write_meta_mat(path, rel_of(path))
        guids.append(guid_for(rel_of(path)))
    return guids


def region_of(x, z, geo, regions) -> str:
    lat, lon = xz_to_latlon(x, z, geo)
    for feat in regions.get("features") or []:
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates") or []
        if geom.get("type") == "Polygon" and coords:
            ring = coords[0]
        elif geom.get("type") == "MultiPolygon" and coords:
            ring = coords[0][0]
        else:
            continue
        if point_in_ring(lon, lat, ring):
            return props.get("id") or ""
    return ""


def point_in_ring(x, y, ring) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def facade_front(building) -> tuple[float, float, float]:
    yaw = float(building.get("yawDeg") or 0.0)
    rx, rz, tx, tz = yaw_axes(yaw)
    depth = float(building.get("depth") or 8.0)
    cx = float(building["centerX"])
    cz = float(building["centerZ"])
    # Street-facing: local +Z of the building yaw.
    fx = cx + tx * (depth * 0.5 + 0.35)
    fz = cz + tz * (depth * 0.5 + 0.35)
    heading = yaw
    return fx, fz, heading


def overlaps_road(corners, road_hash, segs) -> bool:
    for i in road_hash.query(corners, pad=4.0):
        if sat_overlap(corners, segs[i]["corners"], eps=0.05):
            return True
    return False


def nudge_off_road(x, z, yaw, fw, fd, road_hash, segs, wall=False):
    # Wall signs sit on the facade above the sidewalk. Only freestanding
    # poles and cabinets are tested against the roadway.
    if wall:
        return x, z, True
    corners = obb_corners(x, z, fw, fd, yaw)
    if not overlaps_road(corners, road_hash, segs):
        return x, z, True
    rx, rz, tx, tz = yaw_axes(yaw)
    for dist in (0.6, 1.2, 1.8, 2.4, 3.2, 4.0, 5.5, 7.0, 9.0, 12.0):
        for sx, sz in ((tx, tz), (-tx, -tz), (rx, rz), (-rx, -rz)):
            nx, nz = x + sx * dist, z + sz * dist
            c = obb_corners(nx, nz, fw, fd, yaw)
            if not overlaps_road(c, road_hash, segs):
                return nx, nz, True
    return x, z, False


def nearest_named_roads(roads):
    named = []
    for road in roads:
        name = (road.get("name") or "").strip()
        if not name:
            continue
        pts = road.get("points") or []
        if len(pts) < 2:
            continue
        named.append(road)
    return named


def place_all(geo, buildings, roads, poi, regions):
    segs = road_segments(roads)
    road_hash = SpatialHash()
    for i, seg in enumerate(segs):
        road_hash.insert(i, seg["corners"])

    placements = []
    slots = []
    skipped = []

    def add_place(**kwargs):
        kit = KITS[kwargs["kit"]]
        fw, fd = kit["footprint"]
        x, z, ok = nudge_off_road(
            kwargs["x"], kwargs["z"], kwargs["heading_deg"], fw, fd, road_hash, segs, wall=kit["wall"]
        )
        if not ok:
            skipped.append({"id": kwargs["id"], "reason": "road"})
            return
        lat, lon = xz_to_latlon(x, z, geo)
        rec = {
            "id": kwargs["id"],
            "name": kwargs["name"],
            "kit": kwargs["kit"],
            "prefab": f"Assets/_Project/City/Vegas/Signage/Prefabs/{kit['prefab']}.prefab",
            "lat": round(lat, 7),
            "lon": round(lon, 7),
            "heading_deg": round(kwargs["heading_deg"], 3),
            "footprint_m": [fw, fd],
            "height_m": kit["height"],
            "clear_footprint_xz": [
                {"x": -fw * 0.5, "z": -fd * 0.5},
                {"x": fw * 0.5, "z": -fd * 0.5},
                {"x": fw * 0.5, "z": fd * 0.5},
                {"x": -fw * 0.5, "z": fd * 0.5},
            ],
            "world": {"x": round(x, 3), "y": round(kwargs.get("y", 0.0), 3), "z": round(z, 3)},
            "region": region_of(x, z, geo, regions),
            "ownable": kwargs.get("ownable", False),
            "slotId": kwargs.get("slotId"),
            "businessId": kwargs.get("businessId"),
            "category": kwargs.get("category"),
            "defaultLabel": kwargs.get("defaultLabel") or kwargs["name"],
            "ownerName": "",
            "buildingId": kwargs.get("buildingId"),
        }
        placements.append(rec)
        if rec["ownable"]:
            slots.append(
                {
                    "slotId": rec["slotId"],
                    "businessId": rec["businessId"],
                    "buildingId": rec["buildingId"],
                    "signId": rec["id"],
                    "defaultLabel": rec["defaultLabel"],
                    "ownerName": "",
                    "ownerNameBinding": "ownerName",
                    "category": rec["category"],
                    "lat": rec["lat"],
                    "lon": rec["lon"],
                    "world": rec["world"],
                    "heading_deg": rec["heading_deg"],
                    "prefab": rec["prefab"],
                }
            )

    # Landmark / POI hero signs.
    poi_kit = {
        "vegas.poi.fremont": "fremont_blade",
        "vegas.poi.golden_nugget": "downtown_vintage",
        "vegas.poi.bellagio": "strip_pylon",
        "vegas.poi.caesars": "strip_marquee",
        "vegas.poi.luxor": "strip_pylon",
        "vegas.poi.wynn": "casino_led",
    }
    for p in poi.get("pois") or []:
        key = p.get("key")
        if key == "H":
            kit = "wayfinding"
        elif key == "N":
            kit = poi_kit.get(p["id"], "strip_pylon")
        else:
            kit = "storefront"
        x, z = latlon_to_xz(float(p["lat"]), float(p["lon"]), geo)
        add_place(
            id=f"sign.{p['id']}",
            name=p.get("label") or p["id"],
            kit=kit,
            x=x,
            z=z,
            heading_deg=180.0 if "strip" in (p.get("region") or "").lower() or p.get("region") in ("V4", "V5", "V6") else 0.0,
            ownable=key in ("B", "N", "W", "$", "!"),
            slotId=f"slot.{p['id']}",
            businessId=p["id"],
            category="Casino" if key == "N" else "Retail",
            defaultLabel=p.get("label") or p["id"],
        )

    placed_poi_labels = {(p.get("label") or "").upper() for p in poi.get("pois") or []}
    landmark_kit = {
        "welcome_sign": "welcome_gateway",
        "neon_boneyard": "neon_boneyard",
        "fremont_canopy": "fremont_blade",
        "caesars_frontage": "strip_marquee",
        "strat": "strip_pylon",
        "luxor": "strip_pylon",
        "nyny": "strip_marquee",
        "sphere": "casino_led",
        "high_roller": "casino_led",
        "paris_eiffel": "strip_pylon",
        "allegiant_stadium": "billboard",
        "bellagio_fountains": "wayfinding",
    }
    for lm in poi.get("landmarkReservations") or []:
        label = (lm.get("name") or lm["id"]).upper()
        if lm["id"] in ("luxor", "caesars_frontage") or label in placed_poi_labels:
            continue
        kit = landmark_kit.get(lm["id"], "wayfinding")
        x, z = latlon_to_xz(float(lm["lat"]), float(lm["lon"]), geo)
        # Keep landmark signs on the sidewalk side of the reserved pad.
        heading = float(lm.get("headingDeg") or 0.0)
        add_place(
            id=f"sign.landmark.{lm['id']}",
            name=lm.get("name") or lm["id"],
            kit=kit,
            x=x,
            z=z,
            heading_deg=heading,
            ownable=lm["id"] in ("luxor", "nyny", "strat", "caesars_frontage"),
            slotId=f"slot.landmark.{lm['id']}",
            businessId=f"landmark.{lm['id']}",
            category="Casino",
            defaultLabel=lm.get("name") or lm["id"],
        )

    # Extra Fremont East / downtown vintage cluster near the neon museum and Fremont.
    fremont_bits = [
        ("sign.fremont.east.01", "FREMONT EAST", 36.1694, -115.1398, 90.0, "fremont_blade"),
        ("sign.fremont.east.02", "EAST neon", 36.1691, -115.1386, 90.0, "downtown_vintage"),
        ("sign.fremont.vintage.01", "VINTAGE ROW", 36.1712, -115.1438, 0.0, "downtown_vintage"),
        ("sign.fremont.vintage.02", "CASINO BLADE", 36.1709, -115.1452, 180.0, "fremont_blade"),
        ("sign.strip.welcome.approach", "STRIP SOUTH", 36.0905, -115.1740, 180.0, "billboard"),
        ("sign.strip.mid.billboard", "CENTER STRIP", 36.1147, -115.1702, 90.0, "billboard"),
        ("sign.chapel.downtown", "CHAPEL", 36.1688, -115.1466, 45.0, "wedding_chapel"),
        ("sign.pawn.downtown", "PAWN", 36.1672, -115.1404, 200.0, "pawn_shop"),
    ]
    for sid, name, lat, lon, heading, kit in fremont_bits:
        x, z = latlon_to_xz(lat, lon, geo)
        add_place(
            id=sid,
            name=name,
            kit=kit,
            x=x,
            z=z,
            heading_deg=heading,
            ownable=kit in ("wedding_chapel", "pawn_shop"),
            slotId=f"slot.{sid}",
            businessId=sid,
            category="WeddingChapel" if kit == "wedding_chapel" else ("PawnShop" if kit == "pawn_shop" else "Retail"),
            defaultLabel=name,
        )

    # Every ownable enterable business gets a sign slot.
    ownable_arch = {"commercial", "resort", "tower"}
    business_index = 4  # Block01 uses 0-3
    for b in buildings:
        if not b.get("enterable"):
            continue
        if (b.get("archetype") or "") not in ownable_arch:
            continue
        fx, fz, heading = facade_front(b)
        name = (b.get("name") or "").strip() or f"BUSINESS {b.get('id')}"
        arch = b.get("archetype")
        if arch == "resort":
            kit = "strip_marquee" if float(b.get("width") or 0) > 40 else "casino_led"
            category = "Casino"
        elif arch == "tower":
            kit = "casino_led"
            category = "Showroom"
        else:
            kit = "storefront"
            category = "Retail"
        bid = str(b.get("id"))
        packed = business_index if business_index <= 1023 else -1
        if packed >= 0:
            business_index += 1
        add_place(
            id=f"sign.bldg.{bid}",
            name=name,
            kit=kit,
            x=fx,
            z=fz,
            heading_deg=heading,
            y=0.0,
            ownable=True,
            slotId=f"slot.bldg.{bid}",
            businessId=f"bldg.{bid}",
            category=category,
            defaultLabel=name,
            buildingId=bid,
        )
        if slots:
            slots[-1]["businessIndex"] = packed

    # Street name signs from named roads, sidewalk offset, skip if an existing dressing sign is nearby.
    existing_signs = []
    for path in layout_files():
        try:
            layout = load_json(path)
        except Exception:
            continue
        for d in layout.get("dressing") or []:
            if d.get("kind") == "street_sign":
                existing_signs.append((float(d["x"]), float(d["z"])))

    named = nearest_named_roads(roads)
    street_count = 0
    for road in named:
        pts = road.get("points") or []
        width = float(road.get("width") or 8.0)
        sidewalk = float(road.get("sidewalkWidth") or 3.0)
        name = road.get("name")
        # Place at ends (intersections) and every ~80 m.
        # Intersection / corridor ends only. Rings 0-2 already ship street name signs.
        samples = [pts[0], pts[-1]]
        for pi, pt in enumerate(samples):
            x, z = float(pt["x"]), float(pt["z"])
            # Offset to the sidewalk, outside the lane.
            if pi + 1 < len(pts):
                nx, nz = float(pts[min(pi + 1, len(pts) - 1)]["x"]) - x, float(pts[min(pi + 1, len(pts) - 1)]["z"]) - z
            else:
                nx, nz = x - float(pts[-2]["x"]), z - float(pts[-2]["z"])
            length = math.hypot(nx, nz) or 1.0
            px, pz = -nz / length, nx / length
            offset = width * 0.5 + max(sidewalk, 3.0) * 0.85
            heading = math.degrees(math.atan2(nx, nz))
            placed_street = False
            for side in (1.0, -1.0):
                ox = x + px * offset * side
                oz = z + pz * offset * side
                if any(math.hypot(ox - sx, oz - sz) < 14.0 for sx, sz in existing_signs):
                    continue
                before = len(placements)
                add_place(
                    id=f"sign.street.{road.get('id')}.{pi}.{street_count}",
                    name=name,
                    kit="street_name",
                    x=ox,
                    z=oz,
                    heading_deg=heading,
                    ownable=False,
                    defaultLabel=name,
                )
                if len(placements) > before:
                    street_count += 1
                    existing_signs.append((placements[-1]["world"]["x"], placements[-1]["world"]["z"]))
                    placed_street = True
                    break
            if not placed_street:
                continue

    # Valley wayfinding at region centroids for regions without dense downtown coverage.
    for feat in regions.get("features") or []:
        props = feat.get("properties") or {}
        rid = props.get("id")
        if rid in (None, "FREEWAYS", "V7"):
            continue
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates") or []
        ring = coords[0] if geom.get("type") == "Polygon" and coords else None
        if not ring:
            continue
        lon = sum(p[0] for p in ring[:-1]) / max(1, len(ring) - 1)
        lat = sum(p[1] for p in ring[:-1]) / max(1, len(ring) - 1)
        x, z = latlon_to_xz(lat, lon, geo)
        add_place(
            id=f"sign.wayfinding.{rid}",
            name=props.get("displayName") or rid,
            kit="wayfinding",
            x=x,
            z=z,
            heading_deg=0.0,
            ownable=False,
            defaultLabel=props.get("displayName") or rid,
        )

    # Drop any freestanding sign whose stored meter position still clips a lane.
    kept = []
    kept_slots_ids = set()
    for rec in placements:
        kit = KITS[rec["kit"]]
        if kit["wall"]:
            kept.append(rec)
            if rec.get("slotId"):
                kept_slots_ids.add(rec["slotId"])
            continue
        fw, fd = kit["footprint"]
        corners = obb_corners(rec["world"]["x"], rec["world"]["z"], fw, fd, rec["heading_deg"])
        if overlaps_road(corners, road_hash, segs):
            skipped.append({"id": rec["id"], "reason": "road-final"})
            continue
        kept.append(rec)
        if rec.get("slotId"):
            kept_slots_ids.add(rec["slotId"])
    placements = kept
    slots = [s for s in slots if s.get("slotId") in kept_slots_ids or not s.get("slotId")]
    street_count = sum(1 for p in placements if p["kit"] == "street_name")
    return placements, slots, skipped, street_count


def ensure_folders():
    folders = [
        SIGNAGE,
        SIGNAGE / "Pipeline",
        SIGNAGE / "Editor",
        SIGNAGE / "Runtime",
        SIGNAGE / "Materials",
        SIGNAGE / "Textures",
        SIGNAGE / "Meshes",
        SIGNAGE / "Prefabs",
        SIGNAGE / "Previews",
        SIGNAGE / "Scenes",
        DATA,
        DATA / "inputs",
        ROOT / "Assets/_Project/City/Vegas",
        ROOT / "Assets/_Project/City/Data/vegas",
    ]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
        write_meta_folder(folder, rel_of(folder))


def build_kit(mat_guids, marker_guid, slot_guid):
    MESH.mkdir(parents=True, exist_ok=True)
    PREFAB.mkdir(parents=True, exist_ok=True)
    kit_stats = {}
    tiles = {
        "strip_pylon": 0,
        "strip_marquee": 0,
        "casino_led": 1,
        "fremont_blade": 2,
        "downtown_vintage": 3,
        "billboard": 4,
        "storefront": 5,
        "wedding_chapel": 6,
        "pawn_shop": 7,
        "welcome_gateway": 8,
        "street_name": 9,
        "wayfinding": 10,
        "neon_boneyard": 2,
    }
    for kit_id, spec in KITS.items():
        FACE_TILE["tile"] = tiles.get(kit_id, 5)
        mesh_guids = []
        lod_mats = []
        tris = []
        for lod in range(4):
            mesh = spec["builder"](lod)
            stem = f"{spec['prefab']}_{'Impostor' if lod == 3 else f'LOD{lod}'}"
            obj = MESH / f"{stem}.obj"
            asset = MESH / f"{stem}.asset"
            mesh.write_obj(obj)
            mesh.write_asset(asset)
            write_meta_text(obj, rel_of(obj))
            write_meta_mesh(asset, rel_of(asset))
            mesh_guids.append(guid_for(rel_of(asset)))
            used = mesh.used_materials()
            lod_mats.append([mat_guids[i] for i in used])
            tris.append(mesh.tris)
        prefab = PREFAB / f"{spec['prefab']}.prefab"
        write_prefab(
            prefab,
            spec["prefab"],
            mesh_guids,
            lod_mats,
            marker_guid,
            slot_guid,
            max(spec["height"], spec["footprint"][0]),
            spec["collider"],
        )
        write_meta_prefab(prefab, rel_of(prefab))
        kit_stats[kit_id] = {"lod0": tris[0], "lod1": tris[1], "lod2": tris[2], "impostor": tris[3], "prefab": rel_of(prefab)}
        print(f"{kit_id} tris {tris}")
    return kit_stats


def main() -> None:
    ensure_folders()
    geo = resolve_georef()
    poi = load_poi()
    regions = load_regions()
    buildings, roads = load_city_geom()
    tex = prepare_textures()
    mat_guids = write_materials(tex)

    runtime = SIGNAGE / "Runtime"
    editor = SIGNAGE / "Editor"
    marker = runtime / "VegasSignageMarker.cs"
    slot = runtime / "VegasSignSlot.cs"
    marker_guid = guid_for(rel_of(marker))
    slot_guid = guid_for(rel_of(slot))
    for cs in list(runtime.glob("*.cs")) + list(editor.glob("*.cs")):
        write_meta_script(cs, rel_of(cs))
    for py in PIPE.glob("*.py"):
        write_meta_text(py, rel_of(py))

    kit_stats = build_kit(mat_guids, marker_guid, slot_guid)
    placements, slots, skipped, street_count = place_all(geo, buildings, roads, poi, regions)

    counts = Counter(p["kit"] for p in placements)
    manifest = {
        "format": "gabagool.vegas.signage.v1",
        "bot": "Ricky-bot-13",
        "georef": geo,
        "load": {"upFront": True, "runtimeCellStreaming": False},
        "kits": kit_stats,
        "counts": {
            "placements": len(placements),
            "signSlots": len(slots),
            "skippedRoad": len(skipped),
            "streetNameAdded": street_count,
            "byKit": dict(counts),
        },
        "signs": placements,
        "skipped": skipped,
        "skippedCount": len(skipped),
    }
    (DATA / "vegas_signage_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (DATA / "vegas_sign_slots.json").write_text(
        json.dumps(
            {
                "format": "gabagool.vegas.sign_slots.v1",
                "note": "ownerName is empty. Gameplay can drive the fascia label later. Data only.",
                "slots": slots,
            },
            indent=2,
        )
        + "\n"
    )
    (SIGNAGE / "Pipeline" / "stage.json").write_text(
        json.dumps(
            {
                "id": "vegas.signage",
                "bot": "Ricky-bot-13",
                "after": ["roads", "buildings"],
                "reads": [
                    "config/cities/vegas.json",
                    "Tools/CityPipeline/city/vegas.json",
                    "Assets/_Project/City/Data/vegas/vegas_poi_manifest.json",
                    "Assets/_Project/City/Data/vegas/vegas_regions.geojson",
                    "Assets/_Project/City/Data/ring00_layout.json",
                    "Assets/_Project/City/Data/ring01_layout.json",
                    "Assets/_Project/City/Data/ring02/*_layout.json",
                ],
                "writes": [
                    "Assets/_Project/City/Vegas/Signage/",
                    "Assets/_Project/City/Data/vegas/signage/",
                ],
                "command": "python3 Assets/_Project/City/Vegas/Signage/Pipeline/generate_signage.py",
            },
            indent=2,
        )
        + "\n"
    )
    print(json.dumps(manifest["counts"], indent=2))
    print("georef", geo["source"], geo["originLat"], geo["originLon"])


if __name__ == "__main__":
    main()
