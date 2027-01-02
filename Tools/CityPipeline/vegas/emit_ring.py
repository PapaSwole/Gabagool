#!/usr/bin/env python3
"""Emit Ring additive scenes, building wrappers, and street-dressing prefabs."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

PIPELINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PIPELINE))

from emit_unity import (  # noqa: E402
    MAT,
    OBSTACLE,
    OBSTACLE_BATCHED,
    WALKABLE,
    PrefabBuilder,
    SceneBuilder,
    ensure_folder,
    guid_for,
    load_city_materials,
    write_meta,
    write_prefab,
    write_scene,
)
from emit_plaza import emit_district_shell, patch_bootstrap_camera, patch_manifest, write_load_config  # noqa: E402
from fetch_ring import load_config, ring_by_id  # noqa: E402
from spawn_plaza import build_spawn_plaza, default_spawn_from_plaza  # noqa: E402
from road_buildings import clip_strips_against_buildings, fill_area_strips, is_area_road  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]

ART = {
    "lamp": ("2383dd6dbf9067204481c6d5ea45cd28", 67851755, 67851756),
    "stop": ("43c2088c882f91d468b423d84b0bafb8", 774311597, 774311598),
    "signal": ("2c089c7ca703896e03924b2b97fbbb9b", 555641908, 555641909),
    "sign": ("eb2a0bf7e0e73250a678a25beaec40ed", 360379356, 360379357),
    "trash": ("29bcbe38268f2b18b88e1ee295ee1752", 505125075, 505125076),
}

WRAPPER_ROOT = {
    "Building_Commercial": ("dfff3802dee4e9733e769a884da7b96f", 100001, 100002),
    "Building_Residential": ("b3a56f98c8bf6e920faca214c2b0264b", 100001, 100002),
    "Building_Tower": None,
    "Building_Resort": None,
    "Building_Solid": ("46ecd5992e04399ec97352a3a5fff974", 100001, 100002),
    "FastTravel_Marker": ("6676efbf9b685a283e2033ca12187004", 100001, 100002),
}


def wrapper_ids(kind: str) -> tuple[str, int, int]:
    path = ROOT / "Assets/_Project/City/Prefabs/Wrappers" / f"{kind}.prefab"
    guid = (ROOT / "Assets/_Project/City/Prefabs/Wrappers" / f"{kind}.prefab.meta").read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    # First GameObject / Transform pair is the root.
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


_RING00_IDS: set[str] | None = None


def ring00_building_ids() -> set[str]:
    """Ring 0 owns the shared Vegas prefab folder. Later rings must not overwrite those files."""
    global _RING00_IDS
    if _RING00_IDS is None:
        path = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
        if path.exists():
            payload = json.loads(path.read_text())
            _RING00_IDS = {str(b["id"]) for b in payload.get("buildings") or []}
        else:
            _RING00_IDS = set()
    return _RING00_IDS


def enterable_prefab_rel(ring_id: str, building_id: str) -> str:
    # Microsoft CSV row ids such as ms_ms_023013100.csv_127 are reused across rings.
    # Ring 1 used to emit into Prefabs/Vegas/Bld_{id}.prefab and replace the Ring 0
    # Floor scale, which is what made way_864027291 overlap csv_127.
    if ring_id != "ring00" and building_id in ring00_building_ids():
        folder = f"Assets/_Project/City/Prefabs/Vegas/{ring_id}"
        ensure_folder(folder)
        return f"{folder}/Bld_{building_id}.prefab"
    return f"Assets/_Project/City/Prefabs/Vegas/Bld_{building_id}.prefab"


def prefab_ids(rel: str) -> tuple[str, int, int]:
    path = ROOT / rel
    guid = (ROOT / (rel + ".meta")).read_text().split("guid: ")[1].splitlines()[0].strip()
    text = path.read_text()
    go = int(text.split("--- !u!1 &")[1].splitlines()[0])
    tr = int(text.split("--- !u!4 &")[1].splitlines()[0])
    return guid, go, tr


def text_mesh_block(fid, go, text: str) -> str:
    safe = text.replace("\\", "\\\\").replace('"', '\\"')
    return (
        f"--- !u!102 &{fid}\n"
        "TextMesh:\n"
        "  serializedVersion: 3\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n"
        f"  m_Text: \"{safe}\"\n"
        "  m_OffsetZ: 0\n"
        "  m_CharacterSize: 0.18\n"
        "  m_LineSpacing: 1\n"
        "  m_Anchor: 4\n"
        "  m_Alignment: 1\n"
        "  m_TabSize: 4\n"
        "  m_FontSize: 32\n"
        "  m_FontStyle: 1\n"
        "  m_RichText: 1\n"
        "  m_Font: {fileID: 10102, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_Color: {r: 1, g: 1, b: 1, a: 1}\n"
    )


def mesh_renderer_text(fid, go) -> str:
    return (
        f"--- !u!23 &{fid}\n"
        "MeshRenderer:\n"
        "  m_ObjectHideFlags: 0\n"
        "  m_CorrespondingSourceObject: {fileID: 0}\n"
        "  m_PrefabInstance: {fileID: 0}\n"
        "  m_PrefabAsset: {fileID: 0}\n"
        f"  m_GameObject: {{fileID: {go}}}\n"
        "  m_Enabled: 1\n"
        "  m_CastShadows: 0\n"
        "  m_ReceiveShadows: 0\n"
        "  m_DynamicOccludee: 1\n"
        "  m_StaticShadowCaster: 0\n"
        "  m_MotionVectors: 1\n"
        "  m_LightProbeUsage: 1\n"
        "  m_ReflectionProbeUsage: 1\n"
        "  m_RayTracingMode: 2\n"
        "  m_RayTraceProcedural: 0\n"
        "  m_RayTracingAccelStructBuildFlagsOverride: 0\n"
        "  m_RayTracingAccelStructBuildFlags: 1\n"
        "  m_SmallMeshCulling: 1\n"
        "  m_ForceMeshLod: -1\n"
        "  m_MeshLodSelectionBias: 0\n"
        "  m_RenderingLayerMask: 1\n"
        "  m_RendererPriority: 0\n"
        "  m_Materials:\n"
        "  - {fileID: 10100, guid: 0000000000000000e000000000000000, type: 0}\n"
        "  m_StaticBatchInfo:\n"
        "    firstSubMesh: 0\n"
        "    subMeshCount: 0\n"
        "  m_StaticBatchRoot: {fileID: 0}\n"
        "  m_ProbeAnchor: {fileID: 0}\n"
        "  m_LightProbeVolumeOverride: {fileID: 0}\n"
        "  m_ScaleInLightmap: 1\n"
        "  m_ReceiveGI: 1\n"
        "  m_PreserveUVs: 0\n"
        "  m_IgnoreNormalsForChartDetection: 0\n"
        "  m_ImportantGI: 0\n"
        "  m_StitchLightmapSeams: 1\n"
        "  m_SelectedEditorRenderState: 3\n"
        "  m_MinimumChartSize: 4\n"
        "  m_AutoUVMaxDistance: 0.5\n"
        "  m_AutoUVMaxAngle: 89\n"
        "  m_LightmapParameters: {fileID: 0}\n"
        "  m_GlobalIlluminationMeshLod: 0\n"
        "  m_SortingLayerID: 0\n"
        "  m_SortingLayer: 0\n"
        "  m_SortingOrder: 0\n"
        "  m_MaskInteraction: 0\n"
        "  m_AdditionalVertexStreams: {fileID: 0}\n"
    )


def build_simple_wrapper(name: str, boxes: list, art_key: str | None = None, label: str | None = None) -> tuple[str, int, int]:
    pb = PrefabBuilder(name)
    root = pb.empty(name, 0, static=OBSTACLE_BATCHED)
    visual = pb.empty("Visual", root)
    pb.empty("ArtSwapPoint", root)
    if art_key and art_key in ART:
        guid, go, tr = ART[art_key]
        pb.doc  # keep builder alive
        # Art instance is added after emit via a second pass if needed.
    for box_name, pos, scale, mat in boxes:
        pb.box(box_name, visual, pos, scale, mat, OBSTACLE_BATCHED)
    yaml, go, tr = pb.emit()
    if label:
        # Append a label child with TextMesh. Rebuild YAML simply by suffixing objects.
        label_go = 190001
        label_tr = 190002
        label_tm = 190003
        label_mr = 190004
        yaml += (
            f"--- !u!1 &{label_go}\nGameObject:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  serializedVersion: 6\n  m_Component:\n"
            f"  - component: {{fileID: {label_tr}}}\n  - component: {{fileID: {label_tm}}}\n  - component: {{fileID: {label_mr}}}\n"
            f"  m_Layer: 0\n  m_Name: StreetName\n  m_TagString: Untagged\n  m_Icon: {{fileID: 0}}\n  m_NavMeshLayer: 0\n"
            f"  m_StaticEditorFlags: 0\n  m_IsActive: 1\n"
            f"--- !u!4 &{label_tr}\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {label_go}}}\n"
            f"  serializedVersion: 2\n  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}\n  m_LocalPosition: {{x: 0, y: 2.55, z: 0.08}}\n"
            f"  m_LocalScale: {{x: 1, y: 1, z: 1}}\n  m_ConstrainProportionsScale: 0\n  m_Children: []\n  m_Father: {{fileID: {tr}}}\n"
            f"  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n"
        )
        yaml += text_mesh_block(label_tm, label_go, label)
        yaml += mesh_renderer_text(label_mr, label_go)
        needle = "  m_Father: {fileID: 0}\n  m_LocalEulerAnglesHint:"
        yaml = yaml.replace(
            needle,
            f"  - {{fileID: {label_tr}}}\n  m_Father: {{fileID: 0}}\n  m_LocalEulerAnglesHint:",
            1,
        )
    return yaml, go, tr


_SIGN_CACHE: dict[str, tuple[str, int, int]] = {}


def street_sign_prefab(label: str, dress: dict) -> tuple[str, int, int]:
    if label in _SIGN_CACHE:
        return _SIGN_CACHE[label]
    safe = "".join(ch if ch.isalnum() else "_" for ch in label)[:48]
    yaml, go, tr = build_simple_wrapper(
        f"Dress_StreetNameSign_{safe}",
        [("Pole", (0, 1.5, 0), (0.08, 3.0, 0.08), "marker"), ("BladeA", (0, 2.55, 0), (1.6, 0.28, 0.06), "sidewalk"), ("BladeB", (0, 2.25, 0), (0.06, 0.28, 1.6), "sidewalk")],
        "sign",
        label,
    )
    rel = f"Assets/_Project/City/Prefabs/VegasDressing/Dress_StreetNameSign_{safe}.prefab"
    guid = write_prefab(rel, yaml)
    _SIGN_CACHE[label] = (guid, go, tr)
    return _SIGN_CACHE[label]


def dressing_prefabs() -> dict:
    specs = {
        "Dress_StreetLight": ([("Pole", (0, 2.4, 0), (0.12, 4.8, 0.12), "metal"), ("Head", (0.35, 4.7, 0), (0.7, 0.18, 0.28), "lamp")], "lamp", None),
        "Dress_StopSign": ([("Pole", (0, 1.2, 0), (0.08, 2.4, 0.08), "marker"), ("Blade", (0, 2.2, 0), (0.7, 0.7, 0.06), "counter")], "stop", None),
        "Dress_TrafficSignal": ([("Pole", (0, 2.2, 0), (0.12, 4.4, 0.12), "marker"), ("Head", (0, 4.3, 0.2), (0.35, 1.0, 0.28), "building")], "signal", None),
        "Dress_StreetNameSign": ([("Pole", (0, 1.5, 0), (0.08, 3.0, 0.08), "marker"), ("BladeA", (0, 2.55, 0), (1.6, 0.28, 0.06), "sidewalk"), ("BladeB", (0, 2.25, 0), (0.06, 0.28, 1.6), "sidewalk")], "sign", "STREET"),
        "Dress_Hydrant": ([("Body", (0, 0.4, 0), (0.28, 0.8, 0.28), "counter"), ("Cap", (0, 0.85, 0), (0.22, 0.12, 0.22), "counter")], None, None),
        "Dress_Bench": ([("Seat", (0, 0.42, 0), (1.6, 0.08, 0.45), "paintedmetal"), ("Back", (0, 0.7, -0.18), (1.6, 0.45, 0.08), "paintedmetal")], None, None),
        "Dress_TrashCan": ([("Can", (0, 0.45, 0), (0.45, 0.9, 0.45), "paintedmetal")], "trash", None),
        "Dress_BusStop": ([("Pole", (0, 1.3, 0), (0.08, 2.6, 0.08), "marker"), ("Sign", (0, 2.4, 0), (0.5, 0.5, 0.06), "sidewalk"), ("Bench", (0.8, 0.4, 0), (1.4, 0.08, 0.4), "sidewalk")], None, None),
        "Dress_ParkingMeter": ([("Pole", (0, 0.6, 0), (0.08, 1.2, 0.08), "marker"), ("Head", (0, 1.25, 0), (0.18, 0.28, 0.12), "counter")], None, None),
        "Dress_Palm": ([("Trunk", (0, 2.2, 0), (0.28, 4.4, 0.28), "counter"), ("Crown", (0, 4.6, 0), (2.2, 0.5, 2.2), "foliage")], None, None),
        "Dress_Newspaper": ([("Box", (0, 0.55, 0), (0.4, 1.1, 0.35), "building")], None, None),
        "Dress_Crosswalk": ([("Zebra", (0, 0.02, 0), (3.2, 0.04, 0.45), "sidewalk")], None, None),
    }
    folder = "Assets/_Project/City/Prefabs/VegasDressing"
    ensure_folder("Assets/_Project/City/Prefabs")
    ensure_folder(folder)
    dress_dir = ROOT / folder
    _SIGN_CACHE.clear()
    out = {}
    for name, (boxes, art, label) in specs.items():
        rel = f"{folder}/{name}.prefab"
        path = ROOT / rel
        meta = Path(str(path) + ".meta")
        if path.exists() and meta.exists():
            out[name] = prefab_ids(rel)
            continue
        yaml, go, tr = build_simple_wrapper(name, boxes, art, label)
        guid = write_prefab(rel, yaml)
        out[name] = (guid, go, tr)
    return out


def emit_district_shell_plain(cap: str) -> None:
    """Later-ring shells have no spawn plaza, camera, lights, or network."""
    shell = SceneBuilder()
    shell.empty(f"{cap}_District", 0)
    write_scene(f"Assets/_Project/City/Vegas/{cap}/{cap}_District.unity", shell.dump())


def emit_ring(
    ring_id: str,
    layout_path: Path,
    cells: list[tuple[int, int]] | None = None,
    write_manifest: bool = True,
    emit_shell: bool = True,
) -> None:
    load_city_materials()
    cfg = load_config()
    ring = ring_by_id(cfg, ring_id)
    layout = json.loads(Path(layout_path).read_text())
    cell = float(layout["cellSizeMeters"])
    sidewalk_h = float(layout["sidewalkHeight"])
    idx = int(ring["index"])
    cap = f"Vegas_R{idx:02d}"

    for folder in [
        "Assets/_Project/City",
        "Assets/_Project/City/Data",
        "Assets/_Project/City/Vegas",
        f"Assets/_Project/City/Vegas/{cap}",
        f"Assets/_Project/City/Vegas/{cap}/Cells",
        "Assets/_Project/City/Prefabs",
        "Assets/_Project/City/Prefabs/Vegas",
        "Assets/_Project/City/Editor",
    ]:
        ensure_folder(folder)

    write_meta(ROOT / layout_path, guid_for(str(Path(layout_path).relative_to(ROOT)).replace("\\", "/")), "text")
    dress = dressing_prefabs()
    wrappers = {k: wrapper_ids(k) for k in [
        "Building_Commercial", "Building_Residential", "Building_Tower", "Building_Resort", "Building_Solid", "FastTravel_Marker"
    ]}

    # Unique enterable prefabs so doorways stay 2.4 x 2.8 at real building size.
    from emit_unity import build_building_prefab
    enterable_prefabs = {}
    wanted = {(int(c["x"]), int(c["z"])) for c in layout.get("cells") or []}
    if cells:
        wanted = set(cells)
    prefab_folder = ROOT / "Assets/_Project/City/Prefabs/Vegas"
    ensure_folder("Assets/_Project/City/Prefabs/Vegas")
    for b in layout["buildings"]:
        if not b["enterable"]:
            continue
        rel = enterable_prefab_rel(ring_id, b["id"])
        if wanted and (int(b["cellX"]), int(b["cellZ"])) not in wanted:
            if (ROOT / rel).exists():
                enterable_prefabs[b["id"]] = prefab_ids(rel)
            continue
        yaml, go, tr = build_building_prefab(b, layout["doorWidth"], layout["doorHeight"])
        guid = write_prefab(rel, yaml)
        enterable_prefabs[b["id"]] = (guid, go, tr)

    # Ring 0 keeps the Downtown Plaza shell. Later rings get a spawn-free shell.
    if emit_shell:
        if ring_id == "ring00":
            if not layout.get("spawnPlaza"):
                plaza = build_spawn_plaza(layout)
                layout["spawnPlaza"] = plaza
                layout["spawn"] = default_spawn_from_plaza(plaza)
            emit_district_shell(layout, cap)
        else:
            emit_district_shell_plain(cap)

    buckets = {}
    def bucket(cx, cz):
        key = (cx, cz)
        if key not in buckets:
            buckets[key] = {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []}
        return buckets[key]

    street_i = walk_i = 0
    fill_i = 0
    for road in layout["roads"]:
        pts = road["points"]
        width = float(road["width"])
        sw = float(road.get("sidewalkWidth") or 3.0)
        if is_area_road(road):
            # OSM area=yes highways are plazas, not centerlines. Fill the polygon
            # instead of stroking a wide ribbon along the building fronts.
            if (road.get("highway") or "") == "pedestrian":
                for mx, mz, strip_w, strip_d in clip_strips_against_buildings(fill_area_strips(road), layout.get("buildings") or []):
                    fill_i += 1
                    cx, cz = math.floor(mx / cell), math.floor(mz / cell)
                    bucket(cx, cz)["streets"].append((f"Street_Area_{fill_i:04d}", mx, mz, strip_w, strip_d, 0.0))
            continue
        if not pts or len(pts) < 2:
            continue
        for i in range(len(pts) - 1):
            ax, az = pts[i]["x"], pts[i]["z"]
            bx, bz = pts[i + 1]["x"], pts[i + 1]["z"]
            dx, dz = bx - ax, bz - az
            length = math.hypot(dx, dz)
            if length < 1:
                continue
            mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
            yaw = math.degrees(math.atan2(dx, dz))
            cx, cz = math.floor(mx / cell), math.floor(mz / cell)
            street_i += 1
            bucket(cx, cz)["streets"].append((f"Street_{street_i:04d}", mx, mz, width, length, yaw))
            # Center lane marking
            bucket(cx, cz)["lanes"].append((f"Lane_{street_i:04d}", mx, mz, 0.15, length * 0.92, yaw))
            nx, nz = dz / length, -dx / length
            side_off = width * 0.5 + sw * 0.5
            curb_off = width * 0.5 + 0.12
            for side, sign in (("L", 1.0), ("R", -1.0)):
                walk_i += 1
                sx = mx + nx * side_off * sign
                sz = mz + nz * side_off * sign
                wcx, wcz = math.floor(sx / cell), math.floor(sz / cell)
                bucket(wcx, wcz)["walks"].append((f"Sidewalk_{walk_i:04d}_{side}", sx, sz, sw, length, yaw))
                cxb = mx + nx * curb_off * sign
                czb = mz + nz * curb_off * sign
                bucket(math.floor(cxb / cell), math.floor(czb / cell))["curbs"].append(
                    (f"Curb_{walk_i:04d}_{side}", cxb, czb, 0.22, length, yaw)
                )

    for b in layout["buildings"]:
        bucket(b["cellX"], b["cellZ"])["buildings"].append(b)
    for d in layout["dressing"]:
        bucket(d["cellX"], d["cellZ"])["dressing"].append(d)

    cell_folder = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells"
    if cell_folder.exists() and not cells:
        for old in cell_folder.glob(f"{cap}_Cell_*.unity"):
            old.unlink()
            meta = Path(str(old) + ".meta")
            if meta.exists():
                meta.unlink()
    elif cell_folder.exists() and cells:
        for cx, cz in cells:
            old = cell_folder / f"{cap}_Cell_{cx}_{cz}.unity"
            if old.exists():
                old.unlink()
                meta = Path(str(old) + ".meta")
                if meta.exists():
                    meta.unlink()

    kind_prefab = {
        "street_light": "Dress_StreetLight",
        "stop_sign": "Dress_StopSign",
        "traffic_signal": "Dress_TrafficSignal",
        "street_sign": "Dress_StreetNameSign",
        "hydrant": "Dress_Hydrant",
        "bench": "Dress_Bench",
        "trash": "Dress_TrashCan",
        "bus_stop": "Dress_BusStop",
        "parking_meter": "Dress_ParkingMeter",
        "palm": "Dress_Palm",
        "newspaper": "Dress_Newspaper",
        "crosswalk": "Dress_Crosswalk",
    }

    cell_records = []
    occupied = {(c["x"], c["z"]) for c in layout["cells"]}
    if cells:
        occupied = set(cells)
    for cx, cz in sorted(occupied):
        content = buckets.get((cx, cz), {"streets": [], "walks": [], "curbs": [], "lanes": [], "buildings": [], "dressing": []})
        scene = SceneBuilder()
        root = scene.empty(f"{cap}_Cell_{cx}_{cz}", 0)
        roads_root = scene.empty("Roads", root)
        walks_root = scene.empty("Sidewalks", root)
        curb_root = scene.empty("Curbs", root)
        lane_root = scene.empty("LaneMarkings", root)
        bld_root = scene.empty("Buildings", root)
        dress_root = scene.empty("Dressing", root)
        for name, mx, mz, width, length, yaw in content["streets"]:
            scene.box(name, roads_root, (mx, -0.1, mz), (width, 0.2, length), "street", WALKABLE, yaw=yaw)
        for name, sx, sz, sw, length, yaw in content["walks"]:
            scene.box(name, walks_root, (sx, sidewalk_h * 0.5, sz), (sw, sidewalk_h, length), "sidewalk", WALKABLE, yaw=yaw)
        for name, x, z, w, length, yaw in content["curbs"]:
            scene.box(name, curb_root, (x, 0.08, z), (w, 0.16, length), "sidewalk", WALKABLE, yaw=yaw)
        for name, x, z, w, length, yaw in content["lanes"]:
            scene.box(name, lane_root, (x, 0.02, z), (w, 0.02, length), "sidewalk", WALKABLE, yaw=yaw)
        for b in content["buildings"]:
            if b["enterable"] and b["id"] in enterable_prefabs:
                guid, go, tr = enterable_prefabs[b["id"]]
                scene.add_prefab(bld_root, guid, go, tr, f"Bld_{b['id']}", (b["centerX"], sidewalk_h, b["centerZ"]), b["yawDeg"])
        # Solid / residential as real-size gray cubes so houses stay facades at true footprint size.
        for b in content["buildings"]:
            if b["enterable"]:
                continue
            scene.box(
                f"Bld_{b['id']}",
                bld_root,
                (b["centerX"], sidewalk_h + b["height"] * 0.5, b["centerZ"]),
                (b["width"], max(3.2, b["height"]), b["depth"]),
                "building",
                OBSTACLE_BATCHED,
                yaw=b["yawDeg"],
            )
        for d in content["dressing"]:
            prefab_name = kind_prefab.get(d["kind"])
            if not prefab_name:
                continue
            if d["kind"] == "street_sign" and d.get("label"):
                guid, go, tr = street_sign_prefab(d["label"], dress)
                scene.add_prefab(dress_root, guid, go, tr, f"street_sign_{d['label'][:48]}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
            else:
                guid, go, tr = dress[prefab_name]
                scene.add_prefab(dress_root, guid, go, tr, f"{d['kind']}_{d['id']}", (d["x"], 0.0, d["z"]), d.get("yawDeg") or 0.0)
        rel = f"Assets/_Project/City/Vegas/{cap}/Cells/{cap}_Cell_{cx}_{cz}.unity"
        write_scene(rel, scene.dump())
        cell_records.append({
            "x": cx,
            "z": cz,
            "sceneName": f"{cap}_Cell_{cx}_{cz}",
            "scenePath": rel,
            "minX": cx * cell,
            "maxX": (cx + 1) * cell,
            "minZ": cz * cell,
            "maxZ": (cz + 1) * cell,
            "buildingCount": len(content["buildings"]),
            "dressingCount": len(content["dressing"]),
        })

    if write_manifest:
        write_vegas_manifest(cfg, layout, cell_records, cap, partial=bool(cells))
        if ring_id == "ring00" and layout.get("spawnPlaza"):
            patch_manifest(layout, layout["spawnPlaza"])
            write_load_config(layout["spawnPlaza"])
            patch_bootstrap_camera(layout["spawnPlaza"])
    print(f"Emitted {cap}: {len(cell_records)} cells, {len(enterable_prefabs)} enterable prefabs")


def write_vegas_manifest(cfg: dict, layout: dict, cells: list, cap: str, partial: bool = False) -> None:
    path = ROOT / "Assets/_Project/City/Data/vegas_manifest.json"
    existing = {}
    existing_rings = {}
    if path.exists():
        try:
            existing = json.loads(path.read_text())
            existing_rings = {item.get("id"): item for item in existing.get("rings", [])}
        except json.JSONDecodeError:
            existing = {}
            existing_rings = {}
    rings = []
    for ring in cfg["rings"]:
        previous = existing_rings.get(ring["id"], {})
        if ring["id"] == layout["ringId"]:
            item = dict(previous) if previous else dict(ring)
            item.update({k: ring[k] for k in ring if k not in item or k in {"id", "index", "displayName"}})
            item["status"] = "generated"
            item["districtSceneName"] = f"{cap}_District"
            item["districtScenePath"] = f"Assets/_Project/City/Vegas/{cap}/{cap}_District.unity"
            item["layoutPath"] = f"Assets/_Project/City/Data/{layout['ringId']}_layout.json"
            item["cellFolder"] = f"Assets/_Project/City/Vegas/{cap}/Cells"
            if partial and previous.get("cells"):
                merged = {(int(c["x"]), int(c["z"])): c for c in previous["cells"]}
                for rec in cells:
                    merged[(int(rec["x"]), int(rec["z"]))] = rec
                item["cells"] = [merged[k] for k in sorted(merged)]
            else:
                item["cells"] = cells
                item["buildingCounts"] = layout["buildingCounts"]
                item["dressingCounts"] = layout["dressingCounts"]
            if layout.get("fastTravel"):
                item["fastTravel"] = layout["fastTravel"]
            if layout.get("transitStop"):
                item["transitStop"] = layout["transitStop"]
            # Never rewrite Ring 0 spawn / plaza fields from a later-ring emit.
            if layout["ringId"] == "ring00":
                if layout.get("spawn"):
                    item["spawn"] = layout["spawn"]
                if layout.get("spawnPlaza"):
                    item["spawnPlaza"] = layout["spawnPlaza"]
            elif previous.get("spawn"):
                item["spawn"] = previous["spawn"]
        elif ring["id"] in existing_rings:
            item = existing_rings[ring["id"]]
        else:
            item = dict(ring)
        rings.append(item)
    manifest = dict(existing) if existing else {}
    manifest.update({
        "id": "vegas",
        "displayName": cfg["displayName"],
        "originLat": cfg["originLat"],
        "originLon": cfg["originLon"],
        "originName": cfg["originName"],
        "projection": cfg["projection"],
        "worldOffset": cfg["worldOffset"],
        "cellSizeMeters": cfg["cellSizeMeters"],
        "valleyBbox": {"south": cfg["south"], "west": cfg["west"], "north": cfg["north"], "east": cfg["east"]},
        "helperContract": existing.get("helperContract") or {
            "unit": "one ring, one named street, or one 128 m cell",
            "cellScene": "Vegas_R{ring:02d}_Cell_{x}_{z}",
            "doNotEdit": ["Assets/_Project/Scripts/", "Assets/_Project/Scenes/Block01_Play.unity", "Assets/_Project/City/Fremont/"],
            "generate": "python3 Tools/CityPipeline/vegas/rebuild_vegas.py --ring ring00",
        },
        "rings": rings,
    })
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    write_meta(path, guid_for("Assets/_Project/City/Data/vegas_manifest.json"), "text")

    # Keep Fremont district entry; add a vegas pointer without rewriting Fremont cells.
    city_path = ROOT / "Assets/_Project/City/Data/city_manifest.json"
    city = json.loads(city_path.read_text())
    city["vegasManifest"] = "Assets/_Project/City/Data/vegas_manifest.json"
    city["worldOrigin"] = {
        "lat": cfg["originLat"],
        "lon": cfg["originLon"],
        "name": cfg["originName"],
        "note": "1:1 Vegas uses this geographic anchor. Fremont hold files stay unchanged.",
    }
    city_path.write_text(json.dumps(city, indent=2) + "\n")
