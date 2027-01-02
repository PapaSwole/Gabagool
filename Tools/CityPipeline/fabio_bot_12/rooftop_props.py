#!/usr/bin/env python3
"""Seeded rooftop HVAC, exhaust vents, water towers, and parapet walls.

The facade generator calls ``apply_rooftop_props_to_mesh`` once per roof
footprint. Runtime dressing uses the same plan via the C# placer.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1]
if str(PIPELINE) not in sys.path:
    sys.path.insert(0, str(PIPELINE))

from geom import MAT_METAL, MAT_TRIM, MAT_WALL, MeshBuf  # noqa: E402

SHARED_FOLDER = "Assets/_Project/City/Meshes/RooftopProps"
PROP_SLOTS = [MAT_METAL, MAT_WALL, MAT_TRIM]


class Rng:
    def __init__(self, seed: int):
        self.s = seed & 0xFFFFFFFF

    def next(self) -> int:
        self.s = (1664525 * self.s + 1013904223) & 0xFFFFFFFF
        return self.s

    def rand(self) -> float:
        return self.next() / 4294967296.0

    def randf(self, a: float, b: float) -> float:
        return a + (b - a) * self.rand()

    def randi(self, a: int, b: int) -> int:
        if b <= a:
            return a
        return a + (self.next() % (b - a + 1))

    def choice(self, items):
        return items[self.next() % len(items)]


def roof_footprint_from_building(building: dict, wall_h: float | None = None) -> dict:
    """Build the footprint dict the placer expects from a city-pipeline building."""
    height = float(wall_h if wall_h is not None else building.get("height") or 8.0)
    return {
        "width": float(building["width"]),
        "depth": float(building["depth"]),
        "height": max(3.2, height),
        "archetype": str(building.get("archetype") or "commercial"),
        "enterable": bool(building.get("enterable")),
        "seed": int(building.get("seed") or 1),
        "reserveFacadeClutter": True,
    }


def _kind_from_size(fp: dict) -> str:
    arch = str(fp.get("archetype") or "commercial")
    height = float(fp.get("height") or 8.0)
    if arch in ("tower", "resort", "residential", "commercial", "solid"):
        if height >= 40.0 and arch not in ("tower", "resort"):
            return "tower"
        return arch
    if height >= 40.0:
        return "tower"
    if height >= 20.0:
        return "commercial"
    return "residential"


def _parapet_height(kind: str, height: float) -> float:
    if kind in ("tower", "resort") or height >= 28.0:
        return 1.05
    if kind == "commercial" or height >= 12.0:
        return 0.78
    if kind == "solid":
        return 0.62
    return 0.46


def _fits(occupied: list[tuple[float, float, float]], x: float, z: float, radius: float) -> bool:
    for ox, oz, orad in occupied:
        dx = x - ox
        dz = z - oz
        if dx * dx + dz * dz < (radius + orad) ** 2:
            return False
    return True


def _place_disk(
    rng: Rng,
    occupied: list[tuple[float, float, float]],
    half_w: float,
    half_d: float,
    radius: float,
    tries: int = 18,
) -> tuple[float, float] | None:
    span_x = max(0.2, half_w - radius)
    span_z = max(0.2, half_d - radius)
    if span_x < 0.25 or span_z < 0.25:
        return None
    for _ in range(tries):
        x = rng.randf(-span_x, span_x)
        z = rng.randf(-span_z, span_z)
        if _fits(occupied, x, z, radius):
            occupied.append((x, z, radius))
            return x, z
    return None


def plan_rooftop_props(footprint: dict, lod: int = 0) -> list[dict]:
    """Return seeded placements in roof-local space.

    Origin is the roof-deck center. +Y is up from the deck. +X/+Z follow the
    building footprint. ``lod`` only drops tiny extras; silhouettes stay.
    """
    width = max(1.2, float(footprint["width"]))
    depth = max(1.2, float(footprint["depth"]))
    height = max(3.2, float(footprint.get("height") or 8.0))
    seed = int(footprint.get("seed") or 1)
    kind = _kind_from_size(footprint)
    rng = Rng(seed ^ 0xB012F00D)
    area = width * depth
    min_span = min(width, depth)
    parapet_h = _parapet_height(kind, height)
    parapet_t = 0.20 if kind in ("tower", "resort") else 0.16
    inset = parapet_t + 0.42
    half_w = max(0.35, width * 0.5 - inset)
    half_d = max(0.35, depth * 0.5 - inset)

    placements: list[dict] = []
    occupied: list[tuple[float, float, float]] = []

    if footprint.get("reserveFacadeClutter"):
        occupied.append((width * 0.28, depth * 0.22, 1.7))
        occupied.append((-width * 0.30, -depth * 0.28, 0.7))

    if min_span >= 3.0:
        placements.extend(
            [
                {
                    "kind": "parapet",
                    "edge": "north",
                    "x": 0.0,
                    "z": depth * 0.5 - parapet_t * 0.5,
                    "yaw": 0.0,
                    "length": width,
                    "height": parapet_h,
                    "thickness": parapet_t,
                },
                {
                    "kind": "parapet",
                    "edge": "south",
                    "x": 0.0,
                    "z": -depth * 0.5 + parapet_t * 0.5,
                    "yaw": 0.0,
                    "length": width,
                    "height": parapet_h,
                    "thickness": parapet_t,
                },
                {
                    "kind": "parapet",
                    "edge": "east",
                    "x": width * 0.5 - parapet_t * 0.5,
                    "z": 0.0,
                    "yaw": 90.0,
                    "length": max(0.4, depth - parapet_t * 2.0),
                    "height": parapet_h,
                    "thickness": parapet_t,
                },
                {
                    "kind": "parapet",
                    "edge": "west",
                    "x": -width * 0.5 + parapet_t * 0.5,
                    "z": 0.0,
                    "yaw": 90.0,
                    "length": max(0.4, depth - parapet_t * 2.0),
                    "height": parapet_h,
                    "thickness": parapet_t,
                },
            ]
        )

    if area < 36.0:
        n_hvac = 1 if rng.rand() > 0.28 else 0
    elif area < 110.0:
        n_hvac = 1 + rng.randi(0, 1)
    elif area < 320.0:
        n_hvac = 2 + rng.randi(0, 2)
    else:
        n_hvac = 3 + rng.randi(0, 4)
    if kind in ("tower", "resort"):
        n_hvac = max(n_hvac, 2 if area > 80.0 else 1)
    if kind == "residential":
        n_hvac = min(n_hvac, 1 if area < 90.0 else 2)
    if min_span < 3.4:
        n_hvac = min(n_hvac, 1)

    n_vent = 1
    if area > 70.0:
        n_vent += rng.randi(0, 2)
    if kind in ("tower", "resort", "commercial") and area > 160.0:
        n_vent += 1
    if kind == "residential":
        n_vent = 1 + (1 if rng.rand() > 0.45 else 0)
    if lod >= 2:
        n_vent = min(n_vent, 2)
        n_hvac = min(n_hvac, 3)

    want_tower = False
    if kind in ("tower", "resort") and area >= 120.0:
        want_tower = True
    elif area >= 240.0:
        want_tower = True
    elif height >= 26.0 and area >= 110.0:
        want_tower = rng.rand() > 0.35
    elif kind == "commercial" and area >= 180.0:
        want_tower = rng.rand() > 0.4
    if kind == "residential" and height < 14.0:
        want_tower = area >= 300.0 and rng.rand() > 0.5

    if want_tower:
        radius = 1.55 if area > 280.0 else 1.25
        spot = _place_disk(rng, occupied, half_w, half_d, radius)
        if spot:
            scale = 1.12 if area > 400.0 else (1.0 if area > 200.0 else 0.86)
            placements.append(
                {
                    "kind": "water_tower",
                    "x": spot[0],
                    "z": spot[1],
                    "yaw": rng.choice([0.0, 90.0, 180.0, 270.0]),
                    "scale": scale,
                }
            )

    for i in range(n_hvac):
        radius = 1.35 if i == 0 and area > 200.0 else 1.05
        spot = _place_disk(rng, occupied, half_w, half_d, radius)
        if not spot:
            continue
        scale = rng.randf(0.86, 1.18)
        if kind in ("tower", "resort"):
            scale *= 1.12
        if kind == "residential":
            scale *= 0.82
        placements.append(
            {
                "kind": "hvac",
                "x": spot[0],
                "z": spot[1],
                "yaw": rng.choice([0.0, 90.0, 180.0, 270.0]),
                "scale": scale,
            }
        )

    for _ in range(n_vent):
        spot = _place_disk(rng, occupied, half_w, half_d, 0.42)
        if not spot:
            continue
        placements.append(
            {
                "kind": "vent",
                "x": spot[0],
                "z": spot[1],
                "yaw": rng.randf(0.0, 360.0),
                "scale": rng.randf(0.85, 1.2),
            }
        )

    return placements


def _add_hvac(mesh: MeshBuf, x: float, y: float, z: float, yaw_deg: float, scale: float, lod: int) -> None:
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)

    def rot(lx: float, lz: float) -> tuple[float, float]:
        return x + lx * c - lz * s, z + lx * s + lz * c

    sx, sz = 1.85 * scale, 1.25 * scale
    h = 0.92 * scale
    mesh.add_box(MAT_METAL, x, y + 0.06 * scale, z, sx + 0.18 * scale, 0.12 * scale, sz + 0.18 * scale, uv_scale=1.0)
    mesh.add_box(MAT_METAL, x, y + 0.12 * scale + h * 0.5, z, sx, h, sz, uv_scale=1.0)
    if lod >= 2:
        return
    fan_x, fan_z = rot(0.0, 0.0)
    segs = 10 if lod == 0 else 6
    mesh.add_cylinder(MAT_METAL, fan_x, y + 0.12 * scale + h, fan_z, 0.38 * scale, 0.16 * scale, segments=segs)
    if lod == 0:
        mesh.add_cylinder(MAT_TRIM, fan_x, y + 0.26 * scale + h, fan_z, 0.12 * scale, 0.08 * scale, segments=8)
        gx, gz = rot(sx * 0.5 + 0.02, 0.0)
        mesh.add_box(MAT_TRIM, gx, y + 0.12 * scale + h * 0.5, gz, 0.05 * scale, h * 0.72, sz * 0.78, uv_scale=1.0)
        dx, dz = rot(-sx * 0.28, sz * 0.42)
        mesh.add_box(MAT_METAL, dx, y + 0.28 * scale, dz, 0.28 * scale, 0.32 * scale, 0.18 * scale, uv_scale=1.0)


def _add_vent(mesh: MeshBuf, x: float, y: float, z: float, scale: float, lod: int) -> None:
    segs = 8 if lod == 0 else 6
    mesh.add_box(MAT_METAL, x, y + 0.03 * scale, z, 0.62 * scale, 0.06 * scale, 0.62 * scale, uv_scale=1.0)
    stack_h = 1.15 * scale if lod < 2 else 0.85 * scale
    mesh.add_cylinder(MAT_METAL, x, y + 0.06 * scale, z, 0.13 * scale, stack_h, segments=segs)
    if lod < 2:
        mesh.add_cylinder(MAT_TRIM, x, y + 0.06 * scale + stack_h, z, 0.22 * scale, 0.08 * scale, segments=segs)
    if lod == 0:
        mesh.add_cylinder(MAT_METAL, x, y + 0.12 * scale + stack_h, z, 0.16 * scale, 0.10 * scale, segments=segs)


def _add_water_tower(mesh: MeshBuf, x: float, y: float, z: float, yaw_deg: float, scale: float, lod: int) -> None:
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)

    def rot(lx: float, lz: float) -> tuple[float, float]:
        return x + lx * c - lz * s, z + lx * s + lz * c

    leg_h = 2.35 * scale
    tank_r = 1.15 * scale
    tank_h = 1.85 * scale
    segs = 12 if lod == 0 else (8 if lod == 1 else 6)
    if lod < 2:
        for lx, lz in ((-0.72, -0.72), (0.72, -0.72), (-0.72, 0.72), (0.72, 0.72)):
            px, pz = rot(lx * scale, lz * scale)
            mesh.add_box(MAT_METAL, px, y + leg_h * 0.5, pz, 0.12 * scale, leg_h, 0.12 * scale, uv_scale=1.0)
        if lod == 0:
            mesh.add_box(MAT_TRIM, x, y + leg_h * 0.55, z, 1.55 * scale, 0.07 * scale, 0.07 * scale, uv_scale=1.0)
            mesh.add_box(MAT_TRIM, x, y + leg_h * 0.55, z, 0.07 * scale, 0.07 * scale, 1.55 * scale, uv_scale=1.0)
    else:
        mesh.add_box(MAT_METAL, x, y + leg_h * 0.5, z, 0.28 * scale, leg_h, 0.28 * scale, uv_scale=1.0)
    mesh.add_box(MAT_METAL, x, y + leg_h + 0.06 * scale, z, 2.15 * scale, 0.12 * scale, 2.15 * scale, uv_scale=1.0)
    mesh.add_cylinder(MAT_WALL, x, y + leg_h + 0.12 * scale, z, tank_r, tank_h, segments=segs)
    if lod == 0:
        mesh.add_cylinder(MAT_TRIM, x, y + leg_h + 0.55 * scale, z, tank_r + 0.03 * scale, 0.08 * scale, segments=segs)
        mesh.add_cylinder(MAT_TRIM, x, y + leg_h + 1.25 * scale, z, tank_r + 0.03 * scale, 0.08 * scale, segments=segs)
    roof_h = 0.55 * scale
    # Cone approximated with stacked shrinking cylinders so MeshBuf stays simple.
    steps = 4 if lod == 0 else 2
    for i in range(steps):
        t0 = i / steps
        r = tank_r * (1.0 - t0 * 0.92)
        mesh.add_cylinder(
            MAT_METAL,
            x,
            y + leg_h + 0.12 * scale + tank_h + roof_h * t0,
            z,
            max(0.08 * scale, r),
            roof_h / steps + 0.01,
            segments=segs,
        )


def _add_parapet(mesh: MeshBuf, place: dict, y: float, lod: int) -> None:
    length = float(place["length"])
    height = float(place["height"])
    thick = float(place["thickness"])
    yaw = math.radians(float(place["yaw"]))
    # Axis-aligned edges only (yaw 0 or 90).
    if abs(math.sin(yaw)) > 0.5:
        sx, sz = thick, length
    else:
        sx, sz = length, thick
    mesh.add_box(MAT_WALL, float(place["x"]), y + height * 0.5, float(place["z"]), sx, height, sz, uv_scale=1.5)
    if lod < 2:
        cap_h = 0.08
        mesh.add_box(
            MAT_TRIM,
            float(place["x"]),
            y + height + cap_h * 0.5,
            float(place["z"]),
            sx + 0.06,
            cap_h,
            sz + 0.06,
            uv_scale=1.2,
        )


def stamp_placement(mesh: MeshBuf, place: dict, roof_y: float, lod: int) -> None:
    kind = place["kind"]
    if kind == "parapet":
        _add_parapet(mesh, place, roof_y, lod)
        return
    x, z = float(place["x"]), float(place["z"])
    scale = float(place.get("scale") or 1.0)
    yaw = float(place.get("yaw") or 0.0)
    if kind == "hvac":
        _add_hvac(mesh, x, roof_y, z, yaw, scale, lod)
    elif kind == "vent":
        _add_vent(mesh, x, roof_y, z, scale, lod)
    elif kind == "water_tower":
        _add_water_tower(mesh, x, roof_y, z, yaw, scale, lod)


def apply_rooftop_props_to_mesh(mesh: MeshBuf, building: dict, wall_h: float, lod: int, rng=None) -> list[dict]:
    """Facade-generator hook: stamp props onto a building LOD mesh.

    ``rng`` is accepted so callers can keep a single RNG stream; placement
    itself is seeded from the building footprint.
    """
    del rng
    footprint = roof_footprint_from_building(building, wall_h)
    plan = plan_rooftop_props(footprint, lod)
    for place in plan:
        stamp_placement(mesh, place, wall_h, lod)
    return plan


def _build_hvac_mesh(lod: int) -> MeshBuf:
    mesh = MeshBuf()
    _add_hvac(mesh, 0.0, 0.0, 0.0, 0.0, 1.0, lod)
    return mesh


def _build_vent_mesh(lod: int) -> MeshBuf:
    mesh = MeshBuf()
    _add_vent(mesh, 0.0, 0.0, 0.0, 1.0, lod)
    return mesh


def _build_water_tower_mesh(lod: int) -> MeshBuf:
    mesh = MeshBuf()
    _add_water_tower(mesh, 0.0, 0.0, 0.0, 0.0, 1.0, lod)
    return mesh


def _build_parapet_mesh(lod: int) -> MeshBuf:
    mesh = MeshBuf()
    _add_parapet(
        mesh,
        {"x": 0.0, "z": 0.0, "yaw": 0.0, "length": 1.0, "height": 1.0, "thickness": 0.18},
        0.0,
        lod,
    )
    return mesh


def emit_shared_meshes(folder: str = SHARED_FOLDER) -> dict:
    """Write instanced LOD OBJ meshes for the four rooftop prop families."""
    builders = {
        "Hvac": _build_hvac_mesh,
        "Vent": _build_vent_mesh,
        "WaterTower": _build_water_tower_mesh,
        "Parapet": _build_parapet_mesh,
    }
    out = {}
    for name, builder in builders.items():
        out[name] = {}
        for lod in (0, 1, 2):
            mesh = builder(lod)
            rel = f"{folder}/{name}_LOD{lod}.obj"
            guid = mesh.write_obj(rel, PROP_SLOTS)
            out[name][lod] = {"rel": rel, "guid": guid, "tris": mesh.tri_count()}
    return out


if __name__ == "__main__":
    emitted = emit_shared_meshes()
    for name, lods in emitted.items():
        for lod, info in lods.items():
            print(f"{name} LOD{lod}: {info['tris']} tris -> {info['rel']}")
