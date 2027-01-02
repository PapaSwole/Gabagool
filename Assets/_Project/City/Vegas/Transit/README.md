# Vegas Transit

Cross-cutting elevated transit for the 1:1 Las Vegas valley.

- Monorail guideway and seven stations, SAHARA to MGM Grand
- Vegas Loop station portals at LVCC and resorts
- Strip pedestrian bridges at Tropicana, Harmon, Flamingo, and Spring Mountain
- Deuce bus shelters on Strip sidewalks

World frame matches Ring 0-2: Fremont origin `36.17005, -115.14155`, `+X` east, `+Z` north, 1 unit = 1 m. The placement utility reads `config/cities/vegas.json` when that file is present.

```bash
python3 Assets/_Project/City/Vegas/Transit/Editor/generate_transit.py
python3 Assets/_Project/City/Vegas/Transit/Editor/validate_transit.py
blender --background --python Assets/_Project/City/Vegas/Transit/Editor/render_previews.py
```

Scene: `Scenes/Vegas_Transit.unity` (additive, no camera / lights / NetworkManager).
Manifest: `Assets/_Project/City/Data/vegas/transit/vegas_transit_manifest.json`.

Freeway decks stay with bot-12. This layer does not emit motorway geometry.

Visual checks: `Docs/VISUAL_CHECKLIST.md`.
Licenses: `CREDITS.md`.
