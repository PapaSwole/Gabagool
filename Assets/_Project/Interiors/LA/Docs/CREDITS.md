# LA interiors credits

All third-party art reused here is already in the Gabagool project and is CC0 / public domain. No new third-party packs were downloaded for this kit.

## Reused packs and materials

| Source | License | Use in LA Bank / Syndicate kits |
| --- | --- | --- |
| Quaternius Ultimate House Interior (`Art/ThirdParty/Quaternius_UltimateHouseInterior`) | CC0 1.0 | Ceiling lights, chairs, kitchen cabinets, bookshelves, trash can |
| Kenney Mini Shop (`Art/ThirdParty/Kenney_MiniShop`) | CC0 1.0 | Cash registers, shelves, shop displays |
| Existing interior materials (`Interiors/Materials`) | Project / CC0-derived | Gold trim, felt, carpet, wood, glass, diner and pawn palettes, ceiling, chrome, steel |
| `Art/Materials/MAT_Downtown_InteriorLit` | Project | Classic bank lobby floor |
| Fabio PBR weathered library (`Art/FabioPbrWeathered`) | CC0 textures (ambientCG / Poly Haven lineage) | Bank stucco walls, concrete floor, brushed aluminum, curtain glass |
| City interior material (`City/Materials/M_City_Interior`) | CC0-derived | Available shared interior fallback |
| ambientCG / Poly Haven textures already in `Art/ThirdParty` and `Art/CC0` | CC0 | Source maps for the weathered PBR materials above |

Quaternius: https://quaternius.com — CC0  
Kenney: https://kenney.nl — CC0  
ambientCG: https://ambientcg.com — CC0  
Poly Haven: https://polyhaven.com — CC0  

Credit is not required by CC0. This file records provenance for the swarm.

## Fabio-LA-int-3 Vegas restaurant + retail

Restaurant and retail kits reuse the same CC0 packs and project materials listed above. No new third-party downloads were added.

| Source | Use |
| --- | --- |
| Quaternius Ultimate House Interior | chairs, stools, tables, cabinets, shelves, ceiling lights, windows |
| Kenney Mini Shop | cash registers, gondolas, gift displays |
| Interiors/Materials diner, lounge, casino, neon, steel, chrome | diner, steakhouse, boutique dressing |
| Fabio PBR stucco / terracotta | taco-burger and souvenir walls and floors |

Tint-only URP Lit materials live under `Interiors/LA/Restaurant/Materials` and `Interiors/LA/Retail/Materials`.

## Fabio-LA-int-6 Vegas signature kits

Vegas kits reuse existing project art:

- `Prefabs/SlotMachine.prefab` and `Casino/Materials` slot cabinet, trim, and screen materials
- Casino interior materials (`M_Casino_Carpet`, `M_Casino_Felt`, `M_Casino_Gold`, `M_Casino_Wall`, `M_Casino_Wood`)
- Neon materials (`M_Neon_Gold`, `M_Neon_Cyan`, `M_Neon_Red`, `M_Lounge_Neon`)
- Pawn shop materials, including `M_Pawn_RackMetal`, `M_Pawn_Glass`, and `M_Pawn_Wall`
- Lounge / diner materials for bars, showrooms, and buffets
- Quaternius Ultimate House Interior and Kenney Mini Shop CC0 props already in the repo
- Fremont Street Experience canopy language is echoed with emissive neon vault strips; the city canopy mesh itself stays on the Fremont street runtime

No new third-party packs were downloaded.

## Fabio-LA-int-2 — Vegas nightlife

Reused in-repo art (no new third-party downloads):

- Casino neon and lounge kit: `Interiors/Materials/M_Neon_*`, `M_Casino_Gold`, `M_Casino_Carpet`, `M_Casino_Wood`, `M_Casino_BarTop`, `M_Casino_Wall`, `M_Lounge_*`
- City neon / metal: `City/Materials/M_City_Neon`, `M_City_Metal` (same emissive language as Strip and Fremont night dressing)
- Fremont canopy look: interior LED vaults use `M_City_Neon` plus casino cyan/gold, matching the runtime Fremont Street Experience canopy (`City/Runtime/FremontStreetCanopy.cs`) without editing City scripts
- Quaternius Ultimate House Interior (CC0): stools, chairs, shelves, ceiling lights, doors
- Fabio PBR: curtain glass, concrete, stucco

New nightlife materials under `Interiors/LA/Nightlife/Materials` are original URP Lit colors (dance floor, dayclub pool water, velvet rope, sports-bar felt). No new CC0 downloads.

Nightlife PBR materials under `Interiors/LA/Nightlife/Materials` sample the in-repo CC0 maps (Poly Haven painted plaster, clay plaster, brick, terracotta tile, brushed concrete; ambientCG Metal009 and Plaster007). Those packed maps are 1K in this repository. No new downloads.

## Lighting / QA (Fabio-LA-int-8)

Lighting profiles, probe rigs, and the QA validator reuse the project's existing URP Volume scripts, casino slot materials, and interior art. No new third-party packs were added. Vegas category presets cover Casino, Showroom, Buffet, WeddingChapel, and PawnShop.

Blender preview renders in `Docs/Renders/` use the existing CC0 maps already credited above:

| Map | Source | Use in previews |
| --- | --- | --- |
| `painted_plaster_wall`, `clay_plaster`, `brick_wall_001`, `terracotta_floor_tiles`, `brushed_concrete` | Poly Haven, CC0 | walls and floors |
| `Plaster001`, `Plaster007`, `Concrete034`, `Metal009` | ambientCG, CC0 | wood/marble stand-ins, carpet, metal trim |

No ripped, paid, or Google 3D Tiles assets were used.
