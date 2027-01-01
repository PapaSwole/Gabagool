# City data and art attribution

Fremont / Downtown geometry is derived from:

- **OpenStreetMap** building footprints, roads, and tags. © OpenStreetMap contributors. Data is available under the [Open Database License (ODbL)](https://www.openstreetmap.org/copyright).
- **City of Las Vegas Building Footprints Landuse** (`BuildingFoot_Landuse` FeatureServer), used to enrich land-use codes when a footprint contains a building centroid.

If you redistribute a database that includes this OSM-derived layout (`Assets/_Project/City/Data/fremont_layout.json`), keep the ODbL attribution and share-alike terms for that database.

Vegas 1:1 Ring 0 (`Assets/_Project/City/Data/ring00_layout.json`) also uses:

- **OpenStreetMap** buildings, roads, sidewalks, crossings, signals, stops, and bus stops via Overpass. © OpenStreetMap contributors, ODbL.
- **City of Las Vegas Building Footprints Landuse** and **Downtown Building Heights** (`STORIES` / `HEIGHT` in feet).
- **Microsoft Global ML Building Footprints** as a gap filler. Current Microsoft releases are CDLA Permissive 2.0; earlier OSM wiki catalogs listed ODbL. Keep this notice with the derived layout.

Named landmarks in the layout use parody names only. Real casino names and logos are not used. Street name signs keep real OSM street names.

## CC0 PBR textures

All city surface maps under `Assets/_Project/City/Textures/` are packed from CC0 libraries. No paid asset-store packs, logos, or copyrighted casino photography are used.

### Poly Haven (CC0)

https://polyhaven.com — textures are CC0.

| Packed set | Source asset | Maps used |
| --- | --- | --- |
| Brick | `brick_wall_001` | diffuse, nor_gl, rough, ao |
| Stucco | `white_stucco` | diff, nor_gl, rough, ao |
| Plaster | `painted_plaster_wall` | diff, nor_gl, rough, ao |
| Concrete | `concrete` | diff, nor_gl, rough, ao |
| Metal | `metal_plate` | diff, nor_gl, rough, ao, metal |
| Roof | `bitumen` | diff, nor_gl, rough, ao |
| AsphaltPH | `asphalt_02` | diff, nor_gl, rough, ao |
| SidewalkPH | `concrete_pavement` | diff, nor_gl, rough, ao |

### ambientCG (CC0)

https://ambientcg.com — materials are CC0.

| Packed set | Source asset | Maps used |
| --- | --- | --- |
| Asphalt | `Asphalt025C` 2K | Color, NormalGL, Roughness, AO |
| Sidewalk | `Concrete034` 2K | Color, NormalGL, Roughness |
| BrickACG | `Bricks084` 1K | Color, NormalGL, Roughness, AO |
| PlasterACG | `PaintedPlaster017` 1K | Color, NormalGL, Roughness |
| PaintedMetal | `PaintedMetal004` 1K | Color, NormalGL, Roughness, Metalness |

Glass, lane paint, neon, sign, and lamp materials are authored constants on URP Lit (no third-party albedo). Mask maps pack metallic in R and smoothness (1 − roughness) in A. Occlusion maps store AO in G, matching URP Lit.
