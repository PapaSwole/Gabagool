#!/usr/bin/env python3
"""Validate Fabio-bot-17 residential archetype assets and selection rules."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(PIPELINE / "vegas"))

from fabio_bot_17_residential.mesh_lod import lod_tris  # noqa: E402
from fabio_bot_17_residential.select import residential_style  # noqa: E402
from validate_district import validate_district  # noqa: E402
from validate_ring import validate_ring  # noqa: E402
from validate_spawn import validate_spawn  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "Assets/_Project/City/Data"
CATALOG = ROOT / "Assets/_Project/City/FabioBot17/Resources/FabioBot17Residential/residential_catalog.json"
MAT_DIR = ROOT / "Assets/_Project/City/FabioBot17/Resources/FabioBot17Residential"
TEX_DIR = ROOT / "Assets/_Project/City/FabioBot17/Textures"
RUNTIME = ROOT / "Assets/_Project/City/Runtime/FabioBot17"
REQUIRED_MATS = [
    "M_Home_Stucco",
    "M_Home_StuccoWarm",
    "M_Home_ClayTile",
    "M_Home_Concrete",
    "M_Home_Glass",
    "M_Home_Aluminum",
    "M_Home_Trim",
    "M_Home_Wood",
    "M_Home_Courtyard",
    "M_Home_Grime",
]
REQUIRED_TEX = [
    "Stucco",
    "StuccoWarm",
    "ClayTile",
    "Concrete",
    "Glass",
    "Aluminum",
    "Trim",
    "Wood",
    "Courtyard",
    "Grime",
]
REQUIRED_CS = [
    "FabioBot17ResidentialSelect.cs",
    "FabioBot17MeshBuild.cs",
    "FabioBot17ResidentialDresser.cs",
]


def iter_buildings():
    layouts = [DATA / "ring00_layout.json", DATA / "fremont_layout.json"]
    for folder in (DATA / "ring01", DATA / "ring02"):
        if folder.exists():
            layouts.extend(sorted(folder.glob("*_layout.json")))
    for path in layouts:
        if not path.exists():
            continue
        ring_id = "ring00" if path.name == "ring00_layout.json" else ""
        if "ring01" in str(path):
            ring_id = "ring01"
        elif "ring02" in str(path):
            ring_id = "ring02"
        layout = json.loads(path.read_text())
        for building in layout.get("buildings") or []:
            yield ring_id, building


def main() -> int:
    lines = ["Fabio-bot-17 residential validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    styles = {"spanish_colonial": 0, "midcentury": 0, "skip": 0}
    residential = 0
    enterable_styled = 0
    downtown_claimed_styled = 0
    tall_styled = 0
    seen = set()
    for ring_id, building in iter_buildings():
        bid = str(building.get("id") or "")
        if not bid or bid in seen:
            continue
        seen.add(bid)
        style = residential_style(building, ring_id)
        styles[style] = styles.get(style, 0) + 1
        if building.get("archetype") == "residential":
            residential += 1
        if building.get("enterable") and style != "skip":
            enterable_styled += 1
        if float(building.get("height") or 0) > 14.0 and style != "skip":
            tall_styled += 1
        if ring_id == "ring00":
            from fabio_bot_15_downtown.select import downtown_style

            if downtown_style(building, "ring00") != "skip" and style != "skip":
                downtown_claimed_styled += 1

    check(residential >= 1000, f"city has residential buildings ({residential})")
    check(styles["spanish_colonial"] >= 400, f"spanish colonial homes selected ({styles['spanish_colonial']})")
    check(styles["midcentury"] >= 200, f"mid-century homes selected ({styles['midcentury']})")
    check(enterable_styled == 0, "enterable buildings stay unchanged")
    check(tall_styled == 0, "tall residential blocks stay with other slices")
    check(downtown_claimed_styled == 0, "downtown deco/glass buildings stay unchanged")

    sample = {"width": 12.0, "depth": 10.0, "height": 4.2, "archetype": "residential", "seed": 17, "enterable": False, "stories": 1}
    check(residential_style(sample, "ring01") in ("spanish_colonial", "midcentury"), "sample house is selected")
    check(residential_style({**sample, "archetype": "commercial", "enterable": True}, "ring01") == "skip", "commercial shops stay skipped")
    check(residential_style({**sample, "height": 18.0, "stories": 5}, "ring01") == "skip", "tall houses stay skipped")

    for style in ("spanish_colonial", "midcentury"):
        tris = lod_tris(style, 12.0, 10.0, 4.2)
        check(tris[0] > tris[1] > tris[2], f"{style} LOD triangle counts decrease {tris}")
        check(tris[0] <= 1200, f"{style} LOD0 stays low poly ({tris[0]})")
        check(tris[2] <= 220, f"{style} LOD2 stays cheap ({tris[2]})")

    check(CATALOG.exists(), "residential catalog exists")
    if CATALOG.exists():
        catalog = json.loads(CATALOG.read_text())
        rows = catalog.get("buildings") or []
        check(len(rows) == styles["spanish_colonial"] + styles["midcentury"], "catalog matches selection counts")
        check(any(r.get("style") == "spanish_colonial" for r in rows), "catalog includes spanish colonial homes")
        check(any(r.get("style") == "midcentury" for r in rows), "catalog includes mid-century homes")
        check(all(r.get("archetype") == "residential" for r in rows), "catalog only lists residential buildings")

    for name in REQUIRED_MATS:
        path = MAT_DIR / f"{name}.mat"
        meta = MAT_DIR / f"{name}.mat.meta"
        check(path.exists() and meta.exists(), f"material {name}")
        if path.exists():
            text = path.read_text()
            check("m_EnableInstancingVariants: 1" in text, f"{name} GPU instancing")
            check("_NORMALMAP" in text and "_METALLICSPECGLOSSMAP" in text, f"{name} PBR maps")
            check("guid: 933532a4fcc9baf4fa0491de14d08ed7" in text, f"{name} URP Lit")

    for stem in REQUIRED_TEX:
        for suffix in ("Albedo.jpg", "Normal.jpg", "Mask.png", "Occlusion.jpg"):
            path = TEX_DIR / f"{stem}_{suffix}"
            check(path.exists() and Path(str(path) + ".meta").exists(), f"texture {stem}_{suffix}")

    for name in REQUIRED_CS:
        path = RUNTIME / name
        meta = RUNTIME / f"{name}.meta"
        check(path.exists() and meta.exists(), f"runtime script {name}")
        if path.exists():
            text = path.read_text()
            check("FabioBot17" in text, f"{name} stays in the slice namespace/name")

    dresser = RUNTIME / "FabioBot17ResidentialDresser.cs"
    select = RUNTIME / "FabioBot17ResidentialSelect.cs"
    mesh = RUNTIME / "FabioBot17MeshBuild.cs"
    if dresser.exists():
        text = dresser.read_text()
        check("LODGroup" in text, "dresser builds LOD groups")
        check("FabioBot17ResidentialSelect" in text, "dresser uses residential building type selection")
        check("FabioBot15Downtown" in text, "dresser skips downtown dressed buildings")
        check("FacadeGeometry" in text, "dresser replaces generic facade geometry on houses")
        check("DefaultExecutionOrder(-70)" in text, "dresser runs after the shared facade installer")
    if select.exists():
        text = select.read_text()
        check("Vegas_R01_Cell_" in text, "dresser hooks residential Ring 1 cells")
        check("residential_catalog" in text, "dresser reads the residential catalog")
    if mesh.exists():
        text = mesh.read_text()
        check("HipRoof" in text and "AddArchPorch" in text and "AddCourtyard" in text, "spanish homes have tile roofs, arches, and courtyards")
        check("cant" in text and "carport" in text, "mid-century homes have cantilevers")

    ring_report = validate_ring("ring00")
    spawn_report = validate_spawn()
    check("FAIL:" not in ring_report, "existing ring00 validator")
    check("FAIL:" not in spawn_report, "existing spawn validator")
    district_report = validate_district("fremont")
    check("failed" not in district_report, "existing district validator")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check((ROOT / "Assets/_Project/Scenes/Block01_Play.unity").exists(), "Block01_Play still present")
    check((ROOT / "Assets/_Project/City/Runtime/DowntownCasinoNeonDresser.cs").exists(), "Fremont casino neon dresser intact")
    check((ROOT / "Assets/_Project/City/Runtime/FremontStreetCanopy.cs").exists(), "Fremont canopy intact")
    check((ROOT / "Assets/_Project/City/Runtime/FabioBot15/FabioBot15DowntownDresser.cs").exists(), "downtown dresser intact")
    check((ROOT / "Assets/_Project/City/Runtime/RooftopProps/RooftopPropDresser.cs").exists(), "rooftop props intact")

    lines.append(f"{passed} passed, {fail} failed")
    print("\n".join(lines))
    if fail:
        print(ring_report)
        print(spawn_report)
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
