# LA nightlife interiors (Fabio-LA-int-2)

Modular nightclub and bar kits that snap into city storefronts through Core (`LAInteriorSnapper` + `LAStorefrontInteriorSlot`).

## Kits

| Category | S 6x8 | M 10x14 | L 16x24 |
| --- | --- | --- | --- |
| Nightclub | Sunset, Hollywood | Sunset, Hollywood | Sunset, Hollywood (double-height mezzanine VIP) |
| Bar | Sunset, Hollywood | Sunset, Hollywood | Sunset, Hollywood (rooftop-lounge mezzanine) |

Nightclub dressing: dance floor, DJ booth, bar, VIP booths, coat check, bouncer rope outside the clear zone, restrooms, back-of-house door.

Bar dressing: long bar, booths, pool table, jukebox, back office, back door.

Door socket sits at the floor-center of the 2.4 x 2.8 m opening, local +Z into the room. A 1.5 x 2.4 m clear zone inside every door stays free of props and blocking colliders.

## Build / validate

- Editor: `Tools > Gabagool > LA Interiors > Build Nightlife Kits`
- Editor: `Tools > Gabagool > LA Interiors > Validate Nightlife Kits`
- Cloud (no Unity license):

```bash
python3 Assets/_Project/Interiors/LA/Nightlife/Tools/generate_nightlife_kits.py
python3 Assets/_Project/Interiors/LA/Nightlife/Tools/validate_nightlife_kits.py
```

Re-run the generator after Core lands so DoorSocket / OwnershipHook / kit ScriptableObject GUIDs bind.
