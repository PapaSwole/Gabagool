# Vegas Homes — Set A

Single-family Vegas homes with exteriors and enterable furnished interiors:

- Summerlin stucco tract (3 variants): tile roofs, desert xeriscape, block walls
- Henderson Mediterranean (2 variants)
- Mid-century ranch of the Downtown / Huntridge / Beverly Green kind (2 variants)

Shared interior culling, entry markers, lot markers, and MaterialPropertyBlock tints come from `Assets/_Project/Homes/LA/Core/` by reference. Those files are not edited here.

## Catalog

`Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json`

Placement records use `id`, `name`, `prefab`, `lat`, `lon`, `heading_deg`, `footprint_m`, `height_m`, and a clear footprint polygon. Lots sit on residential parcels and do not occupy road centerlines.

## Georeference

Placement reads `Tools/CityPipeline/city/vegas.json` when that file is present and uses its origin and local tangent-plane projection. If that file is absent, the origin is Fremont Street (`36.17005, -115.14155`), `+X` east, `+Z` north, 1 unit = 1 m. The legacy Strip point `36.1147, -115.1728` maps to world `x = -2811.556`, `z = -6141.754`.

## Rebuild

```
python3 Assets/_Project/Homes/Vegas/SetA/generate_vegas_homes_setA.py
python3 Assets/_Project/Homes/Vegas/SetA/validate_vegas_homes_setA.py
```
