# Characters

Players and ambient pedestrians use stylized people instead of capsules. Players go through a character creator; pedestrians still come from a deterministic seed, the modular Quaternius catalog, and the NPC design roster.

## Assets

| Pack | Source | License | What we imported |
| --- | --- | --- | --- |
| Quaternius Ultimate Modular Men | https://quaternius.com/packs/ultimatemodularcharacters.html | CC0 | Casual, Casual2, Suit, Worker. Heads, bodies, legs, and feet swap within the male rig. |
| Quaternius Ultimate Modular Women | https://quaternius.com/packs/ultimatemodularwomen.html | CC0 | Casual, Formal, Suit, Worker. Same modular swap on the female rig. |
| Quaternius Ultimate Animated Character Pack | https://opengameart.org/content/animated-characters-pack | CC0 | 27 civilian, worker, chef, doctor, suit, cowboy, kimono, and soldier outfits. |
| Quaternius Universal Animation Library (Standard) | https://opengameart.org/content/universal-animation-library and https://quaternius.com/packs/universalanimationlibrary.html | CC0 | Humanoid idle, walk, jog, sprint, and jump clips. |

The full Ultimate Modular Men/Women downloads live on Google Drive and were quota-blocked in the import environment. The four male and four female Humanoid files already in the art library are the modular sources. Extra complete outfits come from the CC0 animated pack above.

Google Drive quota blocked the remaining modular outfits (Adventurer, Punk, Farmer, and the rest). Re-run **Tools > Gabagool > Characters > Build Character Library** after dropping any newly downloaded Humanoid FBX files into the modular folders and adding them to the catalog builder.

## Player look

`PlayerHumanDetailer` dresses each player body with readable eyes, brows, nose, mouth, ears, hair styles, facial hair, layered tops/bottoms/shoes, hats, sunglasses, and accessories such as chains. Body types are average, slim, athletic, heavy, tall, and short.

If the catalog models are missing, `PlayerProceduralHuman` builds a fallback humanoid with the same face and clothing pass.

Company color stays as a shirt, belt, and tie accent so the four players remain easy to tell apart.

## Character creator

After Host or Join, `CharacterCreatorScreen` opens with a rotating live preview. Pick gender, body type, skin, face, hair style and color, facial hair, top, bottom, shoes, hat, eyewear, and accessory. **Randomize** rolls a new look. **Enter the city** saves to PlayerPrefs (`Gabagool.PlayerLook`) and loads that look next session. **F7** reopens the creator.

The graphics picker from the performance pass still appears after Host/Join. Finish the creator, then pick a graphics tier if that panel is open.

## Animation and emotes

Idle, walk, run, and jump still come from the catalog AnimatorController and Quaternius clips. Sit, phone-out, and emotes are bone overlays in `PlayerPoseDriver` so first-person body hiding stays intact.

- **1** / D-pad up: wave
- **2** / D-pad right: cheer
- **3** / D-pad down: dance
- **4** / D-pad left: thumbs up
- Hold **Q**: emote radial
- **C** / left shoulder: sit or stand
- Phone open (**Tab** / **P**): phone-out pose
- **V**: first/third person. Local body meshes hide in first person.

## Networking

`PlayerCharacterAppearance` is a NetworkBehaviour on `Player.prefab`. The owner writes `SyncedLook`, `SyncedEmote`, and `SyncedPose`. Late joiners receive the current NetworkVariable values when the player object spawns.

## Outfit shop

While the phone is open, the Outfit shop window spends company cash on locked jackets, hats, sunglasses, a chain, and loafers. Purchases unlock creator options and apply immediately.

## Pedestrians

`CharacterAppearanceBuilder` still maps a seed to gender, body type, modular parts or a complete outfit, skin, hair, clothing colors, and optional hat/glasses/bag.

- Modular mesh combinations: 4 male parts ^ 4 slots = 256, plus 4 female parts ^ 4 slots = 256.
- Complete outfits: 27.
- Color slots: 7 skin tones, 10 hair colors, and roster palettes.
- Body-type scales cover slim, average, heavy, muscular, tall, and short.
- Fitted height is about 1.8 m, inside the 2.4 x 2.8 m doorways and the player CharacterController.

The same seed always rebuilds the same person.

## Roster

`Assets/_Project/Characters/Data/npc_roster.json` holds 100 archetypes and 289 named variants.

- Each archetype is a preset. Its appearance lists and palette constrain the seed.
- Named variants use a fixed seed from `archetypeId + name`.
- Pedestrians pick an archetype by `spawn_weight`, district, and time of day.
- Block01 is untagged, so every archetype stays eligible until a district scene name is present (`Fremont`, `Strip`, and so on).
- Time of day comes from `TimeOfDayManager` when that clock exists: morning 5-12, afternoon 12-17, evening 17-21, otherwise night.
- Barks and taglines are stored on `NpcIdentity` for later dialogue.

## Networking and cameras

- Pedestrians use `WalkerId`, which the crowd snapshot already syncs.
- First-person mode hides the local player's character meshes. `PlayerCameraController` still hides whatever renderers existed at bind time; `PlayerCharacterAppearance` also hides the new meshes.

Gameplay scripts under `Assets/_Project/Scripts/` are unchanged. Runtime bootstraps attach the new components.

## Editor

1. Open the project in Unity 6000.7.1f1.
2. Run **Tools > Gabagool > Characters > Build Character Library**.
3. Confirm `Assets/_Project/Characters/Resources/GabagoolCharacters/CharacterCatalog.asset` exists.
4. Open `Block01_Play` or the main menu, Host, and finish the character creator.
5. Press `V` and confirm the local body disappears in first person and returns in third person.
6. Host plus a second client: both should see the same customized player outfits and the same pedestrian looks.

The builder also wires `Player.prefab` and writes preview wrappers under `Assets/_Project/Art/Prefabs/Characters/`.
