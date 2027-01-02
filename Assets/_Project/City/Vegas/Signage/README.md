# Vegas neon and signage

Cross-cutting neon and wayfinding layer for the 1:1 Las Vegas valley. Ricky-bot-13.

## What this folder contains

- Emissive PBR neon kit: Strip pylons and marquees, casino LED boards, Fremont blades, Downtown vintage cabinets, billboards, storefront fascia, street-name blades, wayfinding pylons, welcome gateway, chapel and pawn signs, neon-boneyard cabinets.
- Each prefab has LOD0 / LOD1 / LOD2 / Impostor, shared instanced materials, and a simple collider only on freestanding poles.
- Data-driven placement that reads coordinator `vegas.json` / POI / regions when those files exist, otherwise the snapshots in `Assets/_Project/City/Data/vegas/signage/inputs/`.
- A sign slot for every ownable enterable business. `ownerName` starts empty so gameplay can drive the fascia later.

## Rebuild

```bash
python3 Assets/_Project/City/Vegas/Signage/Pipeline/generate_signage.py
python3 Assets/_Project/City/Vegas/Signage/Pipeline/validate_signage.py
blender -b -P Assets/_Project/City/Vegas/Signage/Pipeline/render_previews.py
```

Editor: **Tools > Gabagool > Vegas > Place Signage In Open Scene**.

## Georeference

World origin stays Fremont Street, `36.17005, -115.14155`, `+X` east, `+Z` north, 1 unit = 1 m. The placement utility reads `config/cities/vegas.json` first, then `Tools/CityPipeline/city/vegas.json`. The Strip fallback is used only when no Vegas config is present.

## Clearance

Freestanding signs stay out of road lanes. Wall signs sit on the facade above the 2.4 × 2.8 m door. Existing Ring 0-2 street-name dressing is left in place; this layer adds named-road intersection signs where none already sit within 14 m.
