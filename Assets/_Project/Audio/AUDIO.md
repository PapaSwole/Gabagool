# Gabagool audio foundation

Runtime scripts live in `Assets/_Project/Scripts/Audio/`. Clips live under `Assets/_Project/Audio/Resources/GabagoolAudio/` so the default `SoundLibrary` can load them with `Resources.Load` after Unity imports the `.ogg` files.

`AudioManager` creates itself after the first scene load (`DontDestroyOnLoad`). No scene or prefab wiring is required. On import, Unity will generate `.meta` files.

## Sound event API

```csharp
AudioManager.EnsureExists().Play(SoundId.CashRegister, transform.position); // 3D
AudioManager.Instance.Play(SoundId.UiClick); // 2D, null position
AudioManager.Instance.PlayUiClick();
```

`Play(SoundId id, Vector3? pos)` picks a random clip from the `SoundLibrary` entry, applies pitch/volume variance, respects max instances, and plays through a pooled `AudioSource`. A world position plays 3D when the definition is marked spatial; a null position plays 2D (local footsteps use a small spatial blend so they still feel slightly in-world).

Built-in ids: `FootstepConcrete`, `Jump`, `Land`, `UiClick`, `CashRegister`, `Coin`, `SlotWin`.

Optional: create a `SoundLibrary` asset (`Gabagool/Audio/Sound Library`) at `Resources/GabagoolAudio/SoundLibrary` to override clips, buses, and variance. If that asset is missing, a runtime default library is built from the starter clips.

## PlayerPrefs volume keys

The settings menu should write linear loudness in the **0–1** range. `AudioManager` re-reads these keys about four times a second.

| Key | Bus | Default if missing |
| --- | --- | --- |
| `vol_master` | Master | `1.0` |
| `vol_music` | Music | `0.7` |
| `vol_sfx` | SFX | `1.0` |
| `vol_ambience` | Ambience (optional) | `0.8 * music` if `vol_music` exists, otherwise `0.55` |
| `vol_ui` | UI (optional) | same as SFX if `vol_sfx` exists, otherwise `1.0` |

The settings menu currently being built is expected to write `vol_master`, `vol_music`, and `vol_sfx`. Ambience and UI stay audible from those three sliders until dedicated keys exist.

Values above 1 and up to 100 are treated as percentages so a 0–100 slider still works.

## Buses

Mixer-free by default: each voice’s `AudioSource.volume` is `clipGain * master * bus`. Optional `AudioMixer` / `AudioMixerGroup` fields on `AudioManager` can route Master / Music / SFX / Ambience / UI later. If a mixer is assigned, the manager also tries exposed floats `MasterVolume`, `MusicVolume`, `SFXVolume`, `AmbienceVolume`, and `UIVolume` in decibels.

## Footsteps, ambience, music

`PlayerFootsteps` is attached from `PlayerController.OnNetworkSpawn`. Cadence follows horizontal speed and grounded state. Jump fires when leaving the ground with upward motion; land fires after a short air time. The local owner hears 2D-ish cues; remote players are 3D and follow the remote transform.

City ambience (`city_traffic_loop`) starts automatically and loops on the Ambience bus. The music playlist (`jazz_lounge`, `loop_town`, `crowded_pub`) shuffles and crossfades on the Music bus.

## Untested in this environment

Unity 6 is not installed here, so play-mode, mixer routing, import settings, and in-editor listening were not run. See the pull request for the same list.
