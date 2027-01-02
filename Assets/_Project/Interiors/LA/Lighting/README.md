# Interior lighting (Fabio-LA-int-8)

Per-category URP looks for enterable business interiors on the Las Vegas map. The Core contract and `Assets/_Project/Interiors/LA` folder stay in place. Kits stay cheap after the full map loads: baked ceiling or pool lights, a capped mixed fill, light probes, and a box-projected reflection probe.

## Categories

Core categories: Bank, SyndicateBackroom, Nightclub, Bar, Restaurant, Retail, Office, Warehouse, SupplyHub.

Vegas categories appended by Fabio-LA-int-6: Casino, Showroom, Buffet, WeddingChapel, PawnShop. The catalog also accepts CasinoFloor, Wedding, and Pawn aliases.

Casino floors have no windows. The Casino preset uses a warm low ceiling, darker ambient, and bright baked pools over tables and slot banks. Realtime/mixed lights stay capped (S 3 / M 4 / L 6) so a huge floor does not spawn one light per machine.

Each category has:

- `Profiles/LA_Interior_<Category>.asset` — local Volume profile
- `Presets/LA_Interior_<Category>_Lighting.asset` — ambient, baked intensity, realtime cap

Shared:

- `Prefabs/LA_InteriorLightRig_S|M|L.prefab` — probe group, reflection probe, baked lights
- `Prefabs/LA_InteriorLightRig_Casino_S|M|L.prefab` — warm pool lighting for casino floors
- `Settings/LA_Interior_BakedLighting.lighting` — baked GI, shadowmask, AO
- `Presets/LAInteriorLightingCatalog.asset`

Footprints match the kit sizes: S 6x8 m, M 10x14 m, L 16x24 m. Ceilings are 3.6 m; the L rig also probes a 7.2 m loft. Casino pool lights sit at 2.9 m under the warm ceiling.

## Editor

- **Tools > Gabagool > LA Interiors > Build Lighting Presets** rebuilds profiles and rigs in a licensed Editor.
- **Tools > Gabagool > LA Interiors > Apply Lighting To Selected Kit** applies the catalog preset.

Committed YAML was generated with `generate_la_lighting_assets.py` because this VM has no Unity license.

## Runtime

Drop `LA_InteriorLightRig_*` under a kit, or add `LAInteriorLightingApplier`. The applier reads `LAInteriorOwnershipHook.category` by name when Core is present, including categories appended after the original enum. Realtime/mixed lights above the category cap are disabled. No Addressables and no additive scene loads.
