# Building folder reorg plan

Proposal only. **Do not execute these moves in the catalog PR.** GUID references survive a move only when each asset and its `.meta` travel together. Kota owns `Assets/_Project/Scripts/`. `Block01_Play.unity` stays frozen.

Wait until all of these have landed or been closed:

1. PR #82 interior lighting + QA (still open; writes `Interiors/LA`)
2. PR #91 Vegas freeway network (still open; valley roads, not buildings, but do not collide)
3. Any other in-flight interior squad still writing `Assets/_Project/Interiors/LA/`

Already settled on current main: #81 LA landmarks Set B closed without merge; #84 ambience, #85 nightlife, #89 Vegas landmarks Set B, and #90 Vegas home georef have landed.

Then do the reorg in the order below. One concern per PR. Re-run `python3 tools/validate_buildings.py` after each PR.

## Target layout

```
Assets/_Project/Buildings/
  City/
    DowntownFremont/     # Ring 0 + any remaining Fremont-only cells
    ArtsDistrict/        # Ring 1
    Strip/               # Ring 2 now; Rings 3-4 later
    Valley/              # Rings 5-7 when generated
    Libraries/
      Vegas/             # Bld_* shells used by cells
      Wrappers/
    Dressing/            # facades, rooftops, FabioBot15/16/17 runtime data
  Interiors/
    Vegas/               # current Interiors/LA kits, still using LA* type names
    LegacyBlock01/
  Homes/
    Vegas/
    Shared/              # current Homes/LA/Core
  Landmarks/
    Vegas/               # future Vegas heroes
  Casino/
  Archive/
    LA/
      HomesSetA/
      LandmarksSetA/
      LandmarksSetB/     # only if #81 lands and is rejected for Vegas
    FremontLibrary/      # City/Prefabs/Fremont + Meshes/Fremont after Fremont district unload
    Ring1SectorCopies/   # unused Sectors/**/Bld_* duplicates
    Block01/             # after Kota migrates Building_01-04 gameplay
```

`Art/Prefabs/Storefront/` and third-party packs can stay put. They are source art, not district content.

## Contract that must keep working

`LAStorefrontInteriorSlot` is the city-to-interior snap contract. After any folder rename:

- Keep the C# type names `LAStorefrontInteriorSlot`, `LAInteriorRegistry`, `LAInteriorSnapper`, `LAInteriorKit`, `LAInteriorCategory`.
- Keep `Resources.Load("LAInteriorRegistry")` working, which means a registry asset named `LAInteriorRegistry` must remain under a `Resources` folder.
- Keep both registry copies in sync.
- Keep door size 2.4 × 2.8 m, `DoorSocket`, and `LAInteriorOwnershipHook`.
- Do not rename enum members. Append only.

A folder rename `Interiors/LA` → `Interiors/Vegas` is safe only after the type names stay `LA*` and every generator / validator path is updated in the same PR. If any open squad still hard-codes `Assets/_Project/Interiors/LA`, delay the rename.

## Ordering

### Step 0 — freeze

Land or close #82. Keep #91 freeway work out of building folders. Re-run this catalog after #82 lands. Do not start moves while that branch still writes `Interiors/LA`.

### Step 1 — archive unused Ring 1 sector copies

Cells already instance `City/Prefabs/Vegas/`. Sector `Bld_*` files are near-duplicates with different GUIDs.

Move each unused sector building prefab and its `.meta`:

- `Assets/_Project/City/Vegas/Vegas_R01/Sectors/s01/Buildings/*.prefab` → `Assets/_Project/Buildings/Archive/Ring1SectorCopies/s01/`
- `.../s02/Bld_*.prefab` → `.../Ring1SectorCopies/s02/`
- `.../s03/Bld_*.prefab` → `.../Ring1SectorCopies/s03/`
- `.../s04/Prefabs/Bld_*.prefab` → `.../Ring1SectorCopies/s04/`
- `.../s05/Buildings/*.prefab` → `.../Ring1SectorCopies/s05/`
- `.../s06/Bld_*.prefab` through `s10` the same way

Leave `Dress_*` and `Signs/` in place until a street-dressing pass. Confirm with the validator that Ring 1 cells still resolve every instanced GUID.

### Step 2 — archive unused Vegas library prefabs

830 `City/Prefabs/Vegas/Bld_*` prefabs have no cell GUID users. Move only the unused ones, with `.meta`, to `Buildings/Archive/VegasLibraryUnused/`. Do not move a prefab that any cell instances.

### Step 3 — retire the Fremont library after the district is unloaded

`city_manifest.json` still lists the Fremont district. Fremont cells instance `City/Prefabs/Fremont/`. Vegas Ring 0 already covers downtown.

When Kota / city boot no longer loads `Fremont_District`:

- Move `City/Fremont/` → `Buildings/Archive/FremontLibrary/Scenes/`
- Move `City/Prefabs/Fremont/` → `Buildings/Archive/FremontLibrary/Prefabs/`
- Move `City/Meshes/Fremont/` → `Buildings/Archive/FremontLibrary/Meshes/`

Keep `.meta` files. Do not delete until one release has shipped without Fremont loads.

### Step 4 — gather Vegas interiors without breaking the snap contract

After #82, #84, and #85 land:

| Old path | New path |
| --- | --- |
| `Assets/_Project/Interiors/LA/Core/` | `Assets/_Project/Buildings/Interiors/Vegas/Core/` |
| `Assets/_Project/Interiors/LA/Bank/` | `Assets/_Project/Buildings/Interiors/Vegas/Bank/` |
| `Assets/_Project/Interiors/LA/Syndicate/` | `Assets/_Project/Buildings/Interiors/Vegas/Syndicate/` |
| `Assets/_Project/Interiors/LA/Restaurant/` | `Assets/_Project/Buildings/Interiors/Vegas/Restaurant/` |
| `Assets/_Project/Interiors/LA/Retail/` | `Assets/_Project/Buildings/Interiors/Vegas/Retail/` |
| `Assets/_Project/Interiors/LA/Vegas/` | `Assets/_Project/Buildings/Interiors/Vegas/Signature/` |
| `Assets/_Project/Interiors/LA/Nightlife/` | `Assets/_Project/Buildings/Interiors/Vegas/Nightlife/` |
| `Assets/_Project/Interiors/LA/Lighting/` | `Assets/_Project/Buildings/Interiors/Vegas/Lighting/` |
| `Assets/_Project/Interiors/LA/Ambience/` | `Assets/_Project/Buildings/Interiors/Vegas/Ambience/` |
| `Assets/_Project/Interiors/LA/QA/` | `Assets/_Project/Buildings/Interiors/Vegas/QA/` |
| `Assets/_Project/Interiors/LA/Docs/` | `Assets/_Project/Buildings/Interiors/Vegas/Docs/` |
| `Assets/_Project/Interiors/LA/Editor/` | `Assets/_Project/Buildings/Interiors/Vegas/Editor/` |
| `Assets/_Project/Interiors/LA/Tools/` | `Assets/_Project/Buildings/Interiors/Vegas/Tools/` |
| `Assets/_Project/Interiors/Materials/` | `Assets/_Project/Buildings/Interiors/Materials/` |

Move every `.meta` beside its asset. Update generator path constants in the same PR. Leave type names as `LA*`.

Safer alternative if a rename fight is likely: keep `Interiors/LA` as the physical folder and add `Docs/Buildings` aliases only. The snap contract cares about type names and Resources, not the folder label.

### Step 5 — homes

| Old path | New path | Why |
| --- | --- | --- |
| `Assets/_Project/Homes/LA/Core/` | `Assets/_Project/Buildings/Homes/Shared/` | Vegas Set A still uses these scripts |
| `Assets/_Project/Homes/Vegas/SetA/` | `Assets/_Project/Buildings/Homes/Vegas/SetA/` | Current buyable homes |
| `Assets/_Project/Homes/LA/Houses/` | `Assets/_Project/Buildings/Archive/LA/HomesSetA/Houses/` | LA-legacy meshes |
| `Assets/_Project/Homes/LA/la_homes_catalog.json` | `Assets/_Project/Buildings/Archive/LA/HomesSetA/la_homes_catalog.json` | LA georef |
| `Assets/_Project/Homes/LA/README.md` | archive with Set A | LA brief |

Do not delete LA house prefabs in the first cleanup. Archive them. They are unused on the Vegas map, but they are complete hero assets.

Update Vegas home generators that import `Homes/LA/Houses/generate_house_assets.py` in the same PR as the Core move.

### Step 6 — landmarks

| Old path | New path | Action |
| --- | --- | --- |
| `Assets/_Project/Landmarks/LA/SetA/` | `Assets/_Project/Buildings/Archive/LA/LandmarksSetA/` | Archive. LA lat/lon, unused on Vegas. |
| `Assets/_Project/Landmarks/Vegas/SetB/` | `Assets/_Project/Buildings/Landmarks/Vegas/SetB/` | Keep. Current Vegas heroes. |

Do not place LA landmarks on the Vegas georef. A Vegas landmark set should be a new folder under `Buildings/Landmarks/Vegas/`.

### Step 7 — city scenes and libraries

After archives above:

| Old path | New path |
| --- | --- |
| `Assets/_Project/City/Vegas/Vegas_R00/` | `Assets/_Project/Buildings/City/DowntownFremont/Vegas_R00/` |
| `Assets/_Project/City/Vegas/Vegas_R01/` | `Assets/_Project/Buildings/City/ArtsDistrict/Vegas_R01/` |
| `Assets/_Project/City/Vegas/Vegas_R02/` | `Assets/_Project/Buildings/City/Strip/Vegas_R02/` |
| `Assets/_Project/City/Prefabs/Vegas/` | `Assets/_Project/Buildings/City/Libraries/Vegas/` |
| `Assets/_Project/City/Prefabs/Wrappers/` | `Assets/_Project/Buildings/City/Libraries/Wrappers/` |
| `Assets/_Project/City/FabioBot15/` | `Assets/_Project/Buildings/City/Dressing/Downtown/` |
| `Assets/_Project/City/FabioBot16/` | `Assets/_Project/Buildings/City/Dressing/CommercialStrip/` |
| `Assets/_Project/City/FabioBot17/` | `Assets/_Project/Buildings/City/Dressing/Residential/` |
| `Assets/_Project/City/Meshes/RooftopProps/` | `Assets/_Project/Buildings/City/Dressing/Rooftops/` |
| `Assets/_Project/City/Runtime/FabioBot11_Facade/` | `Assets/_Project/Buildings/City/Dressing/Facades/` |

City scene moves need a matching `streaming_catalog.json` and `vegas_manifest.json` path update in the same PR. Kota `CityPlayFlow` currently loads `Vegas_R00_District` by **scene name**, not folder, so a folder-only move is safe for boot if scene names stay `Vegas_R00_District` / `Vegas_R00_Cell_*`. Still update StreamingAssets paths.

Leave `City/Runtime` streaming, lighting, and Kota loaders unless those owners join the PR.

### Step 8 — casino and Block01

| Old path | New path | Action |
| --- | --- | --- |
| `Assets/_Project/Casino/` | `Assets/_Project/Buildings/Casino/` | Move with `.meta` |
| `Assets/_Project/Prefabs/SlotMachine.prefab` | keep or move to `Buildings/Casino/` | Update network prefab list if moved |
| `Assets/_Project/Environment/Prefabs/Building_0*.prefab` | `Buildings/Archive/Block01/` | Only after Kota stops keying `Building_01`–`04` |
| `Assets/_Project/Interiors/Prefabs/Interior_Building_0*.prefab` | `Buildings/Archive/Block01/Interiors/` | Same gate |
| `Assets/_Project/Scenes/Block01_Play.unity` | do not move in an art reorg | Kota / play flow |

## Renames

| Current | Proposed | Safe? |
| --- | --- | --- |
| `Interiors/LA` | `Buildings/Interiors/Vegas` | Only after open interior PRs land, type names stay `LA*`, Resources registry name stays `LAInteriorRegistry` |
| `Homes/LA/Core` | `Buildings/Homes/Shared` | Yes, after Vegas home scripts and generators are updated in the same PR |
| `Homes/LA/Houses` | archive | Yes, unused on Vegas |
| `Landmarks/LA` | archive | Yes for Set A. #81 never landed. |
| `Landmarks/Vegas/SetB` | `Buildings/Landmarks/Vegas/SetB` | Yes, after #82 if no landmark PR is open |
| `LA_Bank_*` / `LA_Retail_*` prefab prefixes | `LV_*` | Optional later. Prefab renames are safe if `.meta` GUID stays. Do not rename in the same PR as the folder move. |
| `LAInteriorCategory` | keep | Enum append-only. Do not reorder. |

## Archive vs delete

**Archive, do not delete, in the first cleanup:**

- LA homes Set A
- LA landmarks Set A
- Fremont library and Fremont cells
- Unused Ring 1 sector copies
- Unused Vegas library prefabs
- Block01 buildings and old interior prefabs
- Orphan `.meta` files for missing `Core/Kits`, `Core/Materials`, and `City/Resources/GabagoolCity` until an owner confirms the folders are gone for good

**Delete only after an archive has sat unused for a release and the validator still reports zero users:**

- Duplicate sector copies that match archived hashes
- Empty LA folders after archive moves

**Never delete:**

- `Homes/LA/Core` while Vegas homes reference `LaHome*`
- Either `LAInteriorRegistry.asset` copy
- `LAStorefrontInteriorSlot` or other Core snap types
- Anything under `Assets/_Project/Scripts/`
- `Block01_Play.unity`

## Collision rules

- Do not move a folder an open PR is adding to.
- Do not edit `LAInteriorCategory.cs` in a reorg PR. #85 and later squads append there.
- Keep both registry files identical.
- Move `.meta` with the asset. Never generate a new GUID for a moved file.
- After each move PR, run `python3 tools/validate_buildings.py` and confirm broken project GUID refs stay at zero.

## What this catalog PR already did

It inventoried the current layout, recorded the audit, and listed these moves. It did not move or rename any building folder.
