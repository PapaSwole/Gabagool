# Wardrobe content pack (Fabio-char-6)

Vegas wearable overlays for the Quaternius Ultimate Modular Men/Women rig used by
`Gabagool.Characters`. Main did not yet ship a character-creator wardrobe format,
so this folder defines **WardrobeItem schema v1**. The creator can load it by
direct call or reflection without a hard assembly reference.

## Counts

- 15 hair styles
- 50 wearable items (tops, bottoms, shoes, hats, accessories, one full-body jumpsuit)

## Load paths

| What | Path |
| --- | --- |
| Runtime type | `Gabagool.Characters.Wardrobe.WardrobeRegistry` |
| Static load | `WardrobeRegistry.Load()` |
| Optional lookup | `WardrobeRegistry.TryFind(idOrAlias, out item)` |
| Resources JSON | `Resources.Load<TextAsset>("GabagoolWardrobe/wardrobe_registry")` |
| Dress a rig | `WardrobeDresser.Apply(characterRoot, loadout)` |

Reflection sketch:

```csharp
var type = System.Type.GetType("Gabagool.Characters.Wardrobe.WardrobeRegistry, Assembly-CSharp");
var load = type != null ? type.GetMethod("Load") : null;
object registry = load != null ? load.Invoke(null, null) : null;
```

Roster strings such as `retro fedora`, `dealer visor`, and `gold chain` resolve
through `rosterAliases`. Character creator catalog names (`buzz`, `sidepart`,
`hoodie`, `slacks`, `loafers`, `beanie`, `chain+watch`) resolve the same way.
`WardrobeRuntimeHook` optionally dresses `CharacterVisualHost` player visuals
after `PlayerHumanDetailer` runs, without editing creator scripts.

## WardrobeItem schema v1

Each item is a JSON object (also mirrored as `WardrobeItem` ScriptableObject fields):

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | string | Stable id, unique in the registry |
| `displayName` | string | Shop / creator label |
| `slot` | string | `Hair`, `Top`, `Bottom`, `Shoes`, `Hat`, `Eyewear`, `Accessory`, `FullBody` |
| `price` | int | Future shop price in dollars |
| `meshId` | string | Key for `WardrobeMeshFactory` and `Meshes/<meshId>.obj` |
| `attachBone` | string | Quaternius bone (`Head`, `Chest`, `Hips`, `Foot.L`, …) |
| `attachBoneAlt` | string | Fallback bone (women use `Pinky1.L`) |
| `attachMode` | string | `SingleBone` or `PairFeet` |
| `localPosition` / `localEuler` / `localScale` | float[3] | Bone-local Unity transform |
| `genderFit` | string | `Any`, `Male`, `Female` |
| `hidesHair` | bool | Hats that cover hair |
| `tintChannels` | array | `{ id, materialName, defaultHex, submesh }` |
| `tags` | string[] | Filter tags |
| `rosterAliases` | string[] | NPC roster / creator synonyms |
| `description` | string | Short blurb |

Registry file fields: `schemaVersion` (1), `schemaName` (`Gabagool.WardrobeItem`),
`reflectionType`, `resourcesPath`, `items`.

## Rig fit

Meshes are authored in Unity space (Y-up, +Z forward) against:

- Head bone at the modular skull, hair/hats sit above local origin
- Chest for tops, chains, ties, badge
- Hips for bottoms, fanny pack, jumpsuit
- `Foot.L` / `Foot.R` for shoes (`PairFeet` mirrors X on the right foot)

The existing modular body stays visible; these pieces are overlays.

## Materials

URP Lit (`Universal Render Pipeline/Lit`), GPU instancing on, tint via
`_BaseColor` / `_Color` MaterialPropertyBlock — same convention as
`MAT_Quaternius_Character` and city `M_Street_*` mats.

- `M_Wardrobe_Cloth`
- `M_Wardrobe_Metal`
- `M_Wardrobe_Hair`
- `M_Wardrobe_Leather`
- `M_Wardrobe_Glass`

## Rebuild

```bash
python3 Assets/_Project/Characters/Wardrobe/Items/Tools/build_wardrobe_pack.py
python3 Assets/_Project/Characters/Wardrobe/Items/Tools/validate_wardrobe_pack.py
```

Optional Unity bake: **Tools > Gabagool > Wardrobe > Bake ScriptableObject Items**.
Play mode does not need the bake; JSON + the runtime mesh factory are enough.
