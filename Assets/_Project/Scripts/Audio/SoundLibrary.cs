using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Audio
{
    [CreateAssetMenu(fileName = "SoundLibrary", menuName = "Gabagool/Audio/Sound Library")]
    public class SoundLibrary : ScriptableObject
    {
        public const string ResourcesPath = "GabagoolAudio/SoundLibrary";
        public const string ClipRoot = "GabagoolAudio";

        public SoundDefinition[] sounds = System.Array.Empty<SoundDefinition>();
        public AudioClip cityAmbience;
        public AudioClip[] musicPlaylist = System.Array.Empty<AudioClip>();

        private Dictionary<SoundId, SoundDefinition> _lookup;

        public void RebuildLookup()
        {
            _lookup = new Dictionary<SoundId, SoundDefinition>();
            if (sounds == null) return;

            for (int i = 0; i < sounds.Length; i++)
            {
                SoundDefinition def = sounds[i];
                if (def == null || def.id == SoundId.None) continue;
                _lookup[def.id] = def;
            }
        }

        public bool TryGet(SoundId id, out SoundDefinition definition)
        {
            if (_lookup == null)
                RebuildLookup();
            return _lookup.TryGetValue(id, out definition);
        }

        public static SoundLibrary LoadOrCreateDefault()
        {
            SoundLibrary assigned = Resources.Load<SoundLibrary>(ResourcesPath);
            if (assigned != null)
            {
                assigned.RebuildLookup();
                if (assigned.cityAmbience == null || assigned.musicPlaylist == null || assigned.musicPlaylist.Length == 0)
                    assigned.FillMissingClipsFromResources();
                return assigned;
            }

            SoundLibrary runtime = CreateInstance<SoundLibrary>();
            runtime.name = "SoundLibrary_RuntimeDefault";
            runtime.FillMissingClipsFromResources();
            runtime.RebuildLookup();
            return runtime;
        }

        public void FillMissingClipsFromResources()
        {
            sounds = new[]
            {
                Make(SoundId.FootstepConcrete, AudioBus.SFX, true, 0.72f, 0.08f, 1f, 0.07f, 6,
                    LoadClips("SFX/footstep_concrete_000", "SFX/footstep_concrete_001", "SFX/footstep_concrete_002",
                        "SFX/footstep_concrete_003", "SFX/footstep_concrete_004")),
                Make(SoundId.Jump, AudioBus.SFX, true, 0.7f, 0.06f, 1.02f, 0.05f, 3,
                    LoadClips("SFX/jump_000", "SFX/jump_001")),
                Make(SoundId.Land, AudioBus.SFX, true, 0.85f, 0.06f, 0.98f, 0.04f, 3,
                    LoadClips("SFX/land_000", "SFX/land_001")),
                Make(SoundId.UiClick, AudioBus.UI, false, 0.8f, 0.04f, 1f, 0.03f, 4,
                    LoadClips("SFX/ui_click_001", "SFX/ui_click_002", "SFX/ui_click_003")),
                Make(SoundId.CashRegister, AudioBus.SFX, true, 0.9f, 0.03f, 1f, 0.02f, 2,
                    LoadClips("SFX/cash_register")),
                Make(SoundId.Coin, AudioBus.SFX, true, 0.8f, 0.06f, 1f, 0.06f, 4,
                    LoadClips("SFX/coin_001", "SFX/coin_002")),
                Make(SoundId.SlotWin, AudioBus.SFX, false, 0.95f, 0.02f, 1f, 0.01f, 1,
                    LoadClips("SFX/slot_win"))
            };

            if (cityAmbience == null)
                cityAmbience = LoadClip("Ambience/city_traffic_loop");

            if (musicPlaylist == null || musicPlaylist.Length == 0)
            {
                musicPlaylist = LoadClips("Music/jazz_lounge", "Music/loop_town", "Music/crowded_pub");
            }

            RebuildLookup();
        }

        private static SoundDefinition Make(
            SoundId id,
            AudioBus bus,
            bool spatial3D,
            float volume,
            float volumeVariance,
            float pitch,
            float pitchVariance,
            int maxInstances,
            AudioClip[] clips)
        {
            return new SoundDefinition
            {
                id = id,
                bus = bus,
                spatial3D = spatial3D,
                volume = volume,
                volumeVariance = volumeVariance,
                pitch = pitch,
                pitchVariance = pitchVariance,
                maxInstances = maxInstances,
                clips = clips,
                spatialBlend2D = id == SoundId.FootstepConcrete || id == SoundId.Jump || id == SoundId.Land ? 0.18f : 0f
            };
        }

        private static AudioClip[] LoadClips(params string[] relativePaths)
        {
            var list = new List<AudioClip>(relativePaths.Length);
            for (int i = 0; i < relativePaths.Length; i++)
            {
                AudioClip clip = LoadClip(relativePaths[i]);
                if (clip != null)
                    list.Add(clip);
            }
            return list.ToArray();
        }

        private static AudioClip LoadClip(string relativePath)
        {
            AudioClip clip = Resources.Load<AudioClip>(ClipRoot + "/" + relativePath);
            if (clip == null)
                Debug.LogWarning("[Gabagool] Missing audio clip Resources/" + ClipRoot + "/" + relativePath);
            return clip;
        }
    }
}
