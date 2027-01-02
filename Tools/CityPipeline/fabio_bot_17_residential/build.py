#!/usr/bin/env python3
"""Generate residential PBR materials and the city-wide house style catalog."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent
sys.path.insert(0, str(PIPELINE))

from fabio_bot_17_residential.materials import MAT, generate_materials, guid_for  # noqa: E402
from fabio_bot_17_residential.select import residential_style, tag_buildings  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "Assets/_Project/City/Data"
CATALOG = MAT / "residential_catalog.json"


def iter_layouts() -> list[tuple[str, Path]]:
    rows = [("ring00", DATA / "ring00_layout.json"), ("fremont", DATA / "fremont_layout.json")]
    for folder, ring_id in ((DATA / "ring01", "ring01"), (DATA / "ring02", "ring02")):
        if folder.exists():
            for path in sorted(folder.glob("*_layout.json")):
                rows.append((ring_id, path))
    return rows


def write_catalog() -> dict:
    counts = {"spanish_colonial": 0, "midcentury": 0, "skip": 0}
    rows = []
    seen = set()
    for ring_id, path in iter_layouts():
        if not path.exists():
            continue
        layout = json.loads(path.read_text())
        buildings = layout.get("buildings") or []
        tag_buildings(buildings, ring_id if ring_id != "fremont" else "")
        for b in buildings:
            bid = str(b.get("id") or "")
            if not bid or bid in seen:
                continue
            seen.add(bid)
            style = b.get("residentialStyle") or residential_style(b, ring_id if ring_id != "fremont" else "")
            counts[style] = counts.get(style, 0) + 1
            if style == "skip":
                continue
            rows.append(
                {
                    "id": bid,
                    "sceneName": f"Bld_{bid}",
                    "style": style,
                    "height": b.get("height"),
                    "stories": b.get("stories"),
                    "width": b.get("width"),
                    "depth": b.get("depth"),
                    "archetype": b.get("archetype"),
                    "ringId": ring_id,
                    "name": b.get("name") or "",
                }
            )
    payload = {
        "slice": "Fabio-bot-17",
        "counts": counts,
        "buildings": rows,
    }
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    CATALOG.write_text(json.dumps(payload, indent=2) + "\n")
    rel = str(CATALOG.relative_to(ROOT)).replace("\\", "/")
    Path(str(CATALOG) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )
    return payload


def write_script_metas() -> None:
    runtime = ROOT / "Assets/_Project/City/Runtime/FabioBot17"
    runtime.mkdir(parents=True, exist_ok=True)
    scripts = {
        "FabioBot17ResidentialSelect.cs": 0,
        "FabioBot17MeshBuild.cs": 0,
        "FabioBot17ResidentialDresser.cs": -100,
    }
    for name, order in scripts.items():
        path = runtime / name
        if not path.exists():
            continue
        rel = str(path.relative_to(ROOT)).replace("\\", "/")
        Path(str(path) + ".meta").write_text(
            "fileFormatVersion: 2\n"
            f"guid: {guid_for(rel)}\n"
            "MonoImporter:\n"
            "  externalObjects: {}\n"
            "  serializedVersion: 2\n"
            "  defaultReferences: []\n"
            f"  executionOrder: {order}\n"
            "  icon: {instanceID: 0}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )


def main() -> int:
    generate_materials()
    payload = write_catalog()
    write_script_metas()
    print(
        "Fabio-bot-17 residential catalog: "
        f"{payload['counts']} styled={len(payload['buildings'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
