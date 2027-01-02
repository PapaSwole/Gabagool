# Vegas parking and arrivals — credits

Original procedural meshes, layouts, and prefabs in this folder. No paid, ripped, or Google Photorealistic 3D Tiles assets.

## OpenStreetMap

Parking polygons, taxi stands, hotel/casino footprints, buildings, and roads come from OpenStreetMap via Overpass.

© OpenStreetMap contributors. Data available under the [Open Database License (ODbL)](https://www.openstreetmap.org/copyright).

The derived layout `Assets/_Project/City/Data/vegas/parking/parking_layout.json` is an ODbL database. Keep this notice with redistributions.

## CC0 PBR maps (referenced, not replaced)

These maps already ship in the repo from Fabio-bot-20 PR #61 and the city texture pack. Parking materials point at those GUIDs.

| Use | Source | Asset | License |
| --- | --- | --- | --- |
| Lot asphalt | Poly Haven | `worn_asphalt` | CC0 |
| Aged asphalt | ambientCG | `Asphalt025C` | CC0 |
| Garage concrete | Poly Haven | `brushed_concrete` | CC0 |
| Travertine / pavement | Poly Haven | `concrete_pavement` | CC0 |
| Stucco parapets / canopies | Poly Haven | `white_stucco` | CC0 |
| Stall and lane paint base | Poly Haven | `painted_plaster_wall` | CC0 |
| Metal rails, bronze tint | ambientCG | `Metal009` | CC0 |
| Roof decks | ambientCG | `Concrete034` | CC0 |

License text: https://creativecommons.org/publicdomain/zero/1.0/

Poly Haven: https://polyhaven.com  
ambientCG: https://ambientcg.com

Weathered PBR shader: `Gabagool/Weathered PBR` from the existing city material stage. Not modified here.

## Georeference

Placement reads `Tools/CityPipeline/city/vegas.json` when that coordinator file is present. Fallback origin is the Las Vegas Strip, 36.1147, -115.1728, equirectangular, +X east, +Z north, 1 unit = 1 m.
