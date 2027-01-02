using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Phone;
using Gabagool.Player;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Local-only tutorial runner. Each client owns its Uncle Sal, HUD, and step flags.
    /// </summary>
    public sealed class IntroTutorialDirector : MonoBehaviour
    {
        public static IntroTutorialDirector Instance { get; private set; }

        private readonly IntroTutorialHud _hud = new IntroTutorialHud();
        private readonly IntroTutorialSteps _steps = new IntroTutorialSteps();
        private IntroWorldMarkers _markers;
        private IntroMentorActor _mentor;
        private IntroStepId _step = IntroStepId.Greet;
        private bool _running;
        private bool _decided;
        private bool _continuePressed;
        private float _waitRestore;
        private float _creatorWait;
        private bool _sawCreatorOpen;
        private string _playerKey;
        private string _companyKey;

        private void Awake()
        {
            Instance = this;
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            IntroProgressStore.Changed += OnProgressChanged;
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            IntroProgressStore.Changed -= OnProgressChanged;
        }

        private void OnDestroy()
        {
            Teardown(keepHud: false);
            _steps.Dispose();
            if (Instance == this)
                Instance = null;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (GameFlow.IsMainMenuScene(scene) && mode == LoadSceneMode.Single)
            {
                Teardown(keepHud: true);
                _hud.SetVisible(false);
                _decided = false;
                _running = false;
                _sawCreatorOpen = false;
                _creatorWait = 0f;
                IntroProgressStore.ResetSession();
            }
        }

        private void Update()
        {
            if (IntroWorldLookup.IsMainMenu() || !IntroWorldLookup.IsPlayReady())
            {
                if (_running)
                    Teardown(keepHud: true);
                _hud.SetVisible(false);
                return;
            }

            PlayerController player = IntroWorldLookup.LocalPlayer();
            if (player == null || !player.IsSpawned)
                return;

            if (IntroWorldLookup.WorldHeld())
                return;

            if (IntroWorldLookup.CharacterCreatorOpen())
                _sawCreatorOpen = true;

            if (IntroWorldLookup.SessionOverlayOpen() || WaitingForCreator())
            {
                _hud.SetVisible(false);
                if (_markers != null)
                    _markers.Clear();
                if (_mentor != null)
                    _mentor.gameObject.SetActive(false);
                return;
            }

            if (_mentor != null && !_mentor.gameObject.activeSelf)
                _mentor.gameObject.SetActive(true);

            if (!_decided)
            {
                _waitRestore += Time.unscaledDeltaTime;
                if (_waitRestore < 1.6f && !IntroProgressStore.LoadedFromSave)
                    return;
                Decide(player);
                return;
            }

            if (!_running)
                return;

            HandleSkipHotkey();
            HandleContinueHotkey(player);

            _steps.Tick(_step, player, Time.deltaTime);
            if (_mentor != null)
                _mentor.Follow(player.transform);

            RefreshHud(player);
            RefreshMarker(player);

            bool continuePressed = _continuePressed;
            _continuePressed = false;
            if (_steps.IsComplete(_step, player, _mentor, continuePressed))
                Advance();
        }

        public void NotifyContinue()
        {
            _continuePressed = true;
        }

        public void NotifySkip()
        {
            if (!_running)
                return;
            Finish(skipped: true);
        }

        private void Decide(PlayerController player)
        {
            _decided = true;
            _playerKey = IntroWorldLookup.LocalPlayerKey();
            _companyKey = IntroWorldLookup.LocalCompanyKey();

            bool done = IntroProgressStore.IsComplete(_playerKey, _companyKey);
            bool fresh = IntroWorldLookup.SessionLooksFresh();
            if (IntroProgressStore.LoadedFromSave && done)
            {
                Debug.Log("[Gabagool][Intro] Tutorial already finished for " + _playerKey);
                return;
            }

            if (!fresh && done)
            {
                Debug.Log("[Gabagool][Intro] Tutorial already finished for " + _playerKey);
                return;
            }

            // Fresh sessions show the tour again, even if PlayerPrefs remembers an older run.
            Begin(player);
        }

        private void Begin(PlayerController player)
        {
            _running = true;
            _step = IntroStepId.Greet;
            _hud.Build(NotifyContinue, NotifySkip);

            if (_markers == null)
            {
                _markers = gameObject.GetComponent<IntroWorldMarkers>();
                if (_markers == null)
                    _markers = gameObject.AddComponent<IntroWorldMarkers>();
            }

            _markers.BindCanvas(_hud.Canvas);

            Vector3 plaza = IntroWorldLookup.PlazaAnchor();
            _mentor = IntroMentorActor.Spawn(player.transform.position, plaza);
            _mentor.Follow(player.transform);
            _steps.Begin(_step, player);
            RefreshHud(player);
            Debug.Log("[Gabagool][Intro] Uncle Sal started the Downtown Plaza tutorial.");
        }

        private void Advance()
        {
            _steps.End(_step);
            int next = (int)_step + 1;
            if (next >= (int)IntroStepId.Done)
            {
                Finish(skipped: false);
                return;
            }

            _step = (IntroStepId)next;
            PlayerController player = IntroWorldLookup.LocalPlayer();
            _steps.Begin(_step, player);
            RefreshHud(player);
        }

        private void Finish(bool skipped)
        {
            _playerKey = IntroWorldLookup.LocalPlayerKey();
            _companyKey = IntroWorldLookup.LocalCompanyKey();
            IntroProgressStore.MarkComplete(_playerKey, _companyKey, skipped);
            _running = false;
            Teardown(keepHud: true);
            _hud.SetVisible(false);
            Debug.Log("[Gabagool][Intro] Tutorial " + (skipped ? "skipped" : "finished") + " for " + _playerKey);
        }

        private void RefreshHud(PlayerController player)
        {
            int index = Mathf.Clamp((int)_step, 0, IntroTutorialSteps.Script.Length - 1);
            IntroStepCopy copy = IntroTutorialSteps.Script[index];
            string hint = copy.Hint;
            if (_step == IntroStepId.Greet)
                hint = IntroWorldLookup.NearMentor(player, _mentor != null ? _mentor.transform : null)
                    ? "Press E to talk to Uncle Sal. F8 skips the tour."
                    : "Walk up to Uncle Sal and press E. F8 skips the tour.";
            if (_step == IntroStepId.Save && IntroWorldLookup.IsHost())
                hint = "Press F5 to save this session.";
            else if (_steps.ShowContinue(_step) && _step != IntroStepId.Greet)
                hint = hint + "  Press E near Uncle Sal to continue.";
            if (PhoneHudGate.IsPhoneOpen)
                hint = hint + "  Phone is open — Esc closes it.";
            _hud.Show(copy.Body, hint, index, IntroTutorialIds.StepCount, _steps.ShowContinue(_step));
        }

        private void RefreshMarker(PlayerController player)
        {
            if (_markers == null)
                return;
            if (!_steps.UsesWorldMarker(_step))
            {
                _markers.Clear();
                return;
            }

            Vector3 target = _steps.MarkerFor(_step, player, _mentor);
            _markers.SetTarget(target, _steps.MarkerLabel(_step));
        }

        private void HandleSkipHotkey()
        {
            Keyboard kb = Keyboard.current;
            if (kb != null && kb.f8Key.wasPressedThisFrame)
                NotifySkip();
        }

        private void HandleContinueHotkey(PlayerController player)
        {
            if (!_steps.ShowContinue(_step))
                return;

            Keyboard kb = Keyboard.current;
            if (kb != null && (kb.enterKey.wasPressedThisFrame || kb.numpadEnterKey.wasPressedThisFrame))
                NotifyContinue();

            if (!IntroWorldLookup.TalkPressed())
                return;
            if (player != null && IntroWorldLookup.InteractKeyBusy(player.transform.position))
                return;
            if (_mentor != null && player != null && !IntroWorldLookup.NearMentor(player, _mentor.transform))
                return;
            NotifyContinue();
        }

        private bool WaitingForCreator()
        {
            if (_sawCreatorOpen)
                return false;

            NetworkManager network = NetworkManager.Singleton;
            bool networked = network != null && (network.IsListening || network.IsClient);
            if (!networked || CharacterCreatorMissing())
                return false;

            _creatorWait += Time.unscaledDeltaTime;
            return _creatorWait < 2.5f;
        }

        private static bool CharacterCreatorMissing()
        {
            return Gabagool.Characters.CharacterCreatorScreen.Instance == null;
        }

        private void OnProgressChanged()
        {
            if (!_running)
                return;
            _playerKey = IntroWorldLookup.LocalPlayerKey();
            _companyKey = IntroWorldLookup.LocalCompanyKey();
            if (IntroProgressStore.LoadedFromSave && IntroProgressStore.IsComplete(_playerKey, _companyKey))
            {
                _running = false;
                Teardown(keepHud: true);
                _hud.SetVisible(false);
            }
        }

        private void Teardown(bool keepHud)
        {
            _steps.End(_step);
            if (_markers != null)
                _markers.Clear();
            if (_mentor != null)
            {
                Destroy(_mentor.gameObject);
                _mentor = null;
            }

            if (!keepHud)
                _hud.DestroyHud();
        }
    }
}
