# Character voice blips and footsteps

Runtime scripts in this folder. No scene wiring is required: `CharacterAudioRuntime` creates itself after the first scene load.

## Voice API

NPC dialogue can call:

```csharp
Gabagool.Audio.CharacterVoice.Speak(speaker, line, profile);
Gabagool.Audio.CharacterVoice.Speak(speaker, line); // profile derived from the speaker
Gabagool.Audio.CharacterVoice.NotifyTyped(speaker, visiblePrefix); // typewriter
Gabagool.Audio.CharacterVoice.Stop(speaker);
```

`VoiceProfile` is pitched and timbred from gender, age, archetype, personality, height, and a stable seed. Missing identity fields are optional lookups, so this compiles even if later character PRs have not landed.

If dialogue never calls `Speak`, `CharacterVoiceFallback` watches the live `NpcDialogueUi` panel, types the line out, and plays blips for the talking `NpcPersonaTag`. It also watches other typewriter UI (`Dialogue` / `Bark` / `Speech` names) and components whose type name looks like dialogue.

Blips are a small synthesized syllable set (original waveforms, CC0-equivalent). Playback uses the SFX bus gain from `AudioManager` / `GameSettings`. Master volume stays on `AudioListener`.

## Footsteps

`CharacterFootsteps` attaches to players, pedestrian walkers/proxies, and character visual hosts. Surfaces: pavement, carpet, tile, wood. Shoe types: sneaker, oxford, heel, boot, sandal, loafer.

Voices are pooled, 3D-spatialized, and distance-culled. Pavement reuses the existing Kenney concrete clips when they load; other surfaces are synthesized.

Local player jump/land still go through `AudioManager`. Existing `PlayerFootsteps` is disabled at runtime on that player so concrete steps are not doubled.
