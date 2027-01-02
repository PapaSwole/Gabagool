#!/usr/bin/env python3
"""Validate the Fabio-bot-23 premium pause-menu art kit and skin hook."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Assets/_Project/Art/UI/Resources/GabagoolPauseSkin"
SKIN = ROOT / "Assets/_Project/Art/UI/PauseSkin"
SCRIPTS = ROOT / "Assets/_Project/Scripts/UI/PauseSkin"
CONTROLLER = ROOT / "Assets/_Project/Scripts/UI/Menu/PauseMenuController.cs"

passed = 0
failed = 0
lines: list[str] = []


def check(ok: bool, label: str) -> None:
    global passed, failed
    if ok:
        passed += 1
        lines.append("PASS: " + label)
    else:
        failed += 1
        lines.append("FAIL: " + label)


def guid_ok(path: Path) -> bool:
    meta = Path(str(path) + ".meta")
    if not meta.exists():
        return False
    return re.search(r"^guid: [0-9a-f]{32}$", meta.read_text(), re.M) is not None


def collect_guids() -> list[str]:
    found: list[str] = []
    for meta in (ROOT / "Assets").rglob("*.meta"):
        match = re.search(r"^guid: ([0-9a-f]{32})$", meta.read_text(errors="ignore"), re.M)
        if match:
            found.append(match.group(1))
    return found


def main() -> int:
    required = [
        ART / "Textures/velvet.png",
        ART / "Textures/leather.png",
        ART / "Textures/vignette.png",
        ART / "Textures/deco_frame.png",
        ART / "Textures/button_normal.png",
        ART / "Textures/button_hover.png",
        ART / "Textures/button_press.png",
        ART / "Textures/button_disabled.png",
        ART / "Textures/button_danger.png",
        ART / "Textures/button_danger_hover.png",
        ART / "Textures/header_bar.png",
        ART / "Textures/gold_rule.png",
        ART / "Fonts/Cinzel-Regular.ttf",
        ART / "Fonts/Cinzel-Bold.ttf",
        ART / "Fonts/SourceSans3-Regular.ttf",
        ART / "Fonts/SourceSans3-Semibold.ttf",
        ART / "Fonts/Cinzel-OFL.txt",
        ART / "Fonts/SourceSans3-OFL.txt",
        ART / "Icons/icon_resume.png",
        ART / "Icons/icon_settings.png",
        ART / "Icons/icon_controls.png",
        ART / "Icons/icon_save.png",
        ART / "Icons/icon_load.png",
        ART / "Icons/icon_quit.png",
        ART / "Icons/icon_map.png",
        ART / "Icons/icon_businesses.png",
        ART / "Icons/icon_players.png",
        ART / "Icons/icon_cash.png",
        ART / "Icons/icon_networth.png",
        ART / "Icons/icon_objective.png",
        SKIN / "PauseMenuTheme.uss",
        SKIN / "README.md",
        SKIN / "LICENSES.md",
        SCRIPTS / "PauseMenuSkinApplier.cs",
        SCRIPTS / "PauseMenuSkinButtonFx.cs",
        SCRIPTS / "PauseMenuSkinLibrary.cs",
    ]
    for path in required:
        check(path.exists() and path.stat().st_size > 40, f"{path.relative_to(ROOT)} present")
        if path.suffix != ".md":
            check(guid_ok(path), f"{path.name} meta guid")

    cinzel = (ART / "Fonts/Cinzel-OFL.txt").read_text(errors="ignore") if (ART / "Fonts/Cinzel-OFL.txt").exists() else ""
    source = (ART / "Fonts/SourceSans3-OFL.txt").read_text(errors="ignore") if (ART / "Fonts/SourceSans3-OFL.txt").exists() else ""
    check("SIL OPEN FONT LICENSE" in cinzel and "Cinzel" in cinzel, "Cinzel OFL license present")
    check("SIL OPEN FONT LICENSE" in source and "Source" in source, "Source Sans 3 OFL license present")

    licenses = (SKIN / "LICENSES.md").read_text() if (SKIN / "LICENSES.md").exists() else ""
    check("Open Font License" in licenses and "CC0" in licenses, "LICENSES.md lists OFL fonts and CC0 art")

    frame_meta = (ART / "Textures/deco_frame.png.meta").read_text() if (ART / "Textures/deco_frame.png.meta").exists() else ""
    check("spriteBorder: {x: 48, y: 48, z: 48, w: 48}" in frame_meta, "deco frame is 9-sliced")
    check("textureType: 8" in frame_meta, "deco frame imported as sprite")

    velvet_meta = (ART / "Textures/velvet.png.meta").read_text() if (ART / "Textures/velvet.png.meta").exists() else ""
    check("wrapU: 0" in velvet_meta and "wrapV: 0" in velvet_meta, "velvet texture repeats")

    applier = (SCRIPTS / "PauseMenuSkinApplier.cs").read_text() if (SCRIPTS / "PauseMenuSkinApplier.cs").exists() else ""
    library = (SCRIPTS / "PauseMenuSkinLibrary.cs").read_text() if (SCRIPTS / "PauseMenuSkinLibrary.cs").exists() else ""
    fx = (SCRIPTS / "PauseMenuSkinButtonFx.cs").read_text() if (SCRIPTS / "PauseMenuSkinButtonFx.cs").exists() else ""
    combined = applier + library + fx
    check("PauseMenuCanvas" in applier and "PauseCard" in applier and "PauseBackdrop" in applier, "applier binds current pause names")
    check("MapPanel" in applier and "BusinessList" in applier and "SaveLoad" in applier, "applier binds richer pause section names")
    check("PauseMenuController.Instance" in applier, "applier waits for pause controller")
    check("GetInstanceID" not in combined, "skin scripts do not call GetInstanceID")
    check("onClick" not in applier, "applier does not rebind button clicks")

    check(CONTROLLER.exists(), "PauseMenuController.cs exists on this branch")
    try:
        diff = subprocess.check_output(
            ["git", "diff", "origin/main", "--", str(CONTROLLER.relative_to(ROOT))],
            cwd=ROOT,
            text=True,
        )
        check(diff.strip() == "", "PauseMenuController.cs is unmodified versus origin/main")
    except subprocess.CalledProcessError:
        check(False, "could not diff PauseMenuController.cs against origin/main")

    gameplay = [
        ROOT / "Assets/_Project/Scripts/Core/GameplayInputGate.cs",
        ROOT / "Assets/_Project/Scripts/UI/Menu/SettingsPanel.cs",
        ROOT / "Assets/_Project/Scripts/UI/Menu/VegasUi.cs",
    ]
    for path in gameplay:
        try:
            diff = subprocess.check_output(
                ["git", "diff", "origin/main", "--", str(path.relative_to(ROOT))],
                cwd=ROOT,
                text=True,
            )
            check(diff.strip() == "", f"{path.name} is unmodified versus origin/main")
        except subprocess.CalledProcessError:
            check(False, f"could not diff {path.name}")

    guids = collect_guids()
    check(len(guids) == len(set(guids)), "all Asset GUIDs are unique")

    uss = (SKIN / "PauseMenuTheme.uss").read_text() if (SKIN / "PauseMenuTheme.uss").exists() else ""
    check(".pause-button:hover" in uss and "--pause-gold" in uss, "USS theme includes gold hover states")

    print("\n".join(lines))
    print(f"{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
