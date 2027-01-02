# Vegas Transit visual checklist

Cloud VMs cannot render Unity. After opening the project in Unity 6000.7.1f1 URP, verify:

## Import

1. Let Unity import `Assets/_Project/City/Vegas/Transit/Meshes/*.asset` and `*.obj`.
2. Confirm each `VT_*` prefab shows LOD0 / LOD1 / LOD2 / Impostor and a LODGroup.
3. Confirm materials use `Gabagool/Weathered PBR`, GPU instancing on, and CC0 albedo/normal/mask maps. No flat untextured surfaces.
4. Confirm colliders are simple boxes and do not fill road lanes.

## Placement

1. Open `Assets/_Project/City/Vegas/Transit/Scenes/Vegas_Transit.unity` additively with Ring 2 Strip cells, or run **Tools > Gabagool > Vegas > Transit > Place In Open Scene**.
2. **Tools > Gabagool > Vegas > Transit > Log Georeference** should report the Fremont origin `36.17005, -115.14155` when `config/cities/vegas.json` is present.
3. Monorail runs east of the Strip from SAHARA to MGM Grand with seven stations.
4. Loop portals sit at LVCC halls and resort frontages, off the roadway.
5. Pedestrian bridges span Tropicana, Harmon, Flamingo, and Spring Mountain. Decks clear the lanes. Stair towers sit on sidewalks / plaza corners.
6. Deuce shelters sit on sidewalks, not in lanes or doorways.
7. Nothing blocks a 2.4 × 2.8 m doorway or a travel lane.

## Look (Joe quality bar)

1. LOD0 shows real depth: beam skirts and ribs, column capitals, station canopy and glass windscreens, train window bands, bridge railings and canopy, Loop ramp and canopy, Deuce glass and bench.
2. Concrete, steel, travertine, stucco, glass, gold glass, and bronze read as PBR under the desert sun.
3. Day: HDRI / golden-hour sky, soft shadows, glass reflections.
4. Night: neon/sign emission on station, bridge, Loop, and Deuce pieces.
5. Walk close for LOD0, then back up through LOD1, LOD2, and impostor.
6. Offline Blender previews: `Assets/_Project/City/Vegas/Transit/Previews/*.png`.

## Performance

1. Full valley loads up front; this layer is additive and has no camera, lights, or NetworkManager.
2. Shared materials only. Report tris / draw calls / memory from the transit manifest and `PERFORMANCE.md`.
3. Bake NavMesh on station platforms, bridge decks, and Loop plazas in the Editor.

## Validators

```bash
python3 Assets/_Project/City/Vegas/Transit/Editor/validate_transit.py
python3 Tools/CityPipeline/vegas/validate_overlaps.py
python3 Tools/CityPipeline/vegas/validate_road_buildings.py
```
