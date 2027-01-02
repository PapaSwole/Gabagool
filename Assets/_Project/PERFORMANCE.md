# Gabagool performance: video and memory

This pass keeps the 1:1 Vegas city available without holding every additive cell in memory, and tightens URP, texture, audio, and character costs. Gameplay scripts under `Assets/_Project/Scripts/` and `Block01_Play.unity` were not edited.

Unity Editor was not licensed in the cloud VM that authored this change. Settings that normally need an importer reimport are committed in `.meta` / URP YAML, and Editor menus re-apply them after the project opens.

## What changed

### 1. Distance cell streaming

`CityCellStreamer` (`Assets/_Project/City/Runtime/CityCellStreamer.cs`) reads cell AABBs from `Assets/_Project/City/Resources/GabagoolCity/streaming_catalog.json`.

The catalog is built from:

- `vegas_manifest.json` Ring 0 cells (134)
- `Data/ring01/s*_layout.json` Ring 1 cells (591)
- `city_manifest.json` Fremont cells (42, **off by default**)

Default play radius is **384 m** load / **448 m** unload (64 m hysteresis). At most **1 load start per frame** and **2 loads in flight**. Closest cells load first. District shells load with the first wanted cell of that ring and unload after the last cell leaves.

Role split, matching `LOADING.md`:

- **Standalone / host / listen server:** keep cells around every player, registered anchor, and active camera.
- **Client:** keep cells around the local owned player and local cameras only.

`CityPerformanceBootstrap` installs the streamer automatically when `City_Bootstrap` or any `Vegas_R*` / `Fremont_*` scene is loaded. Kota can also call the API below.

The catalog is rebuilt from the current manifests, Ring 1 sector layouts, and any committed cell scene whose name encodes the 128 m grid. After merging realistic Fremont and the Ring 1 sectors, that is Vegas R00 + R01 plus held Fremont, including `Fremont_Cell_0_2`. A preview that used to additive-open every Vegas scene now keeps a neighborhood: about a 384 m disk on the 128 m grid, typically **25–49 cells** around one downtown camera instead of the full Vegas set.

### 2. Rendering / GPU

| Setting | Before | After |
| --- | --- | --- |
| SRP Batcher | On | On (verified) |
| PC renderer | Deferred | Forward+ (required by GPU Resident Drawer and many city lights) |
| GPU Resident Drawer | Off | Instanced Drawing on PC, occlusion culling on, small-mesh screen % 1.5 |
| GPU instancing | Off on older shared materials | On; Fremont PBR materials from main already instanced |
| PC shadow distance / cascades | 50 m / 4, later 90 m from Fremont lighting | 90 m / 4 kept for the Fremont sun; Low/Medium presets drop this |
| PC additional lights per object | 4 + shadows | 2, shadows off |
| Mobile shadow distance / extra lights | 50 m / 4 | 35 m / 1 |
| `City_Bootstrap` far clip | 2000 | 900 |
| Small dressing / lamps | Always drawn | Layer cull: dressing 140 m, street lights 220 m, characters 180 m, buildings 850 m |

City street-light prefabs are emissive meshes and do not carry realtime `Light` components. `CityRenderBudget` disables extra realtime lights on streamed dressing and keeps only the closest N additional lights.

Static batching: walkables stay `127`. Regenerated obstacles/dressing now emit `OBSTACLE_BATCHED` (`127`, Batching Static added). Existing prefabs can be updated with **Tools > Gabagool > Performance > Apply All Performance Settings**. GPU Resident Drawer ignores static batching when it is active; the flags remain a fallback.

Occlusion culling is still an Editor bake. After streaming a downtown neighborhood: **Window > Rendering > Occlusion Culling**, smallest occluder 5, smallest hole 0.25, bake the open cells. GPU Resident Drawer occlusion helps dynamic cameras before that bake exists.

### 3. Memory

- Textures under `Assets/_Project`: mipmaps and streaming mipmaps on, Read/Write off. Walls/props stay at 1024. Fremont asphalt/sidewalk maps keep the 2K size from the realistic-facade pass. Quality settings enable mipmap streaming (512 MB PC budget on High).
- Audio: ambience / loops stream (`loadType: 2`); short SFX stay compressed in memory (`loadType: 1`).
- FBX Read/Write was already off; the Editor menu re-checks models.
- Character colors use `MaterialPropertyBlock` on shared materials. Accessory primitives share one instanced material.
- Pedestrian **visuals** are pooled in `CharacterVisualPool`. Kota's `PedestrianSpawner` still creates walker capsules; this pass cannot edit `Assets/_Project/Scripts/`.

### 4. Quality tiers

`CityQualityPresets.Apply(Potato|Low|Medium|High)` sets additional-light counts, shadow distance, cascade count, render scale, and MSAA on a runtime copy of the active URP asset, plus streaming radius, layer culls, and mipmap limits. PlayerPrefs key: `Gabagool.CityQualityTier`. The copy is assigned to `QualitySettings.renderPipeline` so the project URP asset is not dirtied, and the original asset is restored when the player quits.

The existing settings menu has no quality row. Adding one needs `SettingsPanel` / `GameSettings` under `Assets/_Project/Scripts/`, which this pass must not edit. Kota can hook:

```csharp
Gabagool.City.CityQualityPresets.Apply(Gabagool.City.CityQualityTier.Medium);
```

Editor preview: **Tools > Gabagool > Performance > Quality > Potato/Low/Medium/High**.

## Graphics picker

`Assets/_Project/Performance/Runtime/CityGraphicsPicker.cs` installs itself with `RuntimeInitializeOnLoadMethod`. After `NetworkManager` starts as host or client (`OnClientStarted` / `OnServerStarted`, with an `IsClient`/`IsServer`/`IsHost` poll fallback), it shows an IMGUI panel: Potato, Low, Medium, High. The choice is stored in `Gabagool.CityQualityTier`. **Don't ask again** writes `Gabagool.CityQualityDontAsk`. **F10** reopens the panel. While it is open the cursor is unlocked; the previous lock state is restored on close.

Potato stays playable: render scale 0.65, no shadows, no post-processing, 0 additional lights, no MSAA, mip limit 2, 224 m streaming, tight layer culls, LOD bias 0.45, vsync off, 45 FPS cap.

Kota can later move this into the settings menu by calling `CityQualityPresets.Apply` from `SettingsPanel` and leaving the bootstrap picker disabled, or by deleting `CityGraphicsPicker` after the menu owns the same PlayerPrefs keys. Do not edit `Assets/_Project/Scripts/` from city/performance work.

## Memory audit

Estimates are design budgets, not Memory Profiler captures. The VM had no Unity license.

| Change | What landed | Estimated saving |
| --- | --- | --- |
| City OBJ meshes | Read/Write off, UV2 off, mesh compression Medium, optimize mesh | CPU copies of 498 facade meshes leave memory. UV2 was unused because no lightmaps are baked. Roughly 30–50% less mesh RAM for those assets after reimport. |
| FBX models | Mesh compression Medium, Read/Write off, Optimize Game Objects | Static props and cars drop the extra CPU mesh. Character rigs keep animation. |
| Animation | Optimal compression, remove constant scale curves on animated FBX | Often 30–60% smaller clip data versus keyframe reduction, depending on the Quaternius takes. |
| Audio | 3D SFX and ambience forced mono, 22.05 kHz, lower Vorbis quality. UI clicks stay higher rate. | About half the decoded PCM for spatial clips. Ambience still streams. |
| Textures | Standalone BC7, Android ASTC 6x6. UI pack crunch on. 2K street maps kept. | BC7/ASTC replace automatic uncompressed or larger defaults after reimport. Crunch mainly cuts download size. |
| Streaming catalog | Moved from `Resources` to `StreamingAssets` | Catalog JSON is no longer always loaded with the Resources set. |
| Player settings | `StripUnusedMeshComponents`, mip stripping, Standalone IL2CPP, managed stripping Medium/High, incremental GC already on | Smaller player and less unused vertex data. Incremental GC was already enabled. |
| Shader stripping | URP unused variant and post-process stripping already on | No further safe toggle without an Editor variant log. |
| Duplicates | 4 identical Fremont LOD2 OBJ pairs and one Kenney UI slider PNG | Not deleted: prefabs reference unique GUIDs. Deduping needs an Editor remap. |
| Resources left in place | Audio clips and `CharacterCatalog` | Kota's `SoundLibrary` and character bootstrap load these with `Resources.Load`. Moving them needs Scripts/ changes. |
| NavMesh / lightmaps / probes | No baked NavMesh assets or lightmaps in the repo. Bootstrap reflection probes stay. | Nothing to shrink until an Editor bake exists. |
| GC | Quality and picker code avoids per-frame allocations. Dresser still scans on a 0.2 s timer because `FindObjectsByType` returns an array in this Unity version. | Small. The large win remains cell streaming. |

Re-run:

```bash
python3 Tools/CityPipeline/apply_memory_audit.py
python3 Tools/CityPipeline/build_streaming_catalog.py
```

Then in the Editor: **Tools > Gabagool > Performance > Apply All Performance Settings** so Unity reimports the patched metas.

## Drop the streamer into a play scene

Do **not** edit `Block01_Play.unity` from city work. Kota (or a local play scene) can:

1. Open the play scene.
2. Run **Tools > Gabagool > Performance > Add City Scenes To Build Settings** once (already committed on this branch).
3. Run **Tools > Gabagool > Performance > Install Streamer In Open Scene**.
4. Optionally add `CityStreamingAnchor` to the player or camera.
5. Enter Play. Nearby cells load additively. Do not also additive-open every cell.

Preview without a play scene:

1. Open `Assets/_Project/City/City_Bootstrap.unity` only.
2. Press Play. The bootstrap sees city content and installs `CityPerformance`.
3. Move the bootstrap camera; cells stream around it.

Do not load held Fremont cells together with Ring 0. Leave `includeFremont` off unless Fremont is regenerated onto the Vegas grid.

## Kota API

```csharp
using Gabagool.City;

CityCellStreamer streamer = CityCellStreamer.Instance;
streamer.RegisterAnchor(playerTransform);
streamer.SetLoadRadius(384f);
streamer.SetStreamingEnabled(true);
int loaded = streamer.LoadedCellCount;
bool here = streamer.IsCellLoaded("Vegas_R00_Cell_0_0");
```

`CityCellStreamer` finds cameras and player-like objects on its own if nothing is registered.

## Expected impact

- Memory: resident cells drop from the full Vegas set (~725 scenes) to a radius neighborhood. Texture residency drops further once mipmap streaming is active.
- CPU: additive load spikes are capped at one scene start per frame.
- GPU: SRP Batcher + instancing + Forward+ Resident Drawer cut set-pass cost on repeated buildings and dressing. Layer cull removes hydrants, meters, and distant lamps.
- Characters: no per-pedestrian material instances from the Characters assembler; visuals recycle.

These are design budgets, not Profiler captures. The cloud VM could not enter Play Mode.

## How to profile

1. Open `City_Bootstrap` only, press Play, wait until `CityCellStreamer.LoadedCellCount` stabilizes.
2. **Window > Analysis > Profiler**
   - CPU: `Loading.LoadSceneAsync` spikes, `CityCellStreamer.Update`, GC Alloc while walking.
   - Memory: Scene Memory before/after walking two blocks. Compare against a session that additive-opens every Vegas cell.
   - Rendering: batches, set-pass calls, triangles.
3. **Window > Analysis > Frame Debugger**: confirm SRP Batcher batches (`SRP Batch`) and GPU Resident Drawer / instanced draws on buildings and dressing.
4. **Window > Analysis > Memory Profiler**: snapshot with streaming vs all-cells-open. Check Texture2D, Mesh, and Scene roots.
5. Stats overlay: batches and tris should stay in a similar band while walking, instead of climbing as more of the city is opened.
6. After **Apply All Performance Settings**, confirm Console has no missing Build Settings scenes.

## Player-proximity streaming (Fabio-bot-22)

Profile of the committed 1:1 city, from `python3 Tools/CityPipeline/profile_city_load.py`. These are YAML / catalog counts, not a Unity Profiler capture.

| Scope | Scenes | Scene YAML | MeshRenderers |
| --- | --- | --- | --- |
| Whole Vegas map (R00+R01+R02) | 2047 | 1116 MB | 317004 |
| Downtown Plaza, 384 m load radius | 41 | 31 MB | 7878 |

Catalog buildings: Ring 0 614, Ring 1 5650, Ring 2 3147. City prefabs: 7189. Only 113 of 3737 building prefabs currently carry a `LODGroup`, so distant cells also use `CityBuildingLodBudget`.

Before this pass, each streamed cell could retrigger city-wide work: weathering `ApplyAllLoaded` three times, PBR cache clears, CC0 swaps of every loaded scene, casino neon rescans, and commercial-strip material reapply. After: those passes run once per cell and stay cached until unload. Dresser work per frame is night-glow ticks only.

Expected resident set around one downtown player: about 25–49 cells, ~8k scene renderers before runtime dressing, versus 317k if the whole map stayed open. `-nostreaming` restores the whole-map load.

## View-aware streaming and rendering

`CityCellStreamer` now keeps:
- cells inside the local camera frustum, expanded by a quality-tier margin, out to the load radius
- a forward bias so cells in front of the camera load farther than cells behind it
- a small always-on ring around every streamed player so turning around does not show empty ground
- Downtown Plaza spawn cells until `CitySpawnLoadGate` opens

Host still loads cells around remote players. View tests use the local camera only. Out-of-view cells unload after a delay with the existing radius hysteresis.

`CityCellViewCuller` uses `CullingGroup` bounding spheres for loaded `_Cell_` scenes. Renderers outside the local frustum are disabled; colliders stay on. GPU Resident Drawer occlusion culling remains enabled on the PC URP asset. Cell scenes are separate additive scenes, so frustum culling is not defeated by one city-wide combined mesh.

Quality tiers:
- Potato: always-on 128 m, frustum margin 8 m, unload delay 0.6 s
- Low: 144 m / 12 m / 1.0 s
- Medium: 160 m / 16 m / 1.5 s
- High: 160 m / 24 m / 2.0 s

## Start screen boot

Read of the boot path:
- Build index 0 is already `MainMenu`.
- `MainMenu` is a small scene: camera, light, EventSystem, NetworkManager, menu floor.
- Startup `Resources` loads still happen in Kota's audio bootstrap (`SoundLibrary`) and, until this change, in `CharacterRuntimeBootstrap` (`NpcRoster`, `CharacterCatalog`).
- `CityPerformanceBootstrap` and the graphics picker install on load, but city catalog I/O waits until a city scene is present.
- `CityStartLoader` loads Ring 0 only for city preview.
- Unity splash was left enabled because Personal licenses cannot hide it. Splash animation is now static/shorter.
- `GameFlow` still loads the play scene with synchronous `SceneManager.LoadScene`. That script is owned by Kota.

This pass defers character catalog/roster work until the active scene is not `MainMenu`, or until Netcode is listening.

## For Kota

`GameFlow.LoadPlaySceneFromMenu` can stop hitching the menu by loading asynchronously:

```csharp
// Assets/_Project/Scripts/Core/GameFlow.cs
SceneManager.LoadSceneAsync(PlaySceneName, LoadSceneMode.Single);
// If NGO scene management is active:
// nm.SceneManager.LoadScene(PlaySceneName, LoadSceneMode.Single);
```

`AudioBootstrap` / `SoundLibrary` still `Resources.Load` every clip path at startup. A later change in `Assets/_Project/Scripts/Audio/` can load the library on first play sound instead of `RuntimeInitializeOnLoadMethod`.

Steam and Netcode init stay in Kota's networking scripts. Keep `NetworkManager` on `MainMenu`, but avoid extra `FindObjectsByType` scans before Host/Join.

## Manual Editor steps

1. Open the project in Unity 6000.7.1f1 and let it import.
2. **Tools > Gabagool > Performance > Apply All Performance Settings** (reimports textures/audio, enables instancing, adds Batching Static on city prefabs, refreshes the catalog).
3. Confirm Build Settings lists Vegas/Fremont additive scenes.
4. Confirm URP PC asset: SRP Batcher on, GPU Resident Drawer Instanced Drawing, Forward+.
5. Optional: bake occlusion on a streamed downtown neighborhood.
6. Play `City_Bootstrap` and walk the camera; confirm far cells unload.
7. Kota: install the streamer on the real play scene and, if wanted, add a quality row that calls `CityQualityPresets.Apply`.
8. After Host or Join, confirm the graphics picker appears, F10 reopens it, and Potato stays readable.
9. Reimport after the memory-audit meta changes, then check the Console for importer warnings.
10. Play `City_Bootstrap`, turn the camera, and confirm cells behind the view unload after the delay while a short ring around the camera stays loaded.
11. Confirm `MainMenu` still opens first and character dressing starts after leaving the menu.

## Rebuild catalog

```bash
python3 Tools/CityPipeline/build_streaming_catalog.py
```

`rebuild_vegas.py` also refreshes the catalog after a ring rebuild. After merging a Ring 1 sector, re-run the catalog builder and **Add City Scenes To Build Settings**.

## NPC crowd variety and LOD

`Assets/_Project/Characters/LOD/` lets the city keep a larger, cheaper pedestrian crowd. `CrowdLodBootstrap` installs `CrowdLodDirector` after the menu, the same way character dressing waits for play. Gameplay scripts under `Assets/_Project/Scripts/` and `Block01_Play.unity` were not edited.

### Variety

Looks stay deterministic from the synced walker id, so host and clients build the same person. `CrowdVariety` starts from `CharacterAppearanceBuilder.ForPedestrian`, then applies a seeded hue/accessory jitter. If two pedestrians within **16 m** still fingerprint as the same person, the later walker id re-rolls body type, skin, hair, outfit tint, and accessories. Roster name, archetype, and barks stay on the original identity.

### Character LOD

| LOD | Distance (High) | What draws |
| --- | --- | --- |
| 0 | 0–30 m | Full modular mesh, accessories, Bone4 skinning, LOD0 shadows |
| 1 | 30–60 m | Accessories hidden, Bone2 skinning, palette materials, locomotion every 2 frames |
| 2 | 60 m to cull | Shared capsule/sphere impostor, Animator off |
| Culled | beyond quality cull | Renderers and Animator off |

Cull distance reads `CityRenderBudget.characterCullMeters` (Potato 70 m, Low 110 m, Medium 150 m, High 180 m). If the budget component is missing, the same defaults apply. LOD0/LOD1 split distances shrink on Potato/Low.

Animation: LOD0 uses `AnimatorCullingMode.CullUpdateTransforms`. LOD1 uses `CullCompletely` and updates `CharacterLocomotionAnimator` every 2–4 frames by tier. LOD2 and culled pedestrians disable the Animator.

### Density

`CrowdLodDirector` calls `PedestrianSpawner.SetTargetCount` from the active `CityQualityPresets` tier and listens to `CityQualityPresets.Changed`:

| Tier | Target walkers | Max |
| --- | --- | --- |
| Potato | 8 | 12 |
| Low | 14 | 20 |
| Medium | 22 | 32 |
| High | 36 | 48 |

Clients still display host proxies; density is applied on the simulating peer.

### Materials

LOD0 keeps per-person `MaterialPropertyBlock` tints on the shared character materials, with GPU instancing enabled. LOD1 snaps those renderers onto a 12-swatch URP Lit palette (`M_CrowdImpostor*` templates in `Characters/LOD/Resources/GabagoolCrowdLod`) and clears property blocks so SRP Batcher can batch the mid-distance crowd. Impostors use the same palette, shared primitive meshes, no shadows, and no motion vectors.

These are design budgets, not Profiler captures. The cloud VM could not enter Play Mode.
