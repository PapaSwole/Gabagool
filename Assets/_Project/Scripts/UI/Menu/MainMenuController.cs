using System;
using System.Collections;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using Gabagool.Core;
using Gabagool.Networking;

namespace Gabagool.UI
{
    public class MainMenuController : MonoBehaviour
    {
        private Canvas _canvas;
        private RectTransform _homeRoot;
        private RectTransform _hostRoot;
        private RectTransform _joinRoot;
        private Text _status;
        private Text _steamStatus;
        private InputField _lobbyIdInput;
        private InputField _ipInput;
        private SettingsPanel _settings;
        private Button _hostSteamButton;
        private Button _joinSteamButton;
        private bool _busy;
        internal bool IsBusy => _busy;
        private Button _hostButton;
        private Button _quitButton;
        private RectTransform _quitConfirmRoot;
        private Button _quitCancelButton;

        private void Awake()
        {
            GameFlow.MarkProductFlow();
            GameSettings.EnsureLoaded();
            RestoreMenuInput();
        }

        /// <summary>
        /// The main menu must always be clickable: free and show the cursor, make sure the
        /// EventSystem and its UI input module are enabled, and never leave the full-screen
        /// quit confirmation (added in 0e90150c6) covering the menu.
        /// </summary>
        private void RestoreMenuInput()
        {
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;

            var es = EventSystem.current;
            if (es != null)
            {
                if (!es.enabled) es.enabled = true;
                var module = es.currentInputModule != null ? es.currentInputModule : es.GetComponent<UnityEngine.EventSystems.BaseInputModule>();
                if (module != null && !module.enabled) module.enabled = true;
            }

            if (_quitConfirmRoot != null && _quitConfirmRoot.gameObject.activeSelf)
                _quitConfirmRoot.gameObject.SetActive(false);
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnMenuSceneLoaded;
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnMenuSceneLoaded;
        }

        private void OnMenuSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (GameFlow.IsMainMenuScene(scene) && mode == LoadSceneMode.Single)
                RestoreMenuInput();
        }

        private void Start()
        {
            BuildUi();
            ShowHome();
            RefreshSteamUi();
            TryAdoptSteamPersonaName();
            StartCoroutine(HandleCommandLineWhenReady());
        }

        private void Update()
        {
            RefreshSteamUi();

            var net = GabagoolNetworkController.Instance;
            if (net != null && _status != null && !_settings.IsOpen)
            {
                if (_busy)
                    _status.text = net.StatusMessage;
            }

            if (!_busy && net != null && net.IsSessionActive && GameFlow.IsMainMenuScene(SceneManager.GetActiveScene()))
            {
                // Steam overlay invites can start a client session while the menu is open.
                if (NetworkManager.Singleton != null && NetworkManager.Singleton.IsClient && !NetworkManager.Singleton.IsServer)
                {
                    _busy = true;
                    _status.text = "Connected. Waiting for the host to enter the city...";
                }
            }
        }

        private IEnumerator HandleCommandLineWhenReady()
        {
            yield return null;
            yield return null;

            string[] args = Environment.GetCommandLineArgs();
            bool autoHost = false;
            bool autoClient = false;
            bool forceDirect = false;
            string clientIp = GameConfig.DefaultAddress;

            for (int i = 0; i < args.Length; i++)
            {
                string arg = args[i];
                if (string.Equals(arg, "-direct", StringComparison.OrdinalIgnoreCase))
                    forceDirect = true;
                else if (string.Equals(arg, "-host", StringComparison.OrdinalIgnoreCase))
                    autoHost = true;
                else if (string.Equals(arg, "-client", StringComparison.OrdinalIgnoreCase))
                {
                    autoClient = true;
                    if (i + 1 < args.Length && !args[i + 1].StartsWith("-"))
                    {
                        clientIp = args[i + 1];
                        i++;
                    }
                }
            }

            if (autoHost)
            {
                if (forceDirect)
                    StartDirectHost();
                else
                    StartAutoHost();
            }
            else if (autoClient)
            {
                StartDirectJoin(clientIp);
            }
        }

        private void BuildUi()
        {
            _canvas = VegasUi.CreateCanvas("MainMenuCanvas", 20);

            VegasUi.CreatePanel(_canvas.transform, "Backdrop", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, new Color(0.04f, 0.03f, 0.05f, 1f));

            var glow = VegasUi.CreatePanel(_canvas.transform, "GoldGlow", new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0f, -8f), Vector2.zero, VegasUi.Gold);
            glow.GetComponent<Image>().raycastTarget = false;

            var title = VegasUi.CreateText(_canvas.transform, "Title", "GABAGOOL", 72, VegasUi.Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            title.rectTransform.anchorMin = new Vector2(0.5f, 1f);
            title.rectTransform.anchorMax = new Vector2(0.5f, 1f);
            title.rectTransform.pivot = new Vector2(0.5f, 1f);
            title.rectTransform.sizeDelta = new Vector2(800f, 90f);
            title.rectTransform.anchoredPosition = new Vector2(0f, -48f);

            var subtitle = VegasUi.CreateText(_canvas.transform, "Subtitle", "LAS VEGAS  ·  4-PLAYER BUSINESS EMPIRE", 20, VegasUi.Muted, TextAnchor.MiddleCenter);
            subtitle.rectTransform.anchorMin = new Vector2(0.5f, 1f);
            subtitle.rectTransform.anchorMax = new Vector2(0.5f, 1f);
            subtitle.rectTransform.pivot = new Vector2(0.5f, 1f);
            subtitle.rectTransform.sizeDelta = new Vector2(900f, 32f);
            subtitle.rectTransform.anchoredPosition = new Vector2(0f, -132f);

            _homeRoot = BuildColumn("HomeColumn");
            _hostRoot = BuildColumn("HostColumn");
            _joinRoot = BuildColumn("JoinColumn");

            _hostButton = VegasUi.CreateButton(_homeRoot, "Host", "HOST", ShowHost);
            VegasUi.CreateButton(_homeRoot, "Join", "JOIN", ShowJoin);
            VegasUi.CreateButton(_homeRoot, "Settings", "SETTINGS", () => _settings.Show());
            _quitButton = VegasUi.CreateButton(_homeRoot, "Quit", "QUIT", ShowQuitConfirm, VegasUi.Danger);
            // Quit can never be reached by keyboard/gamepad navigation, so a stray
            // Submit (Enter, Space, gamepad A) can never land on it.
            var quitNav = _quitButton.navigation;
            quitNav.mode = Navigation.Mode.None;
            _quitButton.navigation = quitNav;

            BuildQuitConfirm();

            _hostSteamButton = VegasUi.CreateButton(_hostRoot, "HostSteam", "HOST STEAM LOBBY", StartSteamHost);
            VegasUi.CreateButton(_hostRoot, "HostDirect", "HOST DIRECT IP", StartDirectHost);
            VegasUi.CreateButton(_hostRoot, "HostBack", "BACK", ShowHome);

            _lobbyIdInput = VegasUi.CreateInput(_joinRoot, "LobbyId", "Steam Lobby ID", string.Empty);
            _joinSteamButton = VegasUi.CreateButton(_joinRoot, "JoinSteam", "JOIN STEAM LOBBY", StartSteamJoin);
            _ipInput = VegasUi.CreateInput(_joinRoot, "HostIp", "Host IP", GameConfig.DefaultAddress);
            VegasUi.CreateButton(_joinRoot, "JoinDirect", "JOIN DIRECT IP", () => StartDirectJoin(_ipInput.text));
            VegasUi.CreateButton(_joinRoot, "JoinBack", "BACK", ShowHome);

            _steamStatus = VegasUi.CreateText(_canvas.transform, "SteamStatus", string.Empty, 16, VegasUi.Muted, TextAnchor.MiddleCenter);
            _steamStatus.rectTransform.anchorMin = new Vector2(0.5f, 0f);
            _steamStatus.rectTransform.anchorMax = new Vector2(0.5f, 0f);
            _steamStatus.rectTransform.pivot = new Vector2(0.5f, 0f);
            _steamStatus.rectTransform.sizeDelta = new Vector2(900f, 28f);
            _steamStatus.rectTransform.anchoredPosition = new Vector2(0f, 56f);

            _status = VegasUi.CreateText(_canvas.transform, "Status", "Press F1 for the debug lobby HUD.", 16, VegasUi.Cream, TextAnchor.MiddleCenter);
            _status.rectTransform.anchorMin = new Vector2(0.5f, 0f);
            _status.rectTransform.anchorMax = new Vector2(0.5f, 0f);
            _status.rectTransform.pivot = new Vector2(0.5f, 0f);
            _status.rectTransform.sizeDelta = new Vector2(1000f, 28f);
            _status.rectTransform.anchoredPosition = new Vector2(0f, 28f);

            var hint = VegasUi.CreateText(_canvas.transform, "Hint", "F1  debug HUD     ·     Steam friends can also join from the overlay invite", 14, VegasUi.Muted, TextAnchor.MiddleCenter);
            hint.rectTransform.anchorMin = new Vector2(0.5f, 0f);
            hint.rectTransform.anchorMax = new Vector2(0.5f, 0f);
            hint.rectTransform.pivot = new Vector2(0.5f, 0f);
            hint.rectTransform.sizeDelta = new Vector2(1100f, 24f);
            hint.rectTransform.anchoredPosition = new Vector2(0f, 8f);

            _settings = gameObject.AddComponent<SettingsPanel>();
            _settings.Build(_canvas.transform);
        }

        private RectTransform BuildColumn(string name)
        {
            var column = VegasUi.CreatePanel(
                _canvas.transform,
                name,
                new Vector2(0.5f, 0.5f),
                new Vector2(0.5f, 0.5f),
                new Vector2(-220f, -230f),
                new Vector2(220f, 150f),
                Color.clear);
            column.GetComponent<Image>().raycastTarget = false;
            VegasUi.AddVerticalLayout(column, 0, 12f);
            return column;
        }

        private void ShowHome()
        {
            _busy = false;
            SetColumn(_homeRoot);
            SelectDefault(_hostButton);
            _status.text = "Press F1 for the debug lobby HUD.";
        }

        private void ShowHost()
        {
            SetColumn(_hostRoot);
            SelectDefault(_hostSteamButton != null && _hostSteamButton.interactable ? _hostSteamButton : FindButton(_hostRoot, "HostDirect"));
            _status.text = "Host a Steam friends lobby or a Direct IP session.";
        }

        private void ShowJoin()
        {
            SetColumn(_joinRoot);
            SelectDefault(FindButton(_joinRoot, "JoinDirect"));
            _status.text = "Join with a Steam Lobby ID or the host's IP address.";
        }

        private void SetColumn(RectTransform visible)
        {
            _homeRoot.gameObject.SetActive(visible == _homeRoot);
            _hostRoot.gameObject.SetActive(visible == _hostRoot);
            _joinRoot.gameObject.SetActive(visible == _joinRoot);
        }

        private void TryAdoptSteamPersonaName()
        {
            if (PlayerPrefs.HasKey(GameSettings.PrefDisplayName))
                return;
            if (SteamBootstrap.Instance == null || !SteamBootstrap.Instance.IsInitialized)
                return;
            if (string.IsNullOrWhiteSpace(SteamBootstrap.Instance.SteamPersonaName))
                return;

            GameSettings.SetDisplayName(SteamBootstrap.Instance.SteamPersonaName);
        }

        private void RefreshSteamUi()
        {
            var net = GabagoolNetworkController.Instance;
            bool steamReady = net != null && net.IsSteamAvailable;
            if (_hostSteamButton != null)
                _hostSteamButton.interactable = steamReady && !_busy;
            if (_joinSteamButton != null)
                _joinSteamButton.interactable = steamReady && !_busy;

            if (_steamStatus == null)
                return;

            if (SteamBootstrap.Instance != null)
                _steamStatus.text = "Steam: " + SteamBootstrap.Instance.LastSteamStatus;
            else
                _steamStatus.text = "Steam: component not found — Direct IP still works.";
        }

        private void StartAutoHost()
        {
            var net = RequireNetwork();
            if (net == null) return;

            if (net.IsSteamAvailable)
                StartSteamHost();
            else
                StartDirectHost();
        }

        private void StartSteamHost()
        {
            var net = RequireNetwork();
            if (net == null) return;
            if (!EnsurePlaySceneAvailable()) return;

            net.useSteam = true;
            _busy = true;
            _status.text = "Starting Steam host...";
            if (!net.StartSteamHostSession())
            {
                _busy = false;
                _status.text = net.StatusMessage;
                return;
            }

            StartCoroutine(LoadPlaySceneAfterHostStarts());
        }

        private void StartDirectHost()
        {
            var net = RequireNetwork();
            if (net == null) return;
            if (!EnsurePlaySceneAvailable()) return;

            net.useSteam = false;
            _busy = true;
            _status.text = "Starting Direct IP host...";
            if (!net.StartHostSession())
            {
                _busy = false;
                _status.text = net.StatusMessage;
                return;
            }

            StartCoroutine(LoadPlaySceneAfterHostStarts());
        }

        private void StartSteamJoin()
        {
            var net = RequireNetwork();
            if (net == null) return;
            if (!EnsurePlaySceneAvailable()) return;

            net.useSteam = true;
            _busy = true;
            _status.text = "Joining Steam lobby...";
            net.JoinSteamLobby(_lobbyIdInput != null ? _lobbyIdInput.text : string.Empty);
            StartCoroutine(WaitForClientSceneSync());
        }

        private void StartDirectJoin(string ip)
        {
            var net = RequireNetwork();
            if (net == null) return;
            if (!EnsurePlaySceneAvailable()) return;

            net.useSteam = false;
            _busy = true;
            _status.text = "Connecting over Direct IP...";
            if (!net.StartClientSession(ip))
            {
                _busy = false;
                _status.text = net.StatusMessage;
                return;
            }

            StartCoroutine(WaitForClientSceneSync());
        }

        private IEnumerator LoadPlaySceneAfterHostStarts()
        {
            float timeout = Time.realtimeSinceStartup + 8f;
            while (Time.realtimeSinceStartup < timeout)
            {
                var nm = NetworkManager.Singleton;
                if (nm != null && nm.IsServer && nm.IsListening)
                    break;
                yield return null;
            }

            var server = NetworkManager.Singleton;
            if (server == null || !server.IsServer)
            {
                _busy = false;
                _status.text = "Host started, but NetworkManager is not ready to load the city.";
                yield break;
            }

            _status.text = "Loading Block01_Play...";
            GameFlow.LoadPlaySceneFromMenu();
        }

        private IEnumerator WaitForClientSceneSync()
        {
            float timeout = Time.realtimeSinceStartup + 20f;
            while (Time.realtimeSinceStartup < timeout)
            {
                var nm = NetworkManager.Singleton;
                if (nm != null && nm.IsConnectedClient)
                {
                    _status.text = "Connected. Entering the city...";
                    yield break;
                }

                var net = GabagoolNetworkController.Instance;
                if (net != null && !string.IsNullOrEmpty(net.StatusMessage) &&
                    (net.StatusMessage.IndexOf("Invalid", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     net.StatusMessage.IndexOf("not running", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     net.StatusMessage.IndexOf("Failed", StringComparison.OrdinalIgnoreCase) >= 0))
                {
                    _busy = false;
                    _status.text = net.StatusMessage;
                    yield break;
                }

                yield return null;
            }

            _busy = false;
            var current = GabagoolNetworkController.Instance;
            _status.text = current != null ? current.StatusMessage : "Join timed out.";
        }

        private GabagoolNetworkController RequireNetwork()
        {
            var net = GabagoolNetworkController.Instance;
            if (net == null)
            {
                _status.text = "Network controller missing. Rebuild the Main Menu scene.";
                return null;
            }
            return net;
        }

        private bool EnsurePlaySceneAvailable()
        {
            if (GameFlow.CanLoadPlayScene())
                return true;

            _status.text = "Block01_Play is not in Build Settings. Run Gabagool > Build Block01 Play Scene.";
            return false;
        }

        private static Button FindButton(RectTransform root, string name)
        {
            if (root == null) return null;
            Transform t = root.Find(name);
            return t != null ? t.GetComponent<Button>() : null;
        }

        private static void SelectDefault(Button button)
        {
            if (EventSystem.current == null || button == null || !button.gameObject.activeInHierarchy)
                return;
            EventSystem.current.SetSelectedGameObject(button.gameObject);
        }

        private void BuildQuitConfirm()
        {
            _quitConfirmRoot = VegasUi.CreatePanel(_canvas.transform, "QuitConfirm", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, new Color(0f, 0f, 0f, 0.75f));
            var card = VegasUi.CreatePanel(_quitConfirmRoot, "Card", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-260f, -130f), new Vector2(260f, 130f), new Color(0.08f, 0.06f, 0.07f, 1f));
            VegasUi.AddVerticalLayout(card, 18, 12f);
            var question = VegasUi.CreateText(card, "Question", "Quit Gabagool?", 30, VegasUi.Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            VegasUi.SetHeight(question, 60f);
            var yes = VegasUi.CreateButton(card, "QuitYes", "YES, QUIT", QuitGame, VegasUi.Danger);
            _quitCancelButton = VegasUi.CreateButton(card, "QuitNo", "CANCEL", HideQuitConfirm);
            _quitConfirmRoot.gameObject.SetActive(false);
        }

        private bool QuitConfirmOpen
        {
            get { return _quitConfirmRoot != null && _quitConfirmRoot.gameObject.activeSelf; }
        }

        private void ShowQuitConfirm()
        {
            if (_quitConfirmRoot == null) return;
            _quitConfirmRoot.gameObject.SetActive(true);
            _quitConfirmRoot.SetAsLastSibling();
            SelectDefault(_quitCancelButton);
            Debug.Log("[Gabagool] Quit requested from the menu; waiting for confirmation.");
        }

        private void HideQuitConfirm()
        {
            if (_quitConfirmRoot == null) return;
            _quitConfirmRoot.gameObject.SetActive(false);
            SelectDefault(_hostButton);
        }

        private void LateUpdate()
        {
            // Keep a sensible default selection: Host on the home screen, Cancel on the
            // quit prompt. Never let Quit itself become the selected (Submit-able) button.
            if (EventSystem.current == null || _homeRoot == null)
                return;
            if (_settings != null && _settings.IsOpen)
                return;
            GameObject selected = EventSystem.current.currentSelectedGameObject;
            bool bad = selected == null || !selected.activeInHierarchy || (_quitButton != null && selected == _quitButton.gameObject);
            if (QuitConfirmOpen)
            {
                if (bad || !selected.transform.IsChildOf(_quitConfirmRoot))
                    SelectDefault(_quitCancelButton);
                var kb = Keyboard.current;
                if (kb != null && kb.escapeKey.wasPressedThisFrame)
                    HideQuitConfirm();
                return;
            }
            if (bad && _homeRoot.gameObject.activeSelf)
                SelectDefault(_hostButton);
        }

        private static void QuitGame()
        {
            Debug.Log("[Gabagool] Quit confirmed from the main menu.");
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}
