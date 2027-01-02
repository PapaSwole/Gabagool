#!/usr/bin/env python3
"""Place a finished V8 slice: hero resorts, corridor storefronts, and Vegas homes.

Quality comes before coverage. Every placed building gets a recessed facade or a
MeatYourMaker home prefab, a visible ground-floor room, and an interior slot or
home entry. Neighbors do not share the same home prefab.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VEGAS = HERE.parent
PIPELINE = VEGAS.parent
sys.path[:0] = [str(PIPELINE), str(VEGAS), str(PIPELINE / "FabioBot11_Facade"), str(PIPELINE / "city"), str(HERE)]

from emit_unity import ensure_folder, guid_for, write_meta, write_scene  # noqa: E402
from geom import MeshBuf  # noqa: E402
from FabioBot11_Facade import params_for  # noqa: E402
from build import build_facade_mesh  # noqa: E402
from build_east import obb, obb_poly, road_records, yaw_facing_road  # noqa: E402
from home_picker import pick_home  # noqa: E402
from interiors import available_footprint, door_anchor, stable_seed  # noqa: E402
from region import DATA, ROOT, Region, cell_of  # noqa: E402

HOME_PREFABS = {
    "Home_Ranch_A": "8844bc1a4eca5a088a4efeeae88fa03d",
    "Home_Ranch_B": "4b52aef1979e5616a3112a14194f5bb7",
    "Home_Henderson_A": "43dfbcb905aa59b6b65ae4df718f1328",
    "Home_Henderson_B": "bf9759113ce150289720b1f956c5acf7",
    "Home_Summerlin_A": "c5839327483d594a8e6f5286cba97351",
    "Home_Summerlin_B": "a5e7867ce3c35069bd65e9689bcfa5c6",
    "Home_Summerlin_C": "d396f95a714f501e9a7693e722f294b3",
}
HERO_NAMES = (
    "virgin hotels las vegas",
    "sam's town hotel",
    "boulder station",
    "thomas & mack center",
    "unlv bookstore",
)
CORRIDORS = ("maryland", "eastern", "boulder", "sahara", "charleston", "flamingo", "tropicana")
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"
MAT_WALL = "746f542622c3338df5186db7116a2f87"
MAT_TRIM = "b6de60374bc372b8edd9de410791e62e"
MAT_GLASS = "09260523a4a30758a387afe4d0b5dfe4"
MAT_METAL = "da605d16e45a63e06e2d91ba52a8c310"
MAT_ROOF = "650119aced7ca9cc2ab898221efa85ba"
MAT_INTERIOR = "05728632984428c33e69365fdf3b1bea"
WINDOW_MAT_GUID = guid_for("Assets/_Project/City/Vegas/Eastside/Materials/M_East_InteriorWindow.mat")


def log(msg: str) -> None:
    print(msg, flush=True)


def load_buildings(region: Region) -> list[dict]:
    raw = json.loads((region_cache() / "osm_buildings.json").read_text())["elements"]
    out = []
    for el in raw:
        tags = el.get("tags") or {}
        geom = el.get("geometry") or []
        if len(geom) < 4:
            continue
        pts = [region.frame.to_local(g["lat"], g["lon"]) for g in geom]
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        from build_east import poly_from_local
        poly = poly_from_local(pts)
        if poly is None:
            continue
        cx, cz = poly.centroid.x, poly.centroid.y
        if not region.contains_xz(cx, cz):
            continue
        if cell_of(cx, cz) in region.skip_cells:
            continue
        out.append({"id": f"way_{el['id']}", "tags": tags, "poly": poly, "name": tags.get("name") or "", "area": poly.area})
    return out


def region_cache() -> Path:
    return ROOT / "Tools/CityPipeline/.cache/vegas/east"


def corridor_index(roads: list[dict]) -> dict:
    buckets = {}
    for road in roads:
        name = (road.get("name") or "").lower()
        if not any(c in name for c in CORRIDORS):
            continue
        pts = road["points"]
        for i in range(len(pts) - 1):
            seg = (pts[i]["x"], pts[i]["z"], pts[i + 1]["x"], pts[i + 1]["z"])
            mx = 0.5 * (seg[0] + seg[2])
            mz = 0.5 * (seg[1] + seg[3])
            buckets.setdefault((int(mx // 64), int(mz // 64)), []).append(seg)
    return buckets


def near_corridor(building: dict, index: dict) -> bool:
    cx, cz = building["poly"].centroid.x, building["poly"].centroid.y
    ix, iz = int(cx // 64), int(cz // 64)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for ax, az, bx, bz in index.get((ix + dx, iz + dz), []):
                vx, vz = bx - ax, bz - az
                l2 = vx * vx + vz * vz or 1
                t = max(0, min(1, ((cx - ax) * vx + (cz - az) * vz) / l2))
                if math.hypot(cx - (ax + t * vx), cz - (az + t * vz)) < 42:
                    return True
    return False


def lobby_mesh(building: dict) -> MeshBuf:
    mesh = MeshBuf()
    w, d = building["width"], building["depth"]
    # Ground-floor room behind the front glass, inset from the walls.
    mesh.add_box("interior", 0, 0.04, 0.2, max(3.2, w - 0.8), 0.08, max(3.2, d - 0.8), uv_scale=1.5)
    mesh.add_box("wall", 0, 1.7, d * 0.5 - 0.25, max(3.0, w - 0.7), 3.2, 0.12, uv_scale=2)
    mesh.add_box("trim", 0, 3.25, 0.1, max(3.0, w - 0.7), 0.1, max(3.0, d - 0.7), uv_scale=2)
    mesh.add_box("metal", 0, 0.55, d * 0.15, min(2.4, w * 0.35), 1.0, 0.7, uv_scale=1)
    return mesh


def hero_extra(mesh: MeshBuf, building: dict) -> None:
    name = (building.get("name") or "").lower()
    w, d, h = building["width"], building["depth"], building["height"]
    if "velvet" in name or "virgin" in name:
        mesh.add_box("glass", 0, h * 0.85, 0, max(7, w * 0.25), h * 0.9, max(8, d * 0.3), uv_scale=2)
        mesh.add_box("metal", 0, 4.4, -d * 0.5 - 3.0, min(16, w * 0.6), 0.4, 6.0, uv_scale=1.5)
    elif "sam" in name:
        mesh.add_box("wall", 0, h + 5, 0, 9, 10, 9, uv_scale=2)
        mesh.add_box("sign", 0, 6.2, -d * 0.5 - 0.2, 10, 2.0, 0.3, uv_scale=1)
    elif "boulder" in name:
        mesh.add_box("trim", 0, 5.0, -d * 0.5 - 2.2, min(18, w * 0.7), 0.35, 4.5, uv_scale=1.5)
        mesh.add_box("metal", w * 0.25, h + 3.5, 0, 3, 7, 3, uv_scale=1)


def write_window_material() -> None:
    folder = ROOT / "Assets/_Project/City/Vegas/Eastside/Materials"
    folder.mkdir(parents=True, exist_ok=True)
    shader_rel = "Assets/_Project/City/Vegas/Eastside/Shaders/EastsideInteriorWindow.shader"
    shader_guid = guid_for(shader_rel)
    (ROOT / (shader_rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {shader_guid}\n"
        "ShaderImporter:\n  externalObjects: {}\n  defaultTextures: []\n"
        "  nonModifiableTextures: []\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    )
    mat_rel = "Assets/_Project/City/Vegas/Eastside/Materials/M_East_InteriorWindow.mat"
    (ROOT / mat_rel).write_text(
        "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!21 &2100000\nMaterial:\n"
        "  serializedVersion: 8\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n  m_PrefabAsset: {fileID: 0}\n  m_Name: M_East_InteriorWindow\n"
        f"  m_Shader: {{fileID: 4800000, guid: {shader_guid}, type: 3}}\n"
        "  m_Parent: {fileID: 0}\n  m_ValidKeywords: []\n  m_InvalidKeywords: []\n"
        "  m_LightmapFlags: 4\n  m_EnableInstancingVariants: 1\n  m_DoubleSidedGI: 0\n"
        "  m_CustomRenderQueue: 3000\n  stringTagMap:\n    RenderType: Transparent\n"
        "  disabledShaderPasses: []\n  m_SavedProperties:\n    serializedVersion: 3\n"
        "    m_TexEnvs: []\n    m_Ints: []\n    m_Floats:\n    - _RoomDepth: 4.5\n"
        "    - _RoomWidth: 3.2\n    - _RoomHeight: 3\n    - _Smoothness: 0.92\n"
        "    m_Colors:\n    - _GlassColor: {r: 0.18, g: 0.28, b: 0.32, a: 0.35}\n"
        "    - _RoomWall: {r: 0.72, g: 0.66, b: 0.56, a: 1}\n"
        "    - _RoomFloor: {r: 0.28, g: 0.22, b: 0.18, a: 1}\n"
        "    - _RoomCeil: {r: 0.86, g: 0.84, b: 0.78, a: 1}\n  m_BuildTextureStacks: []\n"
    )
    (ROOT / (mat_rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {WINDOW_MAT_GUID}\n"
        "NativeFormatImporter:\n  externalObjects: {}\n  mainObjectFileID: 2100000\n"
        "  userData: \n  assetBundleName: \n  assetBundleVariant: \n"
    )


def main() -> None:
    region = Region()
    roads = road_records(region)
    buildings = load_buildings(region)
    log(f"candidate buildings {len(buildings)}")

    heroes = []
    shops = []
    homes = []
    corridors = corridor_index(roads)
    for b in buildings:
        name = b["name"].lower()
        tags = b["tags"]
        if any(h in name for h in HERO_NAMES):
            heroes.append(b)
        elif near_corridor(b, corridors) and (
            tags.get("shop") or tags.get("amenity") or tags.get("building") in {"commercial", "retail", "hotel", "yes"}
        ) and 40 <= b["area"] <= 2500:
            shops.append(b)
        elif (tags.get("building") in {"house", "residential", "detached", "yes", None} or tags.get("building") == "yes") and 70 <= b["area"] <= 280:
            homes.append(b)

    shops = sorted(shops, key=lambda b: b["id"])[:48]
    # Spread homes so neighbors differ. Keep a Huntridge-scale block, not the whole valley.
    homes = sorted(homes, key=lambda b: (round(b["poly"].centroid.y / 40), b["poly"].centroid.x))[:36]
    chosen = heroes + shops
    log(f"heroes {len(heroes)} shops {len(shops)} homes {len(homes)}")

    write_window_material()
    ensure_folder("Assets/_Project/City/Vegas/Eastside")
    ensure_folder("Assets/_Project/City/Vegas/Eastside/Cells")
    ensure_folder("Assets/_Project/City/Meshes/Eastside")
    DATA.mkdir(parents=True, exist_ok=True)

    layout_buildings = []
    placed_homes = []
    last_prefab = None
    cells = {}

    def bucket(cx, cz):
        return cells.setdefault((cx, cz), {"meshes": [], "homes": [], "doors": []})

    for rec in chosen:
        tags = rec["tags"]
        cx0, cz0 = rec["poly"].centroid.x, rec["poly"].centroid.y
        yaw = yaw_facing_road(cx0, cz0, roads)
        cx, cz, width, depth = obb(rec["poly"], yaw)
        hero = any(h in rec["name"].lower() for h in HERO_NAMES)
        height = 18.0 if hero else 7.2
        if tags.get("building:levels"):
            try:
                height = max(4.0, float(str(tags["building:levels"]).split(";")[0]) * 3.4)
            except ValueError:
                pass
        name = rec["name"]
        if "virgin" in name.lower():
            name = "Velvet Hotel"
        elif "sam's town" in name.lower():
            name = "Sam's Gulch"
        elif "boulder station" in name.lower():
            name = "Boulder Depot"
        building = {
            "id": rec["id"],
            "stableId": f"vegas.v8.{rec['id']}",
            "name": name,
            "archetype": "resort" if hero else "commercial",
            "centerX": round(cx, 3),
            "centerZ": round(cz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "height": round(height, 2),
            "stories": max(1, int(round(height / 3.4))),
            "yawDeg": round(yaw, 3),
            "area": round(rec["area"], 2),
            "footprint": [{"x": round(x, 3), "z": round(z, 3)} for x, z in rec["poly"].exterior.coords],
            "enterable": True,
            "hero": hero,
            "mapKey": "N" if hero else "B",
            "cellX": cell_of(cx, cz)[0],
            "cellZ": cell_of(cx, cz)[1],
            "seed": stable_seed(rec["id"]),
        }
        building["interiorCategory"] = "Nightclub" if hero else ("Restaurant" if tags.get("amenity") in {"restaurant", "cafe", "fast_food"} else "Retail")
        building["availableFootprint"] = available_footprint(building)
        building["interiorSeed"] = stable_seed(building["stableId"])
        building["doorAnchor"] = door_anchor(building, roads)
        preset = "resort" if hero else "strip_mall"
        mesh = build_facade_mesh(building, 0, params_for(preset), 2.4, 2.8)
        mesh_lobby = lobby_mesh(building)
        for mat, group in mesh_lobby.groups.items():
            mesh.groups.setdefault(mat, {"v": [], "n": [], "uv": [], "f": []})
            base = len(mesh.groups[mat]["v"])
            mesh.groups[mat]["v"].extend(group["v"])
            mesh.groups[mat]["n"].extend(group["n"])
            mesh.groups[mat]["uv"].extend(group["uv"])
            mesh.groups[mat]["f"].extend((a + base, b + base, c + base) for a, b, c in group["f"])
        if hero:
            hero_extra(mesh, building)
        rel = f"Assets/_Project/City/Meshes/Eastside/Bld_{building['id']}_LOD0.obj"
        guid = mesh.write_obj(rel, ["wall", "trim", "glass", "metal", "roof", "sign", "interior"])
        building["meshGuid"] = guid
        building["tris"] = mesh.tri_count()
        layout_buildings.append(building)
        bucket(building["cellX"], building["cellZ"])["meshes"].append(building)
        bucket(building["cellX"], building["cellZ"])["doors"].append(building)

    catalog_homes = []
    for rec in homes:
        cx0, cz0 = rec["poly"].centroid.x, rec["poly"].centroid.y
        yaw = yaw_facing_road(cx0, cz0, roads)
        cx, cz, width, depth = obb(rec["poly"], yaw)
        # Keep the home off the carriageway.
        clear = True
        poly = obb_poly(cx, cz, min(width, 16), min(depth, 18), yaw)
        for road in roads:
            if road["line"].distance(poly) < road["width"] * 0.5 + 1.2:
                clear = False
                break
        if not clear:
            continue
        building = {
            "id": rec["id"],
            "stableId": f"vegas.v8.{rec['id']}",
            "name": "",
            "archetype": "residential",
            "centerX": round(cx, 3),
            "centerZ": round(cz, 3),
            "width": round(width, 3),
            "depth": round(depth, 3),
            "height": 5.4,
            "yawDeg": round(yaw, 3),
            "area": round(rec["area"], 2),
            "enterable": True,
            "home": True,
            "mapKey": "H",
            "cellX": cell_of(cx, cz)[0],
            "cellZ": cell_of(cx, cz)[1],
            "seed": stable_seed(rec["id"]),
        }
        pick = pick_home(building)
        prefab_id = pick.get("prefabId") or "Home_Ranch_A"
        if prefab_id == last_prefab:
            alts = [k for k in HOME_PREFABS if k != last_prefab]
            prefab_id = alts[building["seed"] % len(alts)]
        last_prefab = prefab_id
        building["homePrefab"] = prefab_id
        building["homePick"] = pick
        placed_homes.append(building)
        layout_buildings.append(building)
        bucket(building["cellX"], building["cellZ"])["homes"].append(building)
        catalog_homes.append(building)

    # Emit one scene per occupied cell. Buildings keep their own facade mesh.
    from emit_unity import go_block, transform_block, mesh_filter, mesh_renderer, scene_header, yaw_quat, fmt

    for (cx, cz), content in sorted(cells.items()):
        parts = [scene_header()]
        n = 400000
        def nid():
            nonlocal n
            n += 1
            return n
        root_go, root_tr = nid(), nid()
        child_trs = []
        nodes = []
        for b in content["meshes"]:
            go, tr, mf, mr = nid(), nid(), nid(), nid()
            child_trs.append(tr)
            nodes.append(("mesh", b, go, tr, mf, mr))
        home_nodes = []
        for b in content["homes"]:
            home_nodes.append(b)
        parts.append(go_block(root_go, [root_tr], f"Vegas_East_Cell_{cx}_{cz}", 127))
        parts.append(transform_block(root_tr, root_go, 0, child_trs, (0, 0, 0), (0, 0, 0, 1), (1, 1, 1), (0, 0, 0)))
        for _, b, go, tr, mf, mr in nodes:
            qx, qy, qz, qw = yaw_quat(b["yawDeg"])
            parts.append(go_block(go, [tr, mf, mr], f"Bld_{b['id']}", 127))
            parts.append(transform_block(tr, go, root_tr, [], (b["centerX"], 0.15, b["centerZ"]), (qx, qy, qz, qw), (1, 1, 1), (0, b["yawDeg"], 0)))
            parts.append(mesh_filter(mf, go, (b["meshGuid"], 4300000, 3)))
            parts.append(mesh_renderer(mr, go, [MAT_WALL, MAT_TRIM, WINDOW_MAT_GUID, MAT_METAL, MAT_ROOF, MAT_WALL, MAT_INTERIOR]))
        # Prefab instances for homes are appended as YAML after the root. Use SceneBuilder for reliability.
        rel = f"Assets/_Project/City/Vegas/Eastside/Cells/Vegas_East_Cell_{cx}_{cz}.unity"
        write_scene(rel, "".join(parts))

    # Second pass: rewrite cell scenes with SceneBuilder so home prefabs instance correctly.
    from emit_unity import SceneBuilder
    for (cx, cz), content in sorted(cells.items()):
        scene = SceneBuilder()
        root = scene.empty(f"Vegas_East_Cell_{cx}_{cz}", 0)
        bld_root = scene.empty("Buildings", root)
        home_root = scene.empty("Homes", root)
        door_root = scene.empty("Doors", root)
        for b in content["meshes"]:
            scene.mesh_node(
                f"Bld_{b['id']}", bld_root, (b["centerX"], 0.15, b["centerZ"]), b["meshGuid"],
                [MAT_WALL, MAT_TRIM, WINDOW_MAT_GUID, MAT_METAL, MAT_ROOF, MAT_WALL, MAT_INTERIOR],
                127, yaw=b["yawDeg"], collider=True,
                collider_size=(b["width"], b["height"], b["depth"]),
                collider_center=(0, b["height"] * 0.5, 0),
            )
        for b in content["homes"]:
            guid = HOME_PREFABS[b["homePrefab"]]
            scene.add_prefab(home_root, guid, 100001, 100002, b["homePrefab"] + "_" + b["id"], (b["centerX"], 0.0, b["centerZ"]), b["yawDeg"])
        for b in content["doors"]:
            door = b["doorAnchor"]
            scene.empty(f"Door_{b['id']}", door_root, (door["x"], 0.15, door["z"]), yaw=door["yawDeg"])
        rel = f"Assets/_Project/City/Vegas/Eastside/Cells/Vegas_East_Cell_{cx}_{cz}.unity"
        write_scene(rel, scene.dump())

    # Door slot records live in the layout. Scene empties mark the anchors; runtime kits snap from the slot data
    # written beside each door in eastside_quality_layout.json.
    layout = {
        "region": "V8",
        "qualityFirst": True,
        "originLat": region.frame.origin_lat,
        "originLon": region.frame.origin_lon,
        "buildings": layout_buildings,
        "counts": {
            "buildings": len(layout_buildings),
            "businesses": sum(1 for b in layout_buildings if b.get("mapKey") in {"B", "N"}),
            "homes": len(placed_homes),
            "heroes": sum(1 for b in layout_buildings if b.get("hero")),
            "cells": len(cells),
        },
    }
    (DATA / "eastside_quality_layout.json").write_text(json.dumps(layout, indent=2) + "\n")
    log(json.dumps(layout["counts"]))


if __name__ == "__main__":
    main()
