# Center Strip licenses

Ricky-bot-5. Center Strip, Las Vegas. No Google Photorealistic 3D Tiles, no ripped casino photography, and no paid asset-store packs.

## Geometry sources

- OpenStreetMap building footprints, roads, and names. © OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright
- Microsoft Global ML Building Footprints, used only where OSM has no footprint. CDLA Permissive 2.0.
- Clark County Assessor commercial/residential outlines, `STORIES` field, via the public OpenDoor `AORes_Comm` FeatureServer. Used for story counts when OSM has no height.

City of Las Vegas `BuildingFoot_Landuse` and downtown heights cover downtown, not this Strip bbox. Those services returned zero features here.

## Textures and materials

Existing project CC0 libraries are reused:

- Poly Haven CC0 textures already packed under `Assets/_Project/Art/CC0/` and `Assets/_Project/City/Textures/`. See `Assets/_Project/Art/CC0/LICENSES.md`.
- ambientCG CC0 textures in the same pack.
- Fabio weathered PBR materials under `Assets/_Project/Art/FabioPbrWeathered/Materials/`, including stucco tints, curtain glass, brushed aluminum, aged asphalt, and weathered roof.

New for this region, Poly Haven CC0 `marble_01` 2K:

| Map | File | Source |
| --- | --- | --- |
| Albedo | `Textures/Marble01/marble_01_diff_2k.jpg` | https://polyhaven.com/a/marble_01 |
| Normal GL | `Textures/Marble01/marble_01_nor_gl_2k.jpg` | https://polyhaven.com/a/marble_01 |
| Roughness | `Textures/Marble01/marble_01_rough_2k.jpg` | https://polyhaven.com/a/marble_01 |
| AO | `Textures/Marble01/marble_01_ao_2k.jpg` | https://polyhaven.com/a/marble_01 |
| Packed mask | `Textures/Marble01/marble_01_Mask.png` | derived here: R metallic 0, G AO, A smoothness |

`M_CS_Marble` uses those maps. `M_CS_GoldGlass` and `M_CS_Bronze` reuse the existing CC0 curtain-glass and brushed-aluminum maps with a gold or bronze tint. They are not flat untextured colors.

## Props

Palms instance `Assets/_Project/City/Prefabs/VegasDressing/Dress_Palm.prefab`, which already ships with the Vegas dressing set.

## Names

Hero silhouettes follow public architecture: curved resort slabs, a lattice observation tower, a spherical venue, colonnades, and a guitar-tower mass under construction. Trademarked logos and copied sign art are not included.
