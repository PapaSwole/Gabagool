# LA pipeline

Coordinator branch: `cursor/la-city-pipeline`. Helpers build only inside their region in `Assets/_Project/City/Data/la/la_regions.geojson`. Shared borders follow street or freeway centerlines so the road stage can stitch them. FREEWAYS is network-wide and is not a land polygon.

## Config

- City config: `Tools/CityPipeline/city/la.json`
- Anchor: Pershing Square, `34.0483, -118.2517`
- CRS: WGS84 local tangent plane, `+X` east, `+Z` north, `+Y` up, 1 unit = 1 meter
- Cells: 128 m
- Georeference: `Assets/_Project/City/Data/la/la_georeference.json`
- POIs: `Assets/_Project/City/Data/la/la_poi_manifest.json`
- Design map: `Docs/Reference/la_tycoon_map.jpg`

The design map is stylized. Place buildings from real WGS84, not from map pixels.

## Region folders

| Id | Folder | Data |
| --- | --- | --- |
| R0 | `Assets/_Project/City/LA/R0_Downtown/` | `Assets/_Project/City/Data/la/r0_downtown/` |
| R1 | `Assets/_Project/City/LA/R1_Hollywood/` | `Assets/_Project/City/Data/la/r1_hollywood/` |
| R2 | `Assets/_Project/City/LA/R2_Koreatown/` | `Assets/_Project/City/Data/la/r2_koreatown/` |
| R3 | `Assets/_Project/City/LA/R3_EastsideHills/` | `Assets/_Project/City/Data/la/r3_eastsidehills/` |
| R4 | `Assets/_Project/City/LA/R4_BoyleHeights/` | `Assets/_Project/City/Data/la/r4_boyleheights/` |
| R5 | `Assets/_Project/City/LA/R5_SouthLA/` | `Assets/_Project/City/Data/la/r5_southla/` |
| R6 | `Assets/_Project/City/LA/R6_Westside/` | `Assets/_Project/City/Data/la/r6_westside/` |
| R7 | `Assets/_Project/City/LA/R7_SouthBay/` | `Assets/_Project/City/Data/la/r7_southbay/` |
| R8 | `Assets/_Project/City/LA/R8_Valley/` | `Assets/_Project/City/Data/la/r8_valley/` |
| FREEWAYS | `Assets/_Project/City/LA/Freeways/` | `Assets/_Project/City/Data/la/freeways/` |

Clip every fetched footprint and surface street to your polygon. Leave motorway decks to the freeway helper. Keep buildings and roads out of reserved landmark footprints.

## Run a region

The shared commands land on this branch as the city-agnostic pipeline is filled in. Until a command exists, fetch into your data folder and do not write outside it.

```bash
# fetch OSM + LARIAC + Microsoft fallback for one region bbox, then clip to the polygon
python3 Tools/CityPipeline/city/fetch_region.py --city la --region R1

# layout, dedup, road and landmark clearance
python3 Tools/CityPipeline/city/build_region.py --city la --region R1

# emit cell scenes, door anchors, business records
python3 Tools/CityPipeline/city/emit_region.py --city la --region R1

# overlap, road seams, spawn, landmark clearance, interior slots
python3 Tools/CityPipeline/city/validate_region.py --city la --region R1
```

Vegas stays on `Tools/CityPipeline/vegas/` and must keep validating.

Load the finished map up front. Do not enable runtime cell streaming.

## Business and home records

Players and the four rival tycoons discover shops through `BusinessProperty.All`. Each purchasable or leasable storefront, and each buyable or rentable home, needs:

- a root `NetworkObject`
- `BusinessProperty` with a stable unique `businessIndex`, `businessName`, `purchasePrice`, `incomePerTick`
- child `OwnerBeacon`
- stable string id `la.<region>.<slug>` recorded in the region layout

`CompanyEconomyManager` saves ownership by `businessIndex` under `economy.companies`. Rival saves use `rivals.tycoons` and the same `businessIndex`. Do not renumber an id after it has been emitted. Do not reuse Block01 indices `0-3`.

`RivalDirector` packs asking prices with `businessIndex & 0x3FF`, so indices must stay in `0..1023` until that pack is widened. If the city needs more ids, the Scripts change goes to Kota.

## Interiors

Full contract: `Assets/_Project/Interiors/LA/Docs/README.md`.

On every storefront door anchor, add `LAStorefrontInteriorSlot` with `category`, `availableFootprint`, and `seed`. Forward points into the building. Doors are 2.4 x 2.8 m, with a 1.5 m clear zone inside. At load the slot picks a kit from `LAInteriorRegistry` and snaps it in.

| POI key | Interior category |
| --- | --- |
| B | Retail, Restaurant, or Office |
| N | Nightclub or Bar |
| W | Warehouse or SupplyHub |
| $ | Bank |
| ! | SyndicateBackroom |

## Landmarks

MeatYourMaker publishes JSON under `Assets/_Project/Landmarks/LA/SetA` and `SetB` with `lat`, `lon`, `heading`, footprint, and height. The editor placement utility reads `la.json`. Reserved footprints are listed in `la_poi_manifest.json`. When those manifests land, they replace the coordinator reservations. District buildings and roads stay out of every reserved footprint.

## Homes

`Assets/_Project/Homes/LA/` holds 6 styles and a catalog of buy and rent tiers by neighborhood. Every `H` parcel references that catalog. Until the catalog file is present, keep the `catalogRef` from the POI manifest and do not invent prices that disagree with it.
