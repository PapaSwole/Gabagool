# Vegas valley memory and performance budget

Load mode: full valley up front. Runtime cell streaming is off.

## Committed Ring 0-2

- Cells: 2044
- Buildings: 9113
- Ownable records: 7255 (2174 businesses, 5081 homes)
- Scene YAML: 1064.0 MB
- Scene renderers: 316992
- Drawn triangles (typical camera, LOD + impostors): 3,893,679
- Resident hero LOD0 triangles (unique kits use instancing): 22,851,200
- Draw calls (typical): 2,310
- Resident memory: 0.93 GB

## Full valley estimate

- Valley size: 32389 m x 37727 m
- Cells at 128 m: 74930
- Drawn triangles: 4,477,730 / 25,000,000
- Draw calls: 2,490 / 4,000
- Resident memory: 1.90 GB / 6.0 GB

## Limits

- Draw calls: 4000
- Triangles: 25,000,000
- Resident memory: 6.0 GB

Committed within budget: True
Full valley within budget: True

These figures are measured from committed layouts and cell scenes, plus LOD/impostor math. Unity Profiler captures still need an in-editor pass.
