# Gabagool building catalog

Human index of building content on `main` after PRs #84, #85, #89, and #90. The machine-readable inventory is [`building_catalog.json`](building_catalog.json). Re-run `python3 tools/validate_buildings.py` to refresh the JSON and [`AUDIT_REPORT.md`](AUDIT_REPORT.md).

The playable map is Las Vegas, 1:1 across the valley. Several folders still use LA names because that was the previous city brief. Those kits are Vegas content unless this catalog marks them **LA-legacy**.

This PR does not move or rename anything. Open work that still writes nearby folders:

| PR | Status | Touches |
| --- | --- | --- |
| #82 Interior lighting + QA | Open | `Interiors/LA/Lighting/`, `Interiors/LA/QA/` |
| #91 Vegas freeway network | Open | valley roads; keep out of a building-folder move |

PR #81 LA landmarks Set B was closed without merge. Vegas landmarks Set B landed in PR #89 under `Landmarks/Vegas/SetB/`.

`Assets/_Project/Scripts/` is Kota-owned. `Block01_Play.unity` is frozen for this pass.

## How to find something

| Need | Look here |
| --- | --- |
| Streamed downtown / Fremont shells | `City/Vegas/Vegas_R00/` + `City/Prefabs/Vegas/` |
| Arts District / Medical / near-downtown | `City/Vegas/Vegas_R01/` |
| North Strip / Stratosphere | `City/Vegas/Vegas_R02/` |
| Older Fremont district still in `city_manifest.json` | `City/Fremont/` + `City/Prefabs/Fremont/` |
| Enterable business interiors | `Interiors/LA/` (Vegas kits) |
| Buyable homes | `Homes/Vegas/SetA/` |
| Vegas landmark heroes | `Landmarks/Vegas/SetB/` |
| LA leftover homes / landmarks | `Homes/LA/`, `Landmarks/LA/SetA/` |
| Block01 greybox shops | `Environment/Prefabs/Building_01`–`04` |
| Storefront art wrappers | `Art/Prefabs/Storefront/` |
| Slot machine prop | `Prefabs/SlotMachine.prefab` |

## Counts on current main

Catalogued building-related assets: **8439**.

| Type | Count |
| --- | ---: |
| City building prefabs | 5237 |
| Streamed city cells | 2087 |
| Building meshes | 445 |
| Building materials | 227 |
| Interior kit prefabs | 108 |
| Interior kit assets | 99 |
| Third-party building meshes | 44 |
| Facade material sources | 42 |
| City layout JSON | 31 |
| Home prefabs / definitions | 13 / 13 |
| Storefront facades / parts | 9 / 10 |
| Landmark prefabs | 12 |
| Block01 building prefabs | 4 |
| District scenes | 4 |

| District tag | Count | What it covers |
| --- | ---: | --- |
| Arts District | 3283 | Ring 1 cells, Ring 1 building prefabs, Ring 1 sector copies |
| Strip | 2785 | Ring 2 north Strip cells and buildings, Strip signature interiors, Strip landmarks |
| citywide | 1226 | Unused Vegas library prefabs, shared materials, bank/restaurant/retail kits, storefronts |
| Downtown/Fremont | 969 | Ring 0, Fremont district, downtown deco catalog, Fremont bar / pawn kits, ranch homes, Fremont landmarks |
| LA-legacy | 99 | LA homes, LA landmarks Set A, related meshes |
| suburbs | 59 | Vegas homes Set A plus Allegiant Stadium |
| Block01-legacy | 18 | Greybox block, old interiors, play scenes |

City tags: **8326 Vegas**, **113 LA-legacy**.

## Generated city

Owner: city pipeline. Scale: 1 unit = 1 m. Cells are 128 m. Origin: Fremont / Downtown anchor `36.17005, -115.14155`.

Streaming catalog: `Assets/StreamingAssets/GabagoolCity/streaming_catalog.json` (2044 cells across vegas_r00 / r01 / r02). Layouts live under `City/Data/`.

### Downtown / Fremont (Ring 0)

- District scene: `City/Vegas/Vegas_R00/Vegas_R00_District.unity`
- Cells: 134 under `City/Vegas/Vegas_R00/Cells/`
- Manifest building counts: resort 43, tower 19, commercial 203, residential 260, solid 89
- Source: PR #13 and later overlap / dressing passes
- Runtime boot: Kota `CityPlayFlow` additive-loads `Vegas_R00_District`

Downtown dressing that does not replace the OSM shells:

| Slice | PR | Owner | Where |
| --- | --- | --- | --- |
| Art Deco mid-rises and glass towers | #50 | Fabio-bot-15 | `City/FabioBot15/`, catalog `downtown_catalog.json` (96 deco, 20 glass) |
| Procedural facade modules | #55 | Fabio-bot-11 | `City/Runtime/FabioBot11_Facade/`, `Tools/CityPipeline/FabioBot11_Facade/` |
| Rooftop HVAC, vents, water towers, parapets | #49 | Fabio-bot-12 | `City/Meshes/RooftopProps/`, `City/Runtime/RooftopProps/` |
| Realistic Fremont facades | #12, #33, #72 | art / Fabio-bot-21 | `Art/Realistic/`, `Scripts/World/RealisticFacade*` (Kota/world scripts) |

### Arts District / Medical / near downtown (Ring 1)

- District scene: `City/Vegas/Vegas_R01/Vegas_R01_District.unity`
- Cells: 650
- Manifest: commercial 1080, tower 7, resort 46, solid 1019, residential 3498
- Source: PRs #14–#30
- Sector folders `Sectors/s01`–`s10` still hold extra `Bld_*` copies with four different layouts (`s01/Buildings`, flat `s02`, `s04/Prefabs`, …)

Ring 1 cells instance `City/Prefabs/Vegas/Bld_*`. Almost all sector copies are unused duplicates.

### North Strip (Ring 2)

- District scene: `City/Vegas/Vegas_R02/Vegas_R02_District.unity`
- Cells: 1260
- Manifest: commercial 1421, residential 1388, solid 155, resort 154, tower 29
- Source: PRs #36, #42, #43, #48
- Rings 3–7 (Central Strip, South Strip, airport edge, city remainder, Henderson / North Las Vegas) are planned in `Tools/CityPipeline/vegas/config.json` and are not generated yet

Commercial strip mall archetype for off-core arterials: PR #52, Fabio-bot-16, `City/FabioBot16/`, `commercial_strip_catalog.json` (1689 tagged buildings).

Residential Spanish Colonial / mid-century dressing on OSM houses: PR #57, Fabio-bot-17, `City/FabioBot17/`, `residential_catalog.json` (2661 Spanish Colonial, 2265 mid-century). These dress city shells. They are not the `Homes/` prefabs.

### Shared city libraries

| Path | Contents | Used by |
| --- | --- | --- |
| `City/Prefabs/Vegas/` | 3624 `Bld_*` shells (`way`, `city`, `ms`, `r02*`, `relation`) | Ring 0–2 cells |
| `City/Prefabs/Fremont/` | 113 older downtown shells | Fremont cells only |
| `City/Prefabs/Wrappers/` | `Building_Commercial/Residential/Resort/Solid/Tower` | City pipeline emitters, not current cells |
| `City/Meshes/Fremont/` | LOD OBJs for the Fremont library | Fremont prefabs |
| `City/Materials/` | Shared city materials + `material_guids.json` | Cells and prefabs |

94 building names exist in both Fremont and Vegas libraries. The files are different content and different GUIDs. Fremont cells still instance the Fremont copies. Vegas cells instance the Vegas copies.

## Facades, storefronts, third-party shells

| Asset | PR | District | Notes |
| --- | --- | --- | --- |
| `Art/Prefabs/Storefront/Art_Storefront_*` (19 prefabs) | #10 | citywide | Kenney / Quaternius wrappers. Not instanced by Vegas cells. |
| `Art/ThirdParty/Quaternius_DowntownCityMegaKit/` | #10 | citywide | Source FBX for storefront wrappers |
| `Art/ThirdParty/Kenney_MiniShop/` | #10 | citywide | Registers, shelves, shop walls used by interiors |
| `Art/ThirdParty/Quaternius_UltimateHouseInterior/` | #10 | citywide | Interior props reused by LA/Vegas kits |
| `Art/FabioPbrWeathered/` | #53 | citywide | Weathered PBR library used by facades |
| `Art/Realistic/` | #33 | citywide | Realistic facade materials / shader |

## Interiors

Snap contract: `LAStorefrontInteriorSlot` + `LAInteriorRegistry` + `LAInteriorSnapper`. Door opening 2.4 × 2.8 m. Type names stay `LA*` even though the kits are Vegas. City cells on main do **not** yet drop `LAStorefrontInteriorSlot` on storefronts, so kits are registered and unused by the streamed map.

Both registry copies currently match: `Interiors/LA/Core/LAInteriorRegistry.asset` and `Interiors/LA/Core/Resources/LAInteriorRegistry.asset` (100 GUID refs, 99 kits + script).

`LAInteriorCategory` on main already includes Casino through PawnShop (`0`–`13`). Office, Warehouse, and SupplyHub have enum values and no kits yet.

### Vegas kits under `Interiors/LA/`

| Folder | PR | Owner | Prefabs | District |
| --- | --- | --- | ---: | --- |
| `Core/` | #78 | Fabio-LA-int-1 | contract scripts + registries | citywide |
| `Bank/` | #78 | Fabio-LA-int-1 | 6 (`LA_Bank_{S,M,L}_{A,B}`) | citywide |
| `Syndicate/` | #78 | Fabio-LA-int-1 | 6 | citywide |
| `Restaurant/` | #83 | Fabio-LA-int-3 | 18 (Diner, Steakhouse, TacoBurger) | citywide |
| `Retail/` | #83 | Fabio-LA-int-3 | 18 (Boutique, Convenience, Souvenir) | citywide |
| `Vegas/` | #87 | Fabio-LA-int-6 | 36 `LV_Sig_*` casino, showroom, buffet, chapel, pawn, Fremont bar | Strip, except pawn / Fremont bar → Downtown/Fremont |
| `Nightlife/` | #85 | Fabio-LA-int-2 | 15 nightclub / bar kits | Strip, except Fremont bars → Downtown/Fremont |
| `Ambience/` | #84 | Fabio-LA-int-7 | staff points, fans, neon flicker, register props | citywide |

### Older Block01 interiors

`Interiors/Prefabs/Interior_Building_01`–`04` (PR #40, Fabio-bot-10) belong to the greybox block. They are not referenced by GUID from current scenes. `Interiors/Materials/` still supplies casino, diner, pawn, and lounge materials to the new kits.

## Homes

| Set | PR | Owner | Prefabs | District | Vegas map use |
| --- | --- | --- | --- | --- | --- |
| Vegas Set A | #86, georef #90 | MeatYourMaker | Summerlin A/B/C, Henderson A/B, Ranch A/B | suburbs, ranch → Downtown/Huntridge | Catalogued against the Fremont origin, not placed in city cells |
| LA Set A | #79 | MeatYourMaker | Spanish A/B, Craftsman A/B, MidCentury A/B | LA-legacy | Catalogued for the old LA georef. Not placed in Vegas cells |

Vegas homes reuse `Homes/LA/Core` markers and interior culling (`LaHomeInteriorCuller`, `LaHomeEntryMarker`, `LaHomeLotMarker`). Do not archive `Homes/LA/Core` while Vegas homes still reference those scripts.

`Homes/LA/la_homes_catalog.json` still names a missing `Homes/LA/SetB/` folder.

## Landmarks

| Set | PR | Status | Prefabs | City |
| --- | --- | --- | --- | --- |
| LA Set A | #80 | Merged | Hollywood Sign, Griffith Observatory, Capitol Records, Walt Disney Concert Hall, US Bank Tower, Crypto.com Arena | LA-legacy, LA lat/lon |
| LA Set B | #81 | Closed, not merged | Santa Monica Pier, LAX, Dodger Stadium, Coliseum, Venice, Rodeo Drive | Not on main |
| Vegas Set B | #89 | Merged | Allegiant Stadium, Caesars frontage, Fremont canopy, Luxor, Neon Museum, New York-New York | Vegas |

LA Set A prefabs are referenced only by their own manifest and editor tools. Vegas Set B prefabs are referenced by their Set B manifest and tools.

## Casino

`Casino/` holds slot materials and `SlotPaytable_Default.asset` (PR #9). The playable prop is `Prefabs/SlotMachine.prefab`, instanced by Vegas casino interior kits. Casino **buildings** on the valley map are OSM resort / tower shells in the city libraries, plus the signature casino interior kits.

## Block01 leftovers

PR #1 greybox:

- `Environment/Prefabs/Building_01` Lucky 7 Diner
- `Building_02` Neon Lounge
- `Building_03` High Roller Pawn
- `Building_04` Golden Gabagool Club
- Scenes: `Scenes/Block01_Play.unity`, `Environment/Block01_Environment.unity`

Kota scripts still key businesses off `Building_01`–`04`. Keep this set until gameplay moves onto Vegas storefronts.

## LA-legacy vs Vegas

Treat as LA-legacy (archive candidates after a dedicated cleanup PR):

- `Homes/LA/Houses/` prefabs, meshes, definitions, `la_homes_catalog.json`
- `Landmarks/LA/SetA/`
- Future `Landmarks/LA/SetB/` if #81 lands unchanged

Treat as Vegas content that only has an LA path or type name:

- `Interiors/LA/**` kits, registries, nightlife, ambience, and `LAStorefrontInteriorSlot`
- `Homes/LA/Core/` (shared with Vegas homes)
- `Homes/Vegas/SetA/`
- `Landmarks/Vegas/SetB/`

## Where usage actually happens

- City cells instance `Bld_*` prefabs by GUID.
- Interior kit assets point at kit prefabs; registries point at kit assets.
- Home and landmark catalogs point at prefab paths.
- Storefront wrappers, building wrappers, unused Vegas library prefabs, and almost all Ring 1 sector copies have no scene GUID users.

See [`AUDIT_REPORT.md`](AUDIT_REPORT.md) for duplicates, orphans, registry checks, and LA leftovers. See [`REORG_PLAN.md`](REORG_PLAN.md) for the proposed folder layout. Do not apply that plan until the open interior and landmark PRs have landed.
