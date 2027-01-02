#!/usr/bin/env python3
"""Inventory and audit Gabagool building content without opening Unity.

Reads Assets/_Project (and related StreamingAssets) plus .meta GUIDs.
Writes:
  Assets/_Project/Docs/Buildings/building_catalog.json
  Assets/_Project/Docs/Buildings/AUDIT_REPORT.md

Usage:
  python3 tools/validate_buildings.py
  python3 tools/validate_buildings.py --no-write
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

GUID_RE = re.compile(r"^guid:\s*([0-9a-fA-F]{32})\s*$", re.M)
GUID_REF_RE = re.compile(r"guid:\s*([0-9a-fA-F]{32})")
BUILTIN_GUID_PREFIX = "0000000000000000"
YAML_EXTS = {".prefab", ".unity", ".asset", ".mat", ".controller", ".overrideController"}
TEXT_REF_EXTS = YAML_EXTS | {".json", ".cs", ".py", ".md", ".txt"}
USED_BY_CAP = 24
DOCS_PREFIX = "Assets/_Project/Docs/Buildings/"
PACKAGE_REF_LINE_RE = re.compile(r"\b(m_Shader|m_Script)\s*:")

# Paths that belong in the building catalog.
CATALOG_PREFIXES = (
    "Assets/_Project/City/",
    "Assets/_Project/Casino/",
    "Assets/_Project/Art/Prefabs/Storefront/",
    "Assets/_Project/Art/ThirdParty/Quaternius_DowntownCityMegaKit/",
    "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/",
    "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/",
    "Assets/_Project/Art/Realistic/",
    "Assets/_Project/Art/FabioPbrWeathered/",
    "Assets/_Project/Environment/",
    "Assets/_Project/Prefabs/SlotMachine.prefab",
    "Assets/_Project/Interiors/",
    "Assets/_Project/Homes/",
    "Assets/_Project/Landmarks/",
    "Assets/_Project/Scenes/Block01_Play.unity",
    "Assets/StreamingAssets/GabagoolCity/",
)

SKIP_CITY_PREFIXES = (
    "Assets/_Project/City/Prefabs/VegasDressing/",
    "Assets/_Project/City/Meshes/Shared/",
    "Assets/_Project/City/FabioBot18/",
    "Assets/_Project/City/Lighting/",
    "Assets/_Project/City/Textures/",
)

SOURCE_PR_RULES = (
    ("Assets/_Project/Homes/Vegas/", "86", "MeatYourMaker"),
    ("Assets/_Project/Homes/LA/", "79", "MeatYourMaker"),
    ("Assets/_Project/Landmarks/LA/SetA/", "80", "MeatYourMaker"),
    ("Assets/_Project/Landmarks/Vegas/SetB/", "89", "MeatYourMaker"),
    ("Assets/_Project/Interiors/LA/Nightlife/", "85", "Fabio-LA-int-2"),
    ("Assets/_Project/Interiors/LA/Ambience/", "84", "Fabio-LA-int-7"),
    ("Assets/_Project/Interiors/LA/Vegas/", "87", "Fabio-LA-int-6"),
    ("Assets/_Project/Interiors/LA/Restaurant/", "83", "Fabio-LA-int-3"),
    ("Assets/_Project/Interiors/LA/Retail/", "83", "Fabio-LA-int-3"),
    ("Assets/_Project/Interiors/LA/Bank/", "78", "Fabio-LA-int-1"),
    ("Assets/_Project/Interiors/LA/Syndicate/", "78", "Fabio-LA-int-1"),
    ("Assets/_Project/Interiors/LA/Core/", "78", "Fabio-LA-int-1"),
    ("Assets/_Project/Interiors/LA/", "78", "Fabio-LA-int-1"),
    ("Assets/_Project/Interiors/Prefabs/", "40", "Fabio-bot-10"),
    ("Assets/_Project/Interiors/Materials/", "40", "Fabio-bot-10"),
    ("Assets/_Project/City/FabioBot15/", "50", "Fabio-bot-15"),
    ("Assets/_Project/City/Runtime/FabioBot15/", "50", "Fabio-bot-15"),
    ("Assets/_Project/City/FabioBot16/", "52", "Fabio-bot-16"),
    ("Assets/_Project/City/FabioBot17/", "57", "Fabio-bot-17"),
    ("Assets/_Project/City/Runtime/FabioBot17/", "57", "Fabio-bot-17"),
    ("Assets/_Project/City/Runtime/FabioBot11_Facade/", "55", "Fabio-bot-11"),
    ("Assets/_Project/City/Meshes/RooftopProps/", "49", "Fabio-bot-12"),
    ("Assets/_Project/City/Runtime/RooftopProps/", "49", "Fabio-bot-12"),
    ("Assets/_Project/City/Vegas/Vegas_R02/", "42-48", "city pipeline"),
    ("Assets/_Project/City/Vegas/Vegas_R01/", "14-30", "city pipeline"),
    ("Assets/_Project/City/Vegas/Vegas_R00/", "13", "city pipeline"),
    ("Assets/_Project/City/Prefabs/Vegas/", "13-48", "city pipeline"),
    ("Assets/_Project/City/Fremont/", "2", "city pipeline"),
    ("Assets/_Project/City/Prefabs/Fremont/", "2", "city pipeline"),
    ("Assets/_Project/City/Meshes/Fremont/", "2", "city pipeline"),
    ("Assets/_Project/Art/Prefabs/Storefront/", "10", "art library"),
    ("Assets/_Project/Art/Realistic/", "33", "art/realistic-buildings"),
    ("Assets/_Project/Casino/", "9", "casino"),
    ("Assets/_Project/Prefabs/SlotMachine.prefab", "9", "casino"),
    ("Assets/_Project/Environment/", "1", "Block01"),
    ("Assets/_Project/Scenes/Block01_Play.unity", "1", "Block01"),
)

REGISTRY_PATHS = (
    "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset",
    "Assets/_Project/Interiors/LA/Core/Resources/LAInteriorRegistry.asset",
)

HOMES_CATALOGS = (
    "Assets/_Project/Homes/LA/la_homes_catalog.json",
    "Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json",
)

OPEN_PR_NOTES = (
    "PR #81 LA landmarks Set B was closed without merge. Vegas Set B landed in PR #89 under Landmarks/Vegas/SetB.",
    "PR #82 interior lighting/QA is still open and writes Interiors/LA.",
    "PR #91 Vegas freeway network is open; keep freeway work out of a building-folder move.",
)


def find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for candidate in [cur, *cur.parents]:
        if (candidate / "Assets" / "_Project").is_dir() and (candidate / "ProjectSettings").is_dir():
            return candidate
    raise SystemExit("Could not find Gabagool repo root (Assets/_Project + ProjectSettings).")


def rel(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root).as_posix()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def parse_guid(meta_path: Path) -> str | None:
    match = GUID_RE.search(read_text(meta_path))
    return match.group(1).lower() if match else None


def is_builtin_guid(guid: str) -> bool:
    return guid.startswith(BUILTIN_GUID_PREFIX)


def source_for(path: str) -> tuple[str, str]:
    for prefix, pr, owner in SOURCE_PR_RULES:
        if path == prefix or path.startswith(prefix):
            return pr, owner
    return "", ""


def city_for(path: str) -> str:
    if "/Homes/LA/" in path or "/Landmarks/LA/" in path:
        return "LA-legacy"
    if "/Landmarks/Vegas/" in path:
        return "Vegas"
    if path.startswith("Assets/_Project/Environment/") or path.startswith("Assets/_Project/Scenes/Block01"):
        return "LA-legacy"
    if path.startswith("Assets/_Project/Interiors/Prefabs/"):
        return "Vegas"
    return "Vegas"


def district_for(path: str, used_by: list[str]) -> str:
    p = path.replace("\\", "/")
    name = Path(p).name.lower()
    used = " ".join(used_by)

    if "/Homes/Vegas/" in p:
        if "summerlin" in name:
            return "suburbs"
        if "henderson" in name:
            return "suburbs"
        if "ranch" in name:
            return "Downtown/Fremont"
        return "suburbs"
    if "/Homes/LA/" in p or "/Landmarks/LA/" in p:
        return "LA-legacy"
    if "/Landmarks/Vegas/" in p:
        if "fremont" in name or "neonmuseum" in name or "neon_museum" in name:
            return "Downtown/Fremont"
        if "allegiant" in name:
            return "suburbs"
        return "Strip"
    if "/Interiors/LA/Nightlife/" in p:
        if "fremont" in name:
            return "Downtown/Fremont"
        return "Strip"
    if "/Interiors/LA/Vegas/" in p:
        if "fremont" in name or "pawn" in name:
            return "Downtown/Fremont"
        return "Strip"
    if "/Interiors/LA/Bank/" in p or "/Interiors/LA/Syndicate/" in p:
        return "citywide"
    if "/Interiors/LA/Restaurant/" in p or "/Interiors/LA/Retail/" in p:
        return "citywide"
    if "/Interiors/LA/" in p:
        return "citywide"
    if p.startswith("Assets/_Project/Environment/") or "Block01" in p or p.startswith("Assets/_Project/Interiors/Prefabs/"):
        return "Block01-legacy"
    if "FabioBot15" in p or "downtown" in name:
        return "Downtown/Fremont"
    if "FabioBot16" in p or "commercial_strip" in p:
        return "Strip"
    if "FabioBot17" in p:
        return "suburbs"
    if "/City/Fremont/" in p or "/Prefabs/Fremont/" in p or "/Meshes/Fremont/" in p:
        return "Downtown/Fremont"
    if "Vegas_R00" in p or "Vegas_R00" in used:
        return "Downtown/Fremont"
    if "Vegas_R02" in p or "Vegas_R02" in used:
        return "Strip"
    if "Vegas_R01" in p or "Vegas_R01" in used:
        return "Arts District"
    if "/Art/Prefabs/Storefront/" in p or "DowntownCityMegaKit" in p or "Kenney_MiniShop" in p:
        return "citywide"
    if p.startswith("Assets/_Project/Casino/") or p.endswith("SlotMachine.prefab"):
        return "citywide"
    if "/City/" in p:
        return "citywide"
    return "citywide"


def classify_type(path: str) -> str | None:
    p = path.replace("\\", "/")
    name = Path(p).name
    suffix = Path(p).suffix.lower()

    if any(p.startswith(skip) for skip in SKIP_CITY_PREFIXES):
        if "/VegasDressing/" in p and suffix == ".prefab" and name.startswith("Dress_"):
            return None
        if p.startswith("Assets/_Project/City/Meshes/Shared/"):
            return None
        if p.startswith("Assets/_Project/City/FabioBot18/") or p.startswith("Assets/_Project/City/Lighting/"):
            return None
        if p.startswith("Assets/_Project/City/Textures/"):
            return None

    if not any(p == pref or p.startswith(pref) for pref in CATALOG_PREFIXES):
        return None

    if suffix in {".cs", ".py", ".md", ".asmdef", ".txt"}:
        return None
    if suffix in {".png", ".jpg", ".jpeg", ".tga", ".tif", ".shader", ".wav", ".ogg"}:
        if "Facade" in p or "FabioPbr" in p or "Realistic" in p:
            return "facade-material-source"
        return None

    if suffix == ".unity":
        if "District" in name or name.endswith("_District.unity"):
            return "city-district-scene"
        if "/Cells/" in p or "/Cell_" in name or name.startswith("Fremont_Cell_") or name.startswith("Vegas_R"):
            return "city-cell"
        if "Block01" in name:
            return "legacy-scene"
        if "City_Bootstrap" in name:
            return "city-bootstrap-scene"
        return "scene"

    if suffix == ".prefab":
        if name.startswith("Bld_"):
            return "city-building-prefab"
        if name.startswith("Dress_"):
            return None
        if name.startswith("Building_") and "/Wrappers/" in p:
            return "building-wrapper"
        if name.startswith("Home_"):
            return "home-prefab"
        if name.startswith("LA_") and "/Landmarks/" in p:
            return "landmark-prefab"
        if "/Interiors/" in p:
            return "interior-kit-prefab"
        if "/Art/Prefabs/Storefront/" in p:
            if "Facade" in name or "Building" in name:
                return "storefront-facade"
            return "storefront-part"
        if p.startswith("Assets/_Project/Environment/Prefabs/Building_"):
            return "legacy-block01-building"
        if name == "SlotMachine.prefab":
            return "casino-prop"
        if "/Landmarks/" in p:
            return "landmark-prefab"
        return "building-related-prefab"

    if suffix in {".obj", ".fbx", ".mtl"}:
        if name.startswith("Bld_") or "/Homes/" in p or "/Landmarks/" in p:
            return "building-mesh"
        if "RooftopProps" in p:
            return "rooftop-mesh"
        if "DowntownCityMegaKit" in p or "MiniShop" in p or "HouseInterior" in p:
            return "thirdparty-building-mesh"
        if "/City/Meshes/Fremont/" in p:
            return "building-mesh"
        return None

    if suffix == ".asset":
        if name.endswith("_Kit.asset") or "/Kits/" in p:
            return "interior-kit-asset"
        if "Registry" in name:
            return "interior-registry"
        if "/Homes/" in p and "/Definitions/" in p:
            return "home-definition"
        if "/Landmarks/" in p:
            return "landmark-mesh-asset"
        if "Paytable" in name:
            return "casino-data"
        return None

    if suffix == ".mat":
        if any(k in p for k in ("/City/", "/Homes/", "/Landmarks/", "/Interiors/", "/Casino/", "/Environment/", "Realistic", "FabioPbr", "Storefront")):
            return "building-material"
        return None

    if suffix == ".json":
        if "/City/Data/" in p or "streaming_catalog" in name or name.endswith("_layout.json"):
            return "city-layout-data"
        if any(k in name.lower() for k in ("catalog", "manifest", "landmark", "homes")):
            return "building-catalog-data"
        return None

    return None


def should_scan_refs(path: str) -> bool:
    suffix = Path(path).suffix.lower()
    if suffix not in TEXT_REF_EXTS:
        return False
    if path.endswith(".meta"):
        return False
    return True


def collect_guid_index(root: Path) -> tuple[dict[str, str], dict[str, list[str]], list[str], list[str]]:
    guid_to_asset: dict[str, str] = {}
    guid_to_metas: dict[str, list[str]] = defaultdict(list)
    missing_meta: list[str] = []
    orphan_meta: list[str] = []
    assets_root = root / "Assets"

    for dirpath, dirnames, filenames in os.walk(assets_root):
        dirnames[:] = [d for d in dirnames if d not in {".git"}]
        names = set(filenames)
        dirs = set(dirnames)
        parent = Path(dirpath)

        for dirname in dirnames:
            if dirname + ".meta" not in names:
                missing_meta.append(rel(parent / dirname, root) + "/")

        for filename in filenames:
            full = parent / filename
            if filename.endswith(".meta"):
                target_name = filename[:-5]
                if target_name not in names and target_name not in dirs:
                    orphan_meta.append(rel(full, root))
                guid = parse_guid(full)
                if guid:
                    asset_path = rel(parent / target_name, root)
                    guid_to_metas[guid].append(rel(full, root))
                    guid_to_asset.setdefault(guid, asset_path)
                continue
            if filename.startswith("."):
                continue
            if filename + ".meta" not in names:
                missing_meta.append(rel(full, root))

    streaming = root / "Assets" / "StreamingAssets"
    if streaming.is_dir():
        for dirpath, dirnames, filenames in os.walk(streaming):
            parent = Path(dirpath)
            names = set(filenames)
            for filename in filenames:
                if filename.endswith(".meta") or filename.startswith("."):
                    continue
                if filename + ".meta" not in names:
                    missing_meta.append(rel(parent / filename, root))

    return guid_to_asset, guid_to_metas, missing_meta, orphan_meta


def iter_project_files(root: Path):
    for base in (root / "Assets", root / "Tools", root / "Docs"):
        if not base.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__"}]
            for filename in filenames:
                yield Path(dirpath) / filename


def collect_engine_guids(root: Path, guid_to_asset: dict[str, str]) -> set[str]:
    """GUIDs used by URP/project settings that are not project Assets."""
    found: set[str] = set()
    for folder in (root / "Assets" / "Settings", root / "ProjectSettings"):
        if not folder.exists():
            continue
        for dirpath, _, filenames in os.walk(folder):
            for filename in filenames:
                path = Path(dirpath) / filename
                if path.suffix.lower() not in YAML_EXTS | {".asset"}:
                    continue
                try:
                    text = read_text(path)
                except OSError:
                    continue
                for match in GUID_REF_RE.finditer(text):
                    guid = match.group(1).lower()
                    if not is_builtin_guid(guid) and guid not in guid_to_asset:
                        found.add(guid)
    return found


def scan_references(
    root: Path, guid_to_asset: dict[str, str]
) -> tuple[dict[str, list[str]], dict[str, list[str]], list[dict], list[dict]]:
    """Return guid refs, path refs, broken project refs, and package shader/script refs."""
    guid_refs: dict[str, list[str]] = defaultdict(list)
    path_refs: dict[str, list[str]] = defaultdict(list)
    broken: list[dict] = []
    package_refs: list[dict] = []
    asset_paths = set(guid_to_asset.values())
    package_guids = collect_engine_guids(root, guid_to_asset)

    path_mention_re = re.compile(r"Assets/_Project/[A-Za-z0-9_./\-]+")

    for file_path in iter_project_files(root):
        rel_path = rel(file_path, root)
        if rel_path.startswith(DOCS_PREFIX):
            continue
        if not should_scan_refs(rel_path):
            continue
        try:
            text = read_text(file_path)
        except OSError:
            continue

        suffix = file_path.suffix.lower()
        if suffix in YAML_EXTS or suffix in {".json", ".cs", ".py"}:
            seen_ok = set()
            seen_missing = set()
            for line in text.splitlines():
                for match in GUID_REF_RE.finditer(line):
                    guid = match.group(1).lower()
                    if is_builtin_guid(guid):
                        continue
                    if guid in guid_to_asset:
                        if guid in seen_ok:
                            continue
                        seen_ok.add(guid)
                        target = guid_to_asset[guid]
                        if target != rel_path:
                            guid_refs[guid].append(rel_path)
                    elif suffix in YAML_EXTS:
                        if guid in seen_missing:
                            continue
                        seen_missing.add(guid)
                        record = {"from": rel_path, "guid": guid, "line": line.strip()[:200]}
                        if PACKAGE_REF_LINE_RE.search(line) or guid in package_guids:
                            package_refs.append(record)
                        else:
                            broken.append(record)

        if suffix in {".json", ".cs", ".py", ".md", ".txt"}:
            for mention in set(path_mention_re.findall(text)):
                mention = mention.rstrip(".,);:\"'")
                if mention != rel_path and (mention in asset_paths or (root / mention).exists()):
                    path_refs[mention].append(rel_path)

    return guid_refs, path_refs, broken, package_refs


def file_sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def yaml_fingerprint(path: Path) -> str:
    text = read_text(path)
    text = GUID_REF_RE.sub("guid: GUID", text)
    text = re.sub(r"&[0-9]+", "&ID", text)
    text = re.sub(r"fileID: [0-9\-]+", "fileID: ID", text)
    return hashlib.sha1(text.encode("utf-8", errors="replace")).hexdigest()


def load_registry_guids(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [g.lower() for g in GUID_REF_RE.findall(read_text(path))]


def parse_enum_values(path: Path) -> list[tuple[str, int]]:
    if not path.is_file():
        return []
    text = read_text(path)
    values = []
    for match in re.finditer(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)\s*,?\s*$", text, re.M):
        values.append((match.group(1), int(match.group(2))))
    return values


def collect_catalog_assets(root: Path, guid_to_asset: dict[str, str]) -> list[dict]:
    asset_to_guid = {path: guid for guid, path in guid_to_asset.items()}
    records = []
    for dirpath, dirnames, filenames in os.walk(root / "Assets"):
        dirnames[:] = [d for d in dirnames if d not in {".git"}]
        for filename in filenames:
            if filename.endswith(".meta"):
                continue
            full = Path(dirpath) / filename
            path = rel(full, root)
            kind = classify_type(path)
            if not kind:
                continue
            pr, owner = source_for(path)
            records.append(
                {
                    "path": path,
                    "guid": asset_to_guid.get(path, ""),
                    "type": kind,
                    "district": "",
                    "city": city_for(path),
                    "source_pr": pr,
                    "owner": owner,
                    "used_by": [],
                    "used_by_count": 0,
                }
            )
    records.sort(key=lambda item: item["path"])
    return records


def attach_usage(records: list[dict], guid_refs: dict[str, list[str]], path_refs: dict[str, list[str]]) -> None:
    for rec in records:
        refs = []
        if rec["guid"]:
            refs.extend(guid_refs.get(rec["guid"], []))
        refs.extend(path_refs.get(rec["path"], []))
        # Unique, stable
        uniq = sorted(set(refs))
        rec["used_by_count"] = len(uniq)
        rec["used_by"] = uniq[:USED_BY_CAP]
        rec["district"] = district_for(rec["path"], uniq)


def find_duplicates(root: Path, records: list[dict]) -> dict:
    by_name: dict[str, list[str]] = defaultdict(list)
    by_hash: dict[str, list[str]] = defaultdict(list)
    prefab_records = [r for r in records if r["path"].endswith(".prefab")]

    for rec in prefab_records:
        by_name[Path(rec["path"]).name].append(rec["path"])

    identical = []
    near = []
    for name, paths in sorted(by_name.items()):
        if len(paths) < 2:
            continue
        hashes = {}
        for path in paths:
            hashes[path] = file_sha1(root / path)
        groups: dict[str, list[str]] = defaultdict(list)
        for path, digest in hashes.items():
            groups[digest].append(path)
        same = [group for group in groups.values() if len(group) > 1]
        if same:
            identical.append({"name": name, "paths": paths, "identical_groups": same})
        else:
            near.append({"name": name, "paths": paths, "reason": "same filename, different content"})

    # Near-duplicates: Fremont vs Vegas same Bld_* stem, already covered by name.
    # Also fingerprint interior kits that share structure after GUID strip.
    kit_prints: dict[str, list[str]] = defaultdict(list)
    for rec in prefab_records:
        if rec["type"] != "interior-kit-prefab":
            continue
        kit_prints[yaml_fingerprint(root / rec["path"])].append(rec["path"])
    kit_identical = [paths for paths in kit_prints.values() if len(paths) > 1]

    return {
        "same_filename": near + identical,
        "identical_prefabs": identical,
        "identical_interior_kits": kit_identical,
    }


def find_orphans(records: list[dict]) -> list[dict]:
    orphans = []
    interesting = {
        "city-building-prefab",
        "home-prefab",
        "landmark-prefab",
        "interior-kit-prefab",
        "storefront-facade",
        "storefront-part",
        "legacy-block01-building",
        "building-wrapper",
        "casino-prop",
        "interior-kit-asset",
        "home-definition",
    }
    for rec in records:
        if rec["type"] not in interesting:
            continue
        if rec["used_by_count"] == 0:
            orphans.append(rec)
    return orphans


def la_leftovers(records: list[dict]) -> list[dict]:
    leftovers = []
    for rec in records:
        if rec["city"] != "LA-legacy":
            continue
        vegas_users = [
            ref
            for ref in rec["used_by"]
            if "/City/Vegas/" in ref or "/Homes/Vegas/" in ref or "Vegas_" in ref
        ]
        leftovers.append(
            {
                "path": rec["path"],
                "type": rec["type"],
                "used_by_count": rec["used_by_count"],
                "used_by_vegas": vegas_users,
                "note": "LA-legacy content; Vegas homes reuse Homes/LA/Core scripts by name.",
            }
        )
    return leftovers


def naming_issues(records: list[dict]) -> list[str]:
    issues = []
    la_named_vegas = [
        r["path"]
        for r in records
        if r["city"] == "Vegas" and ("/Interiors/LA/" in r["path"] or Path(r["path"]).name.startswith("LA_"))
        and r["type"] in {"interior-kit-prefab", "interior-kit-asset", "interior-registry"}
    ]
    if la_named_vegas:
        issues.append(
            f"{len(la_named_vegas)} Vegas interior assets still live under Interiors/LA or use the LA_ prefix."
        )
    lv_sig = [r["path"] for r in records if Path(r["path"]).name.startswith("LV_Sig_")]
    la_kit = [r["path"] for r in records if Path(r["path"]).name.startswith("LA_") and "/Interiors/LA/" in r["path"]]
    if lv_sig and la_kit:
        issues.append(
            f"Interior kit prefixes are mixed: {len(la_kit)} LA_* kits and {len(lv_sig)} LV_Sig_* kits."
        )
    fremont_legacy = [r for r in records if "/Prefabs/Fremont/" in r["path"] and r["type"] == "city-building-prefab"]
    vegas_city = [r for r in records if "/Prefabs/Vegas/" in r["path"] and r["type"] == "city-building-prefab"]
    if fremont_legacy and vegas_city:
        issues.append(
            f"Downtown buildings exist in both City/Prefabs/Fremont ({len(fremont_legacy)}) and City/Prefabs/Vegas ({len(vegas_city)})."
        )
    sector_layouts = set()
    for rec in records:
        if "/Vegas_R01/Sectors/" in rec["path"] and rec["type"] == "city-building-prefab":
            parts = rec["path"].split("/")
            # .../Sectors/sXX[/Buildings|Prefabs]/file
            try:
                idx = parts.index("Sectors")
                sector_layouts.add("/".join(parts[idx + 1 : -1]))
            except ValueError:
                pass
    if len(sector_layouts) > 1:
        issues.append(
            "Ring 1 sector folders are inconsistent: " + ", ".join(sorted(sector_layouts))
        )
    return issues


def registry_audit(root: Path, guid_to_asset: dict[str, str], records: list[dict]) -> dict:
    report = {"copies": [], "identical_copies": None, "missing_kit_guids": [], "unregistered_kits": [], "enum": []}
    texts = []
    for rel_path in REGISTRY_PATHS:
        path = root / rel_path
        guids = load_registry_guids(path)
        kit_guids = [g for g in guids if guid_to_asset.get(g, "").endswith(".asset") or g in guid_to_asset]
        missing = [g for g in guids if g not in guid_to_asset and not is_builtin_guid(g)]
        report["copies"].append(
            {
                "path": rel_path,
                "exists": path.is_file(),
                "guid_refs": len(guids),
                "missing_guids": missing,
            }
        )
        texts.append(read_text(path) if path.is_file() else "")
        report["missing_kit_guids"].extend({"registry": rel_path, "guid": g} for g in missing)

    if len(texts) == 2:
        report["identical_copies"] = texts[0] == texts[1] and bool(texts[0])

    registered = set()
    for rel_path in REGISTRY_PATHS:
        registered.update(load_registry_guids(root / rel_path))

    kit_assets = [r for r in records if r["type"] == "interior-kit-asset"]
    for rec in kit_assets:
        if rec["guid"] and rec["guid"] not in registered:
            report["unregistered_kits"].append(rec["path"])

    enum_path = root / "Assets/_Project/Interiors/LA/Core/LAInteriorCategory.cs"
    values = parse_enum_values(enum_path)
    report["enum"] = [{"name": name, "value": value} for name, value in values]
    ints = [value for _, value in values]
    report["enum_duplicate_values"] = [v for v, c in Counter(ints).items() if c > 1]
    report["enum_gaps"] = [i for i in range(min(ints), max(ints) + 1) if i not in ints] if ints else []
    expected_tail = ["Casino", "Showroom", "Buffet", "WeddingChapel", "PawnShop"]
    names = [name for name, _ in values]
    report["enum_has_vegas_signature"] = all(name in names for name in expected_tail)
    return report


def homes_catalog_audit(root: Path) -> dict:
    result = {"catalogs": []}
    for rel_path in HOMES_CATALOGS:
        path = root / rel_path
        entry = {"path": rel_path, "exists": path.is_file(), "missing_prefabs": [], "notes": []}
        if not path.is_file():
            result["catalogs"].append(entry)
            continue
        data = json.loads(read_text(path))
        prefab_root = (
            data.get("placement", {}).get("prefabRoot")
            or data.get("prefabRoot")
            or ""
        )
        styles = data.get("styles", {})
        names = []
        if isinstance(styles, dict):
            for style in styles.values():
                if isinstance(style, dict):
                    names.extend(style.get("prefabs") or [])
        for name in names:
            prefab = f"{prefab_root.rstrip('/')}/{name}.prefab" if prefab_root else name
            if prefab_root and not (root / prefab).is_file():
                entry["missing_prefabs"].append(prefab)
        set_b = data.get("setB")
        if isinstance(set_b, dict):
            folder = set_b.get("ownerFolder")
            if folder and not (root / folder).exists():
                entry["notes"].append(f"Catalog points at missing folder {folder}")
        result["catalogs"].append(entry)
    return result


def scripts_notes(root: Path) -> list[str]:
    notes = []
    scripts = root / "Assets/_Project/Scripts"
    hits = []
    needles = (
        "Building_01",
        "Building_02",
        "Building_03",
        "Building_04",
        "Block01_Play",
        "LAInterior",
        "Homes/LA",
        "Landmarks/LA",
        "Landmarks/Vegas",
        "Interiors/LA",
        "Interiors/LA",
        "Prefabs/Fremont",
        "Vegas_R00",
    )
    for dirpath, _, filenames in os.walk(scripts):
        for filename in filenames:
            if not filename.endswith(".cs"):
                continue
            path = Path(dirpath) / filename
            text = read_text(path)
            found = [n for n in needles if n in text]
            if found:
                hits.append((rel(path, root), found))
    if hits:
        notes.append(
            "Kota-owned Scripts still mention Block01 buildings, city boot, or LA interior names. "
            "This PR does not edit Assets/_Project/Scripts/. Diffs belong in a Kota change."
        )
        for path, found in hits:
            notes.append(f"{path}: {', '.join(found)}")
    return notes


def summarize(records: list[dict]) -> dict:
    by_type = Counter(r["type"] for r in records)
    by_district = Counter(r["district"] for r in records)
    by_city = Counter(r["city"] for r in records)
    by_type_district = Counter((r["type"], r["district"]) for r in records)
    return {
        "total": len(records),
        "by_type": dict(sorted(by_type.items())),
        "by_district": dict(sorted(by_district.items())),
        "by_city": dict(sorted(by_city.items())),
        "by_type_district": {
            f"{kind} | {district}": count
            for (kind, district), count in sorted(by_type_district.items())
        },
    }


def write_audit_report(path: Path, payload: dict) -> None:
    lines = []
    lines.append("# Building content audit")
    lines.append("")
    lines.append(f"Generated: {payload['generated_at']}")
    lines.append(f"Repo HEAD: `{payload['git_head']}`")
    lines.append("")
    lines.append("This report is produced by `python3 tools/validate_buildings.py`. It does not open Unity.")
    lines.append("")
    lines.append("## Inventory counts")
    lines.append("")
    lines.append(f"Catalogued assets: **{payload['summary']['total']}**")
    lines.append("")
    lines.append("### By type")
    lines.append("")
    lines.append("| Type | Count |")
    lines.append("| --- | ---: |")
    for key, value in payload["summary"]["by_type"].items():
        lines.append(f"| `{key}` | {value} |")
    lines.append("")
    lines.append("### By district")
    lines.append("")
    lines.append("| District | Count |")
    lines.append("| --- | ---: |")
    for key, value in payload["summary"]["by_district"].items():
        lines.append(f"| {key} | {value} |")
    lines.append("")
    lines.append("### By city tag")
    lines.append("")
    lines.append("| City | Count |")
    lines.append("| --- | ---: |")
    for key, value in payload["summary"]["by_city"].items():
        lines.append(f"| {key} | {value} |")
    lines.append("")

    findings = payload["findings"]
    lines.append("## Top findings")
    lines.append("")
    for item in findings["top"]:
        lines.append(f"- {item}")
    lines.append("")

    lines.append("## Duplicate and near-duplicate prefabs")
    lines.append("")
    dups = findings["duplicates"]["same_filename"]
    lines.append(f"Same-filename prefab groups: **{len(dups)}**")
    lines.append("")
    for group in dups[:80]:
        lines.append(f"- `{group['name']}`")
        for p in group["paths"]:
            lines.append(f"  - `{p}`")
        if group.get("reason"):
            lines.append(f"  - {group['reason']}")
        if group.get("identical_groups"):
            lines.append("  - identical content groups present")
    if len(dups) > 80:
        lines.append(f"- … {len(dups) - 80} more groups listed in the JSON catalog audit payload")
    lines.append("")

    lines.append("## Orphaned building prefabs")
    lines.append("")
    orphans = findings["orphans"]
    lines.append(f"Prefabs/kits with no GUID or path references: **{len(orphans)}**")
    lines.append("")
    by_type = Counter(o["type"] for o in orphans)
    for key, value in sorted(by_type.items()):
        lines.append(f"- `{key}`: {value}")
    lines.append("")
    for rec in orphans[:120]:
        lines.append(f"- `{rec['path']}` ({rec['type']}, {rec['city']})")
    if len(orphans) > 120:
        lines.append(f"- … {len(orphans) - 120} more")
    lines.append("")

    lines.append("## Broken GUID references")
    lines.append("")
    broken = findings["broken_refs"]
    lines.append(f"Project YAML refs whose GUID has no Assets .meta: **{len(broken)}**")
    lines.append("")
    for item in broken[:80]:
        lines.append(f"- `{item['from']}` → `{item['guid']}`")
    if len(broken) > 80:
        lines.append(f"- … {len(broken) - 80} more")
    if not broken:
        lines.append("- None. Building prefabs, kits, homes, landmarks, and city cells resolve against project .meta GUIDs.")
    lines.append("")
    package_refs = findings.get("package_refs", [])
    package_guids = sorted({item["guid"] for item in package_refs})
    lines.append(
        f"Unity package shader/script GUIDs with no Assets .meta: **{len(package_guids)}** unique, "
        f"**{len(package_refs)}** files/lines. These are URP/Cinemachine/package assets, not missing project files."
    )
    for guid in package_guids[:40]:
        sample = next(item["from"] for item in package_refs if item["guid"] == guid)
        lines.append(f"- `{guid}` e.g. `{sample}`")
    if len(package_guids) > 40:
        lines.append(f"- … {len(package_guids) - 40} more package GUIDs")
    lines.append("")

    lines.append("## Missing and duplicate .meta GUIDs")
    lines.append("")
    lines.append(f"Missing .meta files: **{len(findings['missing_meta'])}**")
    for item in findings["missing_meta"]:
        lines.append(f"- `{item}`")
    lines.append("")
    lines.append(f"Orphan .meta files (target missing): **{len(findings['orphan_meta'])}**")
    for item in findings["orphan_meta"]:
        lines.append(f"- `{item}`")
    lines.append("")
    lines.append(f"Duplicate GUIDs: **{len(findings['duplicate_guids'])}**")
    for guid, metas in findings["duplicate_guids"].items():
        lines.append(f"- `{guid}`")
        for meta in metas:
            lines.append(f"  - `{meta}`")
    lines.append("")

    lines.append("## Naming inconsistencies")
    lines.append("")
    for item in findings["naming"]:
        lines.append(f"- {item}")
    lines.append("")

    lines.append("## LA-legacy content not used by the Vegas map")
    lines.append("")
    leftovers = findings["la_leftovers"]
    unused = [x for x in leftovers if x["used_by_count"] == 0 or not x["used_by_vegas"]]
    lines.append(f"LA-legacy catalogued assets: **{len(leftovers)}**. With no Vegas scene/home use: **{len(unused)}**.")
    lines.append("")
    shown = 0
    for item in leftovers:
        if item["type"] not in {"home-prefab", "landmark-prefab", "legacy-block01-building", "legacy-scene"}:
            continue
        lines.append(
            f"- `{item['path']}` used_by={item['used_by_count']} vegas_refs={len(item['used_by_vegas'])}"
        )
        shown += 1
    if shown == 0:
        lines.append("- No LA-legacy hero prefabs found.")
    lines.append("")

    lines.append("## Shared registry conflicts")
    lines.append("")
    reg = findings["registry"]
    lines.append(f"Registry copies identical: **{reg['identical_copies']}**")
    for copy in reg["copies"]:
        lines.append(
            f"- `{copy['path']}` exists={copy['exists']} guid_refs={copy['guid_refs']} missing={len(copy['missing_guids'])}"
        )
    lines.append(f"Unregistered interior kit assets: **{len(reg['unregistered_kits'])}**")
    for item in reg["unregistered_kits"]:
        lines.append(f"- `{item}`")
    lines.append("")
    lines.append("LAInteriorCategory values:")
    for item in reg["enum"]:
        lines.append(f"- {item['name']} = {item['value']}")
    lines.append(f"Vegas signature enum members present: **{reg['enum_has_vegas_signature']}**")
    if reg["enum_duplicate_values"]:
        lines.append(f"Duplicate enum values: {reg['enum_duplicate_values']}")
    if reg["enum_gaps"]:
        lines.append(f"Enum gaps: {reg['enum_gaps']}")
    lines.append("")
    lines.append("Homes catalogs:")
    for cat in findings["homes"]["catalogs"]:
        lines.append(f"- `{cat['path']}` exists={cat['exists']} missing_prefabs={len(cat['missing_prefabs'])}")
        for note in cat["notes"]:
            lines.append(f"  - {note}")
        for missing in cat["missing_prefabs"]:
            lines.append(f"  - missing `{missing}`")
    lines.append("")

    lines.append("## Scripts notes (read-only)")
    lines.append("")
    lines.append("Assets/_Project/Scripts/ is owned by Kota. This audit only records mentions.")
    lines.append("")
    for note in findings["scripts_notes"]:
        lines.append(f"- {note}")
    lines.append("")

    lines.append("## Open PRs that still touch building folders")
    lines.append("")
    for note in OPEN_PR_NOTES:
        lines.append(f"- {note}")
    lines.append("")

    lines.append("## Safe fixes applied in this PR")
    lines.append("")
    if payload.get("safe_fixes"):
        for item in payload["safe_fixes"]:
            lines.append(f"- {item}")
    else:
        lines.append("- None recorded in this run. Re-run after adding missing .meta files.")
    lines.append("")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def git_head(root: Path) -> str:
    head = root / ".git" / "HEAD"
    if not head.is_file():
        return ""
    text = head.read_text(encoding="utf-8").strip()
    if text.startswith("ref:"):
        ref = text.split(" ", 1)[1].strip()
        ref_path = root / ".git" / ref
        if ref_path.is_file():
            return ref_path.read_text(encoding="utf-8").strip()
    return text


def build_top_findings(findings: dict) -> list[str]:
    top = []
    dups = findings["duplicates"]["same_filename"]
    if dups:
        top.append(f"{len(dups)} prefab filenames exist in more than one folder (Fremont vs Vegas downtown copies are the largest set).")
    orphans = findings["orphans"]
    if orphans:
        top.append(f"{len(orphans)} building prefabs/kits have no GUID or path references.")
    if findings["broken_refs"]:
        top.append(f"{len(findings['broken_refs'])} broken GUID references in YAML assets.")
    else:
        top.append("No broken project GUID references found in scanned YAML assets.")
    package_guids = sorted({item["guid"] for item in findings.get("package_refs", [])})
    if package_guids:
        top.append(
            f"{len(package_guids)} Unity package shader/script GUIDs are referenced "
            "(URP Lit, Volume components, and similar). Those packages are not vendored under Assets/, "
            "so they are listed separately from broken project refs."
        )
    if findings["missing_meta"]:
        top.append(f"{len(findings['missing_meta'])} assets or folders are missing .meta files.")
    if findings["orphan_meta"]:
        top.append(f"{len(findings['orphan_meta'])} .meta files have no matching asset or folder.")
    if findings["duplicate_guids"]:
        top.append(f"{len(findings['duplicate_guids'])} GUIDs are shared by more than one .meta.")
    else:
        top.append("No duplicate .meta GUIDs.")
    la = [x for x in findings["la_leftovers"] if x["type"] in {"home-prefab", "landmark-prefab"}]
    if la:
        top.append(f"{len(la)} LA-legacy home/landmark prefabs are catalogued and are not placed on the Vegas map.")
    if findings["registry"]["identical_copies"] is False:
        top.append("LAInteriorRegistry.asset copies differ between Core/ and Core/Resources/.")
    elif findings["registry"]["identical_copies"]:
        top.append("The two LAInteriorRegistry.asset copies currently match.")
    if findings["registry"]["unregistered_kits"]:
        top.append(f"{len(findings['registry']['unregistered_kits'])} interior kit assets are missing from the registry.")
    for issue in findings["naming"]:
        top.append(issue)
    return top


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Gabagool building content.")
    parser.add_argument("--repo", type=Path, default=None, help="Repo root (default: auto-detect)")
    parser.add_argument("--no-write", action="store_true", help="Print only; do not write catalog/report")
    args = parser.parse_args(argv)

    root = find_repo_root(args.repo or Path(__file__).resolve().parent)
    docs = root / "Assets/_Project/Docs/Buildings"
    catalog_path = docs / "building_catalog.json"
    report_path = docs / "AUDIT_REPORT.md"

    guid_to_asset, guid_to_metas, missing_meta, orphan_meta = collect_guid_index(root)
    duplicate_guids = {g: metas for g, metas in guid_to_metas.items() if len(metas) > 1}

    records = collect_catalog_assets(root, guid_to_asset)
    guid_refs, path_refs, broken, package_refs = scan_references(root, guid_to_asset)

    # Keep broken refs that originate from building-related YAML or point at missing building GUIDs.
    building_paths = {r["path"] for r in records}
    def is_building_source(path: str) -> bool:
        return (
            path in building_paths
            or path.startswith("Assets/_Project/City/")
            or path.startswith("Assets/_Project/Interiors/")
            or path.startswith("Assets/_Project/Homes/")
            or path.startswith("Assets/_Project/Landmarks/")
            or path.startswith("Assets/_Project/Environment/")
            or path.startswith("Assets/_Project/Art/Prefabs/Storefront/")
            or path.startswith("Assets/_Project/Casino/")
            or path == "Assets/_Project/Scenes/Block01_Play.unity"
        )

    broken_building = [item for item in broken if is_building_source(item["from"])]
    package_refs = [item for item in package_refs if is_building_source(item["from"])]

    attach_usage(records, guid_refs, path_refs)
    summary = summarize(records)
    duplicates = find_duplicates(root, records)
    orphans = find_orphans(records)
    leftovers = la_leftovers(records)
    naming = naming_issues(records)
    registry = registry_audit(root, guid_to_asset, records)
    homes = homes_catalog_audit(root)
    script_notes = scripts_notes(root)

    findings = {
        "duplicates": duplicates,
        "orphans": [
            {"path": r["path"], "type": r["type"], "city": r["city"], "district": r["district"]}
            for r in orphans
        ],
        "broken_refs": broken_building,
        "package_refs": package_refs,
        "missing_meta": sorted(set(missing_meta)),
        "orphan_meta": sorted(set(orphan_meta)),
        "duplicate_guids": duplicate_guids,
        "naming": naming,
        "la_leftovers": leftovers,
        "registry": registry,
        "homes": homes,
        "scripts_notes": script_notes,
    }
    findings["top"] = build_top_findings(findings)

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    catalog = {
        "generated_at": generated_at,
        "git_head": git_head(root),
        "summary": summary,
        "open_prs": {
            "held_or_closed": [81],
            "in_flight_interiors": [82],
            "other_open": [91],
        },
        "assets": records,
        "audit": {
            "duplicate_filename_groups": len(duplicates["same_filename"]),
            "orphan_count": len(orphans),
            "broken_ref_count": len(broken_building),
            "package_ref_guid_count": len({item["guid"] for item in package_refs}),
            "missing_meta_count": len(findings["missing_meta"]),
            "orphan_meta_count": len(findings["orphan_meta"]),
            "duplicate_guid_count": len(duplicate_guids),
        },
    }

    payload = {
        "generated_at": generated_at,
        "git_head": catalog["git_head"],
        "summary": summary,
        "findings": findings,
        "safe_fixes": [],
    }

    print("Gabagool building audit")
    print(f"  catalogued assets: {summary['total']}")
    print("  by type:")
    for key, value in summary["by_type"].items():
        print(f"    {key}: {value}")
    print("  by district:")
    for key, value in summary["by_district"].items():
        print(f"    {key}: {value}")
    print("  findings:")
    for item in findings["top"]:
        print(f"    - {item}")

    if not args.no_write:
        docs.mkdir(parents=True, exist_ok=True)
        catalog_path.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
        write_audit_report(report_path, payload)
        print(f"  wrote {rel(catalog_path, root)}")
        print(f"  wrote {rel(report_path, root)}")

    # Non-zero only for hard integrity failures.
    hard = bool(duplicate_guids or broken_building)
    return 1 if hard else 0


def write_safe_fixes(report_path: Path, notes: list[str]) -> None:
    if not report_path.is_file() or not notes:
        return
    text = report_path.read_text(encoding="utf-8")
    block = "## Safe fixes applied in this PR\n\n" + "\n".join(f"- {n}" for n in notes) + "\n"
    if "## Safe fixes applied in this PR" in text:
        pre, _, rest = text.partition("## Safe fixes applied in this PR")
        # drop old section through EOF or next heading
        remainder = rest.split("\n## ", 1)
        tail = ("\n## " + remainder[1]) if len(remainder) == 2 else "\n"
        text = pre + block + tail
    else:
        text = text.rstrip() + "\n\n" + block
    report_path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
