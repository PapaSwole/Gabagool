#!/usr/bin/env python3
"""Attach a baked reflection probe and a light-probe group to each kit prefab."""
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


def patch(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if "ReflectionProbe:" in text and "LightProbeGroup:" in text:
        return

    def add_comp(src, go, comp):
        pattern = rf"(--- !u!1 &{go}\nGameObject:\n(?:.*\n)*?  m_Component:\n(?:  - component: \{{fileID: \d+\}}\n)*)"
        m = re.search(pattern, src)
        if not m:
            raise SystemExit(f"no component list {go} in {path}")
        return src[: m.start(1)] + m.group(1) + f"  - component: {{fileID: {comp}}}\n" + src[m.end(1) :]

    probe_go = light_go = None
    for block in re.split(r"(?=^--- )", text, flags=re.M):
        m = re.match(r"--- !u!1 &(\d+)", block)
        if not m:
            continue
        name = re.search(r"m_Name: (.*)", block)
        if not name:
            continue
        if name.group(1).strip() == "ReflectionProbe":
            probe_go = int(m.group(1))
        elif name.group(1).strip() == "LightProbeGroup":
            light_go = int(m.group(1))
    if probe_go is None or light_go is None:
        print("skip probes", path)
        return

    probe_id = fid(path + "/refl")
    light_id = fid(path + "/lpg")
    text = add_comp(text, probe_go, probe_id)
    text = add_comp(text, light_go, light_id)
    # Footprint from Floor scale if present.
    floor = re.search(r"m_Name: Floor\n(?:.*\n){0,20}?  m_LocalScale: \{x: ([-\d.]+), y: ([-\d.]+), z: ([-\d.]+)\}", text)
    width = float(floor.group(1)) if floor else 10
    depth = float(floor.group(3)) if floor else 14
    height = 3.6
    text = text.rstrip() + f"""
--- !u!215 &{probe_id}
ReflectionProbe:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {probe_go}}}
  m_Enabled: 1
  serializedVersion: 2
  m_Type: 0
  m_Mode: 0
  m_RefreshMode: 2
  m_TimeSlicingMode: 0
  m_Resolution: 128
  m_UpdateFrequency: 0
  m_BoxSize: {{x: {width - 0.4}, y: {height}, z: {depth - 0.4}}}
  m_BoxOffset: {{x: 0, y: 0, z: 0}}
  m_NearClip: 0.3
  m_FarClip: 40
  m_ShadowDistance: 20
  m_ClearFlags: 1
  m_BackGroundColor: {{r: 0.12, g: 0.1, b: 0.09, a: 0}}
  m_CullingMask:
    serializedVersion: 2
    m_Bits: 4294967295
  m_IntensityMultiplier: 1
  m_BlendDistance: 1
  m_HDR: 1
  m_BoxProjection: 1
  m_RenderDynamicObjects: 0
  m_UseOcclusionCulling: 1
  m_Importance: 1
  m_CustomBakedTexture: {{fileID: 0}}
--- !u!220 &{light_id}
LightProbeGroup:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {light_go}}}
  m_Enabled: 1
  m_SourcePositions:
  - {{x: {-width * 0.3}, y: 0.4, z: {-depth * 0.3}}}
  - {{x: {width * 0.3}, y: 0.4, z: {-depth * 0.3}}}
  - {{x: {-width * 0.3}, y: 0.4, z: {depth * 0.3}}}
  - {{x: {width * 0.3}, y: 0.4, z: {depth * 0.3}}}
  - {{x: 0, y: 1.6, z: 0}}
  - {{x: {-width * 0.3}, y: 2.4, z: {-depth * 0.3}}}
  - {{x: {width * 0.3}, y: 2.4, z: {depth * 0.3}}}
  m_BoundingSphereOverride: {{x: 0, y: 0, z: 0, w: 0}}
  m_UseBoundingSphereOverride: 0
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main() -> None:
    for folder in (
        os.path.join(LA, "Office", "Prefabs"),
        os.path.join(LA, "Warehouse", "Prefabs"),
    ):
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".prefab"):
                patch(os.path.join(folder, fn))
                print("probes", fn)


if __name__ == "__main__":
    main()
