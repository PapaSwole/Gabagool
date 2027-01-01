# Fremont realistic city budgets

Runtime streaming, URP budgets, and profiling for the whole 1:1 city live in `Assets/_Project/PERFORMANCE.md`. This file stays the Fremont facade / lighting budget from the realistic-city pass.

Target: 4-player listen server, street-level first/third person, PC URP.

## Draw / mesh

| Item | Budget |
| --- | --- |
| Shared city materials | ~21, GPU instancing on, SRP Batcher compatible URP Lit |
| Building LOD0 | typical 1.5k–8k tris; large resorts up to ~50k |
| Building LOD1 | ~40% of LOD0 |
| Building LOD2 | simple wall/glass/roof shell |
| LOD distances | 0.28 / 0.10 / 0.02 screen height, cross-fade on |
| Street meshes | cached by 0.5 m width and 2 m length |
| Texture size | 1K walls/metal/roof, 2K asphalt/sidewalk, streaming mips |

Each building `Visual` has a LODGroup. Collision stays on the wrapper boxes (`Floor`, walls, `Body`). Facade LOD meshes have no colliders, so the 2.4 × 2.8 m doorway stays clear.

Static flags: walkables Navigation Static; buildings Occluder/Occludee/Batching/GI/ReflectionProbe static. Occlusion bake still needs an Editor pass.

## Lighting

- Main sun shadows, 4 cascades, 90 m shadow distance, 4096 shadow map on PC
- SSAO on the PC renderer
- Five baked reflection probes in `City_Bootstrap` (bake in Editor)
- ACES tonemap, mild bloom, desert color grade
- Night: swap the bootstrap volume to `City_NightProfile` and keep neon/sign/lamp emission
- Street lamps and traffic lights are emissive meshes, not realtime lights

## Editor pass required

Unity Editor was not available when this output was generated. After opening the project:

1. Let Unity import `Assets/_Project/City/Meshes/**/*.obj` and textures.
2. Confirm LOD0 meshes resolve (fileID 4300000).
3. Bake reflection probes in `City_Bootstrap`.
4. Optional: bake lightmaps per cell; interiors should stay readable from the doorway.
5. Bake NavMesh on streets, sidewalks, and interior floors.
6. Bake occlusion culling per cell if you stream many cells at once.
