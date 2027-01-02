# LA Homes — Set A (houses)

Set A covers three single-family styles for the Los Angeles Tycoon map:

- Spanish Colonial Revival
- Craftsman bungalow
- Mid-century modern

Hollywood Hills estates, Westside condos, and Koreatown apartments are Set B (`Assets/_Project/Homes/LA/SetB/`) and are not built here.

Coordinator POIs use `catalogRef` values `neighborhood:<id>` against this catalog. Place homes from WGS84 through `Tools/CityPipeline/city/la.json` (Pershing Square `34.0483, -118.2517`, `+X` east, `+Z` north, 1 unit = 1 m). Design-map pixels are labels only.

## Layout

| Path | Contents |
| --- | --- |
| `Core/` | Shared property data, interior culling, entry and lot markers |
| `Houses/` | Set A prefabs, meshes, materials, definitions, editor builders |
| `la_homes_catalog.json` | Style → prefab map and H-pin neighborhood usage |

## Scale and hooks

- 1 unit = 1 m, ceilings 2.7 m, front doors 1.0 m, interior doors 0.9 m
- Pivot: lot center, Y = 0
- Front door faces local −Z
- `LaHomeInstance` + `LaHomeDefinition` expose style, bedrooms, sqm, buy price, rent tiers
- `LaHomeEntryMarker` and `LaHomeLotMarker` are the placement hooks
- Interiors start disabled; `LaHomeInteriorCuller` enables them within ~22 m or when a probe is inside the lot

## Rebuild

```
python3 Assets/_Project/Homes/LA/Houses/generate_house_assets.py
python3 Assets/_Project/Homes/LA/validate_la_homes.py
scripts/unity-batch.sh Gabagool.Homes.LA.Editor.LaHomeLibraryBuilder.Build
scripts/unity-batch.sh Gabagool.Homes.LA.Editor.LaHomeValidator.ValidateBatch
```

The Python generator writes the committed OBJ / prefab / definition set when the Editor cannot open. With a licensed Editor, `LaHomeLibraryBuilder.Build` regenerates native mesh assets from the same house specs.
