#!/usr/bin/env python3
"""Validate story cast and questline JSON without Unity."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CAST_PATH = ROOT / "Resources" / "StoryCast" / "cast.json"
QUEST_PATH = ROOT / "Resources" / "StoryCast" / "questline.json"

COMPLETE_IDS = {
    "BlueSoldier_Female",
    "BlueSoldier_Male",
    "Casual2_Female",
    "Casual2_Male",
    "Casual3_Female",
    "Casual3_Male",
    "Casual_Bald",
    "Casual_Female",
    "Casual_Male",
    "Chef_Female",
    "Chef_Male",
    "Cowboy_Female",
    "Cowboy_Male",
    "Doctor_Female_Old",
    "Doctor_Female_Young",
    "Doctor_Male_Old",
    "Doctor_Male_Young",
    "Kimono_Female",
    "Kimono_Male",
    "OldClassy_Female",
    "OldClassy_Male",
    "Soldier_Female",
    "Soldier_Male",
    "Suit_Female",
    "Suit_Male",
    "Worker_Female",
    "Worker_Male",
}

MODULAR_IDS = {
    "men_casual",
    "men_casual2",
    "men_suit",
    "men_worker",
    "women_casual",
    "women_formal",
    "women_suit",
    "women_worker",
}

FORBIDDEN_NAMES = {
    "siegel",
    "wynn",
    "adelson",
    "sinatra",
    "liberace",
    "harrison",
    "spilotro",
    "bugs",
    "freeman",
}


def fail(message: str) -> None:
    print("FAIL:", message)
    sys.exit(1)


def main() -> None:
    cast = json.loads(CAST_PATH.read_text())
    quest = json.loads(QUEST_PATH.read_text())
    characters = cast.get("characters") or []
    beats = quest.get("beats") or []

    if len(characters) != 10:
        fail(f"expected 10 characters, got {len(characters)}")
    if not (8 <= len(beats) <= 12):
        fail(f"expected 8-12 beats, got {len(beats)}")

    ids = []
    silhouettes = set()
    for character in characters:
        cid = character.get("id")
        name = character.get("displayName") or ""
        if not cid or cid in ids:
            fail(f"duplicate or missing id: {cid}")
        ids.append(cid)
        for field in ("role", "homeLocation", "personality", "backstory", "anchorName"):
            if not character.get(field):
                fail(f"{cid} missing {field}")
        lines = character.get("signatureLines") or []
        if len(lines) < 3:
            fail(f"{cid} needs at least 3 signature lines")
        lowered = name.lower()
        for banned in FORBIDDEN_NAMES:
            if banned in lowered:
                fail(f"{cid} uses a non-parody name token: {banned}")
        if character.get("useCompleteOutfit"):
            source = character.get("completeSourceId")
            if source not in COMPLETE_IDS:
                fail(f"{cid} unknown complete source {source}")
        for key in ("headSourceId", "bodySourceId", "legsSourceId", "feetSourceId"):
            source = character.get(key)
            if source and source not in MODULAR_IDS:
                fail(f"{cid} unknown modular source {source}")
        silhouettes.add(
            (
                character.get("completeSourceId"),
                character.get("bodyType"),
                round(float(character.get("heightScale") or 1), 2),
                round(float(character.get("widthScale") or 1), 2),
                character.get("headwear"),
            )
        )

    if len(silhouettes) < 10:
        fail("each character needs a distinct silhouette")

    beat_ids = set()
    used = set()
    for beat in beats:
        bid = beat.get("id")
        cid = beat.get("characterId")
        if not bid or bid in beat_ids:
            fail(f"duplicate or missing beat id: {bid}")
        beat_ids.add(bid)
        if cid not in ids:
            fail(f"beat {bid} references unknown character {cid}")
        used.add(cid)
        if not beat.get("dialogue"):
            fail(f"beat {bid} missing dialogue")
        if int(beat.get("rewardCash") or 0) < 0:
            fail(f"beat {bid} has negative reward")

    missing = [cid for cid in ids if cid not in used]
    if missing:
        fail("characters unused by questline: " + ", ".join(missing))

    print(f"OK: {len(characters)} characters, {len(beats)} beats, all referenced.")


if __name__ == "__main__":
    main()
