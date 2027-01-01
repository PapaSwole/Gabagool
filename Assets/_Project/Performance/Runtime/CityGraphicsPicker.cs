using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.City;

namespace Gabagool.Performance
{
    /// <summary>
    /// Self-installing graphics picker shown after Host or Join.
    /// Does not edit Kota's menu scripts or Block01_Play.
    /// </summary>
    public class CityGraphicsPicker : MonoBehaviour
    {
        public const string DontAskKey = "Gabagool.CityQualityDontAsk";

        private static CityGraphicsPicker _instance;

        private bool _open;
        private bool _shownForSession;
        private bool _dontAsk;
        private bool _hookedNetwork;
        private CursorLockMode _savedLock;
        private bool _savedCursorVisible;
        private Rect _window = new Rect(0f, 0f, 420f, 340f);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            if (_instance != null)
                return;

            var go = new GameObject("CityGraphicsPicker");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<CityGraphicsPicker>();
        }

        private void Awake()
        {
            if (_instance != null && _instance != this)
            {
                Destroy(gameObject);
                return;
            }

            _instance = this;
            _dontAsk = PlayerPrefs.GetInt(DontAskKey, 0) == 1;
            _window.x = (Screen.width - _window.width) * 0.5f;
            _window.y = (Screen.height - _window.height) * 0.5f;
        }

        private void Update()
        {
            HookNetworkIfNeeded();
            PollNetworkStart();

            if (WasTogglePressed())
            {
                if (_open)
                    Close(applyCurrent: false);
                else
                    Open();
            }
        }

        private void OnGUI()
        {
            if (!_open)
                return;

            _window = GUI.ModalWindow(0x47414241, _window, DrawWindow, "Graphics");
        }

        public void Open()
        {
            if (_open)
                return;

            _open = true;
            _savedLock = Cursor.lockState;
            _savedCursorVisible = Cursor.visible;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
        }

        public void Close(bool applyCurrent)
        {
            if (!_open)
                return;

            if (applyCurrent)
                CityQualityPresets.Apply(CityQualityPresets.Current);

            _open = false;
            Cursor.lockState = _savedLock;
            Cursor.visible = _savedCursorVisible;
        }

        private void DrawWindow(int id)
        {
            GUILayout.Space(8f);
            GUILayout.Label("Choose a graphics tier. F10 reopens this panel.");
            GUILayout.Space(8f);

            DrawTierButton("Potato", "Playable lowest cost: 0.65 scale, no shadows/post, short stream radius.", CityQualityTier.Potato);
            DrawTierButton("Low", "Short shadows, lighter textures, 256 m streaming.", CityQualityTier.Low);
            DrawTierButton("Medium", "Balanced city view, 320 m streaming.", CityQualityTier.Medium);
            DrawTierButton("High", "Full Fremont lighting and 384 m streaming.", CityQualityTier.High);

            GUILayout.Space(8f);
            bool nextDontAsk = GUILayout.Toggle(_dontAsk, "Don't ask again");
            if (nextDontAsk != _dontAsk)
            {
                _dontAsk = nextDontAsk;
                PlayerPrefs.SetInt(DontAskKey, _dontAsk ? 1 : 0);
                PlayerPrefs.Save();
            }

            if (GUILayout.Button("Close", GUILayout.Height(28f)))
                Close(applyCurrent: false);

            GUI.DragWindow(new Rect(0f, 0f, 10000f, 24f));
        }

        private void DrawTierButton(string label, string hint, CityQualityTier tier)
        {
            string caption = CityQualityPresets.Current == tier ? label + "  (current)" : label;
            if (GUILayout.Button(caption, GUILayout.Height(30f)))
            {
                CityQualityPresets.Apply(tier);
                Close(applyCurrent: false);
            }
            GUILayout.Label(hint);
        }

        private void HookNetworkIfNeeded()
        {
            if (_hookedNetwork)
                return;

            NetworkManager network = NetworkManager.Singleton;
            if (network == null)
                return;

            network.OnClientStarted += HandleNetworkStarted;
            network.OnServerStarted += HandleNetworkStarted;
            _hookedNetwork = true;
        }

        private void PollNetworkStart()
        {
            if (_shownForSession)
                return;

            NetworkManager network = NetworkManager.Singleton;
            if (network == null)
                return;
            if (!network.IsClient && !network.IsServer && !network.IsHost)
                return;

            HandleNetworkStarted();
        }

        private void HandleNetworkStarted()
        {
            if (_shownForSession)
                return;

            _shownForSession = true;
            CityQualityPresets.ApplySaved();
            if (_dontAsk)
                return;

            Open();
        }

        private static bool WasTogglePressed()
        {
            Keyboard keyboard = Keyboard.current;
            return keyboard != null && keyboard.f10Key.wasPressedThisFrame;
        }

        private void OnDestroy()
        {
            NetworkManager network = NetworkManager.Singleton;
            if (network != null && _hookedNetwork)
            {
                network.OnClientStarted -= HandleNetworkStarted;
                network.OnServerStarted -= HandleNetworkStarted;
            }

            if (_instance == this)
                _instance = null;
        }
    }
}
