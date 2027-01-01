# Gabagool art library

This folder is the swappable low-poly art library for Gabagool. Scenes, City wrappers, and gameplay should reference only the prefabs under `Prefabs/`. Raw pack files live under `ThirdParty/` and stay untouched except for Unity import settings.

The look is stylized low-poly so a later Synty POLYGON pass can replace the visual child of each wrapper without renaming the wrapper or rewriting scene references.

## Folder layout

- `ThirdParty/<Pack>/` — selected source models, textures, and the pack license.
- `Materials/` — shared URP Lit materials. Atlas packs use one material per palette/texture set.
- `Prefabs/<Category>/` — project wrappers named `Art_*`.
- `Editor/ArtWrapperBuilder.cs` — editor-only builder.

## Wrapper convention

Each wrapper is a root GameObject named like the prefab (`Art_Taxi`, `Art_Counter_Register`, `Art_Customer_Man_Casual`, …).

- Props, buildings, street pieces, and vehicles use a **ground-center pivot**: the root sits on the ground at the mesh bounds center.
- Characters keep the source rig pivot so Humanoid avatars stay valid for Mixamo retargeting.
- The imported model is a child named `Visual`. Swap art by replacing that child, or by pointing the wrapper at a Synty prefab.
- Gameplay, City gray-block wrappers, and scenes must not reference `ThirdParty/` assets directly.

### Build the wrappers in the Editor

Unity 6000.7.1f1 was not available in the import environment, so the committed wrapper prefabs are named roots. After the project opens:

1. Let Unity import `Assets/_Project/Art`.
2. Run **Tools > Gabagool > Build Art Wrappers**.
3. Confirm each `Art_*` prefab now has a `Visual` child, URP materials, and a ground-center pivot (characters excepted).
4. Confirm character FBX files import as **Humanoid** with an avatar.

The builder is deterministic: it reimports the catalogued sources, instantiates them, recenters props, assigns the shared materials, and overwrites the wrapper prefabs.

## Scale

Project scale is **1 unit = 1 meter**.

| Pack | Import scale | Why |
| --- | --- | --- |
| Quaternius House Interior, Cars, Public Transport, Downtown, characters | 1.0 | Already meter-scale |
| Quaternius Modular Streets tiles | 3.0 | Native 2 m tiles become 6 m |
| Quaternius Modular Streets lamps | 4.5 | Native ~1.09 m lamps become ~4.9 m |
| Quaternius Modular Streets signs / traffic light | 4.0 | Native ~0.54 m signs become ~2.15 m |
| Kenney Mini Shop | 2.4 | Native 1 m modules; doorway width becomes 2.4 m |

## Doorway standard

Project doorway: **2.4 m wide × 2.8 m tall**. Measured in Blender from the source FBX, then adjusted by the import scale above.

| Piece | Measured size | Fits 2.4 × 2.8? |
| --- | --- | --- |
| Kenney `wall-door-rotate` at scale 2.4 | 2.40 × 2.40 m | Width matches. Height is 0.40 m short. |
| Downtown `DoorFrame_Wooden` | 2.304 × 3.000 m | Width is 0.096 m short. Height is 0.20 m over. Closest downtown frame. |
| Downtown `DoorFrame_Metal_Single` / `DoorFrame_Trim` | 2.000 × 3.000 m | Width is 0.40 m short. Height is 0.20 m over. |
| Downtown `Door_1` / `Door_2` / `Door_3` | 1.000 × 2.200 m | Too narrow and too short. Use as a door leaf inside a larger opening, not as the opening itself. |
| Interior `Door_1` | 1.736 × 4.188 m | Too narrow and too tall. Pivot is on the hinge, not ground-center; the wrapper recenters it. |
| Interior `Door_Double` | 3.483 × 4.188 m | Too wide and too tall. |

Until Synty modules arrive, gray-block doorways should keep the 2.4 × 2.8 m opening and place the closest frame as dressing.

## How to swap in Synty POLYGON

1. Import the paid Synty pack into its own folder. Do not put Asset Store files in this repo; the Asset Store EULA forbids redistributing those packs.
2. Open the matching `Art_*` wrapper.
3. Replace the `Visual` child with the Synty prefab, keeping the wrapper root, name, and pivot rules.
4. Leave scene and City references pointing at the wrapper.

Optional Asset Store imports (not committed):

- Casino FREE Low Poly by ithappy
- Low Poly Alphabet Neon Sign

## Attribution and licenses

Verified on the official pack pages on 2027-01-01. CC0: https://creativecommons.org/publicdomain/zero/1.0/

| Pack | Official page | License on the page | License file in repo | Imported |
| --- | --- | --- | --- | --- |
| Quaternius Ultimate House Interior | https://quaternius.com/packs/ultimatehomeinterior.html | CC0 | `ThirdParty/Quaternius_UltimateHouseInterior/License.txt` | Selected doors, windows, shelves, cabinets, lights, seating |
| Quaternius Downtown City MegaKit, free Standard portion | https://quaternius.com/packs/downtowncitymegakit.html and https://quaternius.itch.io/downtown-city-megakit | CC0 | `ThirdParty/Quaternius_DowntownCityMegaKit/License_Standard.txt` | Selected facades, frames, sidewalks, streets, props, textures |
| Quaternius Modular Streets | https://quaternius.com/packs/modularstreets.html | CC0 | `ThirdParty/Quaternius_ModularStreets/License.txt` | Street tiles, lamps, signs, traffic light |
| Quaternius Cars | https://quaternius.com/packs/cars.html | CC0 | `ThirdParty/Quaternius_Cars/License.txt` | Taxi, two sedans, SUV |
| Quaternius Public Transport | https://quaternius.com/packs/publictransport.html | CC0 | `ThirdParty/Quaternius_PublicTransport/LICENSE.txt` (archive had no license file; page lists CC0) | Train used as monorail car, bus, cones, signs |
| Quaternius Ultimate Modular Men | https://quaternius.com/packs/ultimatemodularcharacters.html | CC0 | `ThirdParty/Quaternius_UltimateModularMen/License.txt` | Four Humanoid characters, used as modular head/body/legs/feet sources |
| Quaternius Ultimate Modular Women | https://quaternius.com/packs/ultimatemodularwomen.html | CC0 | `ThirdParty/Quaternius_UltimateModularWomen/License.txt` | Four Humanoid characters, used as modular head/body/legs/feet sources |
| Quaternius Ultimate Animated Character Pack | https://opengameart.org/content/animated-characters-pack | CC0 | `ThirdParty/Quaternius_UltimateAnimatedCharacters/License.txt` | 27 civilian, worker, chef, doctor, suit, and security outfits |
| Quaternius Universal Animation Library Standard | https://opengameart.org/content/universal-animation-library | CC0 | `ThirdParty/Quaternius_UniversalAnimationLibrary/License.txt` | Humanoid idle, walk, jog, sprint, and jump clips |
| Kenney Mini Shop | https://kenney.nl/assets/mini-shop | CC0 | `ThirdParty/Kenney_MiniShop/License.txt` | Registers, shelves, displays, shop walls/floors, colormap |
| Kenney UI Pack | https://kenney.nl/assets/ui-pack | CC0 | `ThirdParty/Kenney_UIPack/License.txt` | Button, slider, check, star sprites and one font |

Quaternius also publishes a site license at https://quaternius.com/license.html (updated 2026-08-28). Pack pages and the Downtown Standard license file still state CC0. Credit is not required.

The Public Transport pack has no dedicated monorail mesh. `Art_Monorail_Car` wraps `Train.fbx`.

## What was left out

Repo size stayed small by skipping duplicates and unused categories:

- Blend, OBJ, glTF, and Unreal FBX copies of the same models
- Downtown Source/paid content, most modular wall/roof/cornice pieces, decals, and ORM maps
- Interior bathrooms, beds, kitchen utensils, extra lamps and plants
- Street bridges, elevated roads, and the combined `Streets_all` mesh
- Cop and sports cars
- Ambulance, bicycles, and school bus
- Remaining Ultimate Modular Men/Women outfits that could not be downloaded while Google Drive was quota-blocked
- Fantasy, zombie, and animal meshes from the animated character pack
- Unreal and Godot copies of the Universal Animation Library
- Kenney Mini Shop GLB/OBJ and the employee character
- Most of the 430 UI Pack sprites, extra colors, sounds, and vector files

## Editor verification

- Open the project in Unity 6000.7.1f1 URP.
- Run **Tools > Gabagool > Build Art Wrappers**.
- Drop `Art_Taxi`, `Art_StreetLamp`, `Art_Counter_Register`, `Art_Storefront_DoorFrame_Wood`, and `Art_Customer_Man_Casual` into a scene.
- Check Console door-fit logs against the 2.4 × 2.8 m standard.
- On a character wrapper, confirm the FBX Rig is Humanoid and Mixamo clips can retarget.
- Confirm materials use URP Lit, and Kenney/Downtown pieces use the shared atlas/texture materials.
