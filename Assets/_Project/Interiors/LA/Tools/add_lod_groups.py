#!/usr/bin/env python3
"""Attach LODGroup components to prop roots that already have LOD0/LOD1 children."""
from __future__ import annotations

import os
import re
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
LA = os.path.join(ROOT, "Assets", "_Project", "Interiors", "LA")
NS = uuid.UUID("c0ffee00-1a04-4b04-9e04-0ff1ce4a1a04")


def fid(seed: str) -> int:
    n = uuid.uuid5(NS, seed).int % (10**15)
    return n if n > 100000 else n + 100000


def patch(path: str) -> int:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if "LODGroup:" in text:
        return 0
    blocks = re.split(r"(?=^--- )", text, flags=re.M)
    # Map GameObject fileID -> name, components, and transform fileID
    gos = {}
    transforms = {}
    renderers_by_go = {}
    for block in blocks:
        m = re.match(r"--- !u!(\d+) &(\d+)", block)
        if not m:
            continue
        kind, id_ = int(m.group(1)), int(m.group(2))
        if kind == 1:
            name = re.search(r"m_Name: (.*)", block)
            comps = [int(x) for x in re.findall(r"component: \{fileID: (\d+)\}", block)]
            gos[id_] = {"name": name.group(1).strip() if name else "", "comps": comps, "block_idx": None}
        elif kind == 4:
            go = int(re.search(r"m_GameObject: \{fileID: (\d+)\}", block).group(1))
            children = [int(x) for x in re.findall(r"- \{fileID: (\d+)\}", block.split("m_Children:")[-1].split("m_Father:")[0])]
            transforms[id_] = {"go": go, "children": children}
        elif kind == 23:
            go = int(re.search(r"m_GameObject: \{fileID: (\d+)\}", block).group(1))
            renderers_by_go.setdefault(go, []).append(id_)

    tr_to_go = {tr: info["go"] for tr, info in transforms.items()}
    go_to_tr = {info["go"]: tr for tr, info in transforms.items()}

    additions = []
    patched = 0
    new_blocks = []
    for block in blocks:
        m = re.match(r"--- !u!1 &(\d+)", block)
        if not m:
            new_blocks.append(block)
            continue
        go = int(m.group(1))
        info = gos.get(go)
        if not info:
            new_blocks.append(block)
            continue
        tr = go_to_tr.get(go)
        if tr is None:
            new_blocks.append(block)
            continue
        child_gos = []
        for child_tr in transforms[tr]["children"]:
            cg = tr_to_go.get(child_tr)
            if cg is not None:
                child_gos.append(cg)
        names = {gos[cg]["name"]: cg for cg in child_gos if cg in gos}
        if "LOD0" not in names or "LOD1" not in names:
            new_blocks.append(block)
            continue
        lod_id = fid(path + f"/lod/{go}")
        # Collect renderers under LOD0 / LOD1
        def rends(root_go):
            out = []
            stack = [root_go]
            seen = set()
            while stack:
                g = stack.pop()
                if g in seen:
                    continue
                seen.add(g)
                out.extend(renderers_by_go.get(g, []))
                t = go_to_tr.get(g)
                if t is None:
                    continue
                for ctr in transforms[t]["children"]:
                    cg = tr_to_go.get(ctr)
                    if cg is not None:
                        stack.append(cg)
            return out
        r0 = rends(names["LOD0"])
        r1 = rends(names["LOD1"])
        r2 = rends(names["LOD2"]) if "LOD2" in names else []
        if not r0 or not r1:
            new_blocks.append(block)
            continue
        # Insert component reference
        block = block.replace(
            "  m_Layer: 0\n",
            f"  - component: {{fileID: {lod_id}}}\n  m_Layer: 0\n",
            1,
        )
        new_blocks.append(block)
        lod_yaml = f"""--- !u!205 &{lod_id}
LODGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalReferencePoint: {{x: 0, y: 0, z: 0}}
  m_Size: 2
  m_FadeMode: 1
  m_AnimateCrossFading: 1
  m_LastLODIsBillboard: 0
  m_LODs:
  - screenRelativeHeight: 0.35
    fadeTransitionWidth: 0.2
    renderers:
"""
        for r in r0:
            lod_yaml += f"    - renderer: {{fileID: {r}}}\n"
        lod_yaml += """  - screenRelativeHeight: 0.08
    fadeTransitionWidth: 0.2
    renderers:
"""
        for r in r1:
            lod_yaml += f"    - renderer: {{fileID: {r}}}\n"
        if r2:
            lod_yaml += """  - screenRelativeHeight: 0.02
    fadeTransitionWidth: 0.15
    renderers:
"""
            for r in r2:
                lod_yaml += f"    - renderer: {{fileID: {r}}}\n"
        lod_yaml += "  m_Enabled: 1\n"
        additions.append(lod_yaml)
        patched += 1

    # Activate LOD1 objects so LODGroup can swap them.
    out = "".join(new_blocks) + "".join(additions)
    out = re.sub(
        r"(m_Name: LOD1\n(?:.*\n){0,6}?  m_IsActive: )0",
        r"\g<1>1",
        out,
    )
    out = re.sub(
        r"(m_Name: LOD2\n(?:.*\n){0,6}?  m_IsActive: )0",
        r"\g<1>1",
        out,
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    return patched


def main() -> None:
    total = 0
    for folder in (
        os.path.join(LA, "Office", "Prefabs"),
        os.path.join(LA, "Warehouse", "Prefabs"),
    ):
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".prefab"):
                n = patch(os.path.join(folder, fn))
                total += n
                print(fn, n)
    print("LODGroups", total)


if __name__ == "__main__":
    main()
