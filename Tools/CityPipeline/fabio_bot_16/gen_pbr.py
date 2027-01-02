#!/usr/bin/env python3
"""Generate shared PBR maps for the commercial-strip archetype.

One texture set per surface, reused by every strip mall. No per-building maps.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
TEX = ROOT / "Assets/_Project/City/FabioBot16/Resources/FabioBot16"
SIZE = 512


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


def write_texture_meta(rel: str, kind: str) -> None:
    srgb = 1 if kind == "albedo" else 0
    tex_type = 1 if kind == "normal" else 0
    (ROOT / (rel + ".meta")).write_text(
        f"""fileFormatVersion: 2
guid: {guid_for(rel)}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 1
    sRGBTexture: {srgb}
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  bumpmap:
    convertToNormalMap: 0
    externalNormalMap: 0
    heightScale: 0.25
    normalMapFilter: 0
    flipGreenChannel: 0
  isReadable: 0
  streamingMipmaps: 1
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: 1024
  textureSettings:
    serializedVersion: 2
    filterMode: 2
    aniso: 8
    mipBias: 0
    wrapU: 0
    wrapV: 0
    wrapW: 0
  nPOTScale: 1
  lightmap: 0
  compressionQuality: 50
  spriteMode: 0
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 1
  alphaUsage: 1
  alphaIsTransparency: 0
  spriteTessellationDetail: -1
  textureType: {tex_type}
  textureShape: 1
  singleChannelComponent: 0
  flipbookRows: 1
  flipbookColumns: 1
  maxTextureSizeSet: 0
  compressionQualitySet: 0
  textureFormatSet: 0
  ignorePngGamma: 0
  applyGammaDecoding: 0
  swizzle: 50462976
  cookieLightType: 0
  platformSettings:
  - serializedVersion: 4
    buildTarget: DefaultTexturePlatform
    maxTextureSize: 1024
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 1
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  spriteSheet:
    serializedVersion: 2
    sprites: []
    outline: []
    physicsShape: []
    bones: []
    spriteID: 
    internalID: 0
    vertices: []
    indices: 
    edges: []
    weights: []
    secondaryTextures: []
    nameFileIdTable: {{}}
  mipmapLimitGroupName: 
  pSDRemoveMatte: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""
    )


def fade(t: np.ndarray) -> np.ndarray:
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def value_noise(rng: np.random.Generator, size: int, cells: int) -> np.ndarray:
    grid = rng.random((cells + 1, cells + 1))
    grid[-1, :] = grid[0, :]
    grid[:, -1] = grid[:, 0]
    ys = np.linspace(0, cells, size, endpoint=False)
    xs = np.linspace(0, cells, size, endpoint=False)
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    fy = fade(ys - y0)[:, None]
    fx = fade(xs - x0)[None, :]
    n00 = grid[y0[:, None], x0[None, :]]
    n10 = grid[y0[:, None], x0[None, :] + 1]
    n01 = grid[y0[:, None] + 1, x0[None, :]]
    n11 = grid[y0[:, None] + 1, x0[None, :] + 1]
    nx0 = n00 * (1 - fx) + n10 * fx
    nx1 = n01 * (1 - fx) + n11 * fx
    return nx0 * (1 - fy) + nx1 * fy


def fbm(rng: np.random.Generator, size: int, octaves: int = 5, start: int = 4) -> np.ndarray:
    acc = np.zeros((size, size), dtype=np.float64)
    amp = 1.0
    total = 0.0
    cells = start
    for _ in range(octaves):
        acc += value_noise(rng, size, cells) * amp
        total += amp
        amp *= 0.5
        cells *= 2
    return acc / total


def height_to_normal(height: np.ndarray, strength: float) -> np.ndarray:
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx * inv + 1) * 0.5, (ny * inv + 1) * 0.5, (nz * inv + 1) * 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(path: Path, arr: np.ndarray) -> None:
    Image.fromarray(arr, mode="RGB").save(path, optimize=True)


def save_rgba(path: Path, arr: np.ndarray) -> None:
    Image.fromarray(arr, mode="RGBA").save(path, optimize=True)


def pack_mask(metal: np.ndarray, ao: np.ndarray, smooth: np.ndarray) -> np.ndarray:
    rgba = np.zeros(metal.shape + (4,), dtype=np.uint8)
    rgba[..., 0] = np.clip(metal * 255.0, 0, 255).astype(np.uint8)
    rgba[..., 1] = np.clip(ao * 255.0, 0, 255).astype(np.uint8)
    rgba[..., 2] = 0
    rgba[..., 3] = np.clip(smooth * 255.0, 0, 255).astype(np.uint8)
    return rgba


def emit_set(stem: str, albedo: np.ndarray, height: np.ndarray, metal: np.ndarray, ao: np.ndarray, smooth: np.ndarray, nstr: float) -> None:
    TEX.mkdir(parents=True, exist_ok=True)
    albedo_u8 = np.clip(albedo * 255.0, 0, 255).astype(np.uint8)
    save_rgb(TEX / f"{stem}_Albedo.png", albedo_u8)
    save_rgb(TEX / f"{stem}_Normal.png", height_to_normal(height, nstr))
    save_rgba(TEX / f"{stem}_Mask.png", pack_mask(metal, ao, smooth))
    ao_u8 = np.clip(ao * 255.0, 0, 255).astype(np.uint8)
    save_rgb(TEX / f"{stem}_Occlusion.png", np.stack([ao_u8, ao_u8, ao_u8], axis=-1))
    for suffix, kind in (("_Albedo.png", "albedo"), ("_Normal.png", "normal"), ("_Mask.png", "mask"), ("_Occlusion.png", "ao")):
        rel = f"Assets/_Project/City/FabioBot16/Resources/FabioBot16/{stem}{suffix}"
        write_texture_meta(rel, kind)


def gen_stucco(rng: np.random.Generator) -> None:
    n = fbm(rng, SIZE, 6, 6)
    blotch = fbm(rng, SIZE, 4, 3)
    grit = rng.random((SIZE, SIZE))
    bleach = np.clip((blotch - 0.42) * 1.6, 0, 1)
    base = np.stack(
        [
            0.78 + n * 0.10 + bleach * 0.10,
            0.70 + n * 0.09 + bleach * 0.08,
            0.58 + n * 0.07 + bleach * 0.04,
        ],
        axis=-1,
    )
    dirt = np.clip((0.38 - blotch) * 1.4, 0, 1)[..., None]
    albedo = np.clip(base * (1.0 - dirt * 0.18) + grit[..., None] * 0.03, 0, 1)
    height = n * 0.65 + grit * 0.35
    ao = np.clip(0.72 + n * 0.28 - dirt[..., 0] * 0.2, 0.35, 1)
    metal = np.zeros((SIZE, SIZE))
    # High-contrast roughness: sun-bleached faces smoother, pits rougher.
    smooth = np.clip(0.18 + bleach * 0.22 + (1.0 - grit) * 0.08, 0.08, 0.48)
    emit_set("StripStucco", albedo, height, metal, ao, smooth, 6.5)


def gen_aluminum(rng: np.random.Generator) -> None:
    yy = np.linspace(0, 1, SIZE)[:, None]
    brush = 0.5 + 0.5 * np.sin(yy * SIZE * 1.7 + fbm(rng, SIZE, 3, 8) * 8.0)
    n = fbm(rng, SIZE, 4, 10)
    albedo = np.stack(
        [
            0.62 + brush * 0.12 + n * 0.04,
            0.64 + brush * 0.12 + n * 0.04,
            0.66 + brush * 0.12 + n * 0.04,
        ],
        axis=-1,
    )
    height = brush * 0.55 + n * 0.45
    ao = np.clip(0.78 + n * 0.2, 0.5, 1)
    metal = np.full((SIZE, SIZE), 0.92)
    smooth = np.clip(0.42 + brush * 0.38, 0.28, 0.88)
    emit_set("StripAluminum", albedo, height, metal, ao, smooth, 3.2)


def gen_awning(rng: np.random.Generator) -> None:
    weave_x = 0.5 + 0.5 * np.sin(np.linspace(0, SIZE * 0.9, SIZE))[None, :]
    weave_y = 0.5 + 0.5 * np.sin(np.linspace(0, SIZE * 0.9, SIZE))[:, None]
    weave = weave_x * 0.5 + weave_y * 0.5
    fade = fbm(rng, SIZE, 4, 3)
    stripe = ((np.arange(SIZE)[None, :] // 32) % 2).astype(np.float64)
    stripe = np.repeat(stripe, SIZE, axis=0)
    albedo = np.stack(
        [
            0.55 + stripe * 0.22 + fade * 0.08,
            0.18 + stripe * 0.10 + fade * 0.05,
            0.14 + stripe * 0.06 + fade * 0.04,
        ],
        axis=-1,
    )
    albedo *= 0.88 + weave[..., None] * 0.12
    height = weave * 0.7 + fade * 0.3
    ao = np.clip(0.7 + weave * 0.25, 0.45, 1)
    metal = np.zeros((SIZE, SIZE))
    smooth = np.clip(0.12 + weave * 0.1, 0.06, 0.28)
    emit_set("StripAwning", albedo, height, metal, ao, smooth, 4.0)


def gen_asphalt(rng: np.random.Generator) -> None:
    n = fbm(rng, SIZE, 6, 5)
    grit = rng.random((SIZE, SIZE))
    cracks = np.clip(1.0 - np.abs(fbm(rng, SIZE, 4, 7) - 0.5) * 8.0, 0, 1)
    albedo_v = 0.16 + n * 0.08 + grit * 0.04 - cracks * 0.05
    albedo = np.stack([albedo_v * 0.96, albedo_v * 0.95, albedo_v * 0.92], axis=-1)
    height = n * 0.5 + grit * 0.4 - cracks * 0.3
    ao = np.clip(0.62 + n * 0.3 - cracks * 0.25, 0.3, 1)
    metal = np.zeros((SIZE, SIZE))
    smooth = np.clip(0.08 + n * 0.18 + (1.0 - grit) * 0.06, 0.04, 0.32)
    emit_set("StripAsphalt", albedo, height, metal, ao, smooth, 5.0)


def gen_roof(rng: np.random.Generator) -> None:
    n = fbm(rng, SIZE, 5, 4)
    grit = rng.random((SIZE, SIZE))
    albedo_v = 0.28 + n * 0.1 + grit * 0.05
    albedo = np.stack([albedo_v * 1.02, albedo_v * 0.96, albedo_v * 0.88], axis=-1)
    height = n * 0.6 + grit * 0.4
    ao = np.clip(0.68 + n * 0.28, 0.4, 1)
    metal = np.zeros((SIZE, SIZE))
    smooth = np.clip(0.1 + n * 0.12, 0.05, 0.28)
    emit_set("StripRoof", albedo, height, metal, ao, smooth, 4.4)


def gen_concrete(rng: np.random.Generator) -> None:
    n = fbm(rng, SIZE, 5, 4)
    board = 0.5 + 0.5 * np.sin(np.linspace(0, 18 * np.pi, SIZE))[:, None]
    albedo_v = 0.62 + n * 0.1 + board * 0.04
    albedo = np.stack([albedo_v, albedo_v * 0.98, albedo_v * 0.93], axis=-1)
    height = n * 0.55 + board * 0.45
    ao = np.clip(0.7 + n * 0.25, 0.4, 1)
    metal = np.zeros((SIZE, SIZE))
    smooth = np.clip(0.16 + n * 0.2, 0.08, 0.42)
    emit_set("StripConcrete", albedo, height, metal, ao, smooth, 5.2)


def gen_billboard(rng: np.random.Generator) -> None:
    # Shared 2x2 atlas of original parody ads. No unique per-building textures.
    img = np.zeros((SIZE, SIZE, 3), dtype=np.float64)
    palettes = [
        ((0.12, 0.18, 0.42), (0.95, 0.78, 0.22), (0.92, 0.92, 0.88)),
        ((0.42, 0.08, 0.10), (0.98, 0.86, 0.30), (0.95, 0.90, 0.82)),
        ((0.08, 0.28, 0.24), (0.30, 0.92, 0.78), (0.90, 0.95, 0.92)),
        ((0.28, 0.10, 0.32), (0.95, 0.45, 0.72), (0.94, 0.90, 0.96)),
    ]
    half = SIZE // 2
    for i, (bg, accent, ink) in enumerate(palettes):
        oy = (i // 2) * half
        ox = (i % 2) * half
        tile = img[oy:oy + half, ox:ox + half]
        tile[:] = bg
        tile[18:half - 18, 18:half - 18] = np.array(bg) * 0.75 + np.array(accent) * 0.25
        tile[36:58, 36:half - 36] = accent
        tile[78:92, 48:half - 48] = ink
        tile[108:120, 48:half - 80] = ink
        tile[half - 70:half - 42, 40:half - 40] = accent
        noise = rng.random((half, half, 1)) * 0.04
        img[oy:oy + half, ox:ox + half] = np.clip(tile + noise, 0, 1)
    height = fbm(rng, SIZE, 3, 8) * 0.2
    ao = np.ones((SIZE, SIZE))
    metal = np.zeros((SIZE, SIZE))
    smooth = np.full((SIZE, SIZE), 0.22)
    emit_set("StripBillboard", img, height, metal, ao, smooth, 1.2)


def main() -> None:
    (ROOT / "Assets/_Project/City/FabioBot16").mkdir(parents=True, exist_ok=True)
    (ROOT / "Assets/_Project/City/FabioBot16/Resources").mkdir(parents=True, exist_ok=True)
    TEX.mkdir(parents=True, exist_ok=True)
    write_folder_meta(ROOT / "Assets/_Project/City/FabioBot16")
    write_folder_meta(ROOT / "Assets/_Project/City/FabioBot16/Resources")
    write_folder_meta(TEX)
    rng = np.random.default_rng(16016)
    gen_stucco(rng)
    gen_aluminum(rng)
    gen_awning(rng)
    gen_asphalt(rng)
    gen_roof(rng)
    gen_concrete(rng)
    gen_billboard(rng)
    print(f"Wrote commercial-strip PBR maps to {TEX}")


if __name__ == "__main__":
    main()
