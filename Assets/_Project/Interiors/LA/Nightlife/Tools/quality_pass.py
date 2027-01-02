#!/usr/bin/env python3
"""Quality-pass dressing: street view, clutter, three seeded looks, window cards."""
from __future__ import annotations

import os
from typing import Dict

g = None


def bind(mod) -> None:
    global g
    g = mod

SHADER_GUID = "c41e9a70b2d34f56a7890abcde300001"
TEX_GUID = {
    "Nightclub": "c41e9a70b2d34f56a7890abcde300011",
    "Bar": "c41e9a70b2d34f56a7890abcde300012",
}
MAT_GUID = {
    "Nightclub": "c41e9a70b2d34f56a7890abcde300021",
    "Bar": "c41e9a70b2d34f56a7890abcde300022",
}

SIGNS = {
    ("Nightclub", "Strip"): ("VELVET ROOM", "NEON SAINT", "AFTERLINE"),
    ("Nightclub", "Mega"): ("SOLSTICE", "GOLD CIRCUIT", "MIRAGE HALL"),
    ("Bar", "Fremont"): ("LUCKY ACE", "CANOPY CLUB", "RAIL SEVEN"),
    ("Bar", "Lounge"): ("AMBER ROOM", "VELVET HOUR", "NOCTURNE"),
    ("Bar", "Sports"): ("FOURTH QUARTER", "BOOK AND TAP", "OVERTIME"),
}


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def emit_window_assets() -> None:
    shader = os.path.join(g.NIGHTLIFE, "Materials", "NightlifeWindowCard.shader")
    _write(
        shader + ".meta",
        "fileFormatVersion: 2\n"
        f"guid: {SHADER_GUID}\n"
        "ShaderImporter:\n"
        "  externalObjects: {}\n"
        "  defaultTextures: []\n"
        "  nonModifiableTextures: []\n"
        "  ignoreFastBuildMode: 0\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
    )
    tex_dir = os.path.join(g.NIGHTLIFE, "Textures")
    os.makedirs(tex_dir, exist_ok=True)
    g.write_folder_meta(tex_dir)
    for kind, guid in TEX_GUID.items():
        jpg = os.path.join(tex_dir, f"windowcard_{kind.lower()}.jpg")
        if not os.path.isfile(jpg):
            # Placeholder until Blender writes the street card. Generator still binds the GUID.
            open(jpg, "wb").close()
        _write(
            jpg + ".meta",
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "TextureImporter:\n"
            "  internalIDToNameTable: []\n"
            "  externalObjects: {}\n"
            "  serializedVersion: 13\n"
            "  mipmaps:\n"
            "    mipMapMode: 0\n"
            "    enableMipMap: 1\n"
            "    sRGBTexture: 1\n"
            "  bumpmap: {}\n"
            "  isReadable: 0\n"
            "  streamingMipmaps: 0\n"
            "  textureFormat: 1\n"
            "  maxTextureSize: 1024\n"
            "  textureSettings:\n"
            "    serializedVersion: 2\n"
            "    filterMode: 1\n"
            "    aniso: 1\n"
            "    mipBias: 0\n"
            "    wrapU: 1\n"
            "    wrapV: 1\n"
            "    wrapW: 1\n"
            "  nPOTScale: 1\n"
            "  lightmap: 0\n"
            "  compressionQuality: 50\n"
            "  spriteMode: 0\n"
            "  spriteExtrude: 1\n"
            "  spriteMeshType: 1\n"
            "  alignment: 0\n"
            "  spritePivot: {x: 0.5, y: 0.5}\n"
            "  spritePixelsToUnits: 100\n"
            "  spriteBorder: {x: 0, y: 0, z: 0, w: 0}\n"
            "  spriteGenerateFallbackPhysicsShape: 1\n"
            "  alphaUsage: 1\n"
            "  alphaIsTransparency: 0\n"
            "  spriteTessellationDetail: -1\n"
            "  textureType: 0\n"
            "  textureShape: 1\n"
            "  singleChannelComponent: 0\n"
            "  flipbookRows: 1\n"
            "  flipbookColumns: 1\n"
            "  maxTextureSizeSet: 0\n"
            "  compressionQualitySet: 0\n"
            "  textureFormatSet: 0\n"
            "  ignorePngGamma: 0\n"
            "  applyGammaDecoding: 0\n"
            "  swizzle: 50462976\n"
            "  cookieLightType: 0\n"
            "  platformSettings: []\n"
            "  spriteSheet:\n"
            "    serializedVersion: 2\n"
            "    sprites: []\n"
            "    outline: []\n"
            "    physicsShape: []\n"
            "    bones: []\n"
            "    spriteID: \n"
            "    internalID: 0\n"
            "    vertices: []\n"
            "    indices: \n"
            "    edges: []\n"
            "    weights: []\n"
            "  spritePackingTag: \n"
            "  pSDRemoveMatte: 0\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n",
        )
        mat_path = os.path.join(g.NIGHTLIFE, "Materials", f"M_Nightlife_WindowCard_{kind}.mat")
        _write(
            mat_path,
            "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
            "--- !u!21 &2100000\n"
            "Material:\n"
            "  serializedVersion: 8\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_Name: M_Nightlife_WindowCard_{kind}\n"
            f"  m_Shader: {{fileID: 4800000, guid: {SHADER_GUID}, type: 3}}\n"
            "  m_Parent: {fileID: 0}\n"
            "  m_ModifiedSerializedProperties: 0\n"
            "  m_ValidKeywords: []\n"
            "  m_InvalidKeywords: []\n"
            "  m_LightmapFlags: 4\n"
            "  m_EnableInstancingVariants: 1\n"
            "  m_DoubleSidedGI: 0\n"
            "  m_CustomRenderQueue: -1\n"
            "  stringTagMap: {}\n"
            "  disabledShaderPasses: []\n"
            "  m_LockedProperties: \n"
            "  m_SavedProperties:\n"
            "    serializedVersion: 3\n"
            "    m_TexEnvs:\n"
            "    - _MainTex:\n"
            f"        m_Texture: {{fileID: 2800000, guid: {guid}, type: 3}}\n"
            "        m_Scale: {x: 1, y: 1}\n"
            "        m_Offset: {x: 0, y: 0}\n"
            "    m_Ints: []\n"
            "    m_Floats:\n"
            "    - _Depth: 0.08\n"
            "    - _Intensity: 1.15\n"
            "    m_Colors:\n"
            "    - _Color: {r: 1, g: 1, b: 1, a: 1}\n"
            "  m_BuildTextureStacks: []\n"
            "  m_AllowLocking: 1\n",
        )
        g.write_native_meta(mat_path, MAT_GUID[kind])
        g.MAT["window_" + kind.lower()] = MAT_GUID[kind]


def _sign(kit: g.Kit, parent: g.Node, name: str, text: str, pos, yaw: float) -> None:
    node = g.Node(name, pos=pos, yaw=yaw, text=text)
    kit.add(parent, node)


def _clutter(kit: g.Kit, parent: g.Node, name: str, pos, scale, mat: str) -> None:
    kit.box(parent, name, pos, scale, mat)


def apply(kit: g.Kit, category: str, size: str, variant: str, pal: Dict, w: float, d: float, height: float) -> None:
    r = kit.root
    club = category == "Nightclub"
    mill = g.MAT["pbr_millwork"]
    names = SIGNS[(category, variant)]

    # Street-facing hero zone, outside the 1.5 m clear box and off the 1.2 m aisle.
    kit.box(r, "StreetMarquee", (0.0, 3.05, 0.22), (2.15, 0.32, 0.08), pal["neon_a"])
    kit.box(r, "StreetMarqueeGold", (0.0, 2.78, 0.22), (1.7, 0.06, 0.05), pal["gold"])
    _sign(kit, r, "StreetSignText", names[0], (0.0, 3.05, 0.28), 180.0)

    if club:
        kit.box(r, "HostStand", (-1.85, 0.55, 2.15), (0.7, 1.1, 0.55), pal["bar_body"], collider=True)
        kit.box(r, "HostStandTop", (-1.85, 1.12, 2.15), (0.78, 0.06, 0.62), pal["bar_top"])
        kit.box(r, "WindowBottleGlow", (1.9, 1.7, 2.05), (0.7, 1.4, 0.18), pal["neon_b"])
        kit.box(r, "SightScreen_L", (-w * 0.5 + 0.9, 1.3, 3.55), (1.1, 2.4, 0.06), pal["curtain"])
        _clutter(kit, r, "Clutter_HostBook", (-1.85, 1.18, 2.15), (0.28, 0.03, 0.2), mill)
        _clutter(kit, r, "Clutter_RopeTag", (-1.7, 0.95, -1.0), (0.12, 0.08, 0.04), pal["gold"])
    else:
        kit.box(r, "HostStand", (1.85, 0.55, 2.15), (0.7, 1.1, 0.55), pal["bar_body"], collider=True)
        kit.box(r, "HostStandTop", (1.85, 1.12, 2.15), (0.78, 0.06, 0.62), pal["bar_top"])
        kit.box(r, "WindowTapGlow", (-1.95, 1.55, 2.2), (0.55, 0.7, 0.16), pal["chrome"])
        kit.box(r, "SightScreen_R", (w * 0.5 - 0.85, 1.35, 3.7), (1.0, 2.5, 0.06), pal["curtain"])
        _clutter(kit, r, "Clutter_Menu", (1.85, 1.18, 2.15), (0.22, 0.02, 0.3), pal["gold"])

    # Practical fixtures. Emissive shades, no extra realtime lights.
    shade_y = min(height - 0.45, 3.15)
    for i, x in enumerate((-1.7, 1.7)):
        kit.cyl(r, f"Pendant_{i}", (x, shade_y, 2.4), (0.18, 0.12, 0.18), pal["neon_b"])
        kit.box(r, f"PendantCord_{i}", (x, shade_y + 0.28, 2.4), (0.02, 0.4, 0.02), pal["chrome"])
    kit.box(r, "Sconce_L", (-w * 0.5 + 0.18, 2.15, 2.6), (0.08, 0.28, 0.16), pal["neon_a"])
    kit.box(r, "Sconce_R", (w * 0.5 - 0.18, 2.15, 2.6), (0.08, 0.28, 0.16), pal["gold"])
    kit.baked_light(r, "StreetFill", (0.0, 2.6, 1.8), (1.0, 0.78, 0.55), 2.4, 5.5)
    kit.baked_light(r, "NeonFill", (0.0, 2.4, 3.2), (0.45, 0.7, 1.0) if not club else (1.0, 0.35, 0.7), 1.8, 4.5)

    # Shared clutter that every look keeps, visual only.
    bar_x = (w * 0.5 - 1.15) if club else (-w * 0.5 + 1.15)
    for i in range(4 if size == "S" else 6):
        z = 2.3 + i * 0.38
        _clutter(kit, r, f"Clutter_Glass_{i}", (bar_x, 1.2, z), (0.07, 0.12, 0.07), pal["glass"])
    _clutter(kit, r, "Clutter_Napkins", (bar_x, 1.19, 2.05), (0.16, 0.04, 0.12), mill)
    kit.box(r, "FootRail", (bar_x + (0.28 if club else -0.28), 0.18, 3.1), (0.04, 0.04, 1.6 if size == "S" else 2.4), pal["chrome"])
    kit.model(r, "FrontShelf", "shelf", ((-w * 0.5 + 0.35) if club else (w * 0.5 - 0.35), 0.0, 2.7), 90.0 if club else -90.0)

    # Three looks. Inactive looks stay in the prefab; colliders are forbidden here
    # because Core validates inactive colliders too.
    accents = (pal["neon_a"], pal["neon_b"], pal["gold"])
    wears = (0, 3, 6)
    for look in range(3):
        group = kit.empty(r, f"Look_{look}")
        group.active = look == 0
        _sign(kit, group, "LookSign", names[look], (0.0, 2.55, d - 0.28), 180.0)
        kit.box(group, "LookNeon", (0.0, 2.95, d - 0.22), (1.6 if size == "S" else 2.4, 0.1, 0.04), accents[look])
        kit.box(group, "LookBanner_L", (-w * 0.5 + 0.2, 2.2, 4.2), (0.04, 0.7, 1.1), accents[look])
        kit.box(group, "LookBanner_R", (w * 0.5 - 0.2, 2.2, 4.2), (0.04, 0.7, 1.1), accents[(look + 1) % 3])
        for i in range(wears[look]):
            z = 2.0 + i * 0.7
            _clutter(kit, group, f"Clutter_Wear_{i}", ((-1.55 if i % 2 == 0 else 1.55), 0.03, z), (0.35, 0.01, 0.22), mill)
        if club:
            kit.sphere(group, "DiscoBall", (0.0, shade_y - 0.15, 4.6 if size == "S" else 6.2), (0.28 + look * 0.04, 0.28, 0.28), pal["chrome"])
            _clutter(kit, group, "Clutter_VIPCard", (-1.7, 0.46, 3.9), (0.12, 0.01, 0.08), pal["gold"])
        else:
            kit.box(group, "LookPoster", (w * 0.5 - 0.14, 2.0, 3.3), (0.04, 0.8, 0.55), accents[look])
            _clutter(kit, group, "Clutter_Coaster", (1.7, 0.76, 2.6), (0.1, 0.01, 0.1), pal["gold"])
            if variant == "Sports":
                kit.box(group, "Pennant", (0.0, 2.9, 3.6), (1.2, 0.28, 0.03), accents[look])
            if variant == "Fremont":
                kit.box(group, "CanopyAccent", (0.0, 3.22, 2.8 + look * 0.4), (w - 1.2, 0.04, 0.08), accents[look])

    # Window card sits just outside the opening and stays off until the distance LOD enables it.
    card_mat = g.MAT["window_nightclub" if club else "window_bar"]
    card = kit.box(r, "WindowCard", (0.0, 1.4, -0.04), (2.3, 2.7, 0.02), card_mat)
    card.active = False

    # Dress the back rooms so they are not empty boxes, still clear of the back-door zone.
    if club:
        kit.box(r, "RestroomMirror", (-w * 0.5 + 0.2, 1.6, d - 2.5), (0.04, 0.7, 0.5), pal["glass"])
        kit.box(r, "CoatRackHooks", (-w * 0.5 + 0.22, 1.7, 3.3), (0.06, 0.5, 0.8), pal["chrome"])
    else:
        kit.box(r, "CueRack", (w * 0.5 - 0.18, 1.3, d - 4.2 if size != "S" else 6.4), (0.08, 1.2, 0.5), mill)
        kit.model(r, "OfficeLamp", "light", (-w * 0.5 + 0.7, 1.2, d - 2.7))
