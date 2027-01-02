# LA Landmarks Set A

Hero prefabs at real-world scale (1 unit = 1 m) for the Los Angeles map.

| Prefab | Landmark |
| --- | --- |
| `Prefabs/LA_HollywoodSign.prefab` | Hollywood Sign |
| `Prefabs/LA_GriffithObservatory.prefab` | Griffith Observatory |
| `Prefabs/LA_CapitolRecords.prefab` | Capitol Records Building |
| `Prefabs/LA_WaltDisneyConcertHall.prefab` | Walt Disney Concert Hall |
| `Prefabs/LA_USBankTower.prefab` | U.S. Bank Tower |
| `Prefabs/LA_CryptoComArena.prefab` | Crypto.com Arena |

## Manifest

`la_landmarks_setA.json` (`gabagool.la.landmarks.v1`) lists `id`, `name`, `prefab`, `lat`, `lon`, `heading_deg`, `footprint_m`, `height_m`, and `clear_footprint_xz`.

`heading_deg` is Unity yaw: the compass heading of prefab local `+Z` (0 = north, 90 = east). World axes: `+X` east, `+Z` north.

## Georeference

Placement reads the coordinator file `Tools/CityPipeline/city/la.json` (`originLat` / `originLon`) when it exists. Until then it uses Pershing Square `34.0483, -118.2517` and an equirectangular projection.

## Editor menus

- `Tools > Gabagool > Landmarks > LA > Set A > Build Prefabs`
- `Tools > Gabagool > Landmarks > LA > Set A > Validate`
- `Tools > Gabagool > Landmarks > LA > Set A > Place In Open Scene`

Batch:

```bash
scripts/unity-batch.sh Gabagool.Landmarks.LA.SetA.Editor.LaSetABuilder.BuildBatch
scripts/unity-batch.sh Gabagool.Landmarks.LA.SetA.Editor.LaSetAValidator.ValidateBatch
```

Materials live in this folder. `Assets/_Project/Landmarks/LA/Shared/` is unused so Set B can create it without a merge fight.
