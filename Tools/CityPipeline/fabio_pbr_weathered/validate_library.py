#!/usr/bin/env python3
"""Validate the Fabio-bot-13 weathered PBR library."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SLICE = ROOT / "Assets/_Project/Art/FabioPbrWeathered"
CITY = ROOT / "Assets/_Project/City/Materials"
GUIDS = CITY / "material_guids.json"

CITY_GUIDS = {
    "M_City_Stucco": "2b0e6d3163301f54346820b573f76891",
    "M_City_Plaster": "a3d842f00a7da555615938ee5adc3faf",
    "M_City_PlasterAlt": "5b1da3f0c3a7c3bdf0c39ea1b913fa6b",
    "M_City_Concrete": "6c6bd8b6257f0954d93b1bf25aae0252",
    "M_City_Metal": "fd9aa3058116b801e88d5114242b8cf3",
    "M_City_Roof": "6ceca8640a76aa66307dd57fee7063d2",
    "M_City_Asphalt": "7f8a2ac33f50f9fe00c76b37f979fb6a",
    "M_City_Glass": "09260523a4a30758a387afe4d0b5dfe4",
    "M_City_Trim": "b6de60374bc372b8edd9de410791e62e",
}

SETS = [
    "StuccoCream", "StuccoSand", "StuccoPeach", "StuccoSage", "StuccoWhite", "StuccoRose",
    "ConcreteBoard", "AluminumBrushed", "AsphaltAged", "Terracotta", "GlassCurtain",
    "TileBarrel", "RoofWeathered",
]

LIB_MATS = [
    "M_Pbr_Stucco_Cream", "M_Pbr_Stucco_Sand", "M_Pbr_Stucco_Peach", "M_Pbr_Stucco_Sage",
    "M_Pbr_Stucco_White", "M_Pbr_Stucco_Rose", "M_Pbr_Concrete_Board", "M_Pbr_Aluminum_Brushed",
    "M_Pbr_Asphalt_Aged", "M_Pbr_Terracotta", "M_Pbr_Glass_Curtain", "M_Pbr_Tile_Barrel",
    "M_Pbr_Roof_Weathered",
]


def main() -> int:
    lines = ["Fabio-bot-13 weathered PBR validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    shader = SLICE / "Shaders/GabagoolWeatheredPbr.shader"
    check(shader.exists(), "weathered PBR shader exists")
    shader_meta = Path(str(shader) + ".meta")
    check(shader_meta.exists(), "shader meta exists")
    shader_guid = ""
    if shader_meta.exists():
        for line in shader_meta.read_text().splitlines():
            if line.startswith("guid: "):
                shader_guid = line.split(": ", 1)[1].strip()
    check(len(shader_guid) == 32, "shader guid is 32 hex chars")

    for name in SETS:
        albedo = SLICE / "Textures" / f"{name}_Albedo.jpg"
        normal = SLICE / "Textures" / f"{name}_Normal.jpg"
        mask = SLICE / "Textures" / f"{name}_Mask.png"
        check(albedo.exists() and normal.exists() and mask.exists(), f"{name} albedo/normal/mask exist")
        for path in (albedo, normal, mask):
            check(Path(str(path) + ".meta").exists(), f"{path.name} meta exists")
        if mask.exists():
            arr = np.array(Image.open(mask).convert("RGBA"))
            rough = 1.0 - arr[..., 3].astype(np.float32) / 255.0
            metal = arr[..., 0].astype(np.float32) / 255.0
            check(float(rough.max() - rough.min()) >= 0.18, f"{name} roughness contrast ({rough.min():.2f}-{rough.max():.2f})")
            if name in ("AluminumBrushed", "GlassCurtain"):
                check(float(metal.max()) >= 0.5, f"{name} metalness present ({metal.max():.2f})")
            if name.startswith("Stucco") or name in ("ConcreteBoard", "AsphaltAged", "Terracotta", "TileBarrel"):
                check(float(metal.max()) <= 0.05, f"{name} stays dielectric")

    for name in LIB_MATS:
        mat = SLICE / "Materials" / f"{name}.mat"
        check(mat.exists(), f"{name} material exists")
        if mat.exists():
            text = mat.read_text()
            check(shader_guid in text, f"{name} uses weathered shader")
            check("m_EnableInstancingVariants: 1" in text, f"{name} GPU instancing on")
            check("_MaskMap:" in text and "_BumpMap:" in text, f"{name} has normal and mask maps")

    guids = json.loads(GUIDS.read_text()) if GUIDS.exists() else {}
    for name, guid in CITY_GUIDS.items():
        meta = CITY / f"{name}.mat.meta"
        mat = CITY / f"{name}.mat"
        check(mat.exists() and meta.exists(), f"{name} still present")
        if meta.exists():
            check(f"guid: {guid}" in meta.read_text(), f"{name} GUID unchanged")
        if mat.exists():
            text = mat.read_text()
            if name == "M_City_Asphalt":
                check(shader_guid in text, f"{name} retargeted to weathered shader")
                check("_MaskMap:" in text, f"{name} has metal/roughness mask")
            else:
                check("933532a4fcc9baf4fa0491de14d08ed7" in text, f"{name} keeps the pre-PBR city wall/facade look")
        check(guids.get(name) == guid, f"material_guids.json keeps {name}")

    lib = SLICE / "Resources/FabioPbrWeatheredLibrary.asset"
    check(lib.exists(), "runtime library asset exists")
    check((SLICE / "Runtime/FabioPbrWeatheredApplier.cs").exists(), "runtime applier exists")
    check((SLICE / "Runtime/FabioPbrWeatheredLibrary.cs").exists(), "library script exists")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check((CITY / "M_City_Neon.mat").exists() and (CITY / "M_City_Interior.mat").exists(), "neon and interior materials untouched")

    neon = (CITY / "M_City_Neon.mat").read_text()
    check("933532a4fcc9baf4fa0491de14d08ed7" in neon, "neon still uses URP Lit")
    interior = (CITY / "M_City_Interior.mat").read_text()
    check("933532a4fcc9baf4fa0491de14d08ed7" in interior, "interior still uses URP Lit")

    lines.append("All checks passed (" + str(passed) + ")." if fail == 0 else f"{fail} check(s) failed, {passed} passed.")
    print("\n".join(lines))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
