using UnityEngine;
using Gabagool.Audio;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Local 3D interior bed. Reuses #76 ambience clips and stays off when the
    /// listener is far away so a fully loaded city stays cheap.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorAmbientEmitter : MonoBehaviour
    {
        public string ambienceResource;
        public string accentResource;
        public string oneShotResource;
        public string[] floorOneShots;
        public bool casinoFloor;
        public float ambienceVolume = 0.22f;
        public float accentVolume = 0.12f;
        public float maxDistance = 22f;
        public float oneShotInterval = 9f;

        private AudioSource _bed;
        private AudioSource _accent;
        private AudioSource _shot;
        private float _shotTimer;
        private AudioClip _oneShot;
        private AudioClip[] _floorClips;
        private int _floorIndex;

        public void Configure(LAInteriorAmbienceConfig config)
        {
            if (config == null)
                return;
            ambienceResource = config.ambienceResource;
            accentResource = config.accentResource;
            oneShotResource = config.oneShotResource;
            floorOneShots = config.floorOneShots;
            casinoFloor = config.casinoFloor;
            ambienceVolume = config.ambienceVolume;
            accentVolume = config.accentVolume;
            if (casinoFloor)
                oneShotInterval = 4.2f;
        }

        private void Awake()
        {
            _bed = MakeSource("Bed", true);
            _accent = MakeSource("Accent", true);
            _shot = MakeSource("Shot", false);
            _shotTimer = 2.5f + (Mathf.Abs(transform.position.GetHashCode()) % 5);
        }

        private void OnEnable()
        {
            PlayLoop(_bed, ambienceResource, ambienceVolume);
            PlayLoop(_accent, accentResource, accentVolume);
            _oneShot = LoadClip(oneShotResource);
            LoadFloorClips();
        }

        private void Update()
        {
            float gain = BusGain();
            bool audible = IsAudible();
            SetLive(_bed, audible, ambienceVolume * gain);
            SetLive(_accent, audible, accentVolume * gain);

            if (!audible || _shot == null)
                return;

            _shotTimer -= Time.deltaTime;
            if (_shotTimer > 0f)
                return;
            _shotTimer = oneShotInterval + (Mathf.Abs(GetHashCode()) % 4);
            _shot.pitch = 0.96f + (Mathf.Abs(GetHashCode() + _floorIndex) % 7) * 0.01f;

            AudioClip clip = NextFloorClip();
            if (clip == null)
                clip = _oneShot;
            if (clip != null)
                _shot.PlayOneShot(clip, (casinoFloor ? 0.28f : 0.35f) * SfxGain());
        }

        private void LoadFloorClips()
        {
            string[] resources = floorOneShots;
            if ((resources == null || resources.Length == 0) && casinoFloor)
                resources = LAInteriorAmbienceDefaults.CasinoFloorShots();
            if (resources == null || resources.Length == 0)
            {
                _floorClips = null;
                return;
            }

            var loaded = new System.Collections.Generic.List<AudioClip>(resources.Length);
            for (int i = 0; i < resources.Length; i++)
            {
                AudioClip clip = LoadClip(resources[i]);
                if (clip != null)
                    loaded.Add(clip);
            }
            _floorClips = loaded.ToArray();
        }

        private AudioClip NextFloorClip()
        {
            if (_floorClips == null || _floorClips.Length == 0)
                return null;
            AudioClip clip = _floorClips[_floorIndex % _floorClips.Length];
            _floorIndex++;
            return clip;
        }

        public void PlayRegister()
        {
            if (_oneShot == null)
                _oneShot = LoadClip(oneShotResource) ?? LoadClip("GabagoolVegasAudio/sfx/casino/cash_register");
            if (_shot != null && _oneShot != null && IsAudible())
                _shot.PlayOneShot(_oneShot, 0.45f * SfxGain());
        }

        private bool IsAudible()
        {
            AudioListener listener = FindFirstObjectByType<AudioListener>();
            Vector3 ear = listener != null ? listener.transform.position :
                (Camera.main != null ? Camera.main.transform.position : transform.position);
            return Vector3.Distance(ear, transform.position) <= maxDistance;
        }

        private void PlayLoop(AudioSource source, string resource, float volume)
        {
            if (source == null || string.IsNullOrEmpty(resource))
                return;
            AudioClip clip = LoadClip(resource);
            if (clip == null)
                return;
            source.clip = clip;
            source.loop = true;
            source.volume = volume * BusGain();
            source.Play();
        }

        private static void SetLive(AudioSource source, bool audible, float volume)
        {
            if (source == null)
                return;
            source.volume = volume;
            if (audible)
            {
                if (source.clip != null && !source.isPlaying)
                    source.Play();
                source.mute = false;
            }
            else
            {
                source.mute = true;
            }
        }

        private AudioSource MakeSource(string name, bool loop)
        {
            var child = new GameObject(name);
            child.transform.SetParent(transform, false);
            var source = child.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = loop;
            source.spatialBlend = 1f;
            source.rolloffMode = AudioRolloffMode.Linear;
            source.minDistance = 2.2f;
            source.maxDistance = maxDistance;
            source.dopplerLevel = 0f;
            source.priority = 180;
            return source;
        }

        private static AudioClip LoadClip(string resource)
        {
            if (string.IsNullOrEmpty(resource))
                return null;
            return Resources.Load<AudioClip>(resource);
        }

        private static float BusGain()
        {
            AudioManager manager = AudioManager.Instance;
            if (manager == null)
                return 0.2f;
            return Mathf.Clamp01(manager.AmbienceVolume);
        }

        private static float SfxGain()
        {
            AudioManager manager = AudioManager.Instance;
            if (manager == null)
                return 0.2f;
            return Mathf.Clamp01(manager.SfxVolume);
        }
    }
}
