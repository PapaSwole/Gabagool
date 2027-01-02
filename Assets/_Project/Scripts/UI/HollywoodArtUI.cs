using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gabagool.Core;
using Gabagool.Networking;
using Gabagool.Player;

namespace Gabagool.UI
{
    public class HollywoodArtUI : MonoBehaviour
    {
        private const string ArtRoot = "GabagoolArtUI/";
        private static readonly string[] LoadingImages =
        {
            "loading_vegas_night",
            "loading_fremont_street",
            "loading_casino_floor"
        };

        private static HollywoodArtUI _instance;
        private MainMenuController _menu;
        private Canvas _menuCanvas;
        private RectTransform _logo;
        private RectTransform _menuCard;
        private Canvas _loadingCanvas;
        private Text _loadingText;
        private bool _loading;
        private bool _finished;
        private float _started;
        private int _readyFrames;

        public static bool IsLoading => _instance != null && _instance._loading;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (_instance != null) return;
            var go = new GameObject("HollywoodArtUI");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<HollywoodArtUI>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (GameFlow.IsMainMenuScene(scene) && mode == LoadSceneMode.Single)
            {
                HideLoading();
                _finished = false;
                _menu = null;
                _menuCanvas = null;
            }
            else if (GameFlow.IsPlayScene(scene))
            {
                BeginLoading();
            }
        }

        private void LateUpdate()
        {
            Scene active = SceneManager.GetActiveScene();
            bool inMenu = GameFlow.IsMainMenuScene(active);
            bool inPlay = Loaded(GameFlow.PlaySceneName) || Loaded(GameFlow.SandboxSceneName);

            if (inMenu)
            {
                if (_menu == null)
                    _menu = FindFirstObjectByType<MainMenuController>();
                if (_menu != null)
                {
                    EnsureMenuArt();
                    if (_menu.IsBusy && !_loading && !_finished)
                        BeginLoading();
                }
            }
            else if (inPlay && !_loading && !_finished)
            {
                BeginLoading();
            }

            if (_loading)
                UpdateLoading(inMenu, inPlay);
        }

        private static bool Loaded(string name)
        {
            Scene s = SceneManager.GetSceneByName(name);
            return s.IsValid() && s.isLoaded;
        }

        private void EnsureMenuArt()
        {
            if (_menuCanvas != null)
            {
                LayoutMenu();
                return;
            }

            GameObject canvasObject = GameObject.Find("MainMenuCanvas");
            if (canvasObject == null) return;
            Canvas canvas = canvasObject.GetComponent<Canvas>();
            if (canvas == null) return;

            Texture2D background = Resources.Load<Texture2D>(ArtRoot + "menu_background_1920x1080");
            Texture2D logo = Resources.Load<Texture2D>(ArtRoot + "logo");
            if (background == null || logo == null) return;

            Transform root = canvas.transform;
            Transform backdrop = root.Find("Backdrop");
            Transform bg = CreateCover(backdrop != null ? backdrop : root, background);
            if (backdrop == null) bg.SetAsFirstSibling();
            else bg.SetAsLastSibling();

            var title = root.Find("Title");
            if (title != null) title.gameObject.SetActive(false);

            _menuCard = VegasUi.CreatePanel(root, "ArtMenuCard", new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                Vector2.zero, Vector2.zero, new Color(0.04f, 0.02f, 0.09f, 1f));
            _menuCard.GetComponent<Image>().raycastTarget = false;
            Transform home = root.Find("HomeColumn");
            if (home != null) _menuCard.SetSiblingIndex(home.GetSiblingIndex());

            RectTransform footer = VegasUi.CreatePanel(root, "ArtFooter", new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(-600f, 0f), new Vector2(600f, 90f), new Color(0.04f, 0.02f, 0.09f, 1f));
            footer.GetComponent<Image>().raycastTarget = false;
            Transform steam = root.Find("SteamStatus");
            if (steam != null) footer.SetSiblingIndex(steam.GetSiblingIndex());

            var logoObject = new GameObject("ArtLogo", typeof(RectTransform), typeof(CanvasRenderer), typeof(RawImage));
            _logo = logoObject.GetComponent<RectTransform>();
            _logo.SetParent(root, false);
            _logo.anchorMin = _logo.anchorMax = new Vector2(0.5f, 1f);
            _logo.pivot = new Vector2(0.5f, 1f);
            var raw = logoObject.GetComponent<RawImage>();
            raw.texture = logo;
            raw.raycastTarget = false;
            _logo.SetSiblingIndex(Mathf.Min(2, root.childCount - 1));

            foreach (string name in new[] { "Subtitle", "SteamStatus", "Status", "Hint" })
            {
                Transform t = root.Find(name);
                if (t == null) continue;
                Text text = t.GetComponent<Text>();
                if (text != null)
                {
                    text.color = VegasUi.Cream;
                    var shadow = t.gameObject.AddComponent<Outline>();
                    shadow.effectColor = new Color(0f, 0f, 0f, 0.95f);
                    shadow.effectDistance = new Vector2(2f, -2f);
                }
            }

            Transform subtitle = root.Find("Subtitle");
            if (subtitle != null)
            {
                RectTransform backing = VegasUi.CreatePanel(root, "ArtSubtitleBacking",
                    new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), Vector2.zero, Vector2.zero,
                    new Color(0.04f, 0.02f, 0.09f, 1f));
                backing.GetComponent<Image>().raycastTarget = false;
                backing.SetSiblingIndex(subtitle.GetSiblingIndex());
            }

            foreach (Button button in root.GetComponentsInChildren<Button>(true))
            {
                Text label = button.GetComponentInChildren<Text>(true);
                if (label != null)
                {
                    label.color = Color.white;
                    label.fontStyle = FontStyle.Bold;
                }
            }

            _menuCanvas = canvas;
            LayoutMenu();
            Debug.Log("[GabagoolArt] Main menu background and logo applied.");
        }

        private void LayoutMenu()
        {
            var canvasRect = (RectTransform)_menuCanvas.transform;
            float h = canvasRect.rect.height;
            float w = canvasRect.rect.width;
            if (h <= 0f || w <= 0f) return;

            Transform root = _menuCanvas.transform;
            Transform active = null;
            foreach (string name in new[] { "HomeColumn", "HostColumn", "JoinColumn" })
            {
                Transform column = root.Find(name);
                if (column != null && column.gameObject.activeSelf) active = column;
            }

            float logoHeight = Mathf.Min(h * 0.36f, 390f);
            RawImage raw = _logo.GetComponent<RawImage>();
            float aspect = (float)raw.texture.width / raw.texture.height;
            if (logoHeight * aspect > w * 0.9f) logoHeight = w * 0.9f / aspect;
            _logo.anchoredPosition = new Vector2(0f, -12f);
            _logo.sizeDelta = new Vector2(logoHeight * aspect, logoHeight);

            float subtitleTop = 14f + logoHeight;
            SetTop((RectTransform)root.Find("Subtitle"), subtitleTop, 620f, 34f);
            SetTop((RectTransform)root.Find("ArtSubtitleBacking"), subtitleTop, 620f, 34f);

            float columnsTop = subtitleTop + 64f;
            foreach (string name in new[] { "HomeColumn", "HostColumn", "JoinColumn" })
            {
                var column = (RectTransform)root.Find(name);
                if (column == null) continue;
                column.anchorMin = column.anchorMax = new Vector2(0.5f, 1f);
                column.pivot = new Vector2(0.5f, 1f);
                float count = column.childCount;
                SetTop(column, columnsTop, 460f, count * 52f + Mathf.Max(0f, count - 1f) * 12f);
            }

            float items = active != null ? active.childCount : 4;
            float height = items * 52f + Mathf.Max(0f, items - 1f) * 12f;
            SetTop(_menuCard, columnsTop - 20f, 508f, height + 40f);
        }

        private static void SetTop(RectTransform rect, float top, float width, float height)
        {
            if (rect == null) return;
            rect.anchorMin = rect.anchorMax = new Vector2(0.5f, 1f);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.anchoredPosition = new Vector2(0f, -top);
            rect.sizeDelta = new Vector2(width, height);
        }

        private static Transform CreateCover(Transform parent, Texture2D texture)
        {
            var mask = new GameObject("ArtBackgroundCover", typeof(RectTransform), typeof(RectMask2D));
            var maskRect = mask.GetComponent<RectTransform>();
            maskRect.SetParent(parent, false);
            maskRect.anchorMin = Vector2.zero;
            maskRect.anchorMax = Vector2.one;
            maskRect.offsetMin = maskRect.offsetMax = Vector2.zero;

            var go = new GameObject("ArtBackground", typeof(RectTransform), typeof(CanvasRenderer), typeof(RawImage), typeof(AspectRatioFitter));
            go.transform.SetParent(maskRect, false);
            var image = go.GetComponent<RawImage>();
            image.texture = texture;
            image.raycastTarget = false;
            var fitter = go.GetComponent<AspectRatioFitter>();
            fitter.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
            fitter.aspectRatio = (float)texture.width / texture.height;
            return maskRect;
        }

        private void BeginLoading()
        {
            if (_loading || _finished) return;

            // Use an independent random source so gameplay random sequences stay unchanged.
            int index = new System.Random(System.Guid.NewGuid().GetHashCode()).Next(LoadingImages.Length);
            Texture2D texture = Resources.Load<Texture2D>(ArtRoot + LoadingImages[index]);
            Texture2D logo = Resources.Load<Texture2D>(ArtRoot + "logo");
            if (texture == null) return;

            _loadingCanvas = VegasUi.CreateCanvas("ArtLoadingCanvas", 30000);
            DontDestroyOnLoad(_loadingCanvas.gameObject);
            RectTransform bg = VegasUi.CreatePanel(_loadingCanvas.transform, "Backdrop", Vector2.zero, Vector2.one,
                Vector2.zero, Vector2.zero, Color.black);
            CreateCover(bg, texture);

            if (logo != null)
            {
                var logoObject = new GameObject("Logo", typeof(RectTransform), typeof(CanvasRenderer), typeof(RawImage));
                var rect = logoObject.GetComponent<RectTransform>();
                rect.SetParent(_loadingCanvas.transform, false);
                SetTop(rect, 28f, 170f * logo.width / logo.height, 170f);
                var image = logoObject.GetComponent<RawImage>();
                image.texture = logo;
                image.raycastTarget = false;
            }

            RectTransform bar = VegasUi.CreatePanel(_loadingCanvas.transform, "ProgressPanel",
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(-420f, 42f), new Vector2(420f, 126f), new Color(0.04f, 0.02f, 0.09f, 1f));
            bar.GetComponent<Image>().raycastTarget = false;
            _loadingText = VegasUi.CreateText(bar, "Progress", "Connecting...", 30, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);

            string tip = Gabagool.Writing.TextDB.RandomTip(string.Empty);
            if (!string.IsNullOrEmpty(tip))
            {
                RectTransform tipPanel = VegasUi.CreatePanel(_loadingCanvas.transform, "LoadingTipPanel",
                    new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                    new Vector2(-520f, 136f), new Vector2(520f, 196f), new Color(0.04f, 0.02f, 0.09f, 0.88f));
                tipPanel.GetComponent<Image>().raycastTarget = false;
                Text tipText = VegasUi.CreateText(tipPanel, "LoadingTip", "Tip: " + tip, 24, Color.white,
                    TextAnchor.MiddleCenter, FontStyle.Normal);
                tipText.resizeTextForBestFit = true;
                tipText.resizeTextMinSize = 16;
                tipText.resizeTextMaxSize = 24;
                tipText.raycastTarget = false;
            }
            _loading = true;
            _started = Time.realtimeSinceStartup;
            _readyFrames = 0;
            Debug.Log("[GabagoolArt] Loading screen shown: " + LoadingImages[index]);
        }

        private void UpdateLoading(bool inMenu, bool inPlay)
        {
            float elapsed = Time.realtimeSinceStartup - _started;
            PlayerController player = PlayerController.LocalPlayer;
            bool spawned = player != null && player.IsSpawned;

            string message;
            int percent;
            NetworkManager nm = NetworkManager.Singleton;

            if (inMenu)
            {
                if (_menu != null && !_menu.IsBusy && elapsed > 0.5f)
                {
                    HideLoading();
                    return;
                }
                if (nm != null && (nm.IsServer || nm.IsConnectedClient))
                {
                    message = "Loading the city";
                    percent = 25;
                }
                else
                {
                    message = "Connecting";
                    percent = 10;
                }
            }
            else if (!inPlay)
            {
                message = "Loading the city";
                percent = 25;
            }
            else
            {
                bool city = CityPlayFlow.ShouldLoadCity();
                bool district = Loaded(CityPlayFlow.DistrictSceneName);
                bool cityDone = !city || CityPlayFlow.CityReady ||
                    (elapsed > 2f && !CityPlayFlow.HoldPlayers && spawned);

                if (city && !district)
                {
                    message = "Loading the city";
                    percent = 40;
                }
                else if (!cityDone)
                {
                    message = "Streaming the streets";
                    percent = Mathf.Min(80, 60 + Mathf.FloorToInt(elapsed));
                }
                else
                {
                    message = "Spawning your character";
                    percent = 90;
                }

                if (cityDone && spawned)
                {
                    _readyFrames++;
                    message = "Ready";
                    percent = 100;
                    if (_readyFrames >= 3)
                    {
                        HideLoading();
                        _finished = true;
                        Debug.Log("[GabagoolArt] Loading screen hidden; local player spawned.");
                        return;
                    }
                }
                else
                {
                    _readyFrames = 0;
                }
            }

            if (inPlay && nm != null && !nm.IsListening && !nm.IsClient && elapsed > 3f)
            {
                var net = GabagoolNetworkController.Instance;
                if (net != null && !net.IsSessionActive && !spawned && elapsed > 10f)
                {
                    HideLoading();
                    _finished = true;
                    return;
                }
            }

            if (elapsed > 120f)
            {
                Debug.LogWarning("[GabagoolArt] Loading screen timed out.");
                HideLoading();
                _finished = true;
                return;
            }

            string dots = percent == 100 ? "" : new string('.', 1 + Mathf.FloorToInt(Time.unscaledTime * 2f) % 3);
            if (_loadingText != null)
                _loadingText.text = message + dots + "   " + percent + "%";
        }

        private void HideLoading()
        {
            if (_loadingCanvas != null)
            {
                _loadingCanvas.gameObject.SetActive(false);
                Destroy(_loadingCanvas.gameObject);
            }
            _loadingCanvas = null;
            _loadingText = null;
            _loading = false;
            _readyFrames = 0;
        }
    }
}
