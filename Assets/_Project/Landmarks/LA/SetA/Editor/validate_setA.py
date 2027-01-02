#!/usr/bin/env python3
"""Offline validation for LA landmarks set A."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "la_landmarks_setA.json"
REQUIRED = [
    "hollywood_sign",
    "griffith_observatory",
    "capitol_records",
    "walt_disney_concert_hall",
    "us_bank_tower",
    "crypto_com_arena",
]


def fail(msg: str, fails: list[str]) -> None:
    fails.append(msg)
    print("FAIL", msg)


def obj_tris(path: Path) -> int:
    n = 0
    for line in path.read_text().splitlines():
        if line.startswith("f "):
            n += 1
    return n


def guid_of(path: Path) -> str | None:
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        return None
    m = re.search(r"^guid: ([0-9a-f]{32})$", meta.read_text(), re.M)
    return m.group(1) if m else None


def main() -> int:
    fails: list[str] = []
    print("[LA SetA] offline validate")

    if not MANIFEST.exists():
        fail("missing manifest", fails)
        return 1

    manifest = json.loads(MANIFEST.read_text())
    if manifest.get("format") != "gabagool.la.landmarks.v1":
        fail("unexpected manifest format", fails)
    landmarks = {rec["id"]: rec for rec in manifest.get("landmarks", [])}
    if len(landmarks) != 6:
        fail("expected 6 landmarks", fails)

    # Georef: +X east, +Z north, anchor at origin.
    anchor_lat, anchor_lon = 34.0483, -118.2517
    m_lat = 111320.0
    m_lon = m_lat * math.cos(math.radians(anchor_lat))
    east_x = 0.001 * m_lon
    north_z = 0.001 * m_lat
    if east_x <= 80 or abs(north_z - 111.32) > 1.5:
        fail("equirectangular scale check failed", fails)
    print(f"georef east_m={east_x:.2f} north_m={north_z:.2f}")

    script = ROOT / "Runtime" / "LaLandmarkMarker.cs"
    script_guid = guid_of(script)
    if not script_guid:
        fail("missing marker script meta", fails)

    mat_guids = []
    for mat in sorted((ROOT / "Materials").glob("*.mat")):
        g = guid_of(mat)
        if not g:
            fail(f"missing material meta {mat.name}", fails)
        else:
            mat_guids.append(g)
        text = mat.read_text()
        if "m_EnableInstancingVariants: 1" not in text:
            fail(f"instancing off on {mat.name}", fails)
        if "933532a4fcc9baf4fa0491de14d08ed7" not in text:
            fail(f"material {mat.name} is not URP Lit", fails)

    for id_ in REQUIRED:
        rec = landmarks.get(id_)
        if rec is None:
            fail(f"missing landmark {id_}", fails)
            continue
        for key in ("name", "prefab", "lat", "lon", "heading_deg", "footprint_m", "height_m", "clear_footprint_xz"):
            if key not in rec:
                fail(f"{id_} missing {key}", fails)
        if len(rec.get("clear_footprint_xz", [])) < 3:
            fail(f"{id_} clear footprint too small", fails)
        if not (33.9 < rec["lat"] < 34.2 and -118.5 < rec["lon"] < -118.1):
            fail(f"{id_} lat/lon out of LA range", fails)

        repo = ROOT.parents[4]
        prefab = repo / rec["prefab"]
        if not prefab.exists():
            fail(f"missing prefab {rec['prefab']}", fails)
            continue
        text = prefab.read_text()
        if "MeshCollider" in text:
            fail(f"{id_} uses MeshCollider", fails)
        if "BoxCollider:" not in text:
            fail(f"{id_} has no BoxCollider", fails)
        if "LODGroup:" not in text:
            fail(f"{id_} missing LODGroup", fails)
        if script_guid and script_guid not in text:
            fail(f"{id_} prefab does not reference marker script", fails)
        if not any(g in text for g in mat_guids):
            fail(f"{id_} prefab has no Set A materials", fails)

        for lod in range(3):
            obj = ROOT / "Meshes" / f"{id_}_LOD{lod}.obj"
            asset = ROOT / "Meshes" / f"{id_}_LOD{lod}.asset"
            if not obj.exists():
                fail(f"missing {obj.name}", fails)
                continue
            if not asset.exists():
                fail(f"missing {asset.name}", fails)
                continue
            tris = obj_tris(obj)
            print(f"{id_} LOD{lod} tris={tris}")
            expected = rec.get(f"lod{lod}_tris")
            if expected not in (None, 0, tris):
                fail(f"{id_} LOD{lod} tri count mismatch manifest {expected} vs {tris}", fails)
            if lod == 0 and tris > 12000:
                fail(f"{id_} LOD0 tri budget exceeded ({tris})", fails)
            if lod > 0:
                prev = obj_tris(ROOT / "Meshes" / f"{id_}_LOD{lod-1}.obj")
                if tris > prev:
                    fail(f"{id_} LOD{lod} has more tris than LOD{lod-1}", fails)
            g = guid_of(asset)
            if not g or g not in text:
                fail(f"{id_} prefab missing mesh {asset.name}", fails)
            if "m_IndexBuffer:" not in asset.read_text() or "_typelessdata:" not in asset.read_text():
                fail(f"{asset.name} is missing mesh buffers", fails)

        # Pivot / ground: LOD0 should have vertices near y=0 and not far below.
        ys = []
        for line in (ROOT / "Meshes" / f"{id_}_LOD0.obj").read_text().splitlines():
            if line.startswith("v "):
                ys.append(float(line.split()[2]))
        if not ys or min(ys) < -0.05 or min(ys) > 0.8:
            fail(f"{id_} pivot is not at ground (min y={min(ys) if ys else 'none'})", fails)
        if max(ys) < rec["height_m"] * 0.7:
            fail(f"{id_} mesh height {max(ys):.1f} is well below declared {rec['height_m']}", fails)

    for cs in ROOT.rglob("*.cs"):
        text = cs.read_text()
        if ("GetInstance" + "ID(") in text:
            fail(f"GetInstanceID in {cs.name}", fails)
        if ("KeyCode." + "F7") in text or ("KeyCode." + "F9") in text:
            fail(f"F7/F9 bind in {cs.name}", fails)

    if fails:
        print(f"FAIL count={len(fails)}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
