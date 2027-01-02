#!/usr/bin/env python3
"""Generate Vegas Set A house meshes, prefabs, definitions, and catalog.

Reuses the LA house MeshBuf helpers by import. Does not edit LA files.
"""
from __future__ import annotations

import importlib.util
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[4]
LA_GEN = REPO / "Assets/_Project/Homes/LA/Houses/generate_house_assets.py"
MESH = ROOT / "Meshes"
MAT = ROOT / "Materials"
PREFAB = ROOT / "Prefabs"
DEF = ROOT / "Definitions"
CATALOG = ROOT / "vegas_homes_catalog_setA.json"

spec = importlib.util.spec_from_file_location("la_house_gen", LA_GEN)
la = importlib.util.module_from_spec(spec)
spec.loader.exec_module(la)

SCRIPT = {
    "VegasHomeDefinition": None,  # filled after metas exist
    "VegasHomeInstance": None,
    "LaHomeTint": "914ed81591744ee8b7a74d74b774d6fb",
    "LaHomeInteriorCuller": "4182b45d3bf748f7bf5b9754345a471a",
    "LaHomeEntryMarker": "5e3d22d5d4e24523aed342441d5e464a",
    "LaHomeLotMarker": "da5cab2d305144d68d8610412a3d1129",
}

MAT_NAMES = [
    "M_VegasHome_Stucco",
    "M_VegasHome_Trim",
    "M_VegasHome_Tile",
    "M_VegasHome_Glass",
    "M_VegasHome_Floor",
    "M_VegasHome_InteriorWall",
    "M_VegasHome_Block",
    "M_VegasHome_Metal",
    "M_VegasHome_Xeriscape",
    "M_VegasHome_Furniture",
]
MAT_COLORS = [
    (0.86, 0.78, 0.66, 1),
    (0.55, 0.42, 0.30, 1),
    (0.62, 0.32, 0.22, 1),
    (0.45, 0.62, 0.72, 0.55),
    (0.62, 0.52, 0.40, 1),
    (0.93, 0.90, 0.84, 1),
    (0.58, 0.52, 0.44, 1),
    (0.42, 0.44, 0.46, 1),
    (0.62, 0.54, 0.38, 1),
    (0.48, 0.36, 0.28, 1),
]


def guid_for(key: str) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, "gabagool-vegas-homes-seta/" + key).hex


def write_cs_meta(path: Path, guid: str) -> None:
    path.write_text(
        "fileFormatVersion: 2\nguid: %s\nMonoImporter:\n  externalObjects: {}\n"
        "  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n"
        "  icon: {instanceID: 0}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n" % guid
    )


def ensure_script_metas() -> None:
    mapping = {
        ROOT / "Runtime/VegasHomeTypes.cs.meta": "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a01",
        ROOT / "Runtime/VegasHomeDefinition.cs.meta": "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a02",
        ROOT / "Runtime/VegasHomeInstance.cs.meta": "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a03",
        ROOT / "Runtime/VegasHomeGeoreference.cs.meta": "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a04",
        ROOT / "Editor/VegasHomePlacement.cs.meta": "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a05",
        ROOT / "Editor/VegasHomeValidator.cs.meta": "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a06",
    }
    for path, guid in mapping.items():
        if not path.exists():
            write_cs_meta(path, guid)
    SCRIPT["VegasHomeDefinition"] = "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a02"
    SCRIPT["VegasHomeInstance"] = "a11e0c0a7e1e4a0a9b1e0c0a7e1e4a03"


def xeriscape(m, lot) -> None:
    m.add_box(0, -0.04, 0, lot[0], 0.08, lot[1], 8)
    # gravel beds and a couple of desert shrubs
    m.add_box(-lot[0] * 0.28, 0.04, -lot[1] * 0.32, 3.2, 0.08, 2.2, 8)
    m.add_box(lot[0] * 0.28, 0.04, -lot[1] * 0.32, 3.2, 0.08, 2.2, 8)
    m.cylinder(-lot[0] * 0.28, 0.45, -lot[1] * 0.32, 0.35, 0.8, 6, 6)
    m.cylinder(lot[0] * 0.28, 0.4, -lot[1] * 0.32, 0.28, 0.7, 6, 6)


def block_wall(m, lot) -> None:
    w, d = lot
    h = 1.8
    t = 0.18
    m.add_box(0, h * 0.5, d * 0.5 - t * 0.5, w - 0.2, h, t, 6)
    m.add_box(-w * 0.5 + t * 0.5, h * 0.5, 0, t, h, d - 0.2, 6)
    m.add_box(w * 0.5 - t * 0.5, h * 0.5, 0, t, h, d - 0.2, 6)
    # front wall with driveway gap
    side = (w - 3.4) * 0.5
    m.add_box(-w * 0.5 + side * 0.5, h * 0.5, -d * 0.5 + t * 0.5, side, h, t, 6)
    m.add_box(w * 0.5 - side * 0.5, h * 0.5, -d * 0.5 + t * 0.5, side, h, t, 6)


def tile_roof(m, w, d, h, rise=1.15) -> None:
    m.gable(0, h, 0, w, d, rise, 0.35, 2)


def garage(m, x, z, w=5.6, d=6.0, h=2.6) -> None:
    m.add_box(x, h * 0.5, z, w, h, d, 0)
    m.add_box(x, h + 0.08, z, w + 0.3, 0.16, d + 0.3, 2)
    m.add_box(x, 1.15, z - d * 0.5 - 0.02, w * 0.72, 2.1, 0.08, 7)


def build_summerlin(variant: int):
    specs = [
        (11.0, 12.4, 3.05, (18.0, 24.0), 2, False),
        (12.6, 13.2, 5.9, (20.0, 26.0), 3, True),
        (14.2, 14.0, 6.1, (22.0, 28.0), 4, True),
    ]
    w, d, h, lot, beds, two = specs[variant]
    l0, l1, l2, interior = la.MeshBuf(), la.MeshBuf(), la.MeshBuf(), la.MeshBuf()
    xeriscape(l0, lot)
    block_wall(l0, lot)
    la.walls_with_door(l0, w, d, h, True)
    tile_roof(l0, w, d, h, 1.05 if not two else 1.2)
    garage(l0, w * 0.5 + 3.2, 1.2, 5.4 if variant < 2 else 7.2, 6.2)
    la.window(l0, -2.8, 1.55, -d * 0.5 - 0.02, 1.5, 1.3, 0.06)
    la.window(l0, 2.8, 1.55, -d * 0.5 - 0.02, 1.5, 1.3, 0.06)
    if two:
        la.window(l0, -2.8, 4.3, -d * 0.5 - 0.02, 1.3, 1.2, 0.06)
        la.window(l0, 2.8, 4.3, -d * 0.5 - 0.02, 1.3, 1.2, 0.06)
    xeriscape(l1, lot)
    la.walls_with_door(l1, w, d, h, True)
    tile_roof(l1, w, d, h, 1.0)
    la.solid_shell(l2, w, h, d, 0.9)
    la.interior_rooms(interior, w, d, beds, two)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 0.45)


def build_henderson(variant: int):
    w, d, h = (12.4, 13.0, 5.85) if variant == 0 else (14.0, 14.2, 6.05)
    lot = (20.0, 26.0) if variant == 0 else (22.0, 28.0)
    beds = 3 if variant == 0 else 4
    l0, l1, l2, interior = la.MeshBuf(), la.MeshBuf(), la.MeshBuf(), la.MeshBuf()
    xeriscape(l0, lot)
    la.walls_with_door(l0, w, d, h, True)
    l0.barrel(0, h, 0, w + 0.55, d + 0.55, 1.2, 10, 2)
    l0.add_box(-0.62, 0.95, -d * 0.5 - 0.06, 0.16, 1.9, 0.28, 1)
    l0.add_box(0.62, 0.95, -d * 0.5 - 0.06, 0.16, 1.9, 0.28, 1)
    la.window(l0, -3.2, 1.55, -d * 0.5 - 0.02, 1.3, 1.35, 0.06)
    la.window(l0, 3.2, 1.55, -d * 0.5 - 0.02, 1.3, 1.35, 0.06)
    la.window(l0, -3.2, 4.25, -d * 0.5 - 0.02, 1.2, 1.2, 0.06)
    la.window(l0, 3.2, 4.25, -d * 0.5 - 0.02, 1.2, 1.2, 0.06)
    l0.add_box(0, 0.05, d * 0.5 + 2.0, 5.6, 0.1, 3.2, 8)
    xeriscape(l1, lot)
    la.walls_with_door(l1, w, d, h, True)
    l1.gable(0, h, 0, w, d, 1.1, 0.3, 2)
    la.solid_shell(l2, w, h, d, 1.0)
    la.interior_rooms(interior, w, d, beds, True)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 0.45)


def build_ranch(variant: int):
    w, d, h = (13.6, 9.4, 2.75) if variant == 0 else (15.2, 10.2, 2.8)
    lot = (20.0, 24.0) if variant == 0 else (22.0, 26.0)
    beds = 2 if variant == 0 else 3
    l0, l1, l2, interior = la.MeshBuf(), la.MeshBuf(), la.MeshBuf(), la.MeshBuf()
    xeriscape(l0, lot)
    la.walls_with_door(l0, w, d, h, True)
    l0.add_box(0, h + 0.12, 0, w + 1.1, 0.22, d + 0.9, 2)
    l0.add_box(w * 0.5 + 2.4, 1.2, -0.4, 4.4, 0.12, 5.2, 2)
    l0.add_box(w * 0.5 + 4.4, 0.6, -0.4, 0.14, 1.2, 0.14, 7)
    la.window(l0, -3.6, 1.45, -d * 0.5 - 0.02, 2.4, 1.35, 0.06)
    la.window(l0, 3.4, 1.45, -d * 0.5 - 0.02, 2.2, 1.35, 0.06)
    l0.add_box(0, 1.35, d * 0.5 + 0.02, w * 0.55, 2.2, 0.06, 3)
    xeriscape(l1, lot)
    la.walls_with_door(l1, w, d, h, True)
    l1.add_box(0, h + 0.1, 0, w + 0.8, 0.18, d + 0.7, 2)
    la.solid_shell(l2, w, h, d, 0.28)
    la.interior_rooms(interior, w, d, beds, False)
    return l0, l1, l2, interior, (w, h, d), lot, (0.0, 0.0, -d * 0.5 - 0.4)


SPECS = [
    dict(id="Home_Summerlin_A", name="Summerlin Tile Ranch", style=0, style_id="summerlin_tract", variant=0,
         beds=2, baths=2, stories=1, sqm=118, buy=28000, rent=460, height=4.2,
         areas=["summerlin", "spring_valley", "enterprise"], builder=lambda: build_summerlin(0)),
    dict(id="Home_Summerlin_B", name="Summerlin Two-Story", style=0, style_id="summerlin_tract", variant=1,
         beds=3, baths=2, stories=2, sqm=168, buy=36000, rent=560, height=7.2,
         areas=["summerlin", "spring_valley", "enterprise"], builder=lambda: build_summerlin(1)),
    dict(id="Home_Summerlin_C", name="Summerlin Family Tract", style=0, style_id="summerlin_tract", variant=2,
         beds=4, baths=3, stories=2, sqm=198, buy=42000, rent=640, height=7.4,
         areas=["summerlin", "spring_valley"], builder=lambda: build_summerlin(2)),
    dict(id="Home_Henderson_A", name="Henderson Casa", style=1, style_id="henderson_mediterranean", variant=0,
         beds=3, baths=2, stories=2, sqm=172, buy=34000, rent=530, height=7.1,
         areas=["henderson", "green_valley", "enterprise"], builder=lambda: build_henderson(0)),
    dict(id="Home_Henderson_B", name="Green Valley Villa", style=1, style_id="henderson_mediterranean", variant=1,
         beds=4, baths=3, stories=2, sqm=206, buy=41000, rent=620, height=7.3,
         areas=["henderson", "green_valley"], builder=lambda: build_henderson(1)),
    dict(id="Home_Ranch_A", name="Huntridge Ranch", style=2, style_id="mid_century_ranch", variant=0,
         beds=2, baths=1, stories=1, sqm=108, buy=22000, rent=380, height=3.2,
         areas=["downtown_huntridge", "north_las_vegas", "spring_valley"], builder=lambda: build_ranch(0)),
    dict(id="Home_Ranch_B", name="Beverly Green Ranch", style=2, style_id="mid_century_ranch", variant=1,
         beds=3, baths=2, stories=1, sqm=136, buy=26000, rent=430, height=3.3,
         areas=["downtown_huntridge", "north_las_vegas"], builder=lambda: build_ranch(1)),
]

AREAS = {
    "summerlin": ("Summerlin", 1.25, 36.1685, -115.3320),
    "henderson": ("Henderson", 1.10, 36.0397, -114.9819),
    "green_valley": ("Green Valley", 1.18, 36.0272, -115.0850),
    "downtown_huntridge": ("Downtown / Huntridge", 1.00, 36.1548, -115.1395),
    "spring_valley": ("Spring Valley", 1.05, 36.1084, -115.2450),
    "enterprise": ("Enterprise", 0.95, 36.0254, -115.2410),
    "north_las_vegas": ("North Las Vegas", 0.85, 36.1989, -115.1175),
}


def write_materials():
    guids = []
    la.MAT_NAMES = MAT_NAMES  # unused; keep local writer
    for i, name in enumerate(MAT_NAMES):
        path = MAT / f"{name}.mat"
        path.write_text(la.mat_yaml(name, MAT_COLORS[i], 0.04, 0.28, i == 3))
        g = guid_for("mat/" + name)
        la.write_meta(path.with_suffix(".mat.meta"), g, "native")
        guids.append(g)
    return guids


def write_definition(spec, built, def_guid, prefab_guid):
    path = DEF / f"{spec['id']}.asset"
    tiers = []
    for area in spec["areas"]:
        name, mul, _, _ = AREAS[area]
        tiers.append(
            "  - areaId: %s\n    displayName: %s\n    monthlyRent: %d\n    suggestedBuyPrice: %d"
            % (area, name, round(spec["rent"] * mul), round(spec["buy"] * mul))
        )
    areas = "\n".join("  - " + a for a in spec["areas"])
    lot = built[5]
    text = f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT['VegasHomeDefinition']}, type: 3}}
  m_Name: {spec['id']}
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.Vegas.SetA.VegasHomeDefinition
  homeId: {spec['id']}
  displayName: {spec['name']}
  style: {spec['style']}
  variantIndex: {spec['variant']}
  bedrooms: {spec['beds']}
  bathrooms: {spec['baths']}
  stories: {spec['stories']}
  squareMeters: {spec['sqm']}
  ceilingHeightMeters: 2.7
  doorWidthMeters: 1
  suggestedBuyPrice: {spec['buy']}
  suggestedMonthlyRent: {spec['rent']}
  rentTiers:
{chr(10).join(tiers)}
  lotWidthMeters: {lot[0]}
  lotDepthMeters: {lot[1]}
  heightMeters: {spec['height']}
  prefab: {{fileID: 100001, guid: {prefab_guid}, type: 3}}
  prefabPath: Assets/_Project/Homes/Vegas/SetA/Prefabs/{spec['id']}.prefab
  lod0Triangles: {built[0].tris}
  lod1Triangles: {built[1].tris}
  lod2Triangles: {built[2].tris}
  interiorTriangles: {built[3].tris}
  areas:
{areas}
  canBuy: 1
  canRent: 1
"""
    path.write_text(text)
    la.write_meta(path.with_suffix(".asset.meta"), def_guid, "native")


def write_prefab(spec, built, mesh_guids, mat_guids, def_guid, prefab_guid):
    # Reuse LA prefab writer structure with Vegas + LA Core scripts.
    ids = la.Ids()
    chunks = ["%YAML 1.1", "%TAG !u! tag:unity3d.com,2011:"]
    house, lot, entry = built[4], built[5], built[6]
    w, h, d = house
    root_go, root_tr = 100001, 100002
    inst_id, tint_id, cull_id = ids.next(), ids.next(), ids.next()
    ext_go, ext_tr, lod_id = ids.next(), ids.next(), ids.next()
    lod_parts, lod_renderers = [], []
    for i, key in enumerate(("LOD0", "LOD1", "LOD2")):
        go, tr, mf, mr = ids.next(), ids.next(), ids.next(), ids.next()
        lod_parts.append((go, tr, mf, mr, key, mesh_guids[i], built[i].used_slots()))
        lod_renderers.append(mr)
    interior_go, interior_tr = ids.next(), ids.next()
    int_mesh_go, int_mesh_tr, int_mf, int_mr = ids.next(), ids.next(), ids.next(), ids.next()
    int_floor_go, int_floor_tr, int_floor_col = ids.next(), ids.next(), ids.next()
    cols = []
    for name, pos, size in la.structure_colliders(w, h, d):
        cols.append((ids.next(), ids.next(), ids.next(), name, pos, size))
    entry_go, entry_tr, entry_mb = ids.next(), ids.next(), ids.next()
    lot_go, lot_tr, lot_mb = ids.next(), ids.next(), ids.next()
    root_children = [ext_tr] + [c[1] for c in cols] + [interior_tr, entry_tr, lot_tr]
    chunks.append(la.go_yaml(root_go, spec["id"], [root_tr, inst_id, tint_id, cull_id]))
    chunks.append(la.tr_yaml(root_tr, root_go, (0, 0, 0), (0, 0, 0, 1), root_children, 0))

    wall_rs, trim_rs, roof_rs = [], [], []
    for go, tr, mf, mr, key, guid, slots in lod_parts:
        if 0 in slots:
            wall_rs.append(mr)
        if 1 in slots:
            trim_rs.append(mr)
        if 2 in slots:
            roof_rs.append(mr)

    inst_body = f"""  definition: {{fileID: 11400000, guid: {def_guid}, type: 2}}
  homeId: {spec['id']}
  style: {spec['style']}
  bedrooms: {spec['beds']}
  bathrooms: {spec['baths']}
  squareMeters: {spec['sqm']}
  suggestedBuyPrice: {spec['buy']}
  suggestedMonthlyRent: {spec['rent']}
  areaId: 
  entry: {{fileID: {entry_mb}}}
  lot: {{fileID: {lot_mb}}}
  interiorCuller: {{fileID: {cull_id}}}
  tint: {{fileID: {tint_id}}}
  canBuy: 1
  canRent: 1
  rentTiers: []"""
    chunks.append(f"""--- !u!114 &{inst_id}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT['VegasHomeInstance']}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.Vegas.SetA.VegasHomeInstance
{inst_body}""")

    def renderer_array(name, items):
        if not items:
            return f"  {name}: []"
        return f"  {name}:\n" + "\n".join(f"  - {{fileID: {i}}}" for i in items)

    tint_body = "\n".join([
        renderer_array("wallRenderers", wall_rs),
        renderer_array("trimRenderers", trim_rs),
        renderer_array("roofRenderers", roof_rs),
        "  wallColor: {r: 0.86, g: 0.78, b: 0.66, a: 1}",
        "  trimColor: {r: 0.55, g: 0.42, b: 0.30, a: 1}",
        "  roofColor: {r: 0.62, g: 0.32, b: 0.22, a: 1}",
        f"  paletteIndex: {spec['variant']}",
    ])
    chunks.append(f"""--- !u!114 &{tint_id}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT['LaHomeTint']}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.LA.LaHomeTint
{tint_body}""")
    chunks.append(f"""--- !u!114 &{cull_id}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT['LaHomeInteriorCuller']}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.LA.LaHomeInteriorCuller
  interiorRoot: {{fileID: {interior_go}}}
  enableRadiusMeters: 22
  disableRadiusMeters: 28
  startDisabled: 1""")

    chunks.append(la.go_yaml(ext_go, "Exterior", [ext_tr, lod_id]))
    chunks.append(la.tr_yaml(ext_tr, ext_go, (0, 0, 0), (0, 0, 0, 1), [p[1] for p in lod_parts], root_tr))
    chunks.append(f"""--- !u!205 &{lod_id}
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {ext_go}}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: {max(w, d, h)}
  m_FadeMode: 1
  m_AnimateCrossFading: 1
  m_LastLODIsBillboard: 0
  m_LODs:
  - screenRelativeHeight: 0.28
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: {lod_renderers[0]}}}
  - screenRelativeHeight: 0.1
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: {lod_renderers[1]}}}
  - screenRelativeHeight: 0.02
    fadeTransitionWidth: 0.2
    renderers:
    - renderer: {{fileID: {lod_renderers[2]}}}
  m_Enabled: 1""")
    for go, tr, mf, mr, key, guid, slots in lod_parts:
        chunks.append(la.go_yaml(go, key, [tr, mf, mr]))
        chunks.append(la.tr_yaml(tr, go, (0, 0, 0), (0, 0, 0, 1), [], ext_tr))
        chunks.append(la.mf_yaml(mf, go, guid))
        chunks.append(la.mr_yaml(mr, go, [mat_guids[s] for s in slots], 1))
    for go, tr, col, name, pos, size in cols:
        chunks.append(la.go_yaml(go, name, [tr, col]))
        chunks.append(la.tr_yaml(tr, go, pos, (0, 0, 0, 1), [], root_tr))
        chunks.append(la.box_yaml(col, go, size))
    chunks.append(la.go_yaml(interior_go, "Interior", [interior_tr], active=0, static=0))
    chunks.append(la.tr_yaml(interior_tr, interior_go, (0, 0, 0), (0, 0, 0, 1), [int_mesh_tr, int_floor_tr], root_tr))
    chunks.append(la.go_yaml(int_mesh_go, "InteriorMesh", [int_mesh_tr, int_mf, int_mr], static=0))
    chunks.append(la.tr_yaml(int_mesh_tr, int_mesh_go, (0, 0, 0), (0, 0, 0, 1), [], interior_tr))
    chunks.append(la.mf_yaml(int_mf, int_mesh_go, mesh_guids[3]))
    chunks.append(la.mr_yaml(int_mr, int_mesh_go, [mat_guids[s] for s in built[3].used_slots()], 0))
    chunks.append(la.go_yaml(int_floor_go, "Col_InteriorFloor", [int_floor_tr, int_floor_col], static=0))
    chunks.append(la.tr_yaml(int_floor_tr, int_floor_go, (0, 0.03, 0), (0, 0, 0, 1), [], interior_tr))
    chunks.append(la.box_yaml(int_floor_col, int_floor_go, (w - 0.4, 0.06, d - 0.4)))
    chunks.append(la.go_yaml(entry_go, "Entry_FrontDoor", [entry_tr, entry_mb], static=0))
    chunks.append(la.tr_yaml(entry_tr, entry_go, entry, (0, 1, 0, 0), [], root_tr))
    chunks.append(f"""--- !u!114 &{entry_mb}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {entry_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT['LaHomeEntryMarker']}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.LA.LaHomeEntryMarker
  markerId: front_door
  doorWidthMeters: 1
  doorHeightMeters: 2.1
  isPrimaryEntry: 1
  unitIndex: 0""")
    chunks.append(la.go_yaml(lot_go, "LotFootprint", [lot_tr, lot_mb], static=0))
    chunks.append(la.tr_yaml(lot_tr, lot_go, (0, 0, 0), (0, 0, 0, 1), [], root_tr))
    chunks.append(f"""--- !u!114 &{lot_mb}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {lot_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {SCRIPT['LaHomeLotMarker']}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Homes.LA.LaHomeLotMarker
  widthMeters: {lot[0]}
  depthMeters: {lot[1]}""")
    path = PREFAB / f"{spec['id']}.prefab"
    path.write_text("\n".join(chunks) + "\n")
    la.write_meta(path.with_suffix(".prefab.meta"), prefab_guid, "prefab")


def write_catalog(reports):
    styles = {
        "summerlin_tract": {
            "displayName": "Summerlin stucco tract",
            "prefabs": ["Home_Summerlin_A", "Home_Summerlin_B", "Home_Summerlin_C"],
        },
        "henderson_mediterranean": {
            "displayName": "Henderson Mediterranean",
            "prefabs": ["Home_Henderson_A", "Home_Henderson_B"],
        },
        "mid_century_ranch": {
            "displayName": "Mid-century ranch",
            "prefabs": ["Home_Ranch_A", "Home_Ranch_B"],
        },
    }
    areas = {}
    for aid, (name, mul, lat, lon) in AREAS.items():
        if aid == "summerlin":
            st = ["summerlin_tract"]
        elif aid in ("henderson", "green_valley"):
            st = ["henderson_mediterranean"]
        elif aid == "downtown_huntridge":
            st = ["mid_century_ranch"]
        elif aid == "north_las_vegas":
            st = ["mid_century_ranch", "summerlin_tract"]
        else:
            st = ["summerlin_tract", "henderson_mediterranean"]
        areas[aid] = {
            "displayName": name,
            "priceMultiplier": mul,
            "lat": lat,
            "lon": lon,
            "setAStyles": st,
            "buyable": True,
            "rentable": True,
        }
    prefabs = []
    by_id = {r["id"]: r for r in reports}
    for spec in SPECS:
        r = by_id[spec["id"]]
        lot_w = 18 if "Summerlin_A" in spec["id"] else 20
        prefabs.append({
            "id": spec["id"],
            "name": spec["name"],
            "style": spec["style_id"],
            "prefab": f"Assets/_Project/Homes/Vegas/SetA/Prefabs/{spec['id']}.prefab",
            "definition": f"Assets/_Project/Homes/Vegas/SetA/Definitions/{spec['id']}.asset",
            "bedrooms": spec["beds"],
            "bathrooms": spec["baths"],
            "stories": spec["stories"],
            "sqm": spec["sqm"],
            "suggestedBuyPrice": spec["buy"],
            "suggestedMonthlyRent": spec["rent"],
            "canBuy": True,
            "canRent": True,
            "areas": spec["areas"],
            "lodTriangles": {"lod0": r["lod0"], "lod1": r["lod1"], "lod2": r["lod2"], "interior": r["interior"]},
            "footprint_m": {"width": lot_w, "depth": 24},
            "height_m": spec["height"],
        })
    placements = []
    # One representative residential parcel per area, offset from arterials.
    samples = [
        ("summerlin", "Home_Summerlin_B", 36.1712, -115.3284, 18),
        ("henderson", "Home_Henderson_A", 36.0421, -114.9788, 90),
        ("green_valley", "Home_Henderson_B", 36.0290, -115.0822, 0),
        ("downtown_huntridge", "Home_Ranch_A", 36.1536, -115.1378, 180),
        ("spring_valley", "Home_Summerlin_A", 36.1102, -115.2422, 270),
        ("enterprise", "Home_Henderson_A", 36.0278, -115.2384, 45),
        ("north_las_vegas", "Home_Ranch_B", 36.1966, -115.1152, 90),
    ]
    spec_by_id = {s["id"]: s for s in SPECS}
    for area, prefab_id, lat, lon, heading in samples:
        spec = spec_by_id[prefab_id]
        # lot footprint in local XZ, inset from parcel edge so the house stays off the street
        hw, hd = 8.0, 10.0
        placements.append({
            "id": f"vegas.home.{area}.sample",
            "name": f"{AREAS[area][0]} sample {spec['name']}",
            "prefab": f"Assets/_Project/Homes/Vegas/SetA/Prefabs/{prefab_id}.prefab",
            "areaId": area,
            "lat": lat,
            "lon": lon,
            "heading_deg": heading,
            "footprint_m": {"width": 20.0, "depth": 26.0},
            "height_m": spec["height"],
            "clear_footprint": [[-hw, -hd], [hw, -hd], [hw, hd], [-hw, hd]],
            "blocksRoads": False,
        })
    catalog = {
        "id": "vegas_homes_set_a",
        "displayName": "Las Vegas homes Set A",
        "owner": "MeatYourMaker",
        "units": "meters",
        "axes": "+X east, +Y up, +Z north",
        "georeference": {
            "vegasJson": "Tools/CityPipeline/city/vegas.json",
            "readWhenPresent": True,
            "originLat": 36.17005,
            "originLon": -115.14155,
            "originName": "Fremont Street / Downtown Las Vegas geographic anchor",
            "pipelineOriginLat": 36.17005,
            "pipelineOriginLon": -115.14155,
            "pipelineOriginName": "Fremont Street / Downtown Las Vegas geographic anchor",
            "fallbackLat": 36.17005,
            "fallbackLon": -115.14155,
            "fallbackName": "Fremont Street / Downtown Las Vegas geographic anchor",
            "fallbackProjection": "WGS84 local tangent plane",
            "projection": "WGS84 local tangent plane, east = +X meters, north = +Z meters, up = +Y",
            "checkPoint": {
                "name": "legacy Strip reference",
                "lat": 36.1147,
                "lon": -115.1728,
                "worldX": -2811.556,
                "worldZ": -6141.754,
            },
            "note": "Use vegas.json origin/projection when present. Otherwise Fremont Street origin 36.17005, -115.14155. +X east, +Z north, 1 unit = 1 m. Legacy Strip point 36.1147, -115.1728 maps to world x=-2811.556, z=-6141.754.",
        },
        "placement": {
            "prefabRoot": "Assets/_Project/Homes/Vegas/SetA/Prefabs",
            "entry": "Entry_FrontDoor / LaHomeEntryMarker",
            "lot": "LotFootprint / LaHomeLotMarker",
            "interiorCulling": "LaHomeInteriorCuller from Homes/LA/Core",
            "roads": "Sample lots sit on residential parcels. clear_footprint stays off road centerlines.",
        },
        "styles": styles,
        "areas": areas,
        "prefabs": prefabs,
        "placements": placements,
    }
    CATALOG.write_text(json.dumps(catalog, indent=2) + "\n")


def main():
    ensure_script_metas()
    for folder in (MESH, MAT, PREFAB, DEF):
        folder.mkdir(parents=True, exist_ok=True)
    # LA generator Ids starts at 200000 after our earlier fix
    mat_guids = write_materials()
    reports = []
    for spec in SPECS:
        built = spec["builder"]()
        mesh_guids = []
        for i, suffix in enumerate(("LOD0", "LOD1", "LOD2", "Interior")):
            mesh_path = MESH / f"{spec['id']}_{suffix}.obj"
            built[i].write_obj(mesh_path, f"{spec['id']}_{suffix}")
            g = guid_for("mesh/" + mesh_path.name)
            la.write_meta(mesh_path.with_suffix(".obj.meta"), g, "model")
            mesh_guids.append(g)
        prefab_guid = guid_for("prefab/" + spec["id"])
        def_guid = guid_for("def/" + spec["id"])
        write_definition(spec, built, def_guid, prefab_guid)
        write_prefab(spec, built, mesh_guids, mat_guids, def_guid, prefab_guid)
        reports.append({
            "id": spec["id"],
            "lod0": built[0].tris,
            "lod1": built[1].tris,
            "lod2": built[2].tris,
            "interior": built[3].tris,
        })
        print(spec["id"], reports[-1])
    write_catalog(reports)
    print("generated", len(reports), "vegas homes")


if __name__ == "__main__":
    main()
