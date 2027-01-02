#!/usr/bin/env python3
"""Emit clipped road, sidewalk, curb, and marking meshes into cell scenes.

Buildings, dressing prefabs, and existing city materials stay in place. Only the
road surfaces are replaced.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

VEGAS = Path(__file__).resolve().parent
PIPELINE = VEGAS.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(VEGAS))

from road_network import (  # noqa: E402
    CURB_Y,
    MARK_Y,
    ROAD_Y,
    WALK_Y,
    get_network,
    triangulate,
)

ROOT = Path(__file__).resolve().parents[3]
MESH_DIR = ROOT / "Assets/_Project/City/Meshes/Roads"

MAT_STREET = "7f8a2ac33f50f9fe00c76b37f979fb6a"
MAT_SIDEWALK = "834cc327ff0a698e71c7d0bfd9a27236"
MAT_LANE = "d6bb474300a122f11851d6c7c7494da0"
MAT_CURB = "7ee495872d5135011d5f842283f44372"

# Sidewalk_ and Curb_ stay in the scene. Fabio-bot-18 (#56) rebuilds those
# boxes at runtime from transform scale, and its offline validator counts them.
ROAD_NAME_RE = re.compile(
    r"^(Street_|Street_Area_|Lane_|Junction_|Crosswalk_)"
)
RING_CAPS = {"ring00": "Vegas_R00", "ring01": "Vegas_R01", "ring02": "Vegas_R02"}


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-city:{path}".encode()).hexdigest()


def write_model_meta(rel: str) -> str:
    guid = guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "ModelImporter:\n"
        "  serializedVersion: 22200\n"
        "  materials:\n"
        "    materialImportMode: 0\n"
        "  meshes:\n"
        "    globalScale: 1\n"
        "    meshCompression: 0\n"
        "    isReadable: 1\n"
        "    optimizeMeshForGPU: 1\n"
        "    weldVertices: 1\n"
        "    indexFormat: 0\n"
        "  tangentSpace:\n"
        "    normalSmoothAngle: 60\n"
        "  importAnimation: 0\n"
        "  meshGeneration: 0\n"
    )
    folder_meta = ROOT / (str(Path(rel).parent) + ".meta")
    if not folder_meta.exists():
        folder_meta.write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(str(Path(rel).parent))}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    return guid


def _write_obj(rel: str, polygons: list, y: float) -> str | None:
    verts = []
    uvs = []
    faces = []
    for poly in polygons:
        for a, b, c in triangulate(poly):
            base = len(verts) + 1
            for x, z in (a, b, c):
                verts.append((x, y, z))
                uvs.append((x / 8.0, z / 8.0))
            faces.append((base, base + 1, base + 2))
    if not faces:
        path = ROOT / rel
        if path.exists():
            path.unlink()
        meta = Path(str(path) + ".meta")
        if meta.exists():
            meta.unlink()
        return None
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Gabagool road mesh, 1 unit = 1 meter, Y-up\n"]
    for x, yy, z in verts:
        lines.append(f"v {x:.3f} {yy:.3f} {z:.3f}\n")
    for u, v in uvs:
        lines.append(f"vt {u:.4f} {v:.4f}\n")
    lines.append("vn 0 1 0\n")
    for a, b, c in faces:
        lines.append(f"f {a}/{a}/1 {b}/{b}/1 {c}/{c}/1\n")
    path.write_text("".join(lines))
    return write_model_meta(rel)


def _split_docs(text: str) -> tuple[str, list[str]]:
    parts = text.split("--- !u!")
    header = parts[0]
    docs = ["--- !u!" + part for part in parts[1:]]
    return header, docs


def _doc_id(doc: str) -> int | None:
    match = re.search(r"&(-?\d+)", doc.splitlines()[0] if doc else "")
    return int(match.group(1)) if match else None


def _gameobject_name(doc: str) -> str | None:
    if not doc.startswith("--- !u!1 "):
        return None
    match = re.search(r"\n  m_Name: ([^\n]+)", doc)
    return match.group(1) if match else None


def _component_ids(doc: str) -> list[int]:
    return [int(x) for x in re.findall(r"component: \{fileID: (-?\d+)\}", doc)]


def patch_scene(scene_path: Path, meshes: dict[str, tuple[str, str]]) -> None:
    """Replace road surface objects. meshes maps kind -> (object name, guid)."""
    text = scene_path.read_text()
    header, docs = _split_docs(text)
    remove_ids: set[int] = set()
    kept = []
    parents = {}
    max_id = 200000
    for doc in docs:
        fid = _doc_id(doc)
        if fid is not None and 0 < fid < 2_000_000_000:
            max_id = max(max_id, fid)
        name = _gameobject_name(doc)
        if name and ROAD_NAME_RE.match(name):
            remove_ids.add(fid)
            remove_ids.update(_component_ids(doc))
            continue
        if name in {"Roads", "Sidewalks", "Curbs", "LaneMarkings"}:
            # Transform id is the first component.
            comps = _component_ids(doc)
            if comps:
                parents[name] = comps[0]
        kept.append(doc)

    # Drop component docs owned by removed road objects, and strip child refs.
    filtered = []
    for doc in kept:
        fid = _doc_id(doc)
        if fid in remove_ids:
            continue
        if doc.startswith("--- !u!4 "):
            lines = []
            for line in doc.splitlines(keepends=True):
                child = re.search(r"fileID: (-?\d+)", line)
                if line.strip().startswith("- {fileID:") and child and int(child.group(1)) in remove_ids:
                    continue
                lines.append(line)
            doc = "".join(lines)
        filtered.append(doc)

    next_id = max_id + 1

    def alloc() -> int:
        nonlocal next_id
        next_id += 1
        return next_id

    additions = []
    parent_children: dict[str, list[int]] = {name: [] for name in parents}

    def add_mesh(parent_name: str, obj_name: str, guid: str, mat: str) -> None:
        if parent_name not in parents:
            return
        go = alloc()
        tr = alloc()
        mf = alloc()
        mr = alloc()
        mc = alloc()
        parent_children[parent_name].append(tr)
        additions.append(
            f"--- !u!1 &{go}\nGameObject:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  serializedVersion: 6\n  m_Component:\n"
            f"  - component: {{fileID: {tr}}}\n  - component: {{fileID: {mf}}}\n  - component: {{fileID: {mr}}}\n"
            f"  - component: {{fileID: {mc}}}\n  m_Layer: 0\n  m_Name: {obj_name}\n  m_TagString: Untagged\n"
            f"  m_Icon: {{fileID: 0}}\n  m_NavMeshLayer: 0\n  m_StaticEditorFlags: 127\n  m_IsActive: 1\n"
            f"--- !u!4 &{tr}\nTransform:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  serializedVersion: 2\n  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}\n"
            f"  m_LocalPosition: {{x: 0, y: 0, z: 0}}\n  m_LocalScale: {{x: 1, y: 1, z: 1}}\n"
            f"  m_ConstrainProportionsScale: 0\n  m_Children: []\n  m_Father: {{fileID: {parents[parent_name]}}}\n"
            f"  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}\n"
            f"--- !u!33 &{mf}\nMeshFilter:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Mesh: {{fileID: 4300000, guid: {guid}, type: 3}}\n"
            f"--- !u!23 &{mr}\nMeshRenderer:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Enabled: 1\n  m_CastShadows: 0\n  m_ReceiveShadows: 1\n  m_DynamicOccludee: 1\n"
            f"  m_StaticShadowCaster: 0\n  m_MotionVectors: 1\n  m_LightProbeUsage: 1\n  m_ReflectionProbeUsage: 1\n"
            f"  m_RayTracingMode: 2\n  m_RayTraceProcedural: 0\n  m_RayTracingAccelStructBuildFlagsOverride: 0\n"
            f"  m_RayTracingAccelStructBuildFlags: 1\n  m_SmallMeshCulling: 1\n  m_ForceMeshLod: -1\n"
            f"  m_MeshLodSelectionBias: 0\n  m_RenderingLayerMask: 1\n  m_RendererPriority: 0\n  m_Materials:\n"
            f"  - {{fileID: 2100000, guid: {mat}, type: 2}}\n  m_StaticBatchInfo:\n    firstSubMesh: 0\n"
            f"    subMeshCount: 0\n  m_StaticBatchRoot: {{fileID: 0}}\n  m_ProbeAnchor: {{fileID: 0}}\n"
            f"  m_LightProbeVolumeOverride: {{fileID: 0}}\n  m_ScaleInLightmap: 1\n  m_ReceiveGI: 1\n"
            f"  m_PreserveUVs: 0\n  m_IgnoreNormalsForChartDetection: 0\n  m_ImportantGI: 0\n"
            f"  m_StitchLightmapSeams: 1\n  m_SelectedEditorRenderState: 3\n  m_MinimumChartSize: 4\n"
            f"  m_AutoUVMaxDistance: 0.5\n  m_AutoUVMaxAngle: 89\n  m_LightmapParameters: {{fileID: 0}}\n"
            f"  m_GlobalIlluminationMeshLod: 0\n  m_SortingLayerID: 0\n  m_SortingLayer: 0\n  m_SortingOrder: 0\n"
            f"  m_MaskInteraction: 0\n  m_AdditionalVertexStreams: {{fileID: 0}}\n"
            f"--- !u!64 &{mc}\nMeshCollider:\n  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {{fileID: 0}}\n"
            f"  m_PrefabInstance: {{fileID: 0}}\n  m_PrefabAsset: {{fileID: 0}}\n  m_GameObject: {{fileID: {go}}}\n"
            f"  m_Material: {{fileID: 0}}\n  m_IncludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n"
            f"  m_ExcludeLayers:\n    serializedVersion: 2\n    m_Bits: 0\n  m_LayerOverridePriority: 0\n"
            f"  m_IsTrigger: 0\n  m_ProvidesContacts: 0\n  m_Enabled: 1\n  serializedVersion: 5\n"
            f"  m_Convex: 0\n  m_CookingOptions: 30\n  m_Mesh: {{fileID: 4300000, guid: {guid}, type: 3}}\n"
        )

    kind_parent = {
        "road": ("Roads", MAT_STREET),
        "sidewalk": ("Sidewalks", MAT_SIDEWALK),
        "curb": ("Curbs", MAT_CURB),
        "lane": ("LaneMarkings", MAT_LANE),
        "crosswalk": ("LaneMarkings", MAT_SIDEWALK),
    }
    for kind, (obj_name, guid) in meshes.items():
        parent, mat = kind_parent[kind]
        add_mesh(parent, obj_name, guid, mat)

    # Attach new children to parent transforms.
    rewritten = []
    parent_by_tr = {tr: name for name, tr in parents.items()}
    for doc in filtered:
        fid = _doc_id(doc)
        if fid in parent_by_tr and doc.startswith("--- !u!4 "):
            kids = parent_children.get(parent_by_tr[fid]) or []
            if kids:
                insert = "".join(f"  - {{fileID: {kid}}}\n" for kid in kids)
                if "  m_Children: []\n" in doc:
                    doc = doc.replace("  m_Children: []\n", "  m_Children:\n" + insert, 1)
                elif "  m_Children:\n" in doc:
                    doc = doc.replace("  m_Children:\n", "  m_Children:\n" + insert, 1)
        rewritten.append(doc)

    scene_path.write_text(header + "".join(rewritten) + "".join(additions))


def emit_cell(network, ring: str, cell: tuple[int, int]) -> bool:
    cap = RING_CAPS[ring]
    geom = network.cell_geometry(cell)
    cx, cz = cell
    meshes = {}
    specs = (
        ("road", geom["roads"], ROAD_Y, f"Street_{cx}_{cz}"),
        ("lane", geom["lanes"], MARK_Y, f"Lane_{cx}_{cz}"),
        ("crosswalk", geom["crosswalks"], MARK_Y, f"Crosswalk_{cx}_{cz}"),
    )
    for kind, polys, y, name in specs:
        rel = f"Assets/_Project/City/Meshes/Roads/{cap}/{name}.obj"
        guid = _write_obj(rel, polys, y)
        if guid:
            meshes[kind] = (name, guid)
    scene = ROOT / f"Assets/_Project/City/Vegas/{cap}/Cells/{cap}_Cell_{cx}_{cz}.unity"
    if not scene.exists():
        return False
    patch_scene(scene, meshes)
    return True


def emit_all(rings: list[str] | None = None, fetch: bool = True) -> None:
    network = get_network(fetch=fetch)
    rings = rings or list(RING_CAPS)
    total = 0
    for ring in rings:
        cells = sorted(network.cells_by_ring.get(ring) or [])
        print(f"emit roads {ring}: {len(cells)} cells", flush=True)
        for i, cell in enumerate(cells, 1):
            emit_cell(network, ring, cell)
            total += 1
            if i % 50 == 0 or i == len(cells):
                print(f"  {ring} {i}/{len(cells)}", flush=True)
    print(f"emitted road meshes for {total} cells", flush=True)
