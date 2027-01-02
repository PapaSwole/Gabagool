# LA interior lighting (Fabio-LA-int-8)

Per-category URP looks for enterable Los Angeles business interiors. Kits stay cheap after the full map loads: baked ceiling lights, a capped mixed fill, light probes, and a box-projected reflection probe. Close-up quality stays on ACES, bloom, and category color.

## Categories

Bank, SyndicateBackroom, Nightclub, Bar, Restaurant, Retail, Office, Warehouse, SupplyHub.

Each category has:

- `Profiles/LA_Interior_<Category>.asset` — local Volume profile
- `Presets/LA_Interior_<Category>_Lighting.asset` — ambient, baked intensity, realtime cap

Shared:

- `Prefabs/LA_InteriorLightRig_S|M|L.prefab` — probe group, reflection probe, baked lights
- `Settings/LA_Interior_BakedLighting.lighting` — baked GI, shadowmask, AO
- `Presets/LAInteriorLightingCatalog.asset`

Footprints match the kit sizes: S 6x8 m, M 10x14 m, L 16x24 m. Ceilings are 3.6 m; the L rig also probes a 7.2 m loft.

## Editor

- **Tools > Gabagool > LA Interiors > Build Lighting Presets** rebuilds profiles and rigs in a licensed Editor.
- **Tools > Gabagool > LA Interiors > Apply Lighting To Selected Kit** applies the catalog preset.

Committed YAML was generated with `generate_la_lighting_assets.py` because this VM has no Unity license.

## Runtime

Drop `LA_InteriorLightRig_*` under a kit, or add `LAInteriorLightingApplier`. The applier reads `LAInteriorOwnershipHook.category` by name when Core is present. Realtime/mixed lights above the category cap are disabled. No Addressables and no additive scene loads.
