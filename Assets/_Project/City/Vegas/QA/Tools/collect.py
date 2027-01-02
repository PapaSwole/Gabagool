#!/usr/bin/env python3
"""Collect Vegas layouts, scenes, prefabs, businesses, and region claims."""

from __future__ import annotations

import json
import re
from pathlib import Path

LAYOUT_GLOBS = (
    "Assets/_Project/City/Data/ring00_layout.json",
    "Assets/_Project/City/Data/ring01_layout.json",
    "Assets/_Project/City/Data/ring01/*.json",
    "Assets/_Project/City/Data/ring02/*.json",
    "Assets/_Project/City/Data/vegas/**/*layout*.json",
    "Assets/_Project/City/Data/vegas/**/*.json",
)

BUSINESS_KEYS = (
    "businessIndex",
    "businessId",
    "stableId",
    "slotId",
    "BusinessId",
    "business_id",
)

ID_RE = re.compile(
    r"(?:businessIndex|businessId|stableId|slotId|BusinessId)\s*[:=]\s*\"([A-Za-z0-9_.:-]+)\""
)
SLOT_GUID = "032cbc88d48f3b644762706ee6f93fc4"


def load_json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def iter_layout_files(root: Path) -> list[Path]:
    found: list[Path] = []
    data = root / "Assets/_Project/City/Data"
    if not data.exists():
        return found
    for path in sorted(data.rglob("*.json")):
        name = path.name.lower()
        if name.endswith("_layout.json") or name in {"layout.json"} or "layout" in name:
            found.append(path)
        elif path.parent.name in {"vegas"} or "vegas" in str(path.parent):
            if name not in {
                "vegas_poi_manifest.json",
                "vegas_georeference.json",
                "region.json",
            }:
                payload = load_json(path)
                if isinstance(payload, dict) and ("buildings" in payload or "roads" in payload):
                    found.append(path)
    return found


def collect_layout_entities(root: Path) -> dict:
    buildings = []
    roads = []
    sidewalks = []
    businesses = []
    files = []
    for path in iter_layout_files(root):
        payload = load_json(path)
        if not isinstance(payload, dict):
            continue
        files.append(str(path.relative_to(root)))
        building_rows = payload.get("buildings") if isinstance(payload.get("buildings"), list) else []
        road_rows = payload.get("roads") if isinstance(payload.get("roads"), list) else []
        sidewalk_rows = payload.get("sidewalks") if isinstance(payload.get("sidewalks"), list) else []
        for b in building_rows:
            if isinstance(b, dict):
                rec = dict(b)
                rec["_file"] = str(path.relative_to(root))
                buildings.append(rec)
                businesses.extend(extract_business_ids(b, str(path.relative_to(root))))
        for r in road_rows:
            if isinstance(r, dict):
                rec = dict(r)
                rec["_file"] = str(path.relative_to(root))
                roads.append(rec)
        for s in sidewalk_rows:
            if isinstance(s, dict):
                sidewalks.append(s)
        businesses.extend(extract_business_ids(payload, str(path.relative_to(root))))
    return {
        "files": files,
        "buildings": buildings,
        "roads": roads,
        "sidewalks": sidewalks,
        "businesses": businesses,
    }


def extract_business_ids(obj, source: str) -> list[dict]:
    found = []
    if isinstance(obj, dict):
        rec = {"source": source}
        hit = False
        for key in BUSINESS_KEYS:
            if key in obj and obj[key] not in (None, ""):
                rec[key] = obj[key]
                hit = True
        if hit:
            rec["name"] = obj.get("name") or obj.get("label") or obj.get("id")
            found.append(rec)
        for value in obj.values():
            found.extend(extract_business_ids(value, source))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(extract_business_ids(item, source))
    return found


def scan_text_ids(root: Path, folders: list[Path]) -> list[dict]:
    found = []
    for folder in folders:
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if path.suffix.lower() not in {".json", ".prefab", ".unity", ".asset", ".cs"}:
                continue
            try:
                text = path.read_text(errors="ignore")
            except OSError:
                continue
            rel = str(path.relative_to(root))
            if "businessIndex:" in text:
                for match in re.finditer(r"businessIndex:\s*(-?\d+)", text):
                    found.append({"businessIndex": int(match.group(1)), "source": rel})
            for match in ID_RE.finditer(text):
                value = match.group(1).strip().strip('"')
                if not value or value.endswith(":") or "." in value and value.split(".", 1)[0] in {"rec", "shop", "business", "b"}:
                    continue
                if value in {"businessId", "slotId", "stableId", "businessIndex"}:
                    continue
                found.append({"id": value, "source": rel})
            if SLOT_GUID in text or "LAStorefrontInteriorSlot" in text:
                found.append({"interiorSlot": True, "source": rel})
    return found


def list_cell_scenes(root: Path) -> list[Path]:
    vegas = root / "Assets/_Project/City/Vegas"
    if not vegas.exists():
        return []
    return sorted(p for p in vegas.rglob("*.unity") if "Cell_" in p.name)


def list_building_prefabs(root: Path) -> list[Path]:
    folders = [
        root / "Assets/_Project/City/Prefabs/Vegas",
        root / "Assets/_Project/City/Vegas",
        root / "Assets/_Project/Landmarks/Vegas",
        root / "Assets/_Project/Homes/Vegas",
    ]
    out = []
    for folder in folders:
        if folder.exists():
            out.extend(sorted(folder.rglob("*.prefab")))
    return out


def region_claims(root: Path) -> list[dict]:
    claims = []
    data = root / "Assets/_Project/City/Data/vegas"
    if data.exists():
        for path in sorted(data.rglob("*")):
            if path.suffix.lower() not in {".json", ".geojson"}:
                continue
            payload = load_json(path)
            if payload is None:
                continue
            claims.append({"path": str(path.relative_to(root)), "payload": payload})
    vegas = root / "Assets/_Project/City/Vegas"
    if vegas.exists():
        for path in sorted(vegas.rglob("region*.json")) + sorted(vegas.rglob("region*.geojson")):
            payload = load_json(path)
            if payload is not None:
                claims.append({"path": str(path.relative_to(root)), "payload": payload})
    return claims


def guid_index(root: Path) -> dict[str, Path]:
    index = {}
    assets = root / "Assets"
    if not assets.exists():
        return index
    for meta in assets.rglob("*.meta"):
        try:
            text = meta.read_text(errors="ignore")
        except OSError:
            continue
        match = re.search(r"^guid: ([0-9a-f]{32})", text, re.M)
        if match:
            index[match.group(1)] = Path(str(meta)[:-5])
    return index
