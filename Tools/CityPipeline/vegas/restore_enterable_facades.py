#!/usr/bin/env python3
"""Restore enterable prefab wall materials and UpperFacade visibility.

Keeps the current prefab transforms from the road-clearance and overlap fixes.
Only wall material GUIDs and UpperFacade renderer enable flags are rewritten.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CITY = ROOT / "Assets/_Project/City"
INTERIOR = "05728632984428c33e69365fdf3b1bea"
CONCRETE = "6c6bd8b6257f0954d93b1bf25aae0252"
PRE47 = "5bcc365e^"
WALL_NAMES = (
    "Wall_Back",
    "Wall_Left",
    "Wall_Right",
    "Wall_Front_Left",
    "Wall_Front_Right",
    "Wall_Front_Header",
    "UpperFacade",
)


def git_show(rev_path: str) -> str | None:
    try:
        return subprocess.check_output(["git", "show", rev_path], cwd=ROOT, text=True, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return None


def pre47_paths() -> set[str]:
    out = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", PRE47, "Assets/_Project/City"],
        cwd=ROOT,
        text=True,
    )
    return {line for line in out.splitlines() if line.endswith(".prefab")}


def renderer_mat(text: str, name: str) -> str | None:
    idx = text.find(f"m_Name: {name}\n")
    if idx < 0:
        return None
    chunk = text[idx : idx + 2200]
    match = re.search(r"m_Materials:\n  - \{fileID: 2100000, guid: ([0-9a-f]+)", chunk)
    return match.group(1) if match else None


def set_named_mat(text: str, name: str, guid: str) -> str:
    idx = text.find(f"m_Name: {name}\n")
    if idx < 0:
        return text
    chunk = text[idx : idx + 2200]
    updated, n = re.subn(
        r"(m_Materials:\n  - \{fileID: 2100000, guid: )[0-9a-f]+",
        rf"\g<1>{guid}",
        chunk,
        count=1,
    )
    if not n:
        return text
    return text[:idx] + updated + text[idx + 2200 :]


def enable_upper(text: str) -> str:
    idx = text.find("m_Name: UpperFacade\n")
    if idx < 0:
        return text
    chunk = text[idx : idx + 2500]
    updated, n = re.subn(
        r"(MeshRenderer:\n(?:.*\n){0,12}?  m_Enabled: )0",
        r"\g<1>1",
        chunk,
        count=1,
    )
    if not n:
        return text
    return text[:idx] + updated + text[idx + 2500 :]


def historical_wall_guid(rel: str, known: set[str]) -> str:
    if rel in known:
        old = git_show(f"{PRE47}:{rel}")
        if old:
            guid = renderer_mat(old, "Wall_Back") or renderer_mat(old, "UpperFacade")
            if guid and guid != INTERIOR:
                return guid
    return CONCRETE


def restore_prefab(path: Path, known: set[str]) -> bool:
    text = path.read_text()
    if "m_Name: Wall_Back" not in text and "m_Name: UpperFacade" not in text:
        return False
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    wall_guid = historical_wall_guid(rel, known)
    updated = text
    current_wall = renderer_mat(updated, "Wall_Back")
    if current_wall == INTERIOR or (current_wall and current_wall != wall_guid and current_wall == INTERIOR):
        for name in WALL_NAMES:
            if renderer_mat(updated, name) == INTERIOR:
                updated = set_named_mat(updated, name, wall_guid)
    elif current_wall == INTERIOR:
        for name in WALL_NAMES:
            updated = set_named_mat(updated, name, wall_guid)
    if current_wall == INTERIOR:
        for name in WALL_NAMES:
            if f"m_Name: {name}\n" in updated:
                updated = set_named_mat(updated, name, wall_guid)
    baked = "m_Name: LOD0\n" in updated
    if "m_Name: UpperFacade\n" in updated and not baked:
        updated = enable_upper(updated)
        if renderer_mat(updated, "UpperFacade") == INTERIOR:
            updated = set_named_mat(updated, "UpperFacade", wall_guid)
    if updated != text:
        path.write_text(updated)
        return True
    return False


def main() -> int:
    known = pre47_paths()
    changed = 0
    scanned = 0
    for path in sorted(CITY.rglob("Bld_*.prefab")):
        scanned += 1
        if restore_prefab(path, known):
            changed += 1
    print(f"scanned {scanned} prefabs; restored {changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
