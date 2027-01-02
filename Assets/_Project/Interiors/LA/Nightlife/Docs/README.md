# Vegas nightlife interiors (Fabio-LA-int-2)

Modular Strip nightclub and Vegas bar kits that snap into city storefronts through Core (`LAInteriorSnapper` + `LAStorefrontInteriorSlot`). Folder stays `Interiors/LA/Nightlife`.

## Kits

| Category | S 6x8 | M 10x14 | L 16x24 |
| --- | --- | --- | --- |
| Nightclub | Strip, Mega | Strip, Mega | Strip, Mega (mezzanine VIP + dayclub pool terrace) |
| Bar | Fremont, Lounge, Sports | Fremont, Lounge, Sports | Fremont, Lounge, Sports (lounge mezzanine) |

Nightclub dressing: dance floor, DJ booth, bar, VIP booths, coat check, bouncer rope outside the clear zone, restrooms, back-of-house door. L adds a pool/dayclub terrace.

Bar dressing: long bar, booths, pool table, jukebox, back office, back door. Fremont variants add a canopy-style LED vault. Sports variants add TV walls. Casino floors, showrooms, chapels, and pawn shops are out of scope.

Door socket sits at the floor-center of the 2.4 x 2.8 m opening, local +Z into the room. A 1.5 x 2.4 m clear zone inside every door stays free of props and blocking colliders.

## Quality pass

Each kit carries `LANightlifeLookRandomizer`. At snap time it reads `LAStorefrontInteriorSlot.seed` and enables one of `Look_0`, `Look_1`, or `Look_2` (sign name, neon accent, wear, and clutter). Clutter with names starting `Clutter_` is jittered from the same seed. Look props have no colliders.

The front 3-4 m is dressed for the street: marquee and sign facing out, host stand, lit bottle or tap display, and a curtain that hides back-of-house from the glass. `WindowCard` is a parallax interior card (`NightlifeWindowCard.shader`) shown only past 28 m, when the dressed room renderers are disabled.

## Build / validate

- Editor: `Tools > Gabagool > LA Interiors > Build Nightlife Kits`
- Editor: `Tools > Gabagool > LA Interiors > Validate Nightlife Kits`
- Cloud (no Unity license):

```bash
python3 Assets/_Project/Interiors/LA/Nightlife/Tools/generate_nightlife_kits.py
python3 Assets/_Project/Interiors/LA/Nightlife/Tools/validate_nightlife_kits.py
```

Re-run the generator after Core lands so DoorSocket / OwnershipHook / kit ScriptableObject GUIDs bind.
