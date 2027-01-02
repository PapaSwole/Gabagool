# City pipeline

Active city: Las Vegas valley only. Config: `config/cities/vegas.json`.
No LA scene, layout, or load entry goes into a build. LA files may remain on disk unused.

## Origin

Ring 0-2 already use Fremont Street, `36.17005, -115.14155`, `+X` east, `+Z` north, 1 unit = 1 meter.
The Strip fallback `36.1147, -115.1728` is world `x=-2811.556`, `z=-6141.754` in that frame. Landmark and region bots must use the Fremont origin.

Spawn stays the existing Downtown Plaza: `x=-61.299`, `z=-15.005`, 8 slots. See `vegas_manifest.json` `spawnPlaza`.

## Regions

`Assets/_Project/City/Data/vegas/vegas_regions.geojson`. Borders and owners are listed in `Docs/VEGAS_BOUNDARIES.md`.
Build only inside your polygon. Shared borders follow street centerlines. FREEWAYS is network-only.

Extend existing Ring 0-2 content. Do not regenerate those cells.

## Load

The full valley loads up front behind the loading screen. Do not enable runtime cell streaming.
Draft up-front budget, to be replaced by measured Ring totals:

| Item | Budget |
| --- | --- |
| Draw calls, whole valley | 4000 |
| Triangles, whole valley | 25 million |
| Resident memory | 6 GB |

Bot-18 owns the measured budget. Bot-19 owns the aggregate validator.
Existing content already on this branch: Ring 0 has 614 buildings, Ring 1 has 5650. Those cells stay and count against the up-front budget.

## Ownable quotas

Valley totals: about 3,000 ownable businesses and about 10,000 ownable homes. Every listed storefront is leasable or purchasable. Every home can be bought or rented. Other real footprints stay detailed exteriors, with instancing, LODs, and impostors.

| Region | Businesses | Homes | Corridors that must be filled |
| --- | --- | --- | --- |
| V4 | 420 | 200 | Strip south, Tropicana, Russell |
| V5 | 620 | 400 | Strip, Flamingo, Tropicana, Spring Mountain |
| V6 | 480 | 600 | Strip north, Sahara, Spring Mountain |
| V7 | 520 | 1400 | Fremont, Charleston, Chinatown on Spring Mountain |
| V8 | 320 | 2800 | Maryland Parkway, Eastern, Boulder Highway, Sahara, Charleston |
| V9 | 280 | 2200 | Sahara, Charleston, Rainbow, Summerlin centers |
| V10 | 220 | 1600 | Water Street, the District, Eastern, Maryland Parkway |
| V11 | 140 | 800 | Lake Mead, Craig |

Quotas live in `vegas_poi_manifest.json` under `regionQuotas`. `actualCounts` is the current measurement.

Measured from existing Ring 0-2 layouts: 9,113 buildings. Emitted ownable records: 2,174 businesses and 5,081 homes. The gap to 3,000 and 10,000 is unbuilt stock, mostly V10 and V11, plus homes the current rings do not yet contain.

## Interiors

Put `Gabagool.Interiors.LA.LAStorefrontInteriorSlot` on every storefront door anchor. Forward points into the building. Doors are 2.4 x 2.8 m.
Fields: `category`, `availableFootprint`, `seed`. Registry: `Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset`.

Current enum: Bank, SyndicateBackroom, Nightclub, Bar, Restaurant, Retail, Office, Warehouse, SupplyHub.
Coming from the interiors squad: Casino, Showroom, Buffet, WeddingChapel, PawnShop. Record those names in layout data now. Do not invent enum integers until that squad adds them.

Towers and resorts: only the ground floor and lobby are playable. A resort is one property with ownable business slots.

## Layer hooks

| Bot | Layer | Hook |
| --- | --- | --- |
| 13 | Signage | Read named roads from the region layout. Place signs after road emit. Do not block the 2.4 m door or the roadway. |
| 14 | Street dressing | Palms, lamps, and props go on sidewalks after clearance. Shared materials. |
| 15 | Parking | Lots stay outside road polygons, door clear zones, and reserved landmark footprints. |
| 16 | Monorail, Loop, ped bridges | Elevated network. Grade-separate from streets. Do not emit freeway decks. |
| 17 | Terrain | Provide `SampleHeight(x, z)` in the Fremont local frame. Buildings and roads sit on that height. |
| 18 | Lighting and performance | Up-front load only. Report triangles, draw calls, and memory for the loaded valley. |
| 19 | QA | Run overlap, road blockage, region clip, landmark reservation, spawn, and interior-slot checks. `#62` `validate_overlaps.py` stays the building overlap check. |

## Ownable emission API

```bash
# Coordinator: existing Ring 0-2, capped at each quota, stable ids preserved
python3 Tools/CityPipeline/city/emit_ownables.py

# Region bot, after writing a layout
python3 Tools/CityPipeline/city/emit_ownables.py --region V10 --layout Assets/_Project/City/Data/vegas/henderson/layout.json
```

The registry is `Assets/_Project/City/Data/vegas/vegas_ownable_registry.json`, copied to `Assets/StreamingAssets/GabagoolCity/`.
`Assets/_Project/City/Runtime/VegasOwnableRuntime.cs` creates one `BusinessProperty` and `NetworkObject` per record, with an `OwnerBeacon`. Stable id format: `vegas.<region>.<buildingId>`. `businessIndex` starts at 16 and is never reused. Homes are `BusinessProperty` records too, because that is the component the game and the rival tycoons already buy. Rent is not a separate component in the current game code.

## For Kota

- `RivalDirector.PackAsking` stores `businessIndex` in 10 bits. Valley indices already exceed 1023. Widen that pack before rival asking prices can address every Vegas record.
- Home rent is not implemented on `BusinessProperty`. Purchase works through the existing buy path.
- Dynamic `NetworkObject.Spawn` of registry records needs a host check in play mode.

## Business ids

Stable unique `businessIndex` values. Do not reuse Block01 indices 0-3. Saves use `economy.companies` and `rivals.tycoons`.
`RivalDirector` packs asking prices with a 10-bit index, so ids must stay in `0..1023` until Kota widens that pack. Put any Scripts change under For Kota.

## Quality

Hyper-real is the bar. Shared facade kits live in `Tools/CityPipeline/city/preview_facades.py`.
Materials are CC0 PBR from `Assets/_Project/Art/CC0` (Poly Haven, ambientCG, and the #61 pack). No flat-color surfaces.
Kits: Strip resort tower, mid-century Downtown, Fremont vintage, stucco strip mall, Summerlin Mediterranean, industrial tilt-up.
Each kit has recessed windows, frames, sills, mullions, cornices, parapets, and rooftop plant. Neighboring buildings vary by seed.
Hero resorts and the reserved landmarks are modeled to reference, not from the procedural kit.
Previews: `Assets/_Project/City/Vegas/Coordinator/Previews/`.
Editor checks: `Docs/visual-checklist-vegas-coordinator.md`.
Licenses: `Assets/_Project/City/Vegas/LICENSES.md`.

## Commands

```bash
python3 Tools/CityPipeline/city/build_vegas_regions.py
python3 Tools/CityPipeline/vegas/validate_overlaps.py
```

Do not edit `Assets/_Project/Scripts/` or `Block01_Play.unity`. Do not bind F7 or F9. Do not use `GetInstanceID()`.
