using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;

namespace Gabagool.Audio
{
    /// <summary>
    /// Persistent host for character voice and footstep voices. Uses its own
    /// pooled AudioSources so the shared <see cref="AudioManager"/> pool is left
    /// for gameplay SFX. Loudness follows GameSettings / AudioManager SFX gain.
    /// Master volume stays on AudioListener via GameSettings.
    /// </summary>
    public class CharacterAudioRuntime : MonoBehaviour
    {
        public static CharacterAudioRuntime Instance { get; private set; }

        public int poolPrewarm = 12;
        public int poolMaxVoices = 28;
        public float footstepCullDistance = 28f;
        public float voiceCullDistance = 22f;
        public int maxFootstepsPerFrame = 6;

        private readonly List<PooledCharacterVoice> _voices = new List<PooledCharacterVoice>(32);
        private Transform _listener;
        private float _sfxGain = 0.2f;
        private int _footstepsThisFrame;
        private int _frame = -1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            EnsureExists();
        }

        public static CharacterAudioRuntime EnsureExists()
        {
            if (Instance != null)
                return Instance;

            var existing = FindFirstObjectByType<CharacterAudioRuntime>();
            if (existing != null)
            {
                Instance = existing;
                return Instance;
            }

            var go = new GameObject("CharacterAudioRuntime");
            Instance = go.AddComponent<CharacterAudioRuntime>();
            return Instance;
        }

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            DontDestroyOnLoad(gameObject);
            for (int i = 0; i < poolPrewarm; i++)
                _voices.Add(CreateVoice());

            GameSettings.Changed -= ReloadGain;
            GameSettings.Changed += ReloadGain;
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
            ReloadGain();
            SyllableBank.EnsureReady();
            FootstepBank.EnsureReady();
            CharacterVoiceFallback.EnsureOn(gameObject);
            CharacterFootstepScanner.EnsureOn(gameObject);
        }

        private void OnDestroy()
        {
            GameSettings.Changed -= ReloadGain;
            SceneManager.sceneLoaded -= OnSceneLoaded;
            if (Instance == this)
                Instance = null;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            _listener = null;
            ReloadGain();
        }

        private void Update()
        {
            TickFollow();
            RecycleFinished();
            ApplyGains();
        }

        public float SfxGain
        {
            get { return _sfxGain; }
        }

        public Vector3 ListenerPosition
        {
            get
            {
                Transform listener = ResolveListener();
                return listener != null ? listener.position : Vector3.zero;
            }
        }

        public bool IsBeyond(Vector3 worldPosition, float maxDistance)
        {
            Transform listener = ResolveListener();
            if (listener == null)
                return false;
            float maxSqr = maxDistance * maxDistance;
            return (worldPosition - listener.position).sqrMagnitude > maxSqr;
        }

        public bool TryBeginFootstep()
        {
            if (_frame != Time.frameCount)
            {
                _frame = Time.frameCount;
                _footstepsThisFrame = 0;
            }

            if (_footstepsThisFrame >= maxFootstepsPerFrame)
                return false;

            _footstepsThisFrame++;
            return true;
        }

        public void Play(
            AudioClip clip,
            Vector3 position,
            Transform follow,
            float pitch,
            float clipGain,
            bool spatial3D,
            float minDistance,
            float maxDistance,
            float spatialBlend)
        {
            if (clip == null)
                return;

            if (spatial3D && IsBeyond(position, maxDistance))
                return;

            PooledCharacterVoice voice = Acquire();
            AudioSource source = voice.Source;
            source.transform.SetParent(transform, true);
            if (spatial3D)
                source.transform.position = position;
            else
                source.transform.localPosition = Vector3.zero;

            voice.Follow = spatial3D ? follow : null;
            voice.ClipGain = Mathf.Clamp01(clipGain);
            voice.InUse = true;
            voice.StartedAt = Time.unscaledTime;

            source.clip = clip;
            source.loop = false;
            source.pitch = Mathf.Clamp(pitch, 0.45f, 2.4f);
            source.spatialBlend = spatial3D ? spatialBlend : 0f;
            source.minDistance = minDistance;
            source.maxDistance = maxDistance;
            source.rolloffMode = AudioRolloffMode.Logarithmic;
            source.dopplerLevel = 0f;
            source.outputAudioMixerGroup = ResolveSfxGroup();
            source.volume = voice.ClipGain * _sfxGain;
            source.Play();
        }

        public void ReloadGain()
        {
            GameSettings.EnsureLoaded();
            AudioManager manager = AudioManager.Instance;
            if (manager != null)
                _sfxGain = manager.BusGain(AudioBus.SFX);
            else
                _sfxGain = GameSettings.SfxVolume;
        }

        private Transform ResolveListener()
        {
            if (_listener != null)
                return _listener;

            AudioListener listener = FindFirstObjectByType<AudioListener>();
            if (listener != null)
            {
                _listener = listener.transform;
                return _listener;
            }

            Camera cam = Camera.main;
            if (cam != null)
                _listener = cam.transform;
            return _listener;
        }

        private static UnityEngine.Audio.AudioMixerGroup ResolveSfxGroup()
        {
            AudioManager manager = AudioManager.Instance;
            return manager != null ? manager.sfxGroup : null;
        }

        private PooledCharacterVoice Acquire()
        {
            RecycleFinished();
            for (int i = 0; i < _voices.Count; i++)
            {
                if (!_voices[i].InUse)
                    return _voices[i];
            }

            if (_voices.Count < poolMaxVoices)
            {
                PooledCharacterVoice created = CreateVoice();
                _voices.Add(created);
                return created;
            }

            PooledCharacterVoice oldest = _voices[0];
            for (int i = 1; i < _voices.Count; i++)
            {
                if (_voices[i].StartedAt < oldest.StartedAt)
                    oldest = _voices[i];
            }

            Release(oldest);
            return oldest;
        }

        private void TickFollow()
        {
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledCharacterVoice voice = _voices[i];
                if (!voice.InUse || voice.Follow == null || voice.Source == null)
                    continue;
                voice.Source.transform.position = voice.Follow.position;
            }
        }

        private void RecycleFinished()
        {
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledCharacterVoice voice = _voices[i];
                if (!voice.InUse || voice.Source == null)
                    continue;
                if (!voice.Source.isPlaying)
                    Release(voice);
            }
        }

        private void ApplyGains()
        {
            for (int i = 0; i < _voices.Count; i++)
            {
                PooledCharacterVoice voice = _voices[i];
                if (!voice.InUse || voice.Source == null)
                    continue;
                voice.Source.volume = voice.ClipGain * _sfxGain;
            }
        }

        private void Release(PooledCharacterVoice voice)
        {
            if (voice == null)
                return;
            if (voice.Source != null)
            {
                voice.Source.Stop();
                voice.Source.clip = null;
                voice.Source.transform.SetParent(transform, false);
                voice.Source.transform.localPosition = Vector3.zero;
            }

            voice.InUse = false;
            voice.Follow = null;
            voice.ClipGain = 0f;
        }

        private PooledCharacterVoice CreateVoice()
        {
            var go = new GameObject("CharacterAudioVoice");
            go.transform.SetParent(transform, false);
            var source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = false;
            source.dopplerLevel = 0f;
            source.rolloffMode = AudioRolloffMode.Logarithmic;
            source.spatialBlend = 1f;
            source.minDistance = 1.4f;
            source.maxDistance = 24f;
            return new PooledCharacterVoice { Source = source };
        }

        private sealed class PooledCharacterVoice
        {
            public AudioSource Source;
            public Transform Follow;
            public float ClipGain;
            public float StartedAt;
            public bool InUse;
        }
    }
}
