#!/usr/bin/env python3
"""Repair committed Vegas layouts, prefabs, and cell scenes so roads clear buildings."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(VEGAS))
sys.path.insert(0, str(PIPELINE))

from emit_unity import (  # noqa: E402
    FLOOR_T,
    GROUND_FLOOR_H,
    ROOF_T,
    WALL,
    guid_for,
    load_city_materials,
    write_prefab,
)
from projection import LocalTangentPlane  # noqa: E402
from road_buildings import centroid  # noqa: E402
from road_buildings import (  # noqa: E402
    fill_area_strips,
    fit_obb_to_facing,
    is_area_road,
    is_closed,
    mark_area_roads_from_osm_tags,
    resolve_layout,
)

CACHE = PIPELINE / ".cache" / "vegas"
ORIGIN = (36.17005, -115.14155)


def load_osm_index() -> tuple[dict, dict]:
    proj = LocalTangentPlane(*ORIGIN)
    footprints = {}
    area_roads = {}
    for name in ("ring00_osm.json", "ring01_osm.json"):
        path = CACHE / name
        if not path.exists():
            path = Path("/tmp/vegas_gis") / name
        if not path.exists():
            continue
        osm = json.loads(path.read_text())
        ways = {e["id"]: e for e in osm["elements"] if e.get("type") == "way"}
        for way in ways.values():
            tags = way.get("tags") or {}
            pts = [proj.to_local(g["lat"], g["lon"]) for g in way.get("geometry") or []]
            if "building" in tags and len(pts) >= 3:
                footprints[f"way/{way['id']}"] = pts
                footprints[f"way_{way['id']}"] = pts
            if tags.get("highway"):
                road = {
                    "id": f"way/{way['id']}",
                    "name": tags.get("name") or "",
                    "highway": tags.get("highway"),
                    "points": [{"x": p[0], "z": p[1]} for p in pts],
                    "width": 12.0 if tags.get("highway") == "pedestrian" else 6.0,
                }
                mark_area_roads_from_osm_tags(road, tags, pts)
                if is_area_road(road):
                    area_roads[road["id"]] = road
        for rel in osm["elements"]:
            if rel.get("type") != "relation":
                continue
            tags = rel.get("tags") or {}
            if "building" not in tags:
                continue
            pts = []
            if rel.get("geometry"):
                pts = [proj.to_local(g["lat"], g["lon"]) for g in rel["geometry"]]
            else:
                for member in rel.get("members") or []:
                    if member.get("type") == "way" and member.get("role") in ("outer", ""):
                        way = ways.get(member.get("ref"))
                        if way:
                            pts = [proj.to_local(g["lat"], g["lon"]) for g in way.get("geometry") or []]
                            break
            if len(pts) >= 3:
                footprints[f"relation/{rel['id']}"] = pts
                footprints[f"relation_{rel['id']}"] = pts
    city_path = CACHE / "city_landuse.geojson"
    if city_path.exists():
        data = json.loads(city_path.read_text())
        for feat in data.get("features") or []:
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Polygon":
                continue
            ring = geom["coordinates"][0]
            pts = [proj.to_local(lat, lon) for lon, lat in ring]
            oid = (feat.get("properties") or {}).get("OBJECTID")
            if oid is None:
                continue
            footprints[f"city/{oid}"] = pts
            footprints[f"city_{oid}"] = pts
    return footprints, area_roads


def footprint_for(building: dict, footprints: dict):
    for key in (building.get("sourceId"), building.get("id"), (building.get("id") or "").replace("Bld_", "")):
        if key and key in footprints:
            return footprints[key]
    bid = building.get("id") or ""
    if bid.startswith("Bld_"):
        bid = bid[4:]
    return footprints.get(bid)


def refit_building(building: dict, footprints: dict) -> bool:
    pts = footprint_for(building, footprints)
    if not pts:
        # Facing yaw was applied to a street-aligned OBB: swap local axes.
        building["width"], building["depth"] = float(building["depth"]), float(building["width"])
        return True
    yaw = float(building.get("yawDeg") or 0.0)
    ocx, ocz, width, depth = fit_obb_to_facing(pts, yaw, 2.4)
    building["centerX"] = round(ocx, 3)
    building["centerZ"] = round(ocz, 3)
    building["width"] = round(width, 3)
    building["depth"] = round(depth, 3)
    building["cellX"] = int(math.floor(ocx / 128.0))
    building["cellZ"] = int(math.floor(ocz / 128.0))
    return True


def layout_paths() -> list[Path]:
    paths = [ROOT / "Assets/_Project/City/Data/ring00_layout.json"]
    folder = ROOT / "Assets/_Project/City/Data/ring01"
    if folder.exists():
        paths.extend(sorted(folder.glob("s*_layout.json")))
    return [p for p in paths if p.exists()]


def mark_layout_areas(layout: dict, area_roads: dict) -> None:
    for road in layout.get("roads") or []:
        src = area_roads.get(road.get("id"))
        if src:
            road["area"] = True
        elif is_area_road(road):
            road["area"] = True


def find_prefab(building_id: str, ring: str = "ring00") -> Path | None:
    name = f"Bld_{building_id}.prefab"
    if ring == "ring00":
        roots = [ROOT / "Assets/_Project/City/Prefabs/Vegas"]
    else:
        roots = [
            ROOT / "Assets/_Project/City/Prefabs/Vegas" / ring,
            ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Sectors",
            ROOT / "Assets/_Project/City/Prefabs/Vegas",
        ]
    for folder in roots:
        direct = folder / name
        if direct.exists():
            return direct
        if folder.exists():
            matches = list(folder.rglob(name))
            if matches:
                return matches[0]
    return None


def _set_named_box(text: str, name: str, pos: tuple[float, float, float], scale: tuple[float, float, float]) -> str:
    pattern = (
        rf"(m_Name: {re.escape(name)}\n(?:.*\n){{0,24}}?  m_LocalPosition: \{{x: )([^,]+)(, y: )([^,]+)(, z: )([^}}]+)(\}}\n"
        rf"  m_LocalScale: \{{x: )([^,]+)(, y: )([^,]+)(, z: )([^}}]+)(\}})"
    )

    def repl(match):
        return (
            f"{match.group(1)}{fmt(pos[0])}{match.group(3)}{fmt(pos[1])}{match.group(5)}{fmt(pos[2])}"
            f"{match.group(7)}{fmt(scale[0])}{match.group(9)}{fmt(scale[1])}{match.group(11)}{fmt(scale[2])}{match.group(13)}"
        )

    new, n = re.subn(pattern, repl, text, count=1)
    return new if n else text


def patch_enterable_prefab(text: str, building: dict, door_w: float = 2.4, door_h: float = 2.8) -> str:
    """Resize an existing enterable prefab in place. Materials and UpperFacade stay."""
    width = float(building["width"])
    depth = float(building["depth"])
    height = float(building["height"])
    archetype = building.get("archetype") or "commercial"
    half_w, half_d = width * 0.5, depth * 0.5
    wall_h = GROUND_FLOOR_H if archetype in ("tower", "resort") else max(GROUND_FLOOR_H, min(height, 8.0))
    if archetype == "commercial":
        wall_h = max(3.2, min(height, 8.0))
    interior_h = wall_h - ROOF_T
    text = _set_named_box(text, "Floor", (0.0, -FLOOR_T * 0.5, 0.0), (width, FLOOR_T, depth))
    text = _set_named_box(text, "Roof", (0.0, interior_h + ROOF_T * 0.5, 0.0), (width, ROOF_T, depth))
    text = _set_named_box(text, "Wall_Back", (0.0, interior_h * 0.5, half_d - WALL * 0.5), (width, interior_h, WALL))
    text = _set_named_box(
        text, "Wall_Left", (-half_w + WALL * 0.5, interior_h * 0.5, 0.0), (WALL, interior_h, max(0.2, depth - WALL * 2))
    )
    text = _set_named_box(
        text, "Wall_Right", (half_w - WALL * 0.5, interior_h * 0.5, 0.0), (WALL, interior_h, max(0.2, depth - WALL * 2))
    )
    side = max(0.2, half_w - door_w * 0.5)
    front_z = -half_d + WALL * 0.5
    text = _set_named_box(text, "Wall_Front_Left", (-half_w + side * 0.5, interior_h * 0.5, front_z), (side, interior_h, WALL))
    text = _set_named_box(text, "Wall_Front_Right", (half_w - side * 0.5, interior_h * 0.5, front_z), (side, interior_h, WALL))
    header_h = max(0.2, interior_h - door_h)
    text = _set_named_box(text, "Wall_Front_Header", (0.0, door_h + header_h * 0.5, front_z), (door_w, header_h, WALL))
    if "m_Name: UpperFacade" in text and archetype in ("tower", "resort") and height > wall_h + 0.5:
        upper_h = height - wall_h
        text = _set_named_box(text, "UpperFacade", (0.0, wall_h + upper_h * 0.5, 0.0), (width, upper_h, depth))
    text = _set_named_box(text, "Doorway", (0.0, door_h * 0.5, -half_d), (1.0, 1.0, 1.0))
    return text


def regenerate_prefab(building: dict, ring: str = "ring00") -> None:
    """Patch transforms of an existing enterable prefab. Do not rewrite materials."""
    if not building.get("enterable"):
        return
    path = find_prefab(building["id"], ring)
    if path is None:
        return
    original = path.read_text()
    patched = patch_enterable_prefab(original, building)
    if patched != original:
        path.write_text(patched)


def yaw_quat(yaw_deg: float) -> tuple[float, float, float, float]:
    half = math.radians(yaw_deg) * 0.5
    return 0.0, math.sin(half), 0.0, math.cos(half)


def fmt(v: float) -> str:
    if abs(v) < 1e-8:
        return "0"
    text = f"{v:.6f}".rstrip("0").rstrip(".")
    return text if text != "-0" else "0"


def patch_solid_building(text: str, building: dict) -> str:
    name = f"Bld_{building['id']}"
    pattern = (
        rf"(m_Name: {re.escape(name)}\n(?:.*\n){{0,12}}?--- !u!4 &\d+\nTransform:\n(?:.*\n){{0,8}}?  m_LocalRotation: \{{x: )([^}}]+)(\}}\n"
        rf"  m_LocalPosition: \{{x: )([^,]+)(, y: )([^,]+)(, z: )([^,]+)(\}}\n"
        rf"  m_LocalScale: \{{x: )([^,]+)(, y: )([^,]+)(, z: )([^}}]+)(\}})"
    )

    def repl(match):
        qx, qy, qz, qw = yaw_quat(float(building.get("yawDeg") or 0.0))
        y = match.group(6)
        height = match.group(12)
        return (
            f"{match.group(1)}{fmt(qx)}, y: {fmt(qy)}, z: {fmt(qz)}, w: {fmt(qw)}"
            f"{match.group(3)}{fmt(float(building['centerX']))}{match.group(5)}{y}{match.group(7)}{fmt(float(building['centerZ']))}"
            f"{match.group(9)}{fmt(float(building['width']))}{match.group(11)}{height}{match.group(13)}{fmt(float(building['depth']))}{match.group(15)}"
        )

    new, n = re.subn(pattern, repl, text, count=1)
    return new if n else text


def patch_prefab_instance(text: str, building: dict) -> str:
    name = f"Bld_{building['id']}"
    if f"value: {name}" not in text:
        return text
    # Update the instance block that owns this name.
    blocks = list(re.finditer(r"PrefabInstance:\n(?:.*\n){0,80}?  m_SourcePrefab: \{fileID: \d+, guid: [0-9a-f]+, type: 3\}", text))
    for block in blocks:
        chunk = block.group(0)
        if f"value: {name}" not in chunk:
            continue
        qx, qy, qz, qw = yaw_quat(float(building.get("yawDeg") or 0.0))
        updated = chunk
        updated = re.sub(r"(propertyPath: m_LocalPosition.x\n      value: )[-\d.eE]+", rf"\g<1>{fmt(float(building['centerX']))}", updated, count=1)
        updated = re.sub(r"(propertyPath: m_LocalPosition.z\n      value: )[-\d.eE]+", rf"\g<1>{fmt(float(building['centerZ']))}", updated, count=1)
        updated = re.sub(r"(propertyPath: m_LocalRotation.y\n      value: )[-\d.eE]+", rf"\g<1>{fmt(qy)}", updated, count=1)
        updated = re.sub(r"(propertyPath: m_LocalRotation.w\n      value: )[-\d.eE]+", rf"\g<1>{fmt(qw)}", updated, count=1)
        updated = re.sub(
            r"(propertyPath: m_LocalEulerAnglesHint.y\n      value: )[-\d.eE]+",
            rf"\g<1>{fmt(float(building.get('yawDeg') or 0.0))}",
            updated,
            count=1,
        )
        return text[: block.start()] + updated + text[block.end() :]
    return text


def segment_keys(road: dict) -> list[tuple[float, float, float]]:
    pts = road.get("points") or []
    keys = []
    width = float(road.get("width") or 8.0)
    for i in range(len(pts) - 1):
        ax, az = float(pts[i]["x"]), float(pts[i]["z"])
        bx, bz = float(pts[i + 1]["x"]), float(pts[i + 1]["z"])
        if math.hypot(bx - ax, bz - az) < 1.0:
            continue
        keys.append(((ax + bx) * 0.5, (az + bz) * 0.5, width))
    return keys


def near_key(x: float, z: float, keys: list[tuple[float, float, float]], tol: float = 0.35) -> bool:
    for kx, kz, _ in keys:
        if abs(x - kx) <= tol and abs(z - kz) <= tol:
            return True
    return False


def remove_named_boxes(text: str, names: set[str]) -> str:
    if not names:
        return text
    # Drop YAML documents for matching GameObjects and their components, then parent refs.
    docs = re.split(r"(?=^--- )", text, flags=re.M)
    drop_ids = set()
    kept = []
    i = 0
    while i < len(docs):
        doc = docs[i]
        name_match = re.search(r"m_Name: ([^\n]+)", doc)
        if name_match and name_match.group(1) in names and doc.startswith("--- !u!1 "):
            go_id = re.search(r"--- !u!1 &(\d+)", doc)
            comps = re.findall(r"component: \{fileID: (\d+)\}", doc)
            if go_id:
                drop_ids.add(go_id.group(1))
            drop_ids.update(comps)
            i += 1
            continue
        kept.append(doc)
        i += 1
    rebuilt = "".join(kept)
    if drop_ids:
        rebuilt = re.sub(
            r"  - \{fileID: (\d+)\}\n",
            lambda m: "" if m.group(1) in drop_ids else m.group(0),
            rebuilt,
        )
        # Remove leftover component documents whose fileIDs were dropped.
        docs = re.split(r"(?=^--- )", rebuilt, flags=re.M)
        kept = []
        for doc in docs:
            id_match = re.search(r"--- !u!\d+ &(\d+)", doc)
            if id_match and id_match.group(1) in drop_ids:
                continue
            kept.append(doc)
        rebuilt = "".join(kept)
    return rebuilt


def collect_box_names(text: str, prefixes: tuple[str, ...], keys: list[tuple[float, float, float]], extra: float) -> set[str]:
    names = set()
    for match in re.finditer(
        r"m_Name: ((?:" + "|".join(prefixes) + r")[^\n]+)\n(?:.*\n){0,12}?--- !u!4 &\d+\nTransform:\n(?:.*\n){0,8}?  m_LocalRotation: \{[^}]+\}\n  m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
        text,
    ):
        x, z = float(match.group(2)), float(match.group(4))
        for kx, kz, width in keys:
            if math.hypot(x - kx, z - kz) <= width * 0.5 + extra:
                names.add(match.group(1))
                break
    return names


def append_fill_boxes(text: str, strips: list[tuple[float, float, float, float]], cell_x: int, cell_z: int) -> str:
    local = []
    for cx, cz, width, depth in strips:
        if int(math.floor(cx / 128.0)) == cell_x and int(math.floor(cz / 128.0)) == cell_z:
            local.append((cx, cz, width, depth))
    if not local:
        return text
    roads = re.search(r"m_Name: Roads\n(?:.*\n){0,20}?--- !u!4 &(\d+)\nTransform:\n(?:.*\n){0,12}?  m_Children:\n((?:  - \{fileID: \d+\}\n)*)", text)
    if not roads:
        return text
    parent = roads.group(1)
    next_id = 800000
    existing = [int(x) for x in re.findall(r"--- !u!\d+ &(\d+)", text)]
    if existing:
        next_id = max(max(existing) + 1, 800000)
    child_lines = []
    chunks = []
    street_guid = "b5a302ff206c4e768052ee26cdacc738"
    mat_path = ROOT / "Assets/_Project/City/Materials/material_guids.json"
    if mat_path.exists():
        street_guid = json.loads(mat_path.read_text()).get("M_City_Asphalt", street_guid)
    for i, (cx, cz, width, depth) in enumerate(local, start=1):
        go, tr, mf, mr, bc = next_id, next_id + 1, next_id + 2, next_id + 3, next_id + 4
        next_id += 5
        child_lines.append(f"  - {{fileID: {tr}}}\n")
        chunks.append(
            f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {mf}}}
  - component: {{fileID: {mr}}}
  - component: {{fileID: {bc}}}
  m_Layer: 0
  m_Name: Street_Area_{cell_x}_{cell_z}_{i:03d}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 127
  m_IsActive: 1
--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: {fmt(cx)}, y: -0.1, z: {fmt(cz)}}}
  m_LocalScale: {{x: {fmt(width)}, y: 0.2, z: {fmt(depth)}}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {parent}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: 10202, guid: 0000000000000000e000000000000000, type: 0}}
--- !u!23 &{mr}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_CastShadows: 1
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 1
  m_ReflectionProbeUsage: 1
  m_RayTracingMode: 2
  m_RayTraceProcedural: 0
  m_RayTracingAccelStructBuildFlagsOverride: 0
  m_RayTracingAccelStructBuildFlags: 1
  m_SmallMeshCulling: 1
  m_ForceMeshLod: -1
  m_MeshLodSelectionBias: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
  - {{fileID: 2100000, guid: {street_guid}, type: 2}}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 0
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 1
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
--- !u!65 &{bc}
BoxCollider:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Material: {{fileID: 0}}
  m_IncludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_ExcludeLayers:
    serializedVersion: 2
    m_Bits: 0
  m_LayerOverridePriority: 0
  m_IsTrigger: 0
  m_ProvidesContacts: 0
  m_Enabled: 1
  serializedVersion: 3
  m_Size: {{x: 1, y: 1, z: 1}}
  m_Center: {{x: 0, y: 0, z: 0}}
"""
        )
    insert_at = roads.end()
    text = text[: roads.start(2)] + roads.group(2) + "".join(child_lines) + text[roads.end() :]
    if not text.endswith("\n"):
        text += "\n"
    return text + "".join(chunks)


def parse_scene_building_records(text: str) -> list[dict]:
    records = []
    for match in re.finditer(
        r"m_Name: (Bld_[^\n]+)\n(?:.*\n){0,12}?--- !u!4 &\d+\nTransform:\n(?:.*\n){0,8}?  m_LocalRotation: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+), w: ([-\d.eE]+)\}\n  m_LocalPosition: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}\n  m_LocalScale: \{x: ([-\d.eE]+), y: ([-\d.eE]+), z: ([-\d.eE]+)\}",
        text,
    ):
        records.append(
            {
                "id": match.group(1)[4:],
                "centerX": float(match.group(6)),
                "centerZ": float(match.group(8)),
                "width": float(match.group(9)),
                "depth": float(match.group(11)),
                "height": float(match.group(10)),
                "yawDeg": math.degrees(2.0 * math.atan2(float(match.group(3)), float(match.group(5)))),
                "enterable": False,
                "archetype": "residential",
            }
        )
    guid_to_prefab = {}
    for meta in (ROOT / "Assets/_Project/City").rglob("Bld_*.prefab.meta"):
        guid = re.search(r"^guid: ([0-9a-f]+)", meta.read_text(), re.M)
        if guid:
            guid_to_prefab[guid.group(1)] = Path(str(meta)[:-5])
    size_cache = {}
    for block in re.finditer(
        r"PrefabInstance:\n(?:.*\n){0,80}?  m_SourcePrefab: \{fileID: \d+, guid: ([0-9a-f]+), type: 3\}",
        text,
    ):
        chunk = block.group(0)
        named = re.search(r"propertyPath: m_Name\n      value: (Bld_[^\n]+)", chunk)
        if not named:
            continue

        def prop(key: str, default: float = 0.0) -> float:
            found = re.search(rf"propertyPath: {re.escape(key)}\n      value: ([-\d.eE]+)", chunk)
            return float(found.group(1)) if found else default

        prefab = guid_to_prefab.get(block.group(1))
        width = depth = 8.0
        height = 8.0
        if prefab and prefab.exists():
            ptext = prefab.read_text(errors="ignore")
            floor = re.search(
                r"m_Name: Floor\n(?:.*\n){0,20}?  m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}",
                ptext,
            )
            if floor:
                width, depth = float(floor.group(1)), float(floor.group(3))
        records.append(
            {
                "id": named.group(1)[4:],
                "centerX": prop("m_LocalPosition.x"),
                "centerZ": prop("m_LocalPosition.z"),
                "width": width,
                "depth": depth,
                "height": height,
                "yawDeg": prop("m_LocalEulerAnglesHint.y"),
                "enterable": True,
                "archetype": "commercial",
            }
        )
    return records


def osm_linear_roads() -> list[dict]:
    proj = LocalTangentPlane(*ORIGIN)
    roads = []
    seen = set()
    for name in ("ring00_osm.json", "ring01_osm.json"):
        path = CACHE / name
        if not path.exists():
            path = Path("/tmp/vegas_gis") / name
        if not path.exists():
            continue
        osm = json.loads(path.read_text())
        for way in osm["elements"]:
            if way.get("type") != "way":
                continue
            tags = way.get("tags") or {}
            highway = tags.get("highway")
            if highway not in {
                "motorway", "motorway_link", "primary", "primary_link", "secondary", "secondary_link",
                "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
                "pedestrian", "service", "busway",
            }:
                continue
            rid = f"way/{way['id']}"
            if rid in seen:
                continue
            seen.add(rid)
            pts = [proj.to_local(g["lat"], g["lon"]) for g in way.get("geometry") or []]
            if len(pts) < 2:
                continue
            road = {
                "id": rid,
                "name": tags.get("name") or "",
                "highway": highway,
                "width": 12.0 if highway == "pedestrian" else (6.0 if highway == "service" else 10.0),
                "points": [{"x": round(p[0], 3), "z": round(p[1], 3)} for p in pts],
            }
            mark_area_roads_from_osm_tags(road, tags, pts)
            roads.append(road)
    return roads


def repair_ring(ring: str, layout_files: list[Path], cell_folder: Path, footprints: dict, area_roads: dict) -> tuple[list[dict], list[dict], int]:
    from road_buildings import collect_intersections, resolve_layout

    layouts = []
    buildings_by_id = {}
    roads_by_id = {}
    for path in layout_files:
        layout = json.loads(path.read_text())
        mark_layout_areas(layout, area_roads)
        layouts.append((path, layout))
        for building in layout.get("buildings") or []:
            refit_building(building, footprints)
            buildings_by_id[building["id"]] = building
        for road in layout.get("roads") or []:
            roads_by_id[road["id"]] = road

    scene_buildings = {}
    for path in sorted(cell_folder.glob("*.unity")):
        for building in parse_scene_building_records(path.read_text()):
            scene_buildings.setdefault(building["id"], building)
            if building["id"] not in buildings_by_id:
                refit_building(building, footprints)
                buildings_by_id[building["id"]] = building

    if ring == "ring01":
        for road in osm_linear_roads():
            roads_by_id.setdefault(road["id"], road)

    bundle = {"buildings": list(buildings_by_id.values()), "roads": list(roads_by_id.values())}
    resolve_layout(bundle)
    hits = collect_intersections(bundle["buildings"], bundle["roads"])
    print(f"{ring} buildings {len(bundle['buildings'])} roads {len(bundle['roads'])} hits {len(hits)}", flush=True)

    for building in bundle["buildings"]:
        buildings_by_id[building["id"]] = building
        regenerate_prefab(building, ring)

    for path, layout in layouts:
        for i, building in enumerate(layout.get("buildings") or []):
            layout["buildings"][i] = buildings_by_id.get(building["id"], building)
        for i, road in enumerate(layout.get("roads") or []):
            if road["id"] in roads_by_id:
                layout["roads"][i] = roads_by_id[road["id"]]
        path.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
        print(f"wrote {path.name}", flush=True)
    return bundle["buildings"], bundle["roads"], len(hits)


def main() -> int:
    from road_buildings import clip_strips_against_buildings, collect_intersections, obb_corners, sat_overlap
    from spawn_plaza import build_spawn_plaza, default_spawn_from_plaza
    from emit_plaza import emit_district_shell, patch_bootstrap_camera, patch_manifest, write_load_config
    from validate_road_buildings import parse_scenes

    load_city_materials()
    footprints, area_roads = load_osm_index()
    print(f"footprints {len(footprints)} areaRoads {len(area_roads)}", flush=True)

    ring00_files = [ROOT / "Assets/_Project/City/Data/ring00_layout.json"]
    ring01_files = sorted((ROOT / "Assets/_Project/City/Data/ring01").glob("s*_layout.json"))
    r00_buildings, r00_roads, hits00 = repair_ring(
        "ring00", ring00_files, ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells", footprints, area_roads
    )
    r01_buildings, r01_roads, hits01 = repair_ring(
        "ring01", ring01_files, ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells", footprints, area_roads
    )

    ring00_path = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
    ring00 = json.loads(ring00_path.read_text())
    plaza = build_spawn_plaza(ring00)
    ring00["spawnPlaza"] = plaza
    ring00["spawn"] = default_spawn_from_plaza(plaza)
    ring00_path.write_text(json.dumps(ring00, separators=(",", ":")) + "\n")
    emit_district_shell(ring00)
    patch_manifest(ring00, plaza)
    write_load_config(plaza)
    patch_bootstrap_camera(plaza)

    area_keys = []
    fill_strips = []
    for road in area_roads.values():
        area_keys.extend(segment_keys(road))
        if (road.get("highway") or "") == "pedestrian":
            fill_strips.extend(fill_area_strips(road))
    fill_strips = clip_strips_against_buildings(fill_strips, r00_buildings + r01_buildings)

    jobs = [
        ("ring00", ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells", {b["id"]: b for b in r00_buildings}),
        ("ring01", ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells", {b["id"]: b for b in r01_buildings}),
    ]
    patched_cells = 0
    for ring, folder, buildings_by_id in jobs:
        scene_paths = sorted(folder.glob("*.unity"))
        for index, path in enumerate(scene_paths, start=1):
            text = path.read_text()
            original = text
            parts = path.stem.split("_")
            cell_x, cell_z = int(parts[-2]), int(parts[-1])
            present = {rec["id"] for rec in parse_scene_building_records(original)}
            for bid in present:
                building = buildings_by_id.get(bid)
                if not building:
                    continue
                text = patch_solid_building(text, building)
                text = patch_prefab_instance(text, building)
            drop = collect_box_names(text, ("Street_", "Lane_"), area_keys, extra=0.6)
            drop |= collect_box_names(text, ("Sidewalk_", "Curb_"), area_keys, extra=8.0)
            text = remove_named_boxes(text, drop)
            text = append_fill_boxes(text, fill_strips, cell_x, cell_z)
            if text != original:
                path.write_text(text)
                patched_cells += 1
            if index % 50 == 0:
                print(f"{ring} scene patch {index}/{len(scene_paths)}", flush=True)

    scene_buildings, streets = parse_scenes()
    drop_by_scene: dict[str, set[str]] = {}
    for street in streets:
        sc = obb_corners(street["centerX"], street["centerZ"], street["width"], street["depth"], street["yawDeg"])
        for building in scene_buildings:
            if abs(building["centerX"] - street["centerX"]) > 80 or abs(building["centerZ"] - street["centerZ"]) > 80:
                continue
            pen = sat_overlap(
                sc,
                obb_corners(building["centerX"], building["centerZ"], building["width"], building["depth"], building["yawDeg"]),
            )
            if pen > 0.15:
                drop_by_scene.setdefault(street.get("scene"), set()).add(street["id"])
                break
    removed = 0
    for folder in [
        ROOT / "Assets/_Project/City/Vegas/Vegas_R00/Cells",
        ROOT / "Assets/_Project/City/Vegas/Vegas_R01/Cells",
    ]:
        for path in folder.glob("*.unity"):
            names = drop_by_scene.get(path.name)
            if not names:
                continue
            path.write_text(remove_named_boxes(path.read_text(), names))
            removed += len(names)
    print(f"patched cells {patched_cells}; removed overlapping streets {removed}", flush=True)
    hits = hits00 + hits01
    print(f"remaining layout hits {hits}", flush=True)
    return 0 if hits == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
