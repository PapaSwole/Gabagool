#!/usr/bin/env python3
"""Generate Downtown PBR materials and the Ring 0 downtown style catalog."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(HERE.parent))

from fabio_bot_15_downtown.materials import MAT, generate_materials, guid_for  # noqa: E402
from fabio_bot_15_downtown.select import downtown_style, tag_buildings  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LAYOUT = ROOT / "Assets/_Project/City/Data/ring00_layout.json"
CATALOG = MAT / "downtown_catalog.json"


def write_catalog(layout: dict) -> dict:
    buildings = layout.get("buildings") or []
    counts = tag_buildings(buildings, layout.get("ringId") or "ring00")
    rows = []
    for b in buildings:
        style = b.get("downtownStyle") or downtown_style(b, "ring00")
        if style == "skip":
            continue
        rows.append(
            {
                "id": b["id"],
                "sceneName": f"Bld_{b['id']}",
                "style": style,
                "height": b.get("height"),
                "stories": b.get("stories"),
                "archetype": b.get("archetype"),
                "name": b.get("name") or "",
            }
        )
    payload = {
        "slice": "Fabio-bot-15",
        "ringId": "ring00",
        "counts": counts,
        "buildings": rows,
    }
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    CATALOG.write_text(json.dumps(payload, indent=2) + "\n")
    rel = str(CATALOG.relative_to(ROOT)).replace("\\", "/")
    meta = Path(str(CATALOG) + ".meta")
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )
    return payload


def main() -> int:
    generate_materials()
    layout = json.loads(LAYOUT.read_text())
    payload = write_catalog(layout)
    print(
        "Fabio-bot-15 downtown catalog: "
        f"{payload['counts']} styled={len(payload['buildings'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
