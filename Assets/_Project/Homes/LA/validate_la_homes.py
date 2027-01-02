#!/usr/bin/env python3
"""Offline validator for LA Homes Set A. Does not inspect SetB/."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "la_homes_catalog.json"
HOUSES = ROOT / "Houses"
CORE = ROOT / "Core"

REQUIRED_PREFABS = [
    "Home_Spanish_A",
    "Home_Spanish_B",
    "Home_Craftsman_A",
    "Home_Craftsman_B",
    "Home_MidCentury_A",
    "Home_MidCentury_B",
]
REQUIRED_STYLES = [
    "spanish_colonial_revival",
    "craftsman_bungalow",
    "mid_century_modern",
]
REQUIRED_CORE = [
    "LaHomeDefinition.cs",
    "LaHomeInstance.cs",
    "LaHomeInteriorCuller.cs",
    "LaHomeInteriorCullDirector.cs",
    "LaHomeEntryMarker.cs",
    "LaHomeLotMarker.cs",
    "LaHomeTint.cs",
    "LaHomeTypes.cs",
]
H_PINS = [
    "hollywood_hills",
    "bel_air_estates",
    "studio_city_valley",
    "eagle_rock_atwater",
    "echo_park",
    "pacific_palisades",
    "santa_monica_homes",
    "mar_vista_palms",
    "mid_city",
    "boyle_heights",
    "view_park_baldwin",
    "inglewood_south_bay",
]


def main() -> int:
    fails = 0
    passes = 0

    def check(ok: bool, msg: str) -> None:
        nonlocal fails, passes
        if ok:
            passes += 1
            print("PASS", msg)
        else:
            fails += 1
            print("FAIL", msg)

    check(CATALOG.is_file(), "catalog exists")
    data = {}
    if CATALOG.is_file():
        data = json.loads(CATALOG.read_text())
        styles = data.get("styles", {})
        for style in REQUIRED_STYLES:
            check(style in styles, f"catalog style {style}")
            prefs = styles.get(style, {}).get("prefabs", [])
            check(len(prefs) >= 2, f"{style} has at least 2 prefabs")
        neighborhoods = data.get("neighborhoods", {})
        for pin in H_PINS:
            check(pin in neighborhoods, f"H pin neighborhood {pin}")
        echo = neighborhoods.get("echo_park", {})
        check("craftsman_bungalow" in echo.get("setAStyles", []), "Echo Park uses Craftsman")
        prefabs = data.get("prefabs", [])
        ids = {p.get("id") for p in prefabs}
        for pid in REQUIRED_PREFABS:
            check(pid in ids, f"catalog prefab {pid}")
        blob = CATALOG.read_text()
        check("Home_Estate_" not in blob, "catalog excludes Set B estates")
        check("Home_Condo_" not in blob, "catalog excludes Set B condos")
        check("Home_Apt_" not in blob, "catalog excludes Set B apartments")
        geo = data.get("georeferenceHint", {})
        check(abs(float(geo.get("lat", 0)) - 34.0483) < 1e-6, "Downtown LA lat hint")
        check(abs(float(geo.get("lon", 0)) + 118.2517) < 1e-6, "Downtown LA lon hint")

    for name in REQUIRED_CORE:
        check((CORE / name).is_file(), f"Core/{name}")

    check((ROOT / "CREDITS.md").is_file(), "CREDITS.md")
    check(not (ROOT / "Houses" / "Editor" / "LaHomeMeshBuilder.cs").read_text().count("EstateA"),
          "mesh builder has no Set B estate generator")

    prefab_dir = HOUSES / "Prefabs"
    mesh_dir = HOUSES / "Meshes"
    def_dir = HOUSES / "Definitions"
    built = prefab_dir.is_dir() and any(prefab_dir.glob("*.prefab"))
    if built:
        for pid in REQUIRED_PREFABS:
            prefab = prefab_dir / f"{pid}.prefab"
            check(prefab.is_file(), f"prefab file {pid}")
            if prefab.is_file():
                text = prefab.read_text(errors="replace")
                check("LaHomeInstance" in text or "m_Script" in text, f"{pid} has scripts")
                check("MeshCollider" not in text, f"{pid} no MeshCollider")
            for lod in ("LOD0", "LOD1", "LOD2", "Interior"):
                mesh_asset = mesh_dir / f"{pid}_{lod}.asset"
                mesh_obj = mesh_dir / f"{pid}_{lod}.obj"
                check(mesh_asset.is_file() or mesh_obj.is_file(), f"mesh {pid}_{lod}")
                if mesh_obj.is_file():
                    tris = sum(1 for line in mesh_obj.read_text().splitlines() if line.startswith("f "))
                    budget = {"LOD0": 4000, "LOD1": 1500, "LOD2": 400, "Interior": 2500}[lod]
                    check(0 < tris <= budget, f"{pid}_{lod} tris {tris} <= {budget}")
            check((def_dir / f"{pid}.asset").is_file(), f"definition {pid}")
        for mat in HOUSES.joinpath("Materials").glob("*.mat"):
            text = mat.read_text(errors="replace")
            check("m_EnableInstancingVariants: 1" in text, f"{mat.name} GPU instancing")
    else:
        print("NOTE prefabs not generated yet; run LaHomeLibraryBuilder.Build in Unity")

    print(f"RESULT {passes} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
