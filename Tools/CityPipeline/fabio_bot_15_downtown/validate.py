#!/usr/bin/env python3
"""Validate Fabio-bot-15 downtown archetype assets and selection rules."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(PIPELINE / "vegas"))

from fabio_bot_15_downtown.select import (  # noqa: E402
    CASINO_IDS,
    HALL_IDS,
    downtown_style,
    is_protected,
)
from validate_ring import validate_ring  # noqa: E402
from validate_spawn import validate_spawn  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LAYOUT = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
CATALOG = ROOT / "Assets/_Project/City/FabioBot15/Resources/FabioBot15Downtown/downtown_catalog.json"
MAT_DIR = ROOT / "Assets/_Project/City/FabioBot15/Resources/FabioBot15Downtown"
TEX_DIR = ROOT / "Assets/_Project/City/FabioBot15/Textures"
RUNTIME = ROOT / "Assets/_Project/City/Runtime/FabioBot15"
REQUIRED_MATS = [
    "M_Downtown_Terracotta",
    "M_Downtown_Concrete",
    "M_Downtown_Glass",
    "M_Downtown_Aluminum",
    "M_Downtown_Trim",
    "M_Downtown_Roof",
    "M_Downtown_Window",
    "M_Downtown_Grime",
]
REQUIRED_TEX = [
    "Terracotta",
    "Concrete",
    "Glass",
    "Aluminum",
    "Trim",
    "Roof",
    "Window",
    "Grime",
]
REQUIRED_CS = [
    "FabioBot15DowntownSelect.cs",
    "FabioBot15MeshBuild.cs",
    "FabioBot15DowntownDresser.cs",
]


def main() -> int:
    lines = ["Fabio-bot-15 downtown validation"]
    fail = passed = 0

    def check(ok: bool, label: str) -> None:
        nonlocal fail, passed
        if ok:
            passed += 1
            lines.append("PASS: " + label)
        else:
            fail += 1
            lines.append("FAIL: " + label)

    check(LAYOUT.exists(), "ring00 layout exists")
    layout = json.loads(LAYOUT.read_text()) if LAYOUT.exists() else {"buildings": []}
    buildings = layout.get("buildings") or []
    check(len(buildings) >= 50, f"ring00 has downtown buildings ({len(buildings)})")

    styles = {"deco_midrise": 0, "glass_tower": 0, "skip": 0}
    protected_styled = []
    hall_ok = True
    casino_ok = True
    for b in buildings:
        style = downtown_style(b, "ring00")
        styles[style] = styles.get(style, 0) + 1
        if is_protected(b) and style != "skip":
            protected_styled.append(b.get("id"))
        if b.get("id") in HALL_IDS and style != "skip":
            hall_ok = False
        if b.get("id") in CASINO_IDS and style != "skip":
            casino_ok = False
    check(styles["deco_midrise"] >= 20, f"deco mid-rises selected ({styles['deco_midrise']})")
    check(styles["glass_tower"] >= 8, f"glass towers selected ({styles['glass_tower']})")
    check(hall_ok, "Block01 business hall stays unchanged")
    check(casino_ok, "Fremont casino footprints stay unchanged")
    check(not protected_styled, "protected downtown buildings are skipped")

    check(CATALOG.exists(), "downtown catalog exists")
    if CATALOG.exists():
        catalog = json.loads(CATALOG.read_text())
        rows = catalog.get("buildings") or []
        check(len(rows) == styles["deco_midrise"] + styles["glass_tower"], "catalog matches selection counts")
        ids = {r["id"] for r in rows}
        check("relation_18772105" not in ids, "catalog omits the Block01 hall")
        check(not (ids & CASINO_IDS), "catalog omits Fremont casinos")
        check(any(r.get("style") == "deco_midrise" for r in rows), "catalog includes deco mid-rises")
        check(any(r.get("style") == "glass_tower" for r in rows), "catalog includes glass towers")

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
            check("FabioBot15" in text, f"{name} stays in the slice namespace/name")

    dresser = RUNTIME / "FabioBot15DowntownDresser.cs"
    select = RUNTIME / "FabioBot15DowntownSelect.cs"
    if dresser.exists():
        text = dresser.read_text()
        check("LODGroup" in text, "dresser builds LOD groups")
        check("FabioBot15DowntownSelect" in text, "dresser uses downtown building type selection")
    if select.exists():
        text = select.read_text()
        check("Vegas_R00_Cell_" in text, "dresser hooks downtown Ring 0 cells")
        check("Bld_relation_18772105" in text, "dresser skips the Block01 hall")

    # Shared city validators still pass; this slice does not rewrite scenes.
    ring_report = validate_ring("ring00")
    spawn_report = validate_spawn()
    check("FAIL:" not in ring_report, "existing ring00 validator")
    check("FAIL:" not in spawn_report, "existing spawn validator")
    check((ROOT / "Assets/_Project/Scripts").exists(), "gameplay Scripts folder still present")
    check((ROOT / "Assets/_Project/Scenes/Block01_Play.unity").exists(), "Block01_Play still present")
    check((ROOT / "Assets/_Project/City/Runtime/DowntownCasinoNeonDresser.cs").exists(), "Fremont casino neon dresser intact")
    check((ROOT / "Assets/_Project/City/Runtime/FremontStreetCanopy.cs").exists(), "Fremont canopy intact")

    lines.append(f"{passed} passed, {fail} failed")
    print("\n".join(lines))
    if fail:
        print(ring_report)
        print(spawn_report)
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
