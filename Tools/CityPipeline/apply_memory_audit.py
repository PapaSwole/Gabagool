#!/usr/bin/env python3
"""Apply committed memory-audit importer and player-setting changes.

Safe to re-run. Does not delete assets. Duplicate LOD meshes are reported only,
because prefabs reference them by unique GUID.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "Assets/_Project"


def patch_text(path: Path, replacements: list[tuple[str, str]]) -> bool:
    text = path.read_text()
    orig = text
    for old, new in replacements:
        text = text.replace(old, new)
    if text == orig:
        return False
    path.write_text(text)
    return True


def audit_duplicates() -> list[list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    for path in PROJECT.rglob("*"):
        if not path.is_file() or path.suffix == ".meta":
            continue
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".tga", ".ogg", ".fbx", ".obj"}:
            continue
        digest = hashlib.md5(path.read_bytes()).hexdigest()
        groups[digest].append(str(path.relative_to(ROOT)))
    return [sorted(v) for v in groups.values() if len(v) > 1]


def patch_city_meshes() -> int:
    changed = 0
    for path in (PROJECT / "City").rglob("*.obj.meta"):
        if patch_text(
            path,
            [
                ("isReadable: 1", "isReadable: 0"),
                ("generateSecondaryUV: 1", "generateSecondaryUV: 0"),
                ("meshCompression: 0", "meshCompression: 2"),
                ("meshCompression: 1", "meshCompression: 2"),
                ("optimizeMeshPolygons: 0", "optimizeMeshPolygons: 1"),
                ("optimizeMeshVertices: 0", "optimizeMeshVertices: 1"),
            ],
        ):
            changed += 1
    return changed


def patch_fbx() -> int:
    changed = 0
    for path in PROJECT.rglob("*.fbx.meta"):
        text = path.read_text()
        orig = text
        text = text.replace("meshCompression: 0", "meshCompression: 2")
        text = text.replace("isReadable: 1", "isReadable: 0")
        text = text.replace("optimizeGameObjects: 0", "optimizeGameObjects: 1")
        if "importAnimation: 1" in text:
            text = text.replace("animationCompression: 1", "animationCompression: 2")
            text = text.replace("animationCompression: 0", "animationCompression: 2")
            text = text.replace("removeConstantScaleCurves: 0", "removeConstantScaleCurves: 1")
        if text != orig:
            path.write_text(text)
            changed += 1
    return changed


def patch_audio() -> int:
    changed = 0
    audio_root = PROJECT / "Audio"
    for path in audio_root.rglob("*.ogg.meta"):
        text = path.read_text()
        orig = text
        rel = str(path).replace("\\", "/")
        ambience = "/Ambience/" in rel or "/Music/" in rel or "loop" in path.name.lower()
        ui = "/SFX/ui_" in rel
        text = text.replace("forceToMono: 0", "forceToMono: 1")
        if ambience:
            text = text.replace("sampleRateSetting: 0", "sampleRateSetting: 2")
            text = text.replace("sampleRateOverride: 44100", "sampleRateOverride: 22050")
            text = text.replace("quality: 0.45", "quality: 0.35")
            text = text.replace("quality: 0.6", "quality: 0.4")
        elif not ui:
            text = text.replace("sampleRateSetting: 0", "sampleRateSetting: 2")
            text = text.replace("sampleRateOverride: 44100", "sampleRateOverride: 22050")
            text = text.replace("quality: 0.6", "quality: 0.45")
        if text != orig:
            path.write_text(text)
            changed += 1
    return changed


def add_platform_override(text: str, target: str, fmt: int, max_size: int) -> str:
    if f"buildTarget: {target}" in text:
        return text
    block = (
        "  - serializedVersion: 3\n"
        f"    buildTarget: {target}\n"
        f"    maxTextureSize: {max_size}\n"
        "    resizeAlgorithm: 0\n"
        f"    textureFormat: {fmt}\n"
        "    textureCompression: 1\n"
        "    compressionQuality: 50\n"
        "    crunchedCompression: 0\n"
        "    allowsAlphaSplitting: 0\n"
        "    overridden: 1\n"
        "    ignorePlatformSupport: 0\n"
        "    androidETC2FallbackOverride: 0\n"
        "    forceMaximumCompressionQuality_BC6H_BC7: 0\n"
    )
    needle = "  spriteSheet:"
    if needle not in text:
        return text
    return text.replace(needle, block + needle, 1)


def patch_textures() -> int:
    changed = 0
    for path in PROJECT.rglob("*"):
        if not str(path).endswith((".png.meta", ".jpg.meta", ".jpeg.meta", ".tga.meta")):
            continue
        text = path.read_text()
        if "TextureImporter:" not in text:
            continue
        orig = text
        max_size = 2048 if "maxTextureSize: 2048" in text else 1024
        # BC7 = 25, ASTC_6x6 = 50
        text = add_platform_override(text, "Standalone", 25, max_size)
        text = add_platform_override(text, "Android", 50, min(max_size, 1024))
        if "crunchedCompression: 0" in text and "/Kenney_UIPack/" in str(path).replace("\\", "/"):
            text = text.replace("crunchedCompression: 0", "crunchedCompression: 1")
        if text != orig:
            path.write_text(text)
            changed += 1
    return changed


def patch_player_settings() -> None:
    path = ROOT / "ProjectSettings/ProjectSettings.asset"
    text = path.read_text()
    text = text.replace("StripUnusedMeshComponents: 0", "StripUnusedMeshComponents: 1")
    text = text.replace("mipStripping: 0", "mipStripping: 1")
    text = text.replace("gcIncremental: 0", "gcIncremental: 1")
    if "scriptingBackend:\n    Android: 1\n" in text and "Standalone: 1" not in text.split("scriptingBackend:")[1][:80]:
        text = text.replace("scriptingBackend:\n    Android: 1\n", "scriptingBackend:\n    Android: 1\n    Standalone: 1\n")
    if "managedStrippingLevel: {}" in text:
        text = text.replace(
            "managedStrippingLevel: {}",
            "managedStrippingLevel:\n    Standalone: 2\n    Android: 3",
        )
    if "il2cppCompilerConfiguration: {}" in text:
        text = text.replace(
            "il2cppCompilerConfiguration: {}",
            "il2cppCompilerConfiguration:\n    Standalone: 1\n    Android: 1",
        )
    path.write_text(text)


def main() -> int:
    dups = audit_duplicates()
    print(f"duplicate content groups: {len(dups)}")
    for group in dups:
        print("  " + " | ".join(group))
    print("city meshes patched", patch_city_meshes())
    print("fbx patched", patch_fbx())
    print("audio patched", patch_audio())
    print("textures patched", patch_textures())
    patch_player_settings()
    print("player settings patched")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
