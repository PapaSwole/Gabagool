#!/usr/bin/env python3
"""Generate the Fabio-bot-23 premium pause-menu art kit (self-authored, CC0-equivalent)."""

from __future__ import annotations

import math
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Assets/_Project/Art/UI/Resources/GabagoolPauseSkin"
TEX = OUT / "Textures"
ICONS = OUT / "Icons"
FONTS = OUT / "Fonts"
FONT_SRC = Path("/tmp/pause-fonts")

GOLD = (242, 199, 90, 255)
GOLD_DIM = (184, 142, 46, 255)
GOLD_HOT = (255, 228, 150, 255)
CREAM = (246, 238, 219, 255)
INK = (11, 9, 8, 255)
VELVET = (74, 16, 32, 255)
NEON_PINK = (255, 61, 154, 255)
NEON_CYAN = (61, 224, 255, 255)


def existing_guids() -> set[str]:
    found: set[str] = set()
    for meta in ROOT.joinpath("Assets").rglob("*.meta"):
        for line in meta.read_text(errors="ignore").splitlines():
            if line.startswith("guid: "):
                found.add(line.split(":", 1)[1].strip())
                break
    return found


GUIDS = existing_guids()


def new_guid() -> str:
    while True:
        g = uuid.uuid4().hex
        if g not in GUIDS:
            GUIDS.add(g)
            return g


def write_folder_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {new_guid()}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_default_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {new_guid()}\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_script_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {new_guid()}\n"
        "MonoImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 2\n"
        "  defaultReferences: []\n"
        "  executionOrder: 0\n"
        "  icon: {instanceID: 0}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_font_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    if meta.exists():
        return
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {new_guid()}\n"
        "TrueTypeFontImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 4\n"
        "  fontSize: 16\n"
        "  forceTextureCase: -2\n"
        "  characterSpacing: 0\n"
        "  characterPadding: 1\n"
        "  includeFontData: 1\n"
        "  fontNames: []\n"
        "  fallbackFontReferences: []\n"
        "  customCharacters: \n"
        "  fontRenderingMode: 0\n"
        "  ascentCalculationMode: 1\n"
        "  useLegacyBoundsCalculation: 0\n"
        "  shouldRoundAdvanceValue: 1\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def existing_guid(path: Path) -> str | None:
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        return None
    for line in meta.read_text(errors="ignore").splitlines():
        if line.startswith("guid: "):
            return line.split(":", 1)[1].strip()
    return None


def write_sprite_meta(path: Path, border: tuple[int, int, int, int] = (0, 0, 0, 0), wrap: int = 1, tiled: bool = False) -> None:
    meta = Path(str(path) + ".meta")
    guid = existing_guid(path) or new_guid()
    bx, by, bz, bw = border
    mesh = 0 if tiled or any(border) else 1
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "TextureImporter:\n"
        "  internalIDToNameTable: []\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 13\n"
        "  mipmaps:\n"
        "    mipMapMode: 0\n"
        "    enableMipMap: 0\n"
        "    sRGBTexture: 1\n"
        "    linearTexture: 0\n"
        "    fadeOut: 0\n"
        "    borderMipMap: 0\n"
        "    mipMapsPreserveCoverage: 0\n"
        "    alphaTestReferenceValue: 0.5\n"
        "    mipMapFadeDistanceStart: 1\n"
        "    mipMapFadeDistanceEnd: 3\n"
        "  bumpmap:\n"
        "    convertToNormalMap: 0\n"
        "    externalNormalMap: 0\n"
        "    heightScale: 0.25\n"
        "    normalMapFilter: 0\n"
        "    flipGreenChannel: 0\n"
        "  isReadable: 0\n"
        "  streamingMipmaps: 0\n"
        "  streamingMipmapsPriority: 0\n"
        "  vTOnly: 0\n"
        "  ignoreMipmapLimit: 0\n"
        "  grayScaleToAlpha: 0\n"
        "  generateCubemap: 6\n"
        "  cubemapConvolution: 0\n"
        "  seamlessCubemap: 0\n"
        "  textureFormat: 1\n"
        "  maxTextureSize: 2048\n"
        "  textureSettings:\n"
        "    serializedVersion: 2\n"
        "    filterMode: 1\n"
        "    aniso: 1\n"
        "    mipBias: 0\n"
        f"    wrapU: {wrap}\n"
        f"    wrapV: {wrap}\n"
        "    wrapW: 0\n"
        "  nPOTScale: 0\n"
        "  lightmap: 0\n"
        "  compressionQuality: 50\n"
        "  spriteMode: 1\n"
        "  spriteExtrude: 1\n"
        f"  spriteMeshType: {mesh}\n"
        "  alignment: 0\n"
        "  spritePivot: {x: 0.5, y: 0.5}\n"
        "  spritePixelsToUnits: 100\n"
        f"  spriteBorder: {{x: {bx}, y: {by}, z: {bz}, w: {bw}}}\n"
        "  spriteGenerateFallbackPhysicsShape: 0\n"
        "  alphaUsage: 1\n"
        "  alphaIsTransparency: 1\n"
        "  spriteTessellationMethod: 0\n"
        "  spriteTessellationDetail: -1\n"
        "  spriteGeometrySubdivision: -1\n"
        "  textureType: 8\n"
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
        "  platformSettings:\n"
        "  - serializedVersion: 4\n"
        "    buildTarget: DefaultTexturePlatform\n"
        "    maxTextureSize: 2048\n"
        "    resizeAlgorithm: 0\n"
        "    textureFormat: -1\n"
        "    textureCompression: 1\n"
        "    compressionQuality: 50\n"
        "    crunchedCompression: 0\n"
        "    allowsAlphaSplitting: 0\n"
        "    overridden: 0\n"
        "    ignorePlatformSupport: 0\n"
        "    androidETC2FallbackOverride: 0\n"
        "    forceMaximumCompressionQuality_BC6H_BC7: 0\n"
        "  spriteSheet:\n"
        "    serializedVersion: 2\n"
        "    sprites: []\n"
        "    outline: []\n"
        "    customData: \n"
        "    physicsShape: []\n"
        "    bones: []\n"
        "    spriteID: \n"
        "    internalID: 0\n"
        "    vertices: []\n"
        "    indices: \n"
        "    edges: []\n"
        "    weights: []\n"
        "    secondaryTextures: []\n"
        "    spriteCustomMetadata:\n"
        "      entries: []\n"
        "    nameFileIdTable: {}\n"
        "  mipmapLimitGroupName: \n"
        "  pSDRemoveMatte: 0\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def save_png(img: Image.Image, path: Path, **meta_kwargs) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG")
    write_sprite_meta(path, **meta_kwargs)


def periodic_noise(w: int, h: int, cells: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((cells, cells), dtype=np.float32)
    ys = np.linspace(0, cells, h, endpoint=False)
    xs = np.linspace(0, cells, w, endpoint=False)
    y0 = np.floor(ys).astype(int) % cells
    x0 = np.floor(xs).astype(int) % cells
    y1 = (y0 + 1) % cells
    x1 = (x0 + 1) % cells
    fy = (ys - np.floor(ys)).astype(np.float32)[:, None]
    fx = (xs - np.floor(xs)).astype(np.float32)[None, :]
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    n00 = grid[y0[:, None], x0[None, :]]
    n10 = grid[y0[:, None], x1[None, :]]
    n01 = grid[y1[:, None], x0[None, :]]
    n11 = grid[y1[:, None], x1[None, :]]
    return (n00 * (1 - fx) + n10 * fx) * (1 - fy) + (n01 * (1 - fx) + n11 * fx) * fy


def fbm(w: int, h: int, seed: int, octaves: int = 5) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    cells = 4
    for i in range(octaves):
        acc += periodic_noise(w, h, cells, seed + i * 17) * amp
        total += amp
        amp *= 0.5
        cells *= 2
    return acc / total


def make_velvet() -> Image.Image:
    w = h = 512
    n = fbm(w, h, 23)
    pile = fbm(w, h, 91, 4)
    yy, xx = np.mgrid[0:h, 0:w]
    sheen = 0.55 + 0.45 * np.sin((xx / w) * math.pi * 2.0 + n * 2.2)
    r = np.clip(42 + n * 88 + pile * 36 + sheen * 22, 0, 255)
    g = np.clip(8 + n * 22 + pile * 10, 0, 255)
    b = np.clip(18 + n * 34 + sheen * 12, 0, 255)
    arr = np.dstack([r, g, b, np.full((h, w), 255)]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def make_leather() -> Image.Image:
    w = h = 512
    n = fbm(w, h, 7, 6)
    grain = fbm(w, h, 44, 5)
    # cheap cellular cracks
    rng = np.random.default_rng(3)
    pts = rng.random((48, 2))
    yy, xx = np.mgrid[0:h, 0:w]
    xf = xx / w
    yf = yy / h
    dist = np.full((h, w), 9.0, dtype=np.float32)
    dist2 = np.full((h, w), 9.0, dtype=np.float32)
    for px, py in pts:
        dx = np.minimum(np.abs(xf - px), 1 - np.abs(xf - px))
        dy = np.minimum(np.abs(yf - py), 1 - np.abs(yf - py))
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < dist
        dist2 = np.where(closer, dist, np.minimum(dist2, d))
        dist = np.where(closer, d, dist)
    cracks = np.clip((dist2 - dist) * 18.0, 0, 1)
    r = np.clip(28 + n * 36 + grain * 18 - cracks * 16, 0, 255)
    g = np.clip(18 + n * 22 + grain * 10 - cracks * 10, 0, 255)
    b = np.clip(14 + n * 16 + grain * 8 - cracks * 8, 0, 255)
    arr = np.dstack([r, g, b, np.full((h, w), 255)]).astype(np.uint8)
    img = Image.fromarray(arr, "RGBA")
    return img.filter(ImageFilter.SMOOTH)


def make_vignette() -> Image.Image:
    w, h = 1920, 1080
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx / (w - 1) - 0.5) * 2
    ny = (yy / (h - 1) - 0.5) * 2
    r = np.sqrt(nx * nx * 0.85 + ny * ny)
    vig = np.clip((r - 0.25) / 0.95, 0, 1) ** 1.35
    dim = 0.42 + vig * 0.5
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[..., 0] = 8
    arr[..., 1] = 5
    arr[..., 2] = 10
    arr[..., 3] = np.clip(dim * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def draw_deco_corners(draw: ImageDraw.ImageDraw, box, gold, inner=False) -> None:
    x0, y0, x1, y1 = box
    arm = 54 if not inner else 36
    step = 10
    corners = [
        (x0, y0, 1, 1),
        (x1, y0, -1, 1),
        (x0, y1, 1, -1),
        (x1, y1, -1, -1),
    ]
    for cx, cy, sx, sy in corners:
        draw.line([(cx, cy), (cx + sx * arm, cy)], fill=gold, width=3)
        draw.line([(cx, cy), (cx, cy + sy * arm)], fill=gold, width=3)
        draw.line([(cx + sx * step, cy + sy * step), (cx + sx * (arm - 8), cy + sy * step)], fill=gold, width=2)
        draw.line([(cx + sx * step, cy + sy * step), (cx + sx * step, cy + sy * (arm - 8))], fill=gold, width=2)
        # fan
        for i in range(5):
            ang = (i / 4.0) * (math.pi / 2)
            ex = cx + sx * int(math.cos(ang) * 22)
            ey = cy + sy * int(math.sin(ang) * 22)
            draw.line([(cx + sx * 4, cy + sy * 4), (ex, ey)], fill=gold, width=1)


def make_deco_frame() -> Image.Image:
    s = 256
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Stretchable rails live in the 9-slice edges; ornaments stay in the 48px corners.
    d.rectangle([2, 2, s - 3, s - 3], outline=GOLD, width=4)
    d.rectangle([8, 8, s - 9, s - 9], outline=GOLD_DIM, width=2)
    d.rectangle([14, 14, s - 15, s - 15], outline=NEON_PINK, width=1)
    d.rectangle([16, 16, s - 17, s - 17], outline=NEON_CYAN, width=1)
    d.rectangle([20, 20, s - 21, s - 21], outline=GOLD, width=2)
    draw_deco_corners(d, (6, 6, s - 7, s - 7), GOLD_HOT)
    return img


def make_button(fill, border, glow=None, inset=False) -> Image.Image:
    w, h = 192, 64
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=6, fill=fill, outline=border, width=3)
    d.rounded_rectangle([6, 6, w - 7, h - 7], radius=4, outline=GOLD_DIM if not inset else GOLD, width=1)
    if glow:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=7, outline=glow, width=2)
    # deco ticks
    d.line([(14, 8), (28, 8)], fill=border, width=2)
    d.line([(w - 29, 8), (w - 15, 8)], fill=border, width=2)
    d.line([(14, h - 9), (28, h - 9)], fill=border, width=2)
    d.line([(w - 29, h - 9), (w - 15, h - 9)], fill=border, width=2)
    return img


def make_header_bar() -> Image.Image:
    w, h = 1024, 96
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    velvet = make_velvet().resize((w, h))
    img.paste(velvet, (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], outline=GOLD, width=3)
    d.line([(0, h - 6), (w, h - 6)], fill=NEON_PINK, width=2)
    d.line([(0, h - 3), (w, h - 3)], fill=GOLD, width=2)
    return img


def make_rule() -> Image.Image:
    w, h = 512, 16
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 6, w, 9], fill=GOLD)
    d.polygon([(w // 2, 1), (w // 2 + 8, 8), (w // 2, 15), (w // 2 - 8, 8)], fill=GOLD_HOT)
    return img


def icon_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def stroke_circle(d, xy, r, fill, width=6):
    x, y = xy
    d.ellipse([x - r, y - r, x + r, y + r], outline=fill, width=width)


def make_icons() -> dict[str, Image.Image]:
    icons: dict[str, Image.Image] = {}

    img, d = icon_canvas()
    d.polygon([(44, 32), (44, 96), (100, 64)], fill=GOLD)
    icons["resume"] = img

    img, d = icon_canvas()
    stroke_circle(d, (64, 64), 22, GOLD, 7)
    for i in range(8):
        a = i * math.pi / 4
        x0 = 64 + math.cos(a) * 28
        y0 = 64 + math.sin(a) * 28
        x1 = 64 + math.cos(a) * 46
        y1 = 64 + math.sin(a) * 46
        d.line([(x0, y0), (x1, y1)], fill=GOLD, width=8)
    stroke_circle(d, (64, 64), 10, GOLD, 5)
    icons["settings"] = img

    img, d = icon_canvas()
    d.rounded_rectangle([28, 40, 100, 92], radius=16, outline=GOLD, width=6)
    d.ellipse([42, 58, 58, 74], outline=GOLD, width=4)
    d.ellipse([74, 52, 84, 62], fill=GOLD)
    d.ellipse([86, 64, 96, 74], fill=GOLD)
    d.rectangle([60, 62, 72, 66], fill=GOLD)
    d.rectangle([64, 58, 68, 70], fill=GOLD)
    icons["controls"] = img

    img, d = icon_canvas()
    d.rounded_rectangle([34, 28, 94, 100], radius=6, outline=GOLD, width=6)
    d.rectangle([46, 28, 82, 52], outline=GOLD, width=5)
    d.rectangle([50, 68, 78, 92], outline=GOLD, width=5)
    icons["save"] = img

    img, d = icon_canvas()
    d.polygon([(64, 24), (96, 56), (80, 56), (80, 100), (48, 100), (48, 56), (32, 56)], fill=GOLD)
    icons["load"] = img

    img, d = icon_canvas()
    d.rounded_rectangle([30, 28, 78, 104], radius=4, outline=GOLD, width=6)
    d.polygon([(78, 40), (108, 64), (78, 88)], outline=GOLD)
    d.line([(78, 64), (108, 64)], fill=GOLD, width=6)
    d.ellipse([64, 60, 72, 68], fill=GOLD)
    icons["quit"] = img

    img, d = icon_canvas()
    d.polygon([(28, 40), (52, 28), (76, 40), (100, 28), (100, 92), (76, 104), (52, 92), (28, 104)], outline=GOLD)
    d.line([(52, 28), (52, 92)], fill=GOLD, width=4)
    d.line([(76, 40), (76, 104)], fill=GOLD, width=4)
    d.ellipse([58, 54, 70, 66], fill=NEON_PINK)
    icons["map"] = img

    img, d = icon_canvas()
    d.rectangle([30, 52, 98, 104], outline=GOLD, width=6)
    d.polygon([(24, 54), (64, 22), (104, 54)], outline=GOLD, width=6)
    d.rectangle([54, 72, 74, 104], outline=GOLD, width=5)
    d.rectangle([38, 64, 50, 76], outline=GOLD, width=3)
    d.rectangle([78, 64, 90, 76], outline=GOLD, width=3)
    icons["businesses"] = img

    img, d = icon_canvas()
    stroke_circle(d, (50, 48), 14, GOLD, 5)
    stroke_circle(d, (82, 52), 12, GOLD, 5)
    d.arc([28, 68, 72, 112], 200, 340, fill=GOLD, width=6)
    d.arc([62, 72, 104, 112], 200, 340, fill=GOLD, width=6)
    icons["players"] = img

    img, d = icon_canvas()
    stroke_circle(d, (64, 64), 40, GOLD, 7)
    stroke_circle(d, (64, 64), 30, GOLD_DIM, 3)
    try:
        font = ImageFont.truetype(str(FONT_SRC / "static/Cinzel-Bold.ttf"), 48)
        d.text((64, 66), "$", font=font, fill=GOLD, anchor="mm")
    except Exception:
        d.text((52, 40), "$", fill=GOLD)
    icons["cash"] = img

    img, d = icon_canvas()
    d.polygon([(64, 22), (76, 52), (108, 52), (82, 72), (92, 104), (64, 84), (36, 104), (46, 72), (20, 52), (52, 52)], fill=GOLD)
    icons["networth"] = img

    img, d = icon_canvas()
    stroke_circle(d, (64, 64), 40, GOLD, 6)
    stroke_circle(d, (64, 64), 24, GOLD, 5)
    stroke_circle(d, (64, 64), 8, NEON_PINK, 6)
    icons["objective"] = img

    img, d = icon_canvas()
    d.polygon([(64, 22), (112, 104), (16, 104)], outline=GOLD)
    d.rectangle([60, 50, 68, 78], fill=GOLD)
    d.ellipse([59, 84, 69, 94], fill=GOLD)
    icons["confirm"] = img

    img, d = icon_canvas()
    d.rounded_rectangle([24, 36, 104, 100], radius=8, outline=GOLD, width=6)
    d.rectangle([24, 36, 104, 56], fill=GOLD)
    d.rectangle([40, 24, 52, 44], fill=GOLD)
    d.rectangle([76, 24, 88, 44], fill=GOLD)
    icons["header"] = img

    return icons


def copy_fonts() -> None:
    mapping = {
        FONT_SRC / "static/Cinzel-Regular.ttf": FONTS / "Cinzel-Regular.ttf",
        FONT_SRC / "static/Cinzel-Bold.ttf": FONTS / "Cinzel-Bold.ttf",
        FONT_SRC / "static/SourceSans3-Regular.ttf": FONTS / "SourceSans3-Regular.ttf",
        FONT_SRC / "static/SourceSans3-Semibold.ttf": FONTS / "SourceSans3-Semibold.ttf",
        FONT_SRC / "static/SourceSans3-Bold.ttf": FONTS / "SourceSans3-Bold.ttf",
        FONT_SRC / "Cinzel-OFL.txt": FONTS / "Cinzel-OFL.txt",
        FONT_SRC / "SourceSans3-OFL.txt": FONTS / "SourceSans3-OFL.txt",
    }
    for src, dst in mapping.items():
        dst.write_bytes(src.read_bytes())
        if dst.suffix == ".ttf":
            write_font_meta(dst)
        else:
            write_default_meta(dst)


def nine_slice(src: Image.Image, tw: int, th: int, border: int) -> Image.Image:
    sw, sh = src.size
    out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    b = border
    out.paste(src.crop((0, 0, b, b)), (0, 0))
    out.paste(src.crop((sw - b, 0, sw, b)), (tw - b, 0))
    out.paste(src.crop((0, sh - b, b, sh)), (0, th - b))
    out.paste(src.crop((sw - b, sh - b, sw, sh)), (tw - b, th - b))
    # edges stretched
    top = src.crop((b, 0, sw - b, b)).resize((tw - 2 * b, b))
    bot = src.crop((b, sh - b, sw - b, sh)).resize((tw - 2 * b, b))
    left = src.crop((0, b, b, sh - b)).resize((b, th - 2 * b))
    right = src.crop((sw - b, b, sw, sh - b)).resize((b, th - 2 * b))
    out.paste(top, (b, 0))
    out.paste(bot, (b, th - b))
    out.paste(left, (0, b))
    out.paste(right, (tw - b, b))
    return out


def make_preview() -> None:
    preview_dir = ROOT / "Tools/PauseSkin"
    canvas = Image.new("RGBA", (1920, 1080), (18, 10, 28, 255))
    bg_path = ROOT / "Assets/_Project/Art/UI/Resources/GabagoolArtUI/loading_vegas_night.png"
    if bg_path.exists() and bg_path.stat().st_size > 1000:
        bg = Image.open(bg_path).convert("RGBA").resize((1920, 1080))
        bg = bg.filter(ImageFilter.GaussianBlur(18))
        canvas = Image.alpha_composite(canvas, bg)
    vig = make_vignette()
    canvas = Image.alpha_composite(canvas, vig)

    card_w, card_h = 620, 760
    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    velvet = make_velvet().resize((card_w, card_h))
    leather = make_leather().resize((card_w, card_h))
    mixed = Image.blend(velvet, leather, 0.28)
    card.paste(mixed, (0, 0))
    overlay = Image.new("RGBA", (card_w, card_h), (8, 6, 8, 90))
    card = Image.alpha_composite(card, overlay)
    frame = nine_slice(make_deco_frame(), card_w, card_h, 48)
    card = Image.alpha_composite(card, frame)

    draw = ImageDraw.Draw(card)
    display = ImageFont.truetype(str(FONTS / "Cinzel-Bold.ttf"), 42)
    ui = ImageFont.truetype(str(FONTS / "SourceSans3-Semibold.ttf"), 26)
    small = ImageFont.truetype(str(FONTS / "SourceSans3-Regular.ttf"), 18)
    draw.text((card_w // 2, 58), "PAUSED", font=display, fill=GOLD, anchor="mm")
    draw.text((card_w // 2, 98), "HIGH ROLLER  ·  LAS VEGAS", font=small, fill=CREAM, anchor="mm")

    icons = make_icons()
    rows = [
        ("resume", "RESUME"),
        ("settings", "SETTINGS"),
        ("save", "QUICKSAVE (F5)"),
        ("load", "QUICKLOAD (F9)"),
        ("quit", "RETURN TO MAIN MENU"),
    ]
    y = 140
    btn = make_button((18, 12, 14, 235), GOLD)
    btn_d = make_button((72, 18, 28, 235), (220, 80, 80, 255))
    for key, label in rows:
        b = btn_d if key == "quit" else btn
        b = b.resize((500, 72))
        card.paste(b, (60, y), b)
        ic = icons[key].resize((40, 40))
        card.paste(ic, (84, y + 16), ic)
        draw.text((card_w // 2 + 16, y + 36), label, font=ui, fill=GOLD, anchor="mm")
        y += 88
    draw.text((card_w // 2, card_h - 48), "Host session active  ·  Esc to resume", font=small, fill=(184, 174, 154, 255), anchor="mm")

    x = (1920 - card_w) // 2
    y0 = (1080 - card_h) // 2
    canvas.paste(card, (x, y0), card)
    out = preview_dir / "preview_pause_skin.png"
    canvas.convert("RGB").save(out, "PNG")
    print("preview", out)


def main() -> None:
    for folder in [
        ROOT / "Assets/_Project/Art/UI",
        ROOT / "Assets/_Project/Art/UI/Resources",
        ROOT / "Assets/_Project/Art/UI/PauseSkin",
        OUT,
        TEX,
        ICONS,
        FONTS,
        ROOT / "Assets/_Project/Scripts/UI/PauseSkin",
        ROOT / "Tools/PauseSkin",
    ]:
        folder.mkdir(parents=True, exist_ok=True)
        if "Assets" in folder.parts:
            write_folder_meta(folder)

    copy_fonts()

    save_png(make_velvet(), TEX / "velvet.png", wrap=0, tiled=True)
    save_png(make_leather(), TEX / "leather.png", wrap=0, tiled=True)
    save_png(make_vignette(), TEX / "vignette.png", wrap=1)
    save_png(make_deco_frame(), TEX / "deco_frame.png", border=(48, 48, 48, 48))
    save_png(make_button((16, 11, 12, 240), GOLD), TEX / "button_normal.png", border=(18, 18, 18, 18))
    save_png(make_button((42, 28, 14, 245), GOLD_HOT, glow=NEON_PINK), TEX / "button_hover.png", border=(18, 18, 18, 18))
    save_png(make_button((10, 8, 8, 250), GOLD_DIM, inset=True), TEX / "button_press.png", border=(18, 18, 18, 18))
    save_png(make_button((28, 28, 28, 180), (110, 110, 110, 255)), TEX / "button_disabled.png", border=(18, 18, 18, 18))
    save_png(make_button((78, 18, 28, 240), (220, 86, 86, 255)), TEX / "button_danger.png", border=(18, 18, 18, 18))
    save_png(make_button((110, 28, 36, 245), (255, 140, 140, 255), glow=NEON_PINK), TEX / "button_danger_hover.png", border=(18, 18, 18, 18))
    save_png(make_header_bar(), TEX / "header_bar.png", border=(24, 24, 24, 24))
    save_png(make_rule(), TEX / "gold_rule.png", border=(32, 0, 32, 0))

    for name, img in make_icons().items():
        save_png(img, ICONS / f"icon_{name}.png", wrap=1)

    make_preview()
    print("generated pause skin into", OUT)


if __name__ == "__main__":
    main()
