using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Audio
{
    internal sealed class PooledVoice
    {
        public AudioSource Source;
        public SoundId Id;
        public AudioBus Bus;
        public float ClipGain;
        public float StartedAt;
        public bool InUse;
        public Transform Follow;
    }

    internal sealed class AudioSourcePool
    {
        private readonly Transform _root;
        private readonly List<PooledVoice> _voices = new List<PooledVoice>(32);
        private readonly int _maxVoices;

        public AudioSourcePool(Transform root, int prewarm, int maxVoices)
        {
            _root = root;
            _maxVoices = Mathf.Max(4, maxVoices);
            for (int i = 0; i < prewarm; i++)
                _voices.Add(CreateVoice());
        }

        public int CountActive(SoundId id)
        {
            int count = 0;
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledVoice voice = _voices[i];
                if (voice.InUse && voice.Id == id && voice.Source != null && voice.Source.isPlaying)
                    count++;
            }
            return count;
        }

        public PooledVoice Acquire(SoundId id, int maxInstances)
        {
            RecycleFinished();

            if (CountActive(id) >= Mathf.Max(1, maxInstances))
                StealOldest(id);

            PooledVoice free = FindFree();
            if (free == null)
            {
                if (_voices.Count >= _maxVoices)
                    free = StealOldestAny();
                else
                {
                    free = CreateVoice();
                    _voices.Add(free);
                }
            }

            free.InUse = true;
            free.Id = id;
            free.StartedAt = Time.unscaledTime;
            free.Follow = null;
            return free;
        }

        public void TickFollow()
        {
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledVoice voice = _voices[i];
                if (!voice.InUse || voice.Follow == null || voice.Source == null) continue;
                voice.Source.transform.position = voice.Follow.position;
            }
        }

        public void ApplyBusGains(System.Func<AudioBus, float> busGain)
        {
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledVoice voice = _voices[i];
                if (!voice.InUse || voice.Source == null) continue;
                voice.Source.volume = voice.ClipGain * busGain(voice.Bus);
            }
        }

        public void RecycleFinished()
        {
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledVoice voice = _voices[i];
                if (!voice.InUse || voice.Source == null) continue;
                if (voice.Source.isPlaying) continue;
                Release(voice);
            }
        }

        public void StopAll()
        {
            for (int i = 0; i < _voices.Count; i++)
                Release(_voices[i]);
        }

        private PooledVoice FindFree()
        {
            for (int i = 0; i < _voices.Count; i++)
            {
                if (!_voices[i].InUse)
                    return _voices[i];
            }
            return null;
        }

        private void StealOldest(SoundId id)
        {
            PooledVoice oldest = null;
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledVoice voice = _voices[i];
                if (!voice.InUse || voice.Id != id) continue;
                if (oldest == null || voice.StartedAt < oldest.StartedAt)
                    oldest = voice;
            }
            if (oldest != null)
                Release(oldest);
        }

        private PooledVoice StealOldestAny()
        {
            PooledVoice oldest = null;
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledVoice voice = _voices[i];
                if (!voice.InUse) return voice;
                if (oldest == null || voice.StartedAt < oldest.StartedAt)
                    oldest = voice;
            }
            if (oldest != null)
                Release(oldest);
            return oldest;
        }

        private void Release(PooledVoice voice)
        {
            if (voice == null) return;
            if (voice.Source != null)
            {
                voice.Source.Stop();
                voice.Source.clip = null;
                voice.Source.loop = false;
                voice.Source.transform.SetParent(_root, false);
                voice.Source.transform.localPosition = Vector3.zero;
            }
            voice.InUse = false;
            voice.Follow = null;
            voice.Id = SoundId.None;
            voice.ClipGain = 0f;
        }

        private PooledVoice CreateVoice()
        {
            var go = new GameObject("AudioVoice");
            go.transform.SetParent(_root, false);
            var source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = false;
            source.dopplerLevel = 0f;
            source.rolloffMode = AudioRolloffMode.Logarithmic;
            source.spatialBlend = 0f;
            return new PooledVoice { Source = source };
        }
    }
}
