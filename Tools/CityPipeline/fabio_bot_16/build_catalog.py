#!/usr/bin/env python3
"""Build the runtime catalog of commercial-strip buildings from committed layouts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from select_commercial_strip import catalog_record, is_commercial_strip, tag_buildings

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "Assets/_Project/City/Data"
OUT = ROOT / "Assets/_Project/City/FabioBot16/Resources/FabioBot16/commercial_strip_catalog.json"


def guid_for(rel: str) -> str:
    return hashlib.md5(f"gabagool-fabio16:{rel}".encode()).hexdigest()


def write_folder_meta(path: Path) -> None:
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_text_meta(rel: str) -> None:
    (ROOT / (rel + ".meta")).write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def iter_layouts() -> list[Path]:
    paths = []
    ring00 = DATA / "ring00_layout.json"
    if ring00.exists():
        paths.append(ring00)
    for folder in (DATA / "ring01", DATA / "ring02"):
        if folder.exists():
            paths.extend(sorted(folder.glob("*_layout.json")))
    return paths


def collect() -> list[dict]:
    records = []
    seen = set()
    for path in iter_layouts():
        layout = json.loads(path.read_text())
        buildings = layout.get("buildings") or []
        roads = layout.get("roads") or []
        tag_buildings(buildings, roads)
        for building in buildings:
            if not is_commercial_strip(building, roads):
                continue
            key = (
                building["id"],
                round(float(building["centerX"]), 1),
                round(float(building["centerZ"]), 1),
            )
            if key in seen:
                continue
            seen.add(key)
            records.append(catalog_record(building))
    records.sort(key=lambda r: r["id"])
    return records


def main() -> None:
    records = collect()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    write_folder_meta(ROOT / "Assets/_Project/City/FabioBot16")
    write_folder_meta(ROOT / "Assets/_Project/City/FabioBot16/Resources")
    write_folder_meta(OUT.parent)
    payload = {
        "version": 1,
        "visualArchetype": "commercial_strip",
        "doorWidth": 2.4,
        "doorHeight": 2.8,
        "count": len(records),
        "buildings": records,
    }
    OUT.write_text(json.dumps(payload, separators=(",", ":")))
    write_text_meta("Assets/_Project/City/FabioBot16/Resources/FabioBot16/commercial_strip_catalog.json")
    print(f"Wrote {len(records)} commercial-strip buildings to {OUT}")


if __name__ == "__main__":
    main()
