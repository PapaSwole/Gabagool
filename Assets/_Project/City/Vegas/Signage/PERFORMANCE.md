# Vegas signage performance

Measured offline from the generated kit and placement manifest. Unity player timings still need an Editor pass.

## Kit

| Item | Value |
| --- | --- |
| Shared materials | 11, GPU instancing on, URP Lit |
| Shared textures | 1024 px CC0 PBR plus generated atlases |
| Prefabs | 13 |
| LOD | LOD0 hero, LOD1, LOD2, Impostor |

## Valley totals (full up-front load)

| Item | Value |
| --- | --- |
| Placed signs | 6650 |
| Sign slots | 2802 |
| LOD0 triangles if every sign were close | 1.21 million |
| LOD1 triangles | 0.35 million |
| LOD2 triangles | 0.32 million |
| Impostor triangles | 0.027 million |
| Estimated instanced draw calls | ~52 (13 kits × ~4 active material groups) |
| Worst-case unbatched draw calls | 6650 |
| Kit + texture disk | ~14 MB |
| Placement JSON | ~9 MB |
| Resident texture memory (uncompressed RGBA estimate) | ~40 MB |

The valley budget draft is 4000 draw calls / 25 million tris / 6 GB. This layer stays inside that budget when GPU instancing and LODs are on. Bot-18 should remeasure after the scene is placed.

## Load

The full signage set is meant to load up front with the valley. No cell streaming.
