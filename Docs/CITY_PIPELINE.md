# City pipeline

Active city: Las Vegas valley. Config: `config/cities/vegas.json`.
LA files under `Tools/CityPipeline/city/la.json` and `Assets/_Project/City/Data/la/` stay in the repo and are unused.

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

## Business ids

Stable unique `businessIndex` values. Do not reuse Block01 indices 0-3. Saves use `economy.companies` and `rivals.tycoons`.
`RivalDirector` packs asking prices with a 10-bit index, so ids must stay in `0..1023` until Kota widens that pack. Put any Scripts change under For Kota.

## Commands

```bash
python3 Tools/CityPipeline/city/build_vegas_regions.py
python3 Tools/CityPipeline/vegas/validate_overlaps.py
```

Do not edit `Assets/_Project/Scripts/` or `Block01_Play.unity`. Do not bind F7 or F9. Do not use `GetInstanceID()`.
