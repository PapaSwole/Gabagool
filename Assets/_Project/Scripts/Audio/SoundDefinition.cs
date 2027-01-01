using System;
using UnityEngine;

namespace Gabagool.Audio
{
    [Serializable]
    public class SoundDefinition
    {
        public SoundId id = SoundId.None;
        public AudioClip[] clips = Array.Empty<AudioClip>();
        public AudioBus bus = AudioBus.SFX;

        [Range(0f, 1f)] public float volume = 1f;
        [Range(0f, 0.5f)] public float volumeVariance = 0.08f;
        [Range(0.1f, 3f)] public float pitch = 1f;
        [Range(0f, 0.5f)] public float pitchVariance = 0.05f;

        [Tooltip("When true, Play() with a world position uses 3D spatialization.")]
        public bool spatial3D;

        [Range(0f, 1f)] public float spatialBlend3D = 1f;
        [Range(0f, 1f)] public float spatialBlend2D = 0f;

        [Min(1)] public int maxInstances = 4;
        [Min(0.1f)] public float minDistance = 1.6f;
        [Min(1f)] public float maxDistance = 42f;
        public bool loop;

        public bool HasClips
        {
            get
            {
                if (clips == null) return false;
                for (int i = 0; i < clips.Length; i++)
                {
                    if (clips[i] != null) return true;
                }
                return false;
            }
        }

        public AudioClip PickClip()
        {
            if (clips == null || clips.Length == 0)
                return null;

            int valid = 0;
            for (int i = 0; i < clips.Length; i++)
            {
                if (clips[i] != null) valid++;
            }
            if (valid == 0) return null;

            int pick = UnityEngine.Random.Range(0, valid);
            for (int i = 0; i < clips.Length; i++)
            {
                if (clips[i] == null) continue;
                if (pick == 0) return clips[i];
                pick--;
            }
            return null;
        }
    }
}
