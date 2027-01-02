#!/usr/bin/env python3
"""Generate original Vegas-tycoon phone, HUD, and business badge icons."""

from __future__ import annotations

import json
import math
import re
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[5]
ICONS = Path(__file__).resolve().parents[1]
SIZES = (1024, 256, 128, 64)
NS = uuid.NAMESPACE_URL

GOLD = (242, 196, 74, 255)
GOLD_DK = (168, 122, 36, 255)
CREAM = (246, 238, 220, 255)
NAVY = (18, 16, 28, 255)
INK = (12, 10, 18, 255)
PINK = (255, 72, 156, 255)
CYAN = (64, 220, 255, 255)
RED = (232, 64, 72, 255)
GREEN = (72, 214, 132, 255)
PURPLE = (176, 96, 232, 255)
SAND = (214, 176, 122, 255)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def guid_for(rel: str) -> str:
    return uuid.uuid5(NS, "gabagool-ui-icons:" + rel.replace("\\", "/")).hex


def font(size: int, bold: bool = True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def new_canvas(size: int = 1024) -> Image.Image:
    return Image.new("RGBA", (size, size), (0, 0, 0, 0))


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def phone_tile(fill, accent) -> Image.Image:
    img = new_canvas()
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((48, 48, 976, 976), radius=220, fill=fill)
    draw.rounded_rectangle((48, 48, 976, 976), radius=220, outline=GOLD, width=28)
    draw.rounded_rectangle((92, 92, 932, 932), radius=188, outline=accent, width=10)
    return img


def glow(img: Image.Image, color, radius: int = 18) -> Image.Image:
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    overlay.paste(color, mask=img.split()[-1])
    blur = overlay.filter(ImageFilter.GaussianBlur(radius))
    out = Image.alpha_composite(blur, img)
    return out


def draw_glyph_bank(draw: ImageDraw.ImageDraw, c=GOLD):
    draw.polygon([(512, 250), (760, 390), (264, 390)], fill=c)
    draw.rectangle((300, 390, 724, 430), fill=c)
    for x in (340, 470, 600):
        draw.rectangle((x, 450, x + 70, 700), fill=c)
    draw.rectangle((280, 710, 744, 760), fill=c)


def draw_glyph_business(draw, c=GOLD):
    draw.rounded_rectangle((300, 360, 724, 760), radius=36, outline=c, width=28)
    draw.rectangle((470, 300, 554, 370), fill=c)
    draw.rectangle((300, 500, 724, 540), fill=c)
    draw.ellipse((470, 560, 554, 644), outline=c, width=18)


def draw_glyph_map(draw, c=CYAN):
    draw.polygon([(300, 300), (470, 250), (640, 310), (760, 260), (760, 740), (640, 790), (470, 730), (300, 780)], outline=c)
    draw.line((470, 250, 470, 730), fill=c, width=16)
    draw.line((640, 310, 640, 790), fill=c, width=16)
    draw.ellipse((470, 430, 590, 550), fill=PINK)
    draw.polygon([(530, 620), (490, 530), (570, 530)], fill=PINK)


def draw_glyph_missions(draw, c=GOLD):
    draw.rounded_rectangle((330, 250, 700, 780), radius=28, outline=c, width=24)
    draw.polygon([(700, 250), (780, 330), (700, 330)], fill=PINK)
    for y in (380, 500, 620):
        draw.rectangle((390, y, 640, y + 28), fill=c)
    draw.ellipse((360, 372, 420, 432), outline=CYAN, width=10)


def draw_glyph_cars(draw, c=GOLD):
    draw.rounded_rectangle((250, 470, 774, 640), radius=50, fill=c)
    draw.polygon([(340, 470), (420, 340), (640, 340), (720, 470)], fill=c)
    draw.ellipse((310, 600, 430, 720), fill=INK, outline=CYAN, width=14)
    draw.ellipse((594, 600, 714, 720), fill=INK, outline=CYAN, width=14)
    draw.rectangle((470, 380, 600, 450), fill=NAVY)


def draw_glyph_settings(draw, c=GOLD):
    cx = cy = 512
    pts = []
    for i in range(16):
        ang = i * math.pi / 8
        r = 250 if i % 2 == 0 else 175
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=c)
    draw.ellipse((392, 392, 632, 632), fill=NAVY)
    draw.ellipse((442, 442, 582, 582), outline=CYAN, width=16)


def draw_glyph_wallet(draw, c=GREEN):
    draw.rounded_rectangle((270, 340, 760, 720), radius=40, fill=c)
    draw.rounded_rectangle((560, 470, 790, 600), radius=28, fill=GOLD)
    draw.ellipse((640, 505, 700, 565), fill=NAVY)


def draw_glyph_clock(draw, c=PURPLE):
    draw.ellipse((270, 270, 754, 754), outline=c, width=28)
    draw.line((512, 512, 512, 360), fill=GOLD, width=22)
    draw.line((512, 512, 640, 560), fill=CYAN, width=18)
    draw.ellipse((492, 492, 532, 532), fill=GOLD)


def draw_glyph_players(draw, c=CYAN):
    draw.ellipse((300, 280, 460, 440), fill=c)
    draw.ellipse((564, 280, 724, 440), fill=GOLD)
    draw.pieslice((250, 470, 510, 780), 200, 340, fill=c)
    draw.pieslice((514, 470, 774, 780), 200, 340, fill=GOLD)


def draw_glyph_messages(draw, c=PINK):
    draw.rounded_rectangle((250, 280, 774, 640), radius=60, fill=c)
    draw.polygon([(360, 640), (320, 780), (500, 640)], fill=c)
    for x in (360, 500, 640):
        draw.ellipse((x, 430, x + 48, 478), fill=CREAM)


def draw_glyph_skills(draw, c=GOLD):
    draw.polygon([(512, 240), (590, 430), (790, 430), (630, 550), (690, 750), (512, 630), (334, 750), (394, 550), (234, 430), (434, 430)], fill=c)


def draw_glyph_outfit(draw, c=SAND):
    draw.polygon([(512, 250), (700, 360), (640, 420), (640, 760), (384, 760), (384, 420), (324, 360)], fill=c)
    draw.ellipse((452, 250, 572, 340), fill=NAVY)


PHONE_APPS = [
    ("bank", "Bank", (28, 46, 38, 255), GREEN, draw_glyph_bank),
    ("businesses", "Businesses", (62, 40, 22, 255), GOLD, draw_glyph_business),
    ("map", "Map", (18, 36, 58, 255), CYAN, draw_glyph_map),
    ("missions", "Missions", (48, 28, 22, 255), GOLD, draw_glyph_missions),
    ("cars", "Cars", (42, 28, 18, 255), GOLD, draw_glyph_cars),
    ("settings", "Settings", (32, 34, 42, 255), GOLD, draw_glyph_settings),
    ("wallet", "Wallet", (22, 48, 36, 255), GREEN, draw_glyph_wallet),
    ("clock", "Clock", (36, 24, 52, 255), PURPLE, draw_glyph_clock),
    ("players", "Players", (18, 40, 48, 255), CYAN, draw_glyph_players),
    ("messages", "Messages", (52, 22, 36, 255), PINK, draw_glyph_messages),
    ("skills", "Skills", (42, 32, 18, 255), GOLD, draw_glyph_skills),
    ("outfit_shop", "Outfit shop", (40, 32, 24, 255), SAND, draw_glyph_outfit),
]


def make_phone_icon(app_id, fill, accent, glyph) -> Image.Image:
    img = phone_tile(fill, accent)
    draw = ImageDraw.Draw(img)
    glyph(draw)
    return img


def make_hud_cash() -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    d.ellipse((140, 140, 884, 884), fill=(28, 48, 32, 255), outline=GOLD, width=36)
    d.ellipse((220, 220, 804, 804), outline=GREEN, width=16)
    d.text((512, 530), "$", font=font(420), fill=GOLD, anchor="mm")
    return img


def make_hud_income() -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((120, 180, 904, 844), radius=160, fill=(22, 36, 28, 255), outline=GOLD, width=28)
    d.polygon([(280, 640), (430, 470), (560, 560), (760, 300), (760, 400), (560, 680), (430, 590), (280, 740)], fill=GREEN)
    d.polygon([(700, 300), (820, 300), (820, 420)], fill=GOLD)
    return img


def make_hud_objective() -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    d.ellipse((150, 150, 874, 874), outline=GOLD, width=32)
    d.ellipse((270, 270, 754, 754), outline=CYAN, width=24)
    d.ellipse((400, 400, 624, 624), fill=PINK)
    d.polygon([(512, 120), (560, 230), (464, 230)], fill=GOLD)
    return img


def make_hud_e() -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((180, 160, 844, 860), radius=120, fill=(36, 32, 28, 255), outline=GOLD, width=28)
    d.rounded_rectangle((230, 210, 794, 760), radius=90, fill=(58, 50, 40, 255), outline=SAND, width=12)
    d.rounded_rectangle((250, 780, 774, 860), radius=30, fill=(24, 20, 18, 255))
    d.text((512, 490), "E", font=font(420), fill=CREAM, anchor="mm")
    return img


def badge_base(accent) -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    d.ellipse((70, 70, 954, 954), fill=NAVY, outline=GOLD, width=36)
    d.ellipse((130, 130, 894, 894), outline=accent, width=14)
    return img


def initials(name: str) -> str:
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", name) if p]
    if not parts:
        return "BZ"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def make_monogram_badge(name: str, accent, subtitle: str = "") -> Image.Image:
    img = badge_base(accent)
    d = ImageDraw.Draw(img)
    d.text((512, 470), initials(name), font=font(280), fill=CREAM, anchor="mm")
    label = name if len(name) <= 18 else name[:16] + "…"
    d.text((512, 760), label.upper(), font=font(54), fill=GOLD, anchor="mm")
    if subtitle:
        d.text((512, 830), subtitle.upper(), font=font(36, bold=False), fill=SAND, anchor="mm")
    return img


def make_core_badge(kind: str, name: str, accent) -> Image.Image:
    img = badge_base(accent)
    d = ImageDraw.Draw(img)
    if kind == "diner":
        d.rounded_rectangle((300, 430, 724, 560), radius=40, fill=SAND)
        d.ellipse((340, 300, 684, 470), fill=GOLD)
        d.rectangle((360, 560, 664, 700), fill=RED)
    elif kind == "lounge":
        d.polygon([(512, 250), (590, 430), (780, 430), (630, 540), (690, 730), (512, 620), (334, 730), (394, 540), (244, 430), (434, 430)], fill=PINK)
    elif kind == "pawn":
        d.ellipse((360, 280, 664, 584), outline=GOLD, width=28)
        d.polygon([(512, 560), (430, 760), (594, 760)], fill=CYAN)
    elif kind == "club":
        d.rounded_rectangle((300, 340, 724, 700), radius=40, outline=GOLD, width=24)
        d.text((512, 520), "G", font=font(260), fill=GOLD, anchor="mm")
    elif kind == "pelican":
        d.ellipse((300, 360, 620, 680), fill=CREAM)
        d.polygon([(600, 430), (820, 500), (600, 560)], fill=GOLD)
        d.ellipse((400, 430, 460, 490), fill=INK)
    elif kind == "bank":
        draw_glyph_bank(d, GOLD)
    elif kind == "syndicate":
        d.polygon([(512, 240), (760, 700), (264, 700)], outline=RED)
        d.rectangle((470, 430, 554, 620), fill=RED)
        d.ellipse((470, 650, 554, 734), fill=RED)
    elif kind == "casino":
        d.rounded_rectangle((300, 300, 724, 724), radius=40, outline=GOLD, width=22)
        d.ellipse((390, 390, 500, 500), fill=RED)
        d.ellipse((524, 390, 634, 500), fill=CREAM)
        d.ellipse((390, 524, 500, 634), fill=CREAM)
        d.ellipse((524, 524, 634, 634), fill=RED)
    else:
        d.text((512, 500), initials(name), font=font(260), fill=CREAM, anchor="mm")
    d.text((512, 820), name.upper()[:18], font=font(48), fill=GOLD, anchor="mm")
    return img


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return s or "business"


def accent_for(name: str):
    n = name.lower()
    if any(k in n for k in ("casino", "resort", "hotel")):
        return GOLD
    if any(k in n for k in ("pawn", "loan")):
        return GREEN
    if any(k in n for k in ("chapel", "wedding")):
        return PINK
    if any(k in n for k in ("bank", "credit")):
        return CYAN
    if any(k in n for k in ("bar", "lounge", "club", "grill")):
        return PURPLE
    if any(k in n for k in ("cafe", "diner", "restaurant", "pizza", "taco")):
        return SAND
    return GOLD


def collect_named_businesses() -> list[dict]:
    found = {}
    data = ROOT / "Assets/_Project/City/Data"
    files = list(data.glob("*layout*.json"))
    files += list((data / "ring01").glob("*.json"))
    files += list((data / "ring02").glob("*.json"))
    for path in files:
        try:
            layout = json.loads(path.read_text())
        except Exception:
            continue
        for b in layout.get("buildings") or []:
            if not b.get("enterable"):
                continue
            name = (b.get("name") or "").strip()
            if not name:
                continue
            bid = "city." + slug(name)
            found[bid] = {"id": bid, "name": name, "source": "city-layout"}
    return [found[k] for k in sorted(found)]


CORE_BUSINESSES = [
    ("biz.0.lucky7_diner", "Lucky 7 Diner", "diner", PINK),
    ("biz.1.neon_lounge", "Neon Lounge", "lounge", PURPLE),
    ("biz.2.high_roller_pawn", "High Roller Pawn", "pawn", GREEN),
    ("biz.3.golden_gabagool_club", "Golden Gabagool Club", "club", GOLD),
    ("biz.4.pelican_meals", "Pelican Meals", "pelican", CYAN),
    ("biz.first_vegas_bank", "First Vegas Bank", "bank", GOLD),
    ("biz.vegas_syndicate", "Vegas Syndicate", "syndicate", RED),
    ("biz.first_la_bank", "First LA Bank", "bank", GOLD),
    ("vegas.poi.fremont", "Fremont Street", "casino", CYAN),
    ("vegas.poi.golden_nugget", "Golden Nugget", "casino", GOLD),
    ("vegas.poi.bellagio", "Bellagio", "casino", CYAN),
    ("vegas.poi.caesars", "Caesars Palace", "casino", GOLD),
    ("vegas.poi.luxor", "Luxor", "casino", GOLD),
    ("vegas.poi.wynn", "Wynn", "casino", GOLD),
]

CATEGORIES = [
    ("category.casino", "Casino", "casino", GOLD),
    ("category.restaurant", "Restaurant", "diner", SAND),
    ("category.retail", "Retail", "generic", CYAN),
    ("category.bank", "Bank", "bank", GOLD),
    ("category.pawn", "Pawn Shop", "pawn", GREEN),
    ("category.chapel", "Wedding Chapel", "generic", PINK),
    ("category.bar", "Bar", "lounge", PURPLE),
    ("category.nightclub", "Nightclub", "lounge", PINK),
    ("category.showroom", "Showroom", "generic", GOLD),
    ("category.buffet", "Buffet", "diner", SAND),
    ("category.warehouse", "Warehouse", "generic", SAND),
    ("category.office", "Office", "generic", CYAN),
]

COMPANIES = [
    ("company.0", "Vegas Gold", GOLD),
    ("company.1", "Neon Cyan", CYAN),
    ("company.2", "Strip Crimson", RED),
    ("company.3", "Emerald Felt", GREEN),
    ("company.100", "Duke Harlan", (219, 56, 46, 255)),
    ("company.101", "Marnie Keene", (56, 158, 122, 255)),
    ("company.102", "Vito Santoro", (199, 107, 235, 255)),
    ("company.103", "Nix Calder", (107, 97, 87, 255)),
]


def write_svg(path: Path, title: str, accent: str) -> None:
    path.write_text(
        f'''<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">
  <title>{title}</title>
  <rect x="48" y="48" width="928" height="928" rx="220" fill="#12101c" stroke="#f2c44a" stroke-width="28"/>
  <circle cx="512" cy="512" r="220" fill="none" stroke="{accent}" stroke-width="18"/>
  <text x="512" y="540" text-anchor="middle" font-family="DejaVu Sans" font-size="120" fill="#f6eedc">{title[:10]}</text>
</svg>
'''
    )


def write_meta_folder(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_text(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n"
    )


def write_meta_script(path: Path, rel: str) -> None:
    Path(str(path) + ".meta").write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid_for(rel)}\n"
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


def write_sprite_meta(path: Path, rel: str, size: int) -> None:
    Path(str(path) + ".meta").write_text(
        f"""fileFormatVersion: 2
guid: {guid_for(rel)}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 0
    sRGBTexture: 1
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
  streamingMipmaps: 0
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: {max(size, 64)}
  textureSettings:
    serializedVersion: 2
    filterMode: 1
    aniso: 1
    mipBias: 0
    wrapU: 1
    wrapV: 1
    wrapW: 1
  nPOTScale: 0
  lightmap: 0
  compressionQuality: 100
  spriteMode: 1
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 0
  alphaUsage: 1
  alphaIsTransparency: 1
  spriteTessellationMethod: 0
  spriteTessellationDetail: -1
  spriteGeometrySubdivision: -1
  textureType: 8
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
    maxTextureSize: {max(size, 64)}
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 1
    compressionQuality: 100
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 1
  spriteSheet:
    serializedVersion: 2
    sprites: []
    outline: []
    physicsShape: []
    bones: []
    spriteID: {guid_for(rel + ':sprite')}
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


def export_icon(img: Image.Image, folder: Path, stem: str) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    master = folder / f"{stem}_1024.png"
    img.save(master)
    write_sprite_meta(master, str(master.relative_to(ROOT)), 1024)
    paths[1024] = str(master.relative_to(ROOT))
    for size in (256, 128, 64):
        out = folder / f"{stem}_{size}.png"
        img.resize((size, size), Image.Resampling.LANCZOS).save(out)
        write_sprite_meta(out, str(out.relative_to(ROOT)), size)
        paths[size] = str(out.relative_to(ROOT))
    svg = folder / f"{stem}.svg"
    write_svg(svg, stem, "#f2c44a")
    write_meta_text(svg, str(svg.relative_to(ROOT)))
    paths["svg"] = str(svg.relative_to(ROOT))
    return paths


def contact_sheet(entries: list[tuple[str, Path]], dest: Path) -> None:
    cols = 12
    cell = 96
    rows = math.ceil(len(entries) / cols)
    sheet = Image.new("RGBA", (cols * cell + 24, rows * cell + 48), (16, 14, 22, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 10), "Gabagool UI icons", font=font(22), fill=GOLD)
    for i, (label, path) in enumerate(entries):
        icon = Image.open(path).convert("RGBA").resize((72, 72), Image.Resampling.LANCZOS)
        x = 12 + (i % cols) * cell
        y = 40 + (i // cols) * cell
        sheet.paste(icon, (x + 8, y), icon)
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest)
    write_sprite_meta(dest, str(dest.relative_to(ROOT)), sheet.size[0])


def main() -> None:
    for folder in (
        ROOT / "Assets/_Project/UI",
        ICONS,
        ICONS / "Phone",
        ICONS / "Hud",
        ICONS / "Businesses",
        ICONS / "Categories",
        ICONS / "Companies",
        ICONS / "Tools",
        ICONS / "Editor",
    ):
        folder.mkdir(parents=True, exist_ok=True)
        write_meta_folder(folder, str(folder.relative_to(ROOT)))

    wiring = []
    sheet_items = []

    for app_id, label, fill, accent, glyph in PHONE_APPS:
        img = make_phone_icon(app_id, fill, accent, glyph)
        paths = export_icon(img, ICONS / "Phone", f"phone_{app_id}")
        wiring.append({"kind": "phone", "id": app_id, "label": label, "paths": paths})
        sheet_items.append((label, ICONS / "Phone" / f"phone_{app_id}_128.png"))

    hud = [
        ("cash", "Cash", make_hud_cash()),
        ("income", "Income", make_hud_income()),
        ("objective", "Objective", make_hud_objective()),
        ("interact_e", "Interact E", make_hud_e()),
    ]
    for hid, label, img in hud:
        paths = export_icon(img, ICONS / "Hud", f"hud_{hid}")
        wiring.append({"kind": "hud", "id": hid, "label": label, "paths": paths})
        sheet_items.append((label, ICONS / "Hud" / f"hud_{hid}_128.png"))

    for bid, name, kind, accent in CORE_BUSINESSES:
        img = make_core_badge(kind, name, accent)
        paths = export_icon(img, ICONS / "Businesses", slug(bid))
        wiring.append({"kind": "business", "id": bid, "label": name, "paths": paths})
        sheet_items.append((name, ICONS / "Businesses" / f"{slug(bid)}_128.png"))

    for bid, name, kind, accent in CATEGORIES:
        img = make_core_badge(kind, name, accent)
        paths = export_icon(img, ICONS / "Categories", slug(bid))
        wiring.append({"kind": "category", "id": bid, "label": name, "paths": paths})
        sheet_items.append((name, ICONS / "Categories" / f"{slug(bid)}_128.png"))

    for cid, name, accent in COMPANIES:
        img = make_monogram_badge(name, accent, "company")
        paths = export_icon(img, ICONS / "Companies", slug(cid))
        wiring.append({"kind": "company", "id": cid, "label": name, "paths": paths})
        sheet_items.append((name, ICONS / "Companies" / f"{slug(cid)}_128.png"))

    named = collect_named_businesses()
    core_names = {n.lower() for _, n, _, _ in CORE_BUSINESSES}
    for rec in named:
        if rec["name"].lower() in core_names:
            continue
        img = make_monogram_badge(rec["name"], accent_for(rec["name"]))
        paths = export_icon(img, ICONS / "Businesses", rec["id"].replace(".", "_"))
        wiring.append({"kind": "business", "id": rec["id"], "label": rec["name"], "paths": paths, "source": rec["source"]})
        sheet_items.append((rec["name"], ICONS / "Businesses" / f"{rec['id'].replace('.', '_')}_128.png"))

    contact = ICONS / "contact_sheet.png"
    contact_sheet(sheet_items, contact)

    (ICONS / "icon_manifest.json").write_text(json.dumps({"icons": wiring, "count": len(wiring)}, indent=2) + "\n")
    write_meta_text(ICONS / "icon_manifest.json", str((ICONS / "icon_manifest.json").relative_to(ROOT)))
    print(f"generated {len(wiring)} icons")


if __name__ == "__main__":
    main()
