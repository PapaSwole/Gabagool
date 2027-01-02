using System.Collections;
using UnityEngine;
using UnityEngine.Audio;

namespace Gabagool.Audio
{
    /// <summary>
    /// Persistent audio singleton. Bus volumes come from PlayerPrefs
    /// (<see cref="AudioVolumeKeys"/>). Works without an AudioMixer; optional
    /// mixer groups can be assigned later for routing.
    /// </summary>
    public class AudioManager : MonoBehaviour
    {
        public static AudioManager Instance { get; private set; }

        [Header("Library")]
        public SoundLibrary library;

        [Header("Optional mixer routing (leave empty for mixer-free buses)")]
        public AudioMixer mixer;
        public AudioMixerGroup masterGroup;
        public AudioMixerGroup musicGroup;
        public AudioMixerGroup sfxGroup;
        public AudioMixerGroup ambienceGroup;
        public AudioMixerGroup uiGroup;

        [Header("Playback")]
        public int poolPrewarm = 16;
        public int poolMaxVoices = 48;
        public float musicCrossfadeSeconds = 2.4f;
        public bool playMusicOnStart = true;
        public bool playAmbienceOnStart = true;
        public bool shuffleMusic = true;

        private AudioSourcePool _pool;
        private AudioSource _musicA;
        private AudioSource _musicB;
        private AudioSource _ambience;
        private bool _musicUsingA = true;
        private int _musicIndex = -1;
        private Coroutine _playlist;
        private bool _musicFading;
        private float _volumePollTimer;
        private float _master = 1f;
        private float _music = 0.10f;
        private float _sfx = 0.20f;
        private float _ambienceVol = 0.20f;
        private float _ui = 0.20f;
        private float _lastMaster, _lastMusic, _lastSfx, _lastAmbience, _lastUi;
        private bool _startedBeds;

        public float MasterVolume => _master;
        public float MusicVolume => _music;
        public float SfxVolume => _sfx;
        public float AmbienceVolume => _ambienceVol;
        public float UiVolume => _ui;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            EnsureExists();
        }

        public static AudioManager EnsureExists()
        {
            if (Instance != null)
                return Instance;

            var existing = FindFirstObjectByType<AudioManager>();
            if (existing != null)
            {
                Instance = existing;
                return Instance;
            }

            var go = new GameObject("AudioManager");
            Instance = go.AddComponent<AudioManager>();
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

            if (library == null)
                library = SoundLibrary.LoadOrCreateDefault();
            else
            {
                library.RebuildLookup();
                if (!library.TryGet(SoundId.FootstepConcrete, out _))
                    library.FillMissingClipsFromResources();
            }

            _pool = new AudioSourcePool(transform, poolPrewarm, poolMaxVoices);
            _musicA = CreateBedSource("MusicA", AudioBus.Music);
            _musicB = CreateBedSource("MusicB", AudioBus.Music);
            _ambience = CreateBedSource("Ambience", AudioBus.Ambience);
            _ambience.loop = true;

            ReloadVolumesFromPrefs();
            ApplyBedVolumes();
            Gabagool.Core.GameSettings.Changed -= ReloadVolumesFromPrefs;
            Gabagool.Core.GameSettings.Changed += ReloadVolumesFromPrefs;
            UnityEngine.SceneManagement.SceneManager.activeSceneChanged -= OnActiveSceneChanged;
            UnityEngine.SceneManagement.SceneManager.activeSceneChanged += OnActiveSceneChanged;
        }

        private void OnActiveSceneChanged(UnityEngine.SceneManagement.Scene previous, UnityEngine.SceneManagement.Scene next)
        {
            ReloadVolumesFromPrefs();
        }

        private void Start()
        {
            StartBedsIfNeeded();
        }

        private void Update()
        {
            _pool?.TickFollow();
            _pool?.RecycleFinished();

            _volumePollTimer += Time.unscaledDeltaTime;
            if (_volumePollTimer >= 0.25f)
            {
                _volumePollTimer = 0f;
                ReloadVolumesFromPrefs();
            }
        }

        private void OnDestroy()
        {
            Gabagool.Core.GameSettings.Changed -= ReloadVolumesFromPrefs;
            UnityEngine.SceneManagement.SceneManager.activeSceneChanged -= OnActiveSceneChanged;
            if (Instance == this)
                Instance = null;
        }

        public void Play(SoundId id)
        {
            Play(id, null);
        }

        public void Play(SoundId id, Vector3? pos)
        {
            PlayInternal(id, pos, null, null);
        }

        public void PlayFollow(SoundId id, Transform follow, bool force2D)
        {
            if (follow == null)
            {
                Play(id);
                return;
            }

            PlayInternal(id, follow.position, follow, force2D);
        }

        public void PlayUiClick()
        {
            Play(SoundId.UiClick);
        }

        public void StartCityAmbience()
        {
            if (library == null || library.cityAmbience == null || _ambience == null)
                return;

            if (_ambience.clip == library.cityAmbience && _ambience.isPlaying)
                return;

            _ambience.clip = library.cityAmbience;
            _ambience.loop = true;
            _ambience.spatialBlend = 0f;
            ApplyBedVolumes();
            _ambience.Play();
        }

        public void StopCityAmbience()
        {
            if (_ambience != null)
                _ambience.Stop();
        }

        public void StartMusicPlaylist()
        {
            if (library == null || library.musicPlaylist == null || library.musicPlaylist.Length == 0)
                return;

            if (_playlist != null)
                return;

            _playlist = StartCoroutine(MusicPlaylistLoop());
        }

        public void StopMusic()
        {
            if (_playlist != null)
            {
                StopCoroutine(_playlist);
                _playlist = null;
            }
            _musicFading = false;
            if (_musicA != null) _musicA.Stop();
            if (_musicB != null) _musicB.Stop();
        }

        public void ReloadVolumesFromPrefs()
        {
            // Use the same saved settings as the main menu and phone sliders.
            // GameSettings applies master volume (and -mute) through AudioListener.
            Gabagool.Core.GameSettings.EnsureLoaded();
            _master = 1f;
            _music = Gabagool.Core.GameSettings.MusicVolume;
            if (Gabagool.Core.GameFlow.IsMainMenuScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene()))
                _music *= 0.6f;
            _sfx = Gabagool.Core.GameSettings.SfxVolume;
            _ambienceVol = _sfx * 0.8f;
            _ui = _sfx;

            if (Mathf.Approximately(_master, _lastMaster) &&
                Mathf.Approximately(_music, _lastMusic) &&
                Mathf.Approximately(_sfx, _lastSfx) &&
                Mathf.Approximately(_ambienceVol, _lastAmbience) &&
                Mathf.Approximately(_ui, _lastUi))
                return;

            _lastMaster = _master;
            _lastMusic = _music;
            _lastSfx = _sfx;
            _lastAmbience = _ambienceVol;
            _lastUi = _ui;

            ApplyBedVolumes();
            _pool?.ApplyBusGains(BusGain);
            ApplyMixerVolumes();
        }

        public float BusGain(AudioBus bus)
        {
            float busVol;
            switch (bus)
            {
                case AudioBus.Music: busVol = _music; break;
                case AudioBus.SFX: busVol = _sfx; break;
                case AudioBus.Ambience: busVol = _ambienceVol; break;
                case AudioBus.UI: busVol = _ui; break;
                default: busVol = 1f; break;
            }
            return _master * busVol;
        }

        private void StartBedsIfNeeded()
        {
            if (_startedBeds) return;
            _startedBeds = true;
            if (GameSoundManager.Active) return;

            if (playAmbienceOnStart)
                StartCityAmbience();
            if (playMusicOnStart)
                StartMusicPlaylist();
        }

        private void PlayInternal(SoundId id, Vector3? pos, Transform follow, bool? force2D)
        {
            if (library == null || id == SoundId.None)
                return;

            if (!library.TryGet(id, out SoundDefinition def) || def == null || !def.HasClips)
            {
                Debug.LogWarning("[Gabagool] No clips for sound " + id);
                return;
            }

            AudioClip clip = def.PickClip();
            if (clip == null) return;

            PooledVoice voice = _pool.Acquire(id, def.maxInstances);
            AudioSource source = voice.Source;
            source.transform.SetParent(transform, true);

            bool use3D = force2D.HasValue
                ? !force2D.Value
                : pos.HasValue && def.spatial3D;

            if (use3D && pos.HasValue)
                source.transform.position = pos.Value;
            else
                source.transform.localPosition = Vector3.zero;

            float pitchJitter = def.pitchVariance > 0f
                ? Random.Range(-def.pitchVariance, def.pitchVariance)
                : 0f;
            float volumeJitter = def.volumeVariance > 0f
                ? Random.Range(-def.volumeVariance, def.volumeVariance)
                : 0f;

            voice.Bus = def.bus;
            voice.ClipGain = Mathf.Clamp01(def.volume + volumeJitter);
            voice.Follow = use3D ? follow : null;

            source.clip = clip;
            source.loop = def.loop;
            source.pitch = Mathf.Clamp(def.pitch + pitchJitter, 0.1f, 3f);
            source.spatialBlend = use3D ? def.spatialBlend3D : def.spatialBlend2D;
            source.minDistance = def.minDistance;
            source.maxDistance = def.maxDistance;
            source.outputAudioMixerGroup = GroupFor(def.bus);
            source.volume = voice.ClipGain * BusGain(def.bus);
            source.Play();
        }

        private IEnumerator MusicPlaylistLoop()
        {
            AudioClip[] playlist = (AudioClip[])library.musicPlaylist.Clone();
            if (shuffleMusic)
                Shuffle(playlist);

            while (true)
            {
                _musicIndex = (_musicIndex + 1) % playlist.Length;
                AudioClip next = playlist[_musicIndex];
                if (next == null)
                {
                    yield return null;
                    continue;
                }

                yield return CrossfadeTo(next);

                float wait = Mathf.Max(0.1f, next.length - musicCrossfadeSeconds);
                float elapsed = 0f;
                while (elapsed < wait)
                {
                    elapsed += Time.unscaledDeltaTime;
                    yield return null;
                }
            }
        }

        private IEnumerator CrossfadeTo(AudioClip next)
        {
            AudioSource incoming = _musicUsingA ? _musicB : _musicA;
            AudioSource outgoing = _musicUsingA ? _musicA : _musicB;
            _musicUsingA = !_musicUsingA;

            incoming.clip = next;
            incoming.loop = library.musicPlaylist.Length == 1;
            incoming.spatialBlend = 0f;
            incoming.volume = 0f;
            incoming.Play();
            _musicFading = true;

            float duration = Mathf.Max(0.05f, musicCrossfadeSeconds);
            float t = 0f;
            float outStart = outgoing.isPlaying ? outgoing.volume : 0f;
            float target = BusGain(AudioBus.Music);

            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                float a = Mathf.Clamp01(t / duration);
                incoming.volume = target * a;
                if (outgoing.isPlaying)
                    outgoing.volume = outStart * (1f - a);
                yield return null;
            }

            incoming.volume = target;
            outgoing.Stop();
            outgoing.clip = null;
            _musicFading = false;
        }

        private void ApplyBedVolumes()
        {
            float musicGain = BusGain(AudioBus.Music);
            if (_musicA != null && _musicA.isPlaying && !_musicFading)
                _musicA.volume = musicGain;
            if (_musicB != null && _musicB.isPlaying && !_musicFading)
                _musicB.volume = musicGain;
            if (_ambience != null)
                _ambience.volume = BusGain(AudioBus.Ambience);
        }

        private void ApplyMixerVolumes()
        {
            if (mixer == null) return;
            SetMixerDb("MasterVolume", _master);
            SetMixerDb("MusicVolume", _music);
            SetMixerDb("SFXVolume", _sfx);
            SetMixerDb("AmbienceVolume", _ambienceVol);
            SetMixerDb("UIVolume", _ui);
        }

        private void SetMixerDb(string exposedName, float linear)
        {
            float db = linear <= 0.0001f ? -80f : Mathf.Log10(linear) * 20f;
            mixer.SetFloat(exposedName, db);
        }

        private AudioSource CreateBedSource(string name, AudioBus bus)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = false;
            source.spatialBlend = 0f;
            source.dopplerLevel = 0f;
            source.outputAudioMixerGroup = GroupFor(bus);
            return source;
        }

        private AudioMixerGroup GroupFor(AudioBus bus)
        {
            switch (bus)
            {
                case AudioBus.Music: return musicGroup;
                case AudioBus.SFX: return sfxGroup;
                case AudioBus.Ambience: return ambienceGroup;
                case AudioBus.UI: return uiGroup;
                default: return masterGroup;
            }
        }

        private static void Shuffle(AudioClip[] clips)
        {
            for (int i = clips.Length - 1; i > 0; i--)
            {
                int j = Random.Range(0, i + 1);
                AudioClip tmp = clips[i];
                clips[i] = clips[j];
                clips[j] = tmp;
            }
        }
    }
}
