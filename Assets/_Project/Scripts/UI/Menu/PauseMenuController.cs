using Unity.Netcode;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gabagool.Core;
using Gabagool.Networking;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.UI
{
    /// <summary>
    /// In-game Escape pause menu. Uses unscaled time so multiplayer simulation never freezes.
    /// Closing order on Esc: Phone (handled by PhoneRuntime) -> Settings -> Confirm -> Pause -> Open Pause.
    /// </summary>
    public sealed class PauseMenuController : MonoBehaviour
    {
        public static PauseMenuController Instance { get; private set; }

        public bool IsOpen => _open;

        private Canvas _canvas;
        private RectTransform _root;
        private RectTransform _mainCard;
        private RectTransform _confirmCard;
        private SettingsPanel _settings;
        private Button _saveButton;
        private Button _loadButton;
        private Text _statusLabel;
        private bool _open;
        private bool _confirmLeave;
        private CursorLockMode _savedLock = CursorLockMode.Locked;
        private bool _savedCursorVisible;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (Instance != null)
                return;

            var go = new GameObject("PauseMenuController");
            DontDestroyOnLoad(go);
            Instance = go.AddComponent<PauseMenuController>();
        }

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            SceneManager.sceneLoaded += OnSceneLoaded;
            BuildUi();
            CloseMenu(restoreCursor: false);
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            if (Instance == this)
                Instance = null;
            GameplayInputGate.SetPauseMenuOpen(false);
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (GameFlow.IsMainMenuScene(scene) && mode == LoadSceneMode.Single)
            {
                CloseMenu(restoreCursor: false);
                GameplayInputGate.ResetAll();
            }
        }

        private void Update()
        {
            bool inPlay = IsPlayContext();
            if (!inPlay)
            {
                if (_open)
                    CloseMenu(restoreCursor: false);
                return;
            }

            var kb = Keyboard.current;
            if (kb == null || !kb.escapeKey.wasPressedThisFrame)
                return;

            if (GameplayInputGate.EscapeConsumedThisFrame)
                return;

            // If Phone is open, PhoneRuntime closes it first.
            if (GameplayInputGate.IsPhoneOpen)
                return;

            GameplayInputGate.ConsumeEscapeThisFrame();

            if (!_open)
            {
                OpenMenu();
                return;
            }

            if (_settings != null && _settings.IsOpen)
            {
                _settings.Hide();
                return;
            }

            if (_confirmLeave)
            {
                ShowMainCard();
                return;
            }

            CloseMenu(restoreCursor: true);
        }

        public void OpenMenu()
        {
            if (_open || !IsPlayContext())
                return;

            EnsureEventSystem();

            _open = true;
            _confirmLeave = false;
            _savedLock = Cursor.lockState;
            _savedCursorVisible = Cursor.visible;

            GameplayInputGate.SetPauseMenuOpen(true);
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;

            if (_root != null)
                _root.gameObject.SetActive(true);
            ShowMainCard();
            RefreshHostControls();

            Debug.Log("[Gabagool][UI] PauseMenuOpened");
        }

        public void CloseMenu(bool restoreCursor)
        {
            bool wasOpen = _open;
            _open = false;
            _confirmLeave = false;
            GameplayInputGate.SetPauseMenuOpen(false);

            if (_settings != null && _settings.IsOpen)
                _settings.Hide();
            if (_root != null)
                _root.gameObject.SetActive(false);

            if (wasOpen && restoreCursor && IsPlayContext() && !GameplayInputGate.IsPhoneOpen)
            {
                Cursor.lockState = _savedLock == CursorLockMode.None ? CursorLockMode.Locked : _savedLock;
                Cursor.visible = Cursor.lockState != CursorLockMode.Locked;
            }

            if (wasOpen)
                Debug.Log("[Gabagool][UI] PauseMenuClosed");
        }

        private void BuildUi()
        {
            _canvas = VegasUi.CreateCanvas("PauseMenuCanvas", 80);
            DontDestroyOnLoad(_canvas.gameObject);

            _root = VegasUi.CreatePanel(
                _canvas.transform,
                "PauseBackdrop",
                Vector2.zero,
                Vector2.one,
                Vector2.zero,
                Vector2.zero,
                new Color(0.03f, 0.02f, 0.04f, 0.72f));

            _mainCard = VegasUi.CreatePanel(
                _root,
                "PauseCard",
                new Vector2(0.5f, 0.5f),
                new Vector2(0.5f, 0.5f),
                new Vector2(-240f, -260f),
                new Vector2(240f, 260f),
                VegasUi.Panel);

            var goldRule = VegasUi.CreatePanel(
                _mainCard,
                "GoldRule",
                new Vector2(0f, 1f),
                new Vector2(1f, 1f),
                new Vector2(0f, -6f),
                Vector2.zero,
                VegasUi.Gold);
            goldRule.GetComponent<Image>().raycastTarget = false;

            VegasUi.AddVerticalLayout(_mainCard, 24, 10f);

            var title = VegasUi.CreateText(_mainCard, "Title", "PAUSED", 34, VegasUi.Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            VegasUi.SetHeight(title, 44f);

            var resumeBtn = VegasUi.CreateButton(_mainCard, "Resume", "RESUME", () => CloseMenu(restoreCursor: true));
            VegasUi.SetHeight(resumeBtn, 48f);

            var settingsBtn = VegasUi.CreateButton(_mainCard, "Settings", "SETTINGS", () =>
            {
                if (_settings != null)
                    _settings.Show();
            });
            VegasUi.SetHeight(settingsBtn, 48f);

            _saveButton = VegasUi.CreateButton(_mainCard, "QuickSave", "QUICKSAVE (F5)", OnQuickSaveClicked);
            VegasUi.SetHeight(_saveButton, 46f);

            _loadButton = VegasUi.CreateButton(_mainCard, "QuickLoad", "QUICKLOAD (F9)", OnQuickLoadClicked);
            VegasUi.SetHeight(_loadButton, 46f);

            var menuBtn = VegasUi.CreateButton(_mainCard, "MainMenu", "RETURN TO MAIN MENU", ShowConfirmCard, VegasUi.Danger);
            VegasUi.SetHeight(menuBtn, 48f);

            _statusLabel = VegasUi.CreateText(_mainCard, "Status", "Press Esc to resume", 15, VegasUi.Muted, TextAnchor.MiddleCenter);
            VegasUi.SetHeight(_statusLabel, 28f);

            _confirmCard = VegasUi.CreatePanel(
                _root,
                "ConfirmLeaveCard",
                new Vector2(0.5f, 0.5f),
                new Vector2(0.5f, 0.5f),
                new Vector2(-240f, -150f),
                new Vector2(240f, 150f),
                VegasUi.Panel);
            VegasUi.AddVerticalLayout(_confirmCard, 24, 12f);

            var confirmTitle = VegasUi.CreateText(_confirmCard, "ConfirmTitle", "LEAVE SESSION?", 28, VegasUi.Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            VegasUi.SetHeight(confirmTitle, 40f);

            var confirmBody = VegasUi.CreateText(_confirmCard, "ConfirmBody", "Return to the main menu and disconnect from this session?", 17, VegasUi.Cream, TextAnchor.MiddleCenter);
            VegasUi.SetHeight(confirmBody, 56f);

            var confirmYes = VegasUi.CreateButton(_confirmCard, "ConfirmLeave", "YES, RETURN TO MENU", LeaveToMainMenu, VegasUi.Danger);
            VegasUi.SetHeight(confirmYes, 48f);

            var confirmNo = VegasUi.CreateButton(_confirmCard, "CancelLeave", "CANCEL", ShowMainCard);
            VegasUi.SetHeight(confirmNo, 48f);

            _settings = gameObject.AddComponent<SettingsPanel>();
            _settings.Build(_canvas.transform);
        }

        private void ShowMainCard()
        {
            _confirmLeave = false;
            if (_mainCard != null) _mainCard.gameObject.SetActive(true);
            if (_confirmCard != null) _confirmCard.gameObject.SetActive(false);
        }

        private void ShowConfirmCard()
        {
            _confirmLeave = true;
            if (_mainCard != null) _mainCard.gameObject.SetActive(false);
            if (_confirmCard != null) _confirmCard.gameObject.SetActive(true);
        }

        private void RefreshHostControls()
        {
            bool isHost = SaveManager.Instance != null && SaveManager.Instance.IsHostSessionActive;
            if (_saveButton != null) _saveButton.interactable = isHost;
            if (_loadButton != null) _loadButton.interactable = isHost;
            if (_statusLabel != null)
                _statusLabel.text = isHost ? "Host session active · Esc to resume" : "Connected as client · Esc to resume";
        }

        private void OnQuickSaveClicked()
        {
            if (SaveManager.Instance == null) return;
            bool ok = SaveManager.Instance.SaveQuicksave();
            if (_statusLabel != null)
                _statusLabel.text = ok ? "Session saved!" : SaveManager.Instance.LastStatus;
        }

        private void OnQuickLoadClicked()
        {
            if (SaveManager.Instance == null) return;
            bool ok = SaveManager.Instance.LoadMostRecent();
            if (_statusLabel != null)
                _statusLabel.text = ok ? "Loading latest save..." : SaveManager.Instance.LastStatus;
        }

        private void LeaveToMainMenu()
        {
            CloseMenu(restoreCursor: false);
            var net = GabagoolNetworkController.Instance;
            if (net != null)
                net.DisconnectSession();
            GameFlow.ReturnToMainMenu();
        }

        private static bool IsPlayContext()
        {
            Scene active = SceneManager.GetActiveScene();
            if (GameFlow.IsMainMenuScene(active))
                return false;
            return GameFlow.IsPlayScene(active) && PlayerController.LocalPlayer != null;
        }

        private static void EnsureEventSystem()
        {
            if (EventSystem.current != null)
                return;

            var es = new GameObject("EventSystem");
            es.AddComponent<EventSystem>();
            es.AddComponent<InputSystemUIInputModule>();
        }
    }
}
