using System;
using System.Collections;
using System.Collections.Generic;
using Gabagool.Casino;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.UI;
using UnityEngine;
using UnityEngine.Audio;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Gabagool.Audio
{
    /// <summary>Self-starting game audio. Watches existing gameplay and UI state.</summary>
    [Unity.Scripting.LifecycleManagement.NoAutoStaticsCleanup]
    [DefaultExecutionOrder(500)]
    public sealed class GameSoundManager : MonoBehaviour
    {
        public const string ResourceRoot = "GabagoolVegasAudio";
        public static GameSoundManager Instance { get; private set; }
        public static bool Active => Instance != null;

        private enum Mode { None, Menu, Play }
        private enum Bus { Music, Sfx, Ambience, Ui }

        private sealed class Sound
        {
            public AudioSource source;
            public Bus bus;
            public float gain;
            public float fade = 1f;
            public float targetFade = 1f;
            public float fadeSpeed = 1f;
            public bool stopAfterFade;
            public float started;
        }

        private sealed class SlotState
        {
            public SlotMachine slot;
            public bool spawned;
            public int sequence;
            public Sound spin;
            public Coroutine result;
        }

        private sealed class StepState
        {
            public Vector3 last;
            public CharacterController controller;
            public float stride;
            public float readyAt;
        }

        private readonly Dictionary<string, AudioClip> _clips = new Dictionary<string, AudioClip>();
        private readonly List<Sound> _sounds = new List<Sound>();
        private readonly List<Sound> _casino = new List<Sound>();
        private readonly List<Sound> _outdoor = new List<Sound>();
        private readonly Dictionary<SlotMachine, SlotState> _slots = new Dictionary<SlotMachine, SlotState>();
        private readonly Dictionary<PlayerController, StepState> _steps = new Dictionary<PlayerController, StepState>();
        private readonly HashSet<Button> _buttons = new HashSet<Button>();
        private readonly List<Renderer> _floors = new List<Renderer>();
        private readonly string[] _playlist = { "gameplay_hot_swing_loop", "gameplay_dispersion_relation_loop" };

        private Mode _mode;
        private Sound _music;
        private int _track = -1;
        private float _musicTime;
        private float _nextScan;
        private bool _phoneOpen;
        private bool _log;
        private float _lastPurchase = -10f;
        private GameObject _creditsCanvas;
        private GameObject _creditsPanel;
        private MainMenuController _menu;
        private bool _creditsVisibleLogged;
        private int _stepCount;
        private AudioListener _listener;
        private Vector3 _outdoorOrigin;
        private bool _outdoorPlaced;
        private bool _localIndoors;

        public static readonly string CreditsText =
            "\"Backbay Lounge\" Kevin MacLeod (incompetech.com)\n" +
            "Licensed under Creative Commons: By Attribution 4.0 License\n" +
            "http://creativecommons.org/licenses/by/4.0/\n\n" +
            "\"Dispersion Relation\" Kevin MacLeod (incompetech.com)\n" +
            "Licensed under Creative Commons: By Attribution 4.0 License\n" +
            "http://creativecommons.org/licenses/by/4.0/\n\n" +
            "\"Hot Swing\" Kevin MacLeod (incompetech.com)\n" +
            "Licensed under Creative Commons: By Attribution 4.0 License\n" +
            "http://creativecommons.org/licenses/by/4.0/\n\n" +
            "Music was trimmed, crossfaded for looping, level-adjusted, and converted to Ogg.\n" +
            "Additional sound effects: Kenney (www.kenney.nl) and other CC0 / public-domain sources.";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Boot()
        {
            if (Instance != null) return;
            if (Resources.Load<AudioClip>(ResourceRoot + "/music/menu_backbay_lounge_loop") == null) return;
            var go = new GameObject("GameSoundManager");
            DontDestroyOnLoad(go);
            go.AddComponent<GameSoundManager>();
        }

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            foreach (AudioClip clip in Resources.LoadAll<AudioClip>(ResourceRoot))
                _clips[clip.name] = clip;

            string[] args = Environment.GetCommandLineArgs();
            bool check = Array.IndexOf(args, "-audiocheck") >= 0;
            _log = check || Array.IndexOf(args, "-audiolog") >= 0;
            GameSettings.EnsureLoaded();
            LoadMixer();
            SceneManager.sceneLoaded += OnSceneLoaded;
            Application.logMessageReceived += OnGameLog;
            _worldScan = StartCoroutine(ScanWorldAudio());
            Debug.Log("[GabagoolAudio] Loaded " + _clips.Count + " clips.");
            if (check) StartCoroutine(CheckAudio());
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            Application.logMessageReceived -= OnGameLog;
            if (Instance == this) Instance = null;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            _nextScan = 0f;
        }

        private Sound CreateSound(string label, Bus bus)
        {
            var go = new GameObject("Sound_" + label);
            go.transform.SetParent(transform, false);
            var a = go.AddComponent<AudioSource>();
            a.playOnAwake = false;
            a.dopplerLevel = 0f;
            a.rolloffMode = AudioRolloffMode.Linear;
            a.outputAudioMixerGroup = MixerGroup(bus);
            var s = new Sound { source = a, bus = bus, started = Time.unscaledTime };
            _sounds.Add(s);
            return s;
        }

        private float Gain(Bus bus)
        {
            // Master volume is applied once, to every source, by GameSettings through AudioListener.volume.
            switch (bus)
            {
                case Bus.Music: return GameSettings.MusicVolume;
                case Bus.Ambience: return GameSettings.SfxVolume;
                default: return GameSettings.SfxVolume;
            }
        }

        private void Apply(Sound s)
        {
            if (s.source != null)
                s.source.volume = Mathf.Clamp01(s.gain * s.fade * Gain(s.bus));
        }

        private Sound StartSound(Sound s, string name, float gain)
        {
            if (!_clips.TryGetValue(name, out AudioClip clip) || clip == null)
            {
                Debug.LogWarning("[GabagoolAudio] Missing clip " + name);
                return s;
            }
            s.source.Stop();
            s.source.clip = clip;
            s.source.loop = clip.name.EndsWith("_loop", StringComparison.Ordinal);
            s.source.pitch = 1f;
            s.gain = gain;
            s.fade = 1f;
            s.targetFade = 1f;
            s.stopAfterFade = false;
            s.started = Time.unscaledTime;
            Apply(s);
            s.source.Play();
            if (_log)
                Debug.Log("[GabagoolAudio] Play " + clip.name + " volume=" + s.source.volume.ToString("0.00") +
                          " loop=" + s.source.loop + " spatial=" + s.source.spatialBlend.ToString("0.00"));
            return s;
        }

        private void Remove(Sound s)
        {
            if (s == null) return;
            _sounds.Remove(s);
            if (s.source != null)
            {
                s.source.Stop();
                Destroy(s.source.gameObject);
            }
        }

        private void FadeOut(Sound s, float seconds)
        {
            if (s == null || s.source == null) return;
            s.targetFade = 0f;
            s.fadeSpeed = 1f / Mathf.Max(0.01f, seconds);
            s.stopAfterFade = true;
        }

        private Sound OneShot(string name, float gain, Bus bus = Bus.Sfx, Vector3? position = null)
        {
            int oneShots = 0;
            Sound oldest = null;
            foreach (Sound existing in _sounds)
            {
                if (existing.source != null && existing.source.name == "Sound_Effect")
                {
                    oneShots++;
                    if (oldest == null || existing.started < oldest.started) oldest = existing;
                }
            }
            if (oneShots >= 20) Remove(oldest);

            Sound s = CreateSound("Effect", bus);
            if (position.HasValue)
            {
                s.source.transform.position = position.Value;
                s.source.spatialBlend = 0.75f;
                s.source.minDistance = 5f;
                s.source.maxDistance = 35f;
            }
            return StartSound(s, name, gain);
        }

        private Sound Loop(string name, float gain, Vector3 position, float min, float max)
        {
            Sound s = CreateSound(name, Bus.Ambience);
            s.source.transform.position = position;
            s.source.spatialBlend = 1f;
            s.source.spread = 120f;
            s.source.minDistance = min;
            s.source.maxDistance = max;
            s.source.priority = 160;
            return StartSound(s, name, gain);
        }

        private Mode DetectMode()
        {
            bool menu = false, play = false;
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (!scene.isLoaded) continue;
                if (GameFlow.IsMainMenuScene(scene)) menu = true;
                if (GameFlow.IsPlayScene(scene) || scene.name.StartsWith("Vegas_", StringComparison.Ordinal))
                    play = true;
            }
            // Some streamed city scenes can remain loaded after returning to the main menu.
            if (menu) return Mode.Menu;
            return play ? Mode.Play : Mode.None;
        }

        private void Update()
        {
            Mode mode = DetectMode();
            if (mode != _mode) ChangeMode(mode);

            if (_mode == Mode.Play)
            {
                _musicTime += Time.unscaledDeltaTime;
                if (_music == null || _music.source == null || _music.source.clip == null ||
                    _musicTime >= _music.source.clip.length - 1.5f)
                    NextTrack();

                UpdateGameplay();
            }

            bool phone = PhoneHudGate.IsPhoneOpen;
            if (phone && !_phoneOpen) OneShot("phone_notification", 0.3f, Bus.Ui);
            if (!phone && _phoneOpen && _mode == Mode.Play) OneShot("ui_back", 0.22f, Bus.Ui);
            _phoneOpen = phone;

            if (Time.unscaledTime >= _nextScan)
            {
                _nextScan = Time.unscaledTime + 1f;
                Scan();
            }

            if (_creditsCanvas != null)
            {
                bool visible = _mode == Mode.Menu;
                if (_creditsCanvas.activeSelf != visible) _creditsCanvas.SetActive(visible);
            }

            for (int i = _sounds.Count - 1; i >= 0; i--)
            {
                Sound s = _sounds[i];
                if (s.source == null)
                {
                    _sounds.RemoveAt(i);
                    continue;
                }
                s.fade = Mathf.MoveTowards(s.fade, s.targetFade, s.fadeSpeed * Time.unscaledDeltaTime);
                Apply(s);
                if (s.stopAfterFade && s.fade <= 0.001f)
                {
                    Remove(s);
                    continue;
                }
                if (s.source.name == "Sound_Effect" && !s.source.loop &&
                    Time.unscaledTime - s.started > 0.3f &&
                    (!s.source.isPlaying || (s.source.clip != null &&
                     Time.unscaledTime - s.started > s.source.clip.length / Mathf.Max(0.1f, s.source.pitch) + 0.5f)))
                {
                    // Keep paused audio if the listener is paused.
                    if (!AudioListener.pause) Remove(s);
                }
            }
        }

        private void ChangeMode(Mode mode)
        {
            _mode = mode;
            for (int i = _sounds.Count - 1; i >= 0; i--)
            {
                Sound s = _sounds[i];
                if (s == _music) FadeOut(s, 1f);
                else if (!(mode == Mode.Play && s.bus == Bus.Ui))
                {
                    // Let a menu confirmation finish while the city loads.
                    if (s.bus != Bus.Ui) Remove(s);
                }
            }
            if (mode != Mode.Play) _music = null;
            ResetPack2();
            _casino.Clear();
            _outdoor.Clear();
            _slots.Clear();
            _steps.Clear();
            _buttons.Clear();
            _floors.Clear();
            _outdoorPlaced = false;
            _localIndoors = false;
            _phoneOpen = PhoneHudGate.IsPhoneOpen;
            StopPendingSlots();

            if (_creditsCanvas != null) Destroy(_creditsCanvas);
            _creditsCanvas = null;
            _creditsPanel = null;
            _menu = null;

            if (mode == Mode.Menu)
            {
                _music = CreateSound("Music", Bus.Music);
                StartSound(_music, "menu_backbay_lounge_loop", 0.6f);
                BeginFadeIn(_music);
            }
            else if (mode == Mode.Play)
            {
                _music = null;
                NextTrack();
            }
            else _music = null;

            _nextScan = 0f;
            Debug.Log("[GabagoolAudio] Mode " + mode);
        }

        private readonly List<Coroutine> _slotCoroutines = new List<Coroutine>();

        private void StopPendingSlots()
        {
            foreach (Coroutine co in _slotCoroutines)
                if (co != null) StopCoroutine(co);
            _slotCoroutines.Clear();
        }

        private void BeginFadeIn(Sound s)
        {
            s.fade = 0.05f;
            s.targetFade = 1f;
            s.fadeSpeed = 1f;
            Apply(s);
        }

        private void NextTrack()
        {
            if (_music != null) FadeOut(_music, 1.4f);
            _track = (_track + 1) % _playlist.Length;
            _music = CreateSound("Music", Bus.Music);
            StartSound(_music, _playlist[_track], 1f);
            BeginFadeIn(_music);
            _musicTime = 0f;
        }

        private AudioListener FindListener()
        {
            if (_listener != null && _listener.isActiveAndEnabled) return _listener;
            _listener = null;
            foreach (AudioListener l in FindObjectsByType<AudioListener>())
            {
                if (l.isActiveAndEnabled)
                {
                    _listener = l;
                    break;
                }
            }
            return _listener;
        }

        private void Scan()
        {
            RouteLegacyAudio();
            if (_mode == Mode.Menu || _mode == Mode.Play)
            {
                _buttons.RemoveWhere(b => b == null);
                foreach (Button b in FindObjectsByType<Button>(FindObjectsInactive.Include))
                {
                    if (_buttons.Contains(b)) continue;
                    bool inMenu = _mode == Mode.Menu;
                    bool inPhone = _mode == Mode.Play && IsPhoneButton(b);
                    if (!inMenu && !inPhone) continue;
                    _buttons.Add(b);
                    Button captured = b;
                    b.onClick.AddListener(() => OnButton(captured));
                    AddHover(b);
                }
            }

            if (_mode == Mode.Menu)
            {
                if (_creditsCanvas == null)
                {
                    _menu = FindAnyObjectByType<MainMenuController>();
                    if (_menu != null)
                    {
                        BuildCredits();
                        _nextScan = 0f;
                    }
                }
                SilenceLegacySlotsAndBeds();
                return;
            }

            if (_mode != Mode.Play) return;
            SilenceLegacySlotsAndBeds();

            foreach (PlayerController p in FindObjectsByType<PlayerController>())
            {
                if (!_steps.ContainsKey(p))
                    _steps[p] = new StepState
                    {
                        last = p.transform.position,
                        controller = p.GetComponent<CharacterController>(),
                        readyAt = Time.time + 0.5f
                    };
            }

            foreach (SlotMachine slot in FindObjectsByType<SlotMachine>())
            {
                if (!_slots.ContainsKey(slot))
                    _slots[slot] = new SlotState { slot = slot, spawned = slot.IsSpawned, sequence = slot.SpinSequence.Value };
            }

            if (_floors.Count == 0 || _floors[0] == null)
            {
                GameObject interiors = GameObject.Find("GabagoolInteriors");
                if (interiors != null)
                {
                    _floors.Clear();
                    foreach (Renderer r in interiors.GetComponentsInChildren<Renderer>(true))
                        if (r.name == "FloorOverlay") _floors.Add(r);
                }
            }

            UpdateCasinoEmitters();
        }

        private static bool IsPhoneButton(Button b)
        {
            Canvas canvas = b.GetComponentInParent<Canvas>();
            if (canvas == null) return false;
            return canvas.rootCanvas.name.IndexOf("Phone", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private void SilenceLegacySlotsAndBeds()
        {
            foreach (SlotState state in _slots.Values)
            {
                if (state.slot == null) continue;
                AudioSource old = state.slot.GetComponent<AudioSource>();
                if (old != null) old.mute = true;
            }
        }

        private void OnButton(Button b)
        {
            if (b == null) return;
            string name = b.name.ToLowerInvariant();
            string label = "";
            Text text = b.GetComponentInChildren<Text>(true);
            if (text != null) label = text.text.ToLowerInvariant();

            if (name.Contains("back") || name.Contains("close") || name.Contains("cancel") ||
                label == "back" || label == "close" || label == "cancel")
                OneShot("ui_back", 0.3f, Bus.Ui);
            else if (name == "hostdirect" || name == "hoststeam" || name == "joindirect" ||
                     name == "joinsteam" || name.Contains("confirm") || name.Contains("apply") ||
                     label == "apply" || label == "confirm")
                OneShot("ui_confirm", 0.3f, Bus.Ui);
            else
                OneShot(_clips.ContainsKey("ui_click") ? "ui_click" : "ui_click_0" + UnityEngine.Random.Range(1, 4), 0.28f, Bus.Ui);
        }

        private void UpdateCasinoEmitters()
        {
            // City mode moves the businesses after loading; wait until that is done.
            if (CityPlayFlow.ShouldLoadCity() && !CityPlayFlow.CityReady &&
                SceneManager.GetSceneByName(GameFlow.PlaySceneName).isLoaded)
                return;

            var groups = new List<Vector3>();
            foreach (BusinessProperty b in BusinessProperty.All)
            {
                if (b == null) continue;
                string n = (b.businessName + " " + b.name).ToLowerInvariant();
                if (n.Contains("golden") || n.Contains("casino"))
                    groups.Add(b.transform.position + Vector3.up * 1.2f);
            }

            // Use the casino interior floor as the center when available.
            foreach (Renderer floor in _floors)
            {
                if (floor == null) continue;
                Material m = floor.sharedMaterial;
                string hierarchy = floor.transform.parent != null ? floor.transform.parent.name.ToLowerInvariant() : "";
                if ((m != null && m.name.IndexOf("Casino_Carpet", StringComparison.Ordinal) >= 0) ||
                    hierarchy.Contains("casino") || hierarchy.Contains("golden"))
                {
                    Vector3 center = floor.bounds.center + Vector3.up * 1.2f;
                    bool replaced = false;
                    for (int i = 0; i < groups.Count; i++)
                    {
                        if (Vector3.Distance(groups[i], center) < 25f)
                        {
                            groups[i] = center;
                            replaced = true;
                            break;
                        }
                    }
                    if (!replaced) groups.Add(center);
                }
            }

            foreach (SlotState state in _slots.Values)
            {
                if (state.slot == null || !state.slot.isActiveAndEnabled) continue;
                Vector3 pos = state.slot.transform.position + Vector3.up;
                bool covered = false;
                foreach (Vector3 g in groups)
                    if (Vector3.Distance(g, pos) < 18f) { covered = true; break; }
                if (!covered && groups.Count < 4) groups.Add(pos);
            }

            if (groups.Count > 4) groups.RemoveRange(4, groups.Count - 4);

            while (_casino.Count > groups.Count)
            {
                int last = _casino.Count - 1;
                Remove(_casino[last]);
                _casino.RemoveAt(last);
            }
            for (int i = 0; i < groups.Count; i++)
            {
                if (i >= _casino.Count)
                    _casino.Add(Loop("casino_floor_ambience_loop",
                                     0.38f, groups[i], 7f, 30f));
                else if (_casino[i].source != null &&
                         Vector3.Distance(_casino[i].source.transform.position, groups[i]) > 1f)
                    _casino[i].source.transform.position = groups[i];
            }

            // A quieter table ambience inside the main casino.
            if (groups.Count > 0)
            {
                if (_table == null || _table.source == null || !_sounds.Contains(_table))
                    _table = Loop("casino_table_ambience_loop", 0.18f, groups[0] + Vector3.right * 3f, 3f, 18f);
                else
                    _table.source.transform.position = groups[0] + Vector3.right * 3f;
            }
        }

        private Sound _table;

        private bool IsIndoors(Vector3 position)
        {
            foreach (Renderer floor in _floors)
            {
                if (floor == null || !floor.gameObject.activeInHierarchy) continue;
                Vector3 local = floor.transform.InverseTransformPoint(position);
                if (Mathf.Abs(local.x) <= 0.5f && Mathf.Abs(local.z) <= 0.5f &&
                    Mathf.Abs(position.y - floor.bounds.center.y) < 2.5f)
                    return true;
            }
            return false;
        }

        private float _nextEnvironment;
        private bool _otherInterior;

        private void UpdateGameplay()
        {
            UpdateSteps();
            UpdateSlots();
            UpdatePack2();

            PlayerController player = PlayerController.LocalPlayer;
            Transform anchor = null;
            if (player != null) anchor = player.transform;
            else
            {
                AudioListener l = FindListener();
                if (l != null) anchor = l.transform;
            }
            if (anchor == null) return;
            Vector3 pos = anchor.position;

            if (Time.unscaledTime >= _nextEnvironment)
            {
                _nextEnvironment = Time.unscaledTime + 0.25f;
                bool interior = IsIndoors(pos);
                _otherInterior = false;
                if (!interior && player != null)
                {
                    if (Physics.Raycast(pos + Vector3.up * 1.5f, Vector3.up, out RaycastHit hit, 15f,
                                        ~0, QueryTriggerInteraction.Ignore))
                    {
                        string n = hit.collider.name.ToLowerInvariant();
                        _otherInterior = n.Contains("roof") || n.Contains("ceiling") || n.Contains("interior");
                    }
                }
                _localIndoors = interior || _otherInterior;
            }

            if (_outdoor.Count == 0)
            {
                _outdoor.Add(Loop("city_street_ambience_loop", 0f, pos + new Vector3(4f, 2f, 3f), 12f, 100f));
                _outdoor.Add(Loop("car_traffic_loop", 0f, pos + new Vector3(-5f, 2f, 4f), 12f, 100f));
                _outdoor.Add(Loop("pedestrian_street_ambience_loop", 0f, pos + new Vector3(2f, 1.5f, -6f), 12f, 100f));
                _outdoorOrigin = pos;
                _outdoorPlaced = true;
            }

            // Surround the listener with world-space emitters; relocate them as the player travels.
            if (_outdoorPlaced && Vector3.Distance(_outdoorOrigin, pos) > 8f)
            {
                Vector3 shift = pos - _outdoorOrigin;
                float t = shift.magnitude > 40f ? 1f : Mathf.Clamp01(Time.deltaTime * 2f);
                Vector3 move = shift * t;
                foreach (Sound s in _outdoor)
                    if (s.source != null) s.source.transform.position += move;
                _outdoorOrigin += move;
            }

            for (int i = 0; i < _outdoor.Count; i++)
            {
                float target = i == 0 ? 0.24f : i == 1 ? 0.20f : 0.14f;
                if (_localIndoors) target *= 0.3f;
                _outdoor[i].gain = Mathf.MoveTowards(_outdoor[i].gain, target, Time.unscaledDeltaTime * 0.3f);
            }
        }

        private void UpdateSteps()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            List<PlayerController> dead = null;
            foreach (var pair in _steps)
            {
                PlayerController p = pair.Key;
                StepState st = pair.Value;
                if (p == null)
                {
                    if (dead == null) dead = new List<PlayerController>();
                    dead.Add(p);
                    continue;
                }
                Vector3 pos = p.transform.position;
                Vector3 delta = pos - st.last;
                st.last = pos;
                delta.y = 0f;
                float distance = delta.magnitude;
                if (!p.IsSpawned || Time.time < st.readyAt || distance > 3f)
                {
                    st.stride = 0f;
                    continue;
                }
                float speed = distance / dt;
                bool grounded = st.controller != null && st.controller.enabled && st.controller.isGrounded;
                if (!grounded)
                    grounded = Physics.Raycast(pos + Vector3.up * 0.3f, Vector3.down, 0.8f, ~0,
                                               QueryTriggerInteraction.Ignore);
                if (speed < 0.6f || !grounded)
                {
                    if (!grounded) st.stride = 0f;
                    continue;
                }

                bool sprint = speed > (p.walkSpeed + p.sprintSpeed) * 0.5f;
                st.stride += distance;
                float stride = sprint ? 2.7f : 2.1f;
                if (st.stride < stride) continue;
                st.stride = 0f;

                bool local = p.IsOwner;
                if (!local && PlayerController.LocalPlayer != null &&
                    Vector3.Distance(PlayerController.LocalPlayer.transform.position, pos) > 25f)
                    continue;

                // Fabio's character audio handles footsteps; never play a second step.
                if (CharacterAudioRuntime.Instance != null) continue;

                bool indoors = IsIndoors(pos) || (local && _otherInterior);
                if (!indoors && !local)
                    indoors = Physics.Raycast(pos + Vector3.up * 1.5f, Vector3.up, out RaycastHit hit, 15f,
                                              ~0, QueryTriggerInteraction.Ignore) &&
                              (hit.collider.name.ToLowerInvariant().Contains("roof") ||
                               hit.collider.name.ToLowerInvariant().Contains("ceiling"));

                string surface = indoors ? "carpet" : "concrete";
                _stepCount++;
                string name = "footstep_" + surface + "_0" + UnityEngine.Random.Range(1, 4);
                Sound step = OneShot(name, (local ? 0.20f : 0.16f) * (sprint ? 1.2f : 1f), Bus.Sfx,
                                     local ? (Vector3?)null : pos);
                step.source.pitch = UnityEngine.Random.Range(0.94f, 1.06f);
            }
            if (dead != null)
                foreach (PlayerController p in dead) _steps.Remove(p);
        }

        private void UpdateSlots()
        {
            foreach (SlotState state in _slots.Values)
            {
                SlotMachine slot = state.slot;
                if (slot == null) continue;
                if (!slot.IsSpawned)
                {
                    state.spawned = false;
                    continue;
                }
                int sequence = slot.SpinSequence.Value;
                if (!state.spawned)
                {
                    state.spawned = true;
                    state.sequence = sequence;
                    continue;
                }
                if (sequence == state.sequence) continue;
                state.sequence = sequence;
                AudioSource old = slot.GetComponent<AudioSource>();
                if (old != null) { old.Stop(); old.mute = true; }
                StartSlot(state);
            }
        }

        private void StartSlot(SlotState state)
        {
            SlotMachine slot = state.slot;
            if (state.result != null)
            {
                StopCoroutine(state.result);
                _slotCoroutines.Remove(state.result);
            }
            if (state.spin != null) Remove(state.spin);

            int payout = slot.LastPayout.Value;
            bool local = PlayerController.LocalPlayer != null &&
                         PlayerController.LocalPlayer.CompanyId.Value == slot.LastCompanyId.Value;
            Vector3? position = local ? (Vector3?)null : slot.transform.position;
            state.spin = OneShot("slot_spin", local ? 0.30f : 0.28f, Bus.Sfx, position);
            state.result = StartCoroutine(SlotResult(state, payout, position));
            _slotCoroutines.Add(state.result);
        }

        private IEnumerator SlotResult(SlotState state, int payout, Vector3? position)
        {
            float duration = state.slot != null ? Mathf.Max(0.1f, state.slot.spinDuration) : 2.1f;
            yield return new WaitForSeconds(duration);
            if (state.spin != null) FadeOut(state.spin, 0.12f);
            state.spin = null;
            state.result = null;
            if (_mode != Mode.Play || state.slot == null) yield break;

            // Network variables normally arrive together; use the final value if the initial one was late.
            if (payout <= 0 && state.slot.LastPayout.Value > 0) payout = state.slot.LastPayout.Value;
            if (payout <= 0) yield break;

            if (IsJackpot(payout, state.slot.BetAmount))
            {
                OneShot("jackpot", 0.40f, Bus.Sfx, position);
                OneShot("slot_coin_payout", 0.18f, Bus.Sfx, position);
            }
            else
            {
                OneShot(UnityEngine.Random.value < 0.5f ? "slot_win_jingle" : "slot_win_jingle_02",
                        0.32f, Bus.Sfx, position);
                OneShot("coins_0" + UnityEngine.Random.Range(1, 3), 0.16f, Bus.Sfx, position);
            }
        }

        // Original table: three sevens pay 40x. Kid-safe table: jackpot pays 20x; next win is 8x.
        private static bool IsJackpot(int payout, int bet)
        {
            return payout > 0 && payout >= Mathf.Max(1, bet) * 20;
        }

        public static void NotifyPurchase(int buyerCompanyId)
        {
            if (Instance == null) return;
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null || local.CompanyId.Value == buyerCompanyId)
                Instance.Purchase();
        }

        private void Purchase()
        {
            if (Time.unscaledTime - _lastPurchase < 0.25f) return;
            _lastPurchase = Time.unscaledTime;
            OneShot("purchase_ka_ching", 0.28f);
            StartCoroutine(RegisterAfterPurchase());
        }

        private IEnumerator RegisterAfterPurchase()
        {
            yield return new WaitForSecondsRealtime(0.35f);
            OneShot(_clips.ContainsKey("pack2_cash_register") ? "pack2_cash_register" : "cash_register", 0.24f);
        }

        private void BuildCredits()
        {
            Canvas canvas = VegasUi.CreateCanvas("AudioCreditsCanvas", 40);
            _creditsCanvas = canvas.gameObject;
            _creditsCanvas.transform.SetParent(transform, false);

            var line = VegasUi.CreateText(canvas.transform, "MusicCreditLine",
                "Music by Kevin MacLeod (incompetech.com) - CC BY 4.0", 16, VegasUi.Cream,
                TextAnchor.MiddleRight);
            line.rectTransform.anchorMin = new Vector2(1f, 1f);
            line.rectTransform.anchorMax = new Vector2(1f, 1f);
            line.rectTransform.pivot = new Vector2(1f, 1f);
            line.rectTransform.sizeDelta = new Vector2(650f, 30f);
            line.rectTransform.anchoredPosition = new Vector2(-24f, -18f);
            line.gameObject.AddComponent<Shadow>().effectColor = new Color(0f, 0f, 0f, 0.9f);

            Button open = VegasUi.CreateButton(canvas.transform, "CreditsOpen", "CREDITS", () =>
            {
                _creditsPanel.SetActive(true);
            });
            Place((RectTransform)open.transform, new Vector2(1f, 1f), new Vector2(-24f, -54f), new Vector2(160f, 42f));

            RectTransform backdrop = VegasUi.CreatePanel(canvas.transform, "CreditsPanel", Vector2.zero, Vector2.one,
                Vector2.zero, Vector2.zero, new Color(0.03f, 0.02f, 0.04f, 0.88f));
            _creditsPanel = backdrop.gameObject;
            RectTransform card = VegasUi.CreatePanel(backdrop, "CreditsCard", new Vector2(0.5f, 0.5f),
                new Vector2(0.5f, 0.5f), new Vector2(-570f, -440f), new Vector2(570f, 440f), VegasUi.Panel);

            Text title = VegasUi.CreateText(card, "CreditsTitle", "MUSIC CREDITS", 40, VegasUi.Gold,
                TextAnchor.MiddleCenter, FontStyle.Bold);
            Place(title.rectTransform, new Vector2(0.5f, 1f), new Vector2(0f, -24f), new Vector2(1000f, 60f));

            Text body = VegasUi.CreateText(card, "CreditsBody", CreditsText, 22, VegasUi.Cream, TextAnchor.UpperCenter);
            Place(body.rectTransform, new Vector2(0.5f, 1f), new Vector2(0f, -110f), new Vector2(1040f, 650f));
            body.supportRichText = false;

            Button close = VegasUi.CreateButton(card, "CreditsBack", "BACK", () => _creditsPanel.SetActive(false));
            Place((RectTransform)close.transform, new Vector2(0.5f, 0f), new Vector2(0f, 28f), new Vector2(240f, 52f));

            _creditsPanel.SetActive(false);
            if (!_creditsVisibleLogged || _log)
            {
                _creditsVisibleLogged = true;
                Debug.Log("[GabagoolAudio] Music credits available on MainMenu.");
            }
        }

        private static void Place(RectTransform rect, Vector2 anchor, Vector2 position, Vector2 size)
        {
            rect.anchorMin = anchor;
            rect.anchorMax = anchor;
            rect.pivot = anchor;
            rect.sizeDelta = size;
            rect.anchoredPosition = position;
        }

        // Opt-in runtime diagnostics: -audiolog or -audiocheck.
        private void Dump(string stage)
        {
            int listeners = 0;
            foreach (AudioListener l in FindObjectsByType<AudioListener>())
                if (l.isActiveAndEnabled) listeners++;
            var data = new float[512];
            AudioListener.GetOutputData(data, 0);
            float sum = 0f;
            foreach (float v in data) sum += v * v;
            float rms = Mathf.Sqrt(sum / data.Length);
            Debug.Log("[GabagoolAudioCheck] " + stage + " mode=" + _mode + " listeners=" + listeners +
                      " listenerVolume=" + AudioListener.volume.ToString("0.00") + " rms=" + rms.ToString("0.00000") +
                      " steps=" + _stepCount + " indoors=" + _localIndoors +
                      " player=" + (PlayerController.LocalPlayer != null ? PlayerController.LocalPlayer.transform.position.ToString() : "none"));
            foreach (Sound s in _sounds)
            {
                if (s.source == null) continue;
                AudioSource a = s.source;
                Debug.Log("[GabagoolAudioCheck] source=" + a.name + " clip=" + (a.clip != null ? a.clip.name : "none") +
                          " playing=" + a.isPlaying + " loop=" + a.loop + " spatial=" + a.spatialBlend.ToString("0.00") +
                          " volume=" + a.volume.ToString("0.00") + " time=" + a.time.ToString("0.00") +
                          " pos=" + a.transform.position +
                          " load=" + (a.clip != null ? a.clip.loadState.ToString() : "none"));
            }
            int legacy = 0;
            if (AudioManager.Instance != null)
                foreach (AudioSource a in AudioManager.Instance.GetComponentsInChildren<AudioSource>())
                    if (a.isPlaying && (a.name == "MusicA" || a.name == "MusicB" || a.name == "Ambience")) legacy++;
            Debug.Log("[GabagoolAudioCheck] legacy music/ambience playing=" + legacy);
        }

        private static void MovePlayer(PlayerController p, Vector3 pos)
        {
            CharacterController cc = p.GetComponent<CharacterController>();
            bool enabledBefore = cc != null && cc.enabled;
            if (cc != null) cc.enabled = false;
            p.transform.position = pos;
            if (cc != null) cc.enabled = enabledBefore;
            Physics.SyncTransforms();
        }

        private IEnumerator SimulateSteps(PlayerController p, float speed, float seconds)
        {
            // Move back and forth around the current point so the player remains in the same area.
            Vector3 origin = p.transform.position;
            float elapsed = 0f;
            while (elapsed < seconds)
            {
                elapsed += Time.deltaTime;
                float offset = Mathf.PingPong(elapsed * speed, 2.5f);
                MovePlayer(p, origin + new Vector3(offset, 0f, 0f));
                yield return null;
            }
            MovePlayer(p, origin);
        }

        private IEnumerator CheckAudio()
        {
            yield return new WaitForSecondsRealtime(4f);
            if (_mode == Mode.Menu)
            {
                Dump("menu");
                foreach (string buttonName in new[] { "Host", "HostBack", "CreditsOpen", "CreditsBack" })
                {
                    foreach (Button b in FindObjectsByType<Button>(FindObjectsInactive.Include))
                    {
                        if (b.name == buttonName && _buttons.Contains(b))
                        {
                            Debug.Log("[GabagoolAudioCheck] Click " + buttonName + " bound=" + _buttons.Contains(b));
                            b.onClick.Invoke();
                            break;
                        }
                    }
                    yield return new WaitForSecondsRealtime(0.4f);
                }
                string[] args = Environment.GetCommandLineArgs();
                int idx = Array.IndexOf(args, "-audiocapture");
                if (idx >= 0 && idx + 1 < args.Length)
                {
                    if (_creditsPanel != null) _creditsPanel.SetActive(true);
                    yield return new WaitForSecondsRealtime(1f);
                    ScreenCapture.CaptureScreenshot(args[idx + 1]);
                    yield return new WaitForSecondsRealtime(1f);
                    if (_creditsPanel != null) _creditsPanel.SetActive(false);
                    yield return new WaitForSecondsRealtime(0.5f);
                    ScreenCapture.CaptureScreenshot(args[idx + 1].Replace(".png", "_menu.png"));
                    yield return new WaitForSecondsRealtime(1f);
                }
                Debug.Log("[GabagoolAudioCheck] Menu test complete.");
                yield break;
            }

            float deadline = Time.realtimeSinceStartup + 60f;
            while (Time.realtimeSinceStartup < deadline &&
                   (PlayerController.LocalPlayer == null || _mode != Mode.Play ||
                    (CityPlayFlow.ShouldLoadCity() && !CityPlayFlow.CityReady)))
                yield return new WaitForSecondsRealtime(0.5f);
            yield return new WaitForSecondsRealtime(3f);
            Dump("city");

            PlayerController player = PlayerController.LocalPlayer;
            if (player == null)
            {
                Debug.LogWarning("[GabagoolAudioCheck] No local player.");
                yield break;
            }
            Vector3 spawn = player.transform.position;
            yield return SimulateSteps(player, player.walkSpeed, 2f);
            Dump("walk");
            yield return SimulateSteps(player, player.sprintSpeed, 2f);
            Dump("sprint");

            BusinessProperty target = null;
            foreach (BusinessProperty b in BusinessProperty.All)
                if (b != null && !b.IsOwned) { target = b; break; }
            if (target != null)
            {
                MovePlayer(player, target.transform.position + Vector3.up * 0.2f);
                yield return new WaitForSecondsRealtime(1f);
                Debug.Log("[GabagoolAudioCheck] Request purchase " + target.businessName);
                MovePlayer(player, target.transform.position + Vector3.up * 0.2f);
                target.RequestPurchase();
                yield return new WaitForSecondsRealtime(2f);
                Debug.Log("[GabagoolAudioCheck] Purchase result " + target.businessName + " owned=" + target.IsOwned);
            }

            if (_floors.Count > 0)
            {
                foreach (Renderer f in _floors)
                    if (f != null)
                        Debug.Log("[GabagoolAudioCheck] floor parent=" + (f.transform.parent != null ? f.transform.parent.name : "") +
                                  " center=" + f.bounds.center + " size=" + f.bounds.size +
                                  " material=" + (f.sharedMaterial != null ? f.sharedMaterial.name : "none"));
            }

            if (_casino.Count > 0 && _casino[0].source != null)
            {
                Vector3 casino = _casino[0].source.transform.position;
                MovePlayer(player, new Vector3(casino.x, casino.y - 1f, casino.z));
                yield return new WaitForSecondsRealtime(1.5f);
                Dump("casino");
                yield return SimulateSteps(player, player.walkSpeed, 2f);
                Dump("casino walk");
            }

            SlotMachine machine = null;
            foreach (SlotMachine s in FindObjectsByType<SlotMachine>())
                if (s.IsSpawned) { machine = s; break; }
            if (machine != null)
            {
                bool sawWin = false;
                for (int i = 0; i < 8; i++)
                {
                    Vector3 sp = machine.transform.position - machine.transform.forward * 0.8f;
                    MovePlayer(player, new Vector3(sp.x, machine.transform.position.y + 0.1f, sp.z));
                    yield return new WaitForSecondsRealtime(0.2f);
                    MovePlayer(player, new Vector3(sp.x, machine.transform.position.y + 0.1f, sp.z));
                    machine.RequestSpinFromLocalPlayer();
                    yield return new WaitForSecondsRealtime(0.6f);
                    Dump("slot " + i);
                    yield return new WaitForSecondsRealtime(machine.spinDuration + 0.2f);
                    Debug.Log("[GabagoolAudioCheck] Slot result " + i + " sequence=" + machine.SpinSequence.Value +
                              " payout=" + machine.LastPayout.Value);
                    Dump("slot result " + i);
                    if (machine.LastPayout.Value > 0) sawWin = true;
                    if (sawWin && i >= 2) break;
                }
            }
            else Debug.LogWarning("[GabagoolAudioCheck] No slot machine.");

            // Jackpots are rare; exercise the same result classification and sound directly.
            Debug.Log("[GabagoolAudioCheck] Jackpot classification 400/10=" + IsJackpot(400, 10) +
                      " 20/10=" + IsJackpot(20, 10) + "; playing jackpot sample.");
            OneShot("jackpot", 0.40f);
            yield return new WaitForSecondsRealtime(0.4f);
            Dump("jackpot sample");

            // Temporarily change only the listener so the saved user preference is preserved.
            AudioListener.volume = 0f;
            yield return new WaitForSecondsRealtime(0.3f);
            Dump("master muted");
            GameSettings.ApplyAudio();

            PhoneHudGate.SetPhoneOpen(true);
            yield return new WaitForSecondsRealtime(0.3f);
            Dump("phone open signal");
            PhoneHudGate.SetPhoneOpen(false);
            yield return new WaitForSecondsRealtime(0.3f);

            MovePlayer(player, spawn);
            if (_music != null && _music.source != null && _music.source.clip != null)
            {
                _musicTime = _music.source.clip.length;
                yield return new WaitForSecondsRealtime(1.8f);
                Dump("music rotation");
            }
            yield return CheckPack2(player);
            GameFlow.ReturnToMainMenu();
            yield return new WaitForSecondsRealtime(5f);
            Dump("menu");
            foreach (string buttonName in new[] { "Host", "HostBack", "CreditsOpen", "CreditsBack" })
            {
                foreach (Button b in FindObjectsByType<Button>(FindObjectsInactive.Include))
                {
                    if (b.name == buttonName && _buttons.Contains(b))
                    {
                        Debug.Log("[GabagoolAudioCheck] Click " + buttonName + " bound=" + _buttons.Contains(b));
                        b.onClick.Invoke();
                        break;
                    }
                }
                yield return new WaitForSecondsRealtime(0.4f);
            }
            Debug.Log("[GabagoolAudioCheck] Credits canvas=" + (_creditsCanvas != null && _creditsCanvas.activeInHierarchy) +
                      " screen=" + Screen.width + "x" + Screen.height + " fullscreen=" + Screen.fullScreen);
            Debug.Log("[GabagoolAudioCheck] Complete.");
        }

        // Additional sounds and world emitters.
        private readonly List<Transform> _crossings = new List<Transform>();
        private readonly List<Transform> _pelicans = new List<Transform>();
        private readonly Dictionary<BusinessProperty, int> _tiers = new Dictionary<BusinessProperty, int>();
        private readonly Dictionary<Bus, AudioMixerGroup> _mixerGroups = new Dictionary<Bus, AudioMixerGroup>();
        private static readonly System.Reflection.FieldInfo TierField = typeof(BusinessProperty).GetField("Tier");
        private Sound _crowd;
        private Sound _grill;
        private float _nextCrosswalk;
        private float _nextHover;
        private float _nextIncome;
        private float _nextPack2;
        private float _nextPelican;
        private float _stingDuckUntil;
        private int _ownedCount = -1;
        private int _pelicanSequence;
        private Coroutine _worldScan;

        private AudioMixerGroup MixerGroup(Bus bus)
        {
            _mixerGroups.TryGetValue(bus, out AudioMixerGroup group);
            return group;
        }

        private void LoadMixer()
        {
            AudioMixer mixer = Resources.Load<AudioMixer>("GabagoolVegasMixer/GabagoolMixer");
            if (mixer == null)
            {
                Debug.LogWarning("[GabagoolAudio] Audio mixer not found.");
                return;
            }
            foreach (Bus bus in Enum.GetValues(typeof(Bus)))
            {
                foreach (AudioMixerGroup group in mixer.FindMatchingGroups("Master/" + bus))
                {
                    if (group.name == bus.ToString())
                    {
                        _mixerGroups[bus] = group;
                        break;
                    }
                }
            }
            Debug.Log("[GabagoolAudio] Mixer loaded with " + _mixerGroups.Count + " groups.");
        }

        private void RouteLegacyAudio()
        {
            AudioManager legacy = AudioManager.Instance;
            if (legacy != null)
            {
            legacy.musicGroup = MixerGroup(Bus.Music);
            legacy.sfxGroup = MixerGroup(Bus.Sfx);
            legacy.ambienceGroup = MixerGroup(Bus.Ambience);
            legacy.uiGroup = MixerGroup(Bus.Ui);
            foreach (AudioSource source in legacy.GetComponentsInChildren<AudioSource>(true))
            {
                if (source.name == "MusicA" || source.name == "MusicB")
                    source.outputAudioMixerGroup = MixerGroup(Bus.Music);
                else if (source.name == "Ambience")
                    source.outputAudioMixerGroup = MixerGroup(Bus.Ambience);
                else
                    source.outputAudioMixerGroup = MixerGroup(Bus.Sfx);
            }
            }
            // CharacterAudioRuntime also reads AudioManager.sfxGroup for every new voice.
            CharacterAudioRuntime characters = CharacterAudioRuntime.Instance;
            if (characters != null)
                foreach (AudioSource source in characters.GetComponentsInChildren<AudioSource>(true))
                    source.outputAudioMixerGroup = MixerGroup(Bus.Sfx);
        }

        private void AddHover(Button button)
        {
            UnityEngine.EventSystems.EventTrigger trigger =
                button.GetComponent<UnityEngine.EventSystems.EventTrigger>();
            if (trigger == null)
                trigger = button.gameObject.AddComponent<UnityEngine.EventSystems.EventTrigger>();
            if (trigger.triggers == null)
                trigger.triggers = new List<UnityEngine.EventSystems.EventTrigger.Entry>();
            var entry = new UnityEngine.EventSystems.EventTrigger.Entry
            {
                eventID = UnityEngine.EventSystems.EventTriggerType.PointerEnter,
                callback = new UnityEngine.EventSystems.EventTrigger.TriggerEvent()
            };
            entry.callback.AddListener(_ =>
            {
                if (button == null || !button.isActiveAndEnabled || !button.IsInteractable()) return;
                if (Time.unscaledTime < _nextHover) return;
                _nextHover = Time.unscaledTime + 0.12f;
                OneShot("ui_hover", 0.35f, Bus.Ui);
            });
            trigger.triggers.Add(entry);
        }

        public static void NotifyIncome(int companyId)
        {
            if (Instance == null || Instance._mode != Mode.Play) return;
            PlayerController local = PlayerController.LocalPlayer;
            if (local != null && local.CompanyId.Value == companyId)
                Instance.PlayIncome();
        }

        private void PlayIncome()
        {
            // Income arrives every few seconds; keep this occasional and quiet.
            if (Time.unscaledTime < _nextIncome || Time.unscaledTime - _lastPurchase < 4f) return;
            _nextIncome = Time.unscaledTime + 12f;
            OneShot("pack2_cash_register", 0.16f);
        }

        public static void NotifyLevelUp(int companyId)
        {
            if (Instance == null || Instance._mode != Mode.Play) return;
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null || local.CompanyId.Value == companyId)
                Instance.Sting("level_up_sting");
        }

        public static void NotifyMissionComplete()
        {
            if (Instance != null && Instance._mode == Mode.Play)
                Instance.Sting("mission_complete_sting");
        }

        private float _lastLevelUp = -10f;
        private float _lastMission = -10f;
        private float _progressMuteUntil;
        private string _progressSaveStatus = "";

        private void Sting(string name)
        {
            bool mission = name == "mission_complete_sting";
            float last = mission ? _lastMission : _lastLevelUp;
            if (Time.unscaledTime - last < 1.5f) return;
            if (mission && Time.unscaledTime - _lastLevelUp < 1.5f)
            {
                // Queue a mission sting so it doesn't overlap a level-up sting.
                _lastMission = Time.unscaledTime;
                StartCoroutine(DelayedMission());
                return;
            }
            if (mission) _lastMission = Time.unscaledTime;
            else _lastLevelUp = Time.unscaledTime;
            _stingDuckUntil = Time.unscaledTime + (mission ? 3.4f : 1.7f);
            OneShot(name, 0.40f);
        }

        private IEnumerator DelayedMission()
        {
            yield return new WaitForSecondsRealtime(1.8f);
            if (_mode != Mode.Play) yield break;
            _stingDuckUntil = Time.unscaledTime + 3.4f;
            OneShot("mission_complete_sting", 0.40f);
        }

        private void OnGameLog(string message, string stackTrace, LogType type)
        {
            // Economy milestones and objectives are local notifications; listen without
            // creating a dependency on features that may land in a separate change.
            if (_mode != Mode.Play || string.IsNullOrEmpty(message)) return;
            if (message.StartsWith("[Gabagool][Objectives] Complete id=", StringComparison.Ordinal))
            {
                NotifyMissionComplete();
            }
            else if (message.StartsWith("[Gabagool][Milestone] ToastReceived ", StringComparison.Ordinal))
            {
                PlayerController local = PlayerController.LocalPlayer;
                if (local != null &&
                    message.StartsWith("[Gabagool][Milestone] ToastReceived companyId=" +
                                       local.CompanyId.Value + " ", StringComparison.Ordinal))
                    NotifyMissionComplete();
            }
        }

        private void ResetPack2()
        {
            _crossings.Clear();
            _pelicans.Clear();
            _tiers.Clear();
            _ownedCount = -1;
            _lastPlayerLevel = -1;
            _lastQuestBeat = -1;
            _crowd = null;
            _grill = null;
            _nextCrosswalk = Time.unscaledTime + 2f;
            _nextPelican = Time.unscaledTime + 2f;
            _progressMuteUntil = Time.unscaledTime + 2f;
        }

        private IEnumerator ScanWorldAudio()
        {
            while (true)
            {
                yield return new WaitForSecondsRealtime(3f);
                if (_mode != Mode.Play) continue;
                var crossings = new List<Transform>();
                var pelicans = new List<Transform>();
                var stack = new List<Transform>();
                Mode startMode = _mode;
                int count = 0;
                for (int i = 0; i < SceneManager.sceneCount; i++)
                {
                    Scene scene = SceneManager.GetSceneAt(i);
                    if (!scene.isLoaded || GameFlow.IsMainMenuScene(scene)) continue;
                    foreach (GameObject root in scene.GetRootGameObjects())
                        if (root.activeInHierarchy) stack.Add(root.transform);
                }
                while (stack.Count > 0 && _mode == startMode)
                {
                    Transform t = stack[stack.Count - 1];
                    stack.RemoveAt(stack.Count - 1);
                    if (t == null || !t.gameObject.activeInHierarchy) continue;
                    string n = t.name;
                    if (n.StartsWith("crosswalk", StringComparison.OrdinalIgnoreCase) ||
                        n.StartsWith("traffic_signal", StringComparison.OrdinalIgnoreCase) ||
                        n.StartsWith("intersection", StringComparison.OrdinalIgnoreCase))
                        crossings.Add(t);
                    else if (n.IndexOf("pelican", StringComparison.OrdinalIgnoreCase) >= 0 &&
                             !n.StartsWith("Sound_", StringComparison.Ordinal))
                    {
                        pelicans.Add(t);
                        // The parent is enough; avoid recording every child under Pelican Meals.
                        if (++count % 1500 == 0) yield return null;
                        continue;
                    }
                    // Buildings and pedestrians don't contain intersections.
                    if (n.StartsWith("Bld_", StringComparison.Ordinal))
                    {
                        if (++count % 1500 == 0) yield return null;
                        continue;
                    }
                    for (int c = 0; c < t.childCount; c++) stack.Add(t.GetChild(c));
                    if (++count % 1500 == 0) yield return null;
                }
                if (_mode == Mode.Play && startMode == _mode)
                {
                    _crossings.Clear();
                    _crossings.AddRange(crossings);
                    _pelicans.Clear();
                    _pelicans.AddRange(pelicans);
                }
                yield return new WaitForSecondsRealtime(5f);
            }
        }

        private static Transform Nearest(List<Transform> list, Vector3 position, float maxDistance)
        {
            Transform best = null;
            float bestSq = maxDistance * maxDistance;
            foreach (Transform t in list)
            {
                if (t == null || !t.gameObject.activeInHierarchy) continue;
                float d = (t.position - position).sqrMagnitude;
                if (d < bestSq)
                {
                    bestSq = d;
                    best = t;
                }
            }
            return best;
        }

        private int ReadTier(BusinessProperty b)
        {
            if (TierField == null) return -1;
            var tier = TierField.GetValue(b) as Unity.Netcode.NetworkVariable<int>;
            return tier != null ? tier.Value : -1;
        }

        private void UpdateProgression(PlayerController player)
        {
            var save = Gabagool.Save.SaveManager.Instance;
            if (save != null)
            {
                string status = save.LastStatus ?? "";
                if (save.IsBusy || (status != _progressSaveStatus && status.StartsWith("Loaded", StringComparison.Ordinal)))
                    _progressMuteUntil = Time.unscaledTime + 2f;
                _progressSaveStatus = status;
            }

            int owned = 0;
            int total = 0;
            bool leveled = false;
            foreach (BusinessProperty b in BusinessProperty.All)
            {
                if (b == null || !b.IsSpawned) continue;
                total++;
                bool mine = b.OwnerCompanyId.Value == player.CompanyId.Value;
                if (mine) owned++;
                if (TierField != null)
                {
                    int tier = ReadTier(b);
                    if (_tiers.TryGetValue(b, out int previous) && mine && tier > previous)
                        leveled = true;
                    _tiers[b] = tier;
                }
            }

            bool audible = Time.unscaledTime >= _progressMuteUntil;
            if (audible && _ownedCount >= 0)
            {
                // The first purchase is celebrated by the purchase sound.
                if (owned >= 2 && owned > _ownedCount) leveled = true;
                if (leveled) Sting("level_up_sting");
                if (total >= 2 && owned >= total && _ownedCount < total)
                    Sting("mission_complete_sting");
            }
            _ownedCount = owned;

            if (Gabagool.Progression.ProgressionQuery.TryGetLocal(out var progress))
            {
                if (audible && _lastPlayerLevel > 0 && progress.Level > _lastPlayerLevel)
                    Sting("level_up_sting");
                _lastPlayerLevel = progress.Level;
            }

            var quest = Gabagool.Story.Cast.StoryCastQuestDirector.Instance;
            if (quest != null)
            {
                int beat = quest.BeatIndex;
                if (audible && _lastQuestBeat >= 0 && beat > _lastQuestBeat)
                    NotifyMissionComplete();
                _lastQuestBeat = beat;
            }
        }

        private int _lastPlayerLevel = -1;
        private int _lastQuestBeat = -1;

        private void UpdatePack2()
        {
            float now = Time.unscaledTime;
            if (_music != null && !_music.stopAfterFade)
            {
                float target = now < _stingDuckUntil ? 0.65f : 1f;
                _music.targetFade = target;
                _music.fadeSpeed = 1.5f;
            }

            if (now < _nextPack2 || _mode != Mode.Play) return;
            _nextPack2 = now + 0.25f;
            PlayerController player = PlayerController.LocalPlayer;
            if (player == null) return;
            Vector3 pos = player.transform.position;
            UpdateProgression(player);

            if (_casino.Count > 0 && _casino[0].source != null)
            {
                Vector3 casino = _casino[0].source.transform.position + Vector3.left * 3f;
                if (_crowd == null || _crowd.source == null || !_sounds.Contains(_crowd))
                    _crowd = Loop("casino_crowd_ambience_loop", 0.22f, casino, 6f, 28f);
                else
                    _crowd.source.transform.position = casino;
            }

            if (now >= _nextCrosswalk && !_localIndoors)
            {
                Transform crossing = Nearest(_crossings, pos, 18f);
                if (crossing != null)
                {
                    Vector3 at = crossing.position;
                    var renderer = crossing.GetComponentInChildren<Renderer>();
                    if (renderer != null) at = renderer.bounds.center;
                    at.y = pos.y + 1f;
                    OneShot("crosswalk_beep", 0.22f, Bus.Ambience, at);
                    _nextCrosswalk = now + UnityEngine.Random.Range(9f, 14f);
                }
            }

            Transform pelican = Nearest(_pelicans, pos, 22f);
            if (pelican != null)
            {
                Vector3 at = pelican.position;
                var renderer = pelican.GetComponentInChildren<Renderer>();
                if (renderer != null) at = renderer.bounds.center;
                else at += Vector3.up;
                if (_grill == null || _grill.source == null || !_sounds.Contains(_grill) || _grill.stopAfterFade)
                    _grill = Loop("grill_sizzle_loop", 0.30f, at, 3f, 22f);
                else
                    _grill.source.transform.position = at;

                if (now >= _nextPelican)
                {
                    string[] sounds = { "pelican_squawk", "fridge_door_open", "fridge_door_close" };
                    OneShot(sounds[_pelicanSequence % sounds.Length], 0.32f, Bus.Ambience, at);
                    _nextPelican = now + (_pelicanSequence % sounds.Length == 1 ? 2.5f :
                                          UnityEngine.Random.Range(7f, 12f));
                    _pelicanSequence++;
                }
            }
            else if (_grill != null)
            {
                FadeOut(_grill, 1f);
                _grill = null;
            }
        }

        private IEnumerator CheckPack2(PlayerController player)
        {
            Debug.Log("[GabagoolAudioCheck] Pack2 world crossings=" + _crossings.Count +
                      " pelicans=" + _pelicans.Count + " mixerGroups=" + _mixerGroups.Count);
            if (_crossings.Count > 0)
            {
                Transform nearest = Nearest(_crossings, player.transform.position, 100000f);
                if (nearest != null)
                {
                    Vector3 at = nearest.position;
                    var renderer = nearest.GetComponentInChildren<Renderer>();
                    if (renderer != null) at = renderer.bounds.center;
                    MovePlayer(player, new Vector3(at.x, Mathf.Max(0.2f, nearest.position.y), at.z));
                    _nextCrosswalk = 0f;
                    yield return new WaitForSecondsRealtime(1f);
                    Dump("crosswalk");
                }
            }

            PlayerController local = PlayerController.LocalPlayer;
            if (local != null)
            {
                _nextIncome = 0f;
                NotifyIncome(local.CompanyId.Value);
            }
            Sting("level_up_sting");
            Sting("mission_complete_sting");

            // Use a temporary test location only to verify the Pelican Meals audio path.
            bool realPelican = _pelicans.Count > 0;
            GameObject temporary = null;
            if (!realPelican)
            {
                temporary = new GameObject("PelicanMeals_AudioTest");
                temporary.transform.position = player.transform.position;
                _pelicans.Add(temporary.transform);
            }
            else
            {
                Transform p = Nearest(_pelicans, player.transform.position, 100000f);
                if (p != null) MovePlayer(player, p.position);
            }
            _nextPelican = 0f;
            yield return new WaitForSecondsRealtime(1f);
            Dump(realPelican ? "pelican" : "pelican test location");
            if (temporary != null)
            {
                _pelicans.Remove(temporary.transform);
                Destroy(temporary);
            }
            yield return new WaitForSecondsRealtime(1f);

            int total = 0, routed = 0;
            foreach (Sound s in _sounds)
            {
                if (s.source == null) continue;
                total++;
                if (s.source.outputAudioMixerGroup != null) routed++;
            }
            CharacterAudioRuntime characters = CharacterAudioRuntime.Instance;
            if (characters != null)
            {
                AudioSource[] sources = characters.GetComponentsInChildren<AudioSource>(true);
                int characterRouted = 0;
                foreach (AudioSource source in sources)
                    if (source.outputAudioMixerGroup != null && source.outputAudioMixerGroup == MixerGroup(Bus.Sfx))
                        characterRouted++;
                AudioManager legacy = AudioManager.Instance;
                Debug.Log("[GabagoolAudioCheck] Character audio routed " + characterRouted + "/" + sources.Length +
                          " characterSfxGain=" + characters.SfxGain.ToString("0.00") +
                          " linkedSfxGroup=" + (legacy != null && legacy.sfxGroup == MixerGroup(Bus.Sfx)) +
                          " playerCharacterFootsteps=" +
                          (player != null && player.GetComponent<CharacterFootsteps>() != null));
            }
            Debug.Log("[GabagoolAudioCheck] Mixer routing " + routed + "/" + total +
                      " master=" + GameSettings.MasterVolume.ToString("0.00") +
                      " music=" + GameSettings.MusicVolume.ToString("0.00") +
                      " sfx=" + GameSettings.SfxVolume.ToString("0.00") +
                      " listener=" + AudioListener.volume.ToString("0.00") +
                      " migration=" + PlayerPrefs.GetInt("Gabagool.QuietVolumeDefaults.v1", 0));
        }

    }
}
