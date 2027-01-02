using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Gabagool.UI
{
    /// <summary>
    /// Applies the premium Vegas pause-menu skin by GameObject name.
    /// Runs only when a pause canvas/controller is present. Does not change pause logic.
    /// </summary>
    public sealed class PauseMenuSkinApplier : MonoBehaviour
    {
        private static readonly string[] CanvasNames =
        {
            "PauseMenuCanvas", "PauseCanvas", "PauseMenu"
        };

        private static readonly string[] BackdropNames =
        {
            "PauseBackdrop", "Backdrop", "Dimmer", "PauseDimmer"
        };

        private static readonly string[] CardNames =
        {
            "PauseCard", "MainCard", "PausePanel", "PauseRoot"
        };

        private static readonly string[] ConfirmNames =
        {
            "ConfirmLeaveCard", "ConfirmCard", "QuitConfirm", "ConfirmQuit"
        };

        private static readonly string[] SettingsNames =
        {
            "SettingsPanel", "PauseSettings"
        };

        private static PauseMenuSkinApplier _instance;

        private Canvas _canvas;
        private RectTransform _backdrop;
        private RectTransform _card;
        private RectTransform _confirm;
        private RectTransform _settings;
        private CanvasGroup _backdropGroup;
        private CanvasGroup _cardGroup;
        private CanvasGroup _confirmGroup;
        private CanvasGroup _settingsGroup;
        private RawImage _blurImage;
        private RenderTexture _blurRt;
        private bool _bound;
        private bool _wasOpen;
        private bool _closing;
        private float _closeT;
        private float _openT;
        private bool _settingsWasOpen;
        private bool _confirmWasOpen;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null)
                return;

            var go = new GameObject("PauseMenuSkinApplier");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<PauseMenuSkinApplier>();
        }

        private void OnDestroy()
        {
            ReleaseBlur();
            if (_instance == this)
                _instance = null;
        }

        private void LateUpdate()
        {
            if (!_bound)
                TryBind();
            if (!_bound)
                return;

            bool open = IsPauseOpen();
            if (open && !_wasOpen)
                BeginOpen();
            else if (!open && _wasOpen)
                BeginClose();

            TickMotion(open);
            TickPanels();
            _wasOpen = open;
        }

        private void TryBind()
        {
            if (PauseMenuController.Instance == null && FindCanvas() == null)
                return;
            if (!PauseMenuSkinLibrary.Ready)
                return;

            _canvas = FindCanvas();
            if (_canvas == null)
                return;

            Transform root = _canvas.transform;
            _backdrop = FindNamed(root, BackdropNames);
            _card = FindNamed(root, CardNames);
            _confirm = FindNamed(root, ConfirmNames);
            _settings = FindNamed(root, SettingsNames);

            if (_backdrop == null && _card == null)
                return;

            ApplySkin();
            _bound = true;
            Debug.Log("[Gabagool][UI] PauseMenuSkin applied.");
        }

        private Canvas FindCanvas()
        {
            for (int i = 0; i < CanvasNames.Length; i++)
            {
                GameObject go = GameObject.Find(CanvasNames[i]);
                if (go != null)
                {
                    Canvas canvas = go.GetComponent<Canvas>();
                    if (canvas != null)
                        return canvas;
                }
            }

            return null;
        }

        private void ApplySkin()
        {
            if (_backdrop != null)
            {
                Image dim = _backdrop.GetComponent<Image>();
                if (dim != null)
                {
                    dim.color = PauseMenuSkinLibrary.Ink;
                    dim.raycastTarget = true;
                }

                EnsureBlurLayer();
                EnsureVignette();
                _backdropGroup = EnsureGroup(_backdrop.gameObject);
            }

            SkinCard(_card, enlarge: true);
            SkinCard(_confirm, enlarge: false);
            if (_settings != null)
            {
                Image dim = _settings.GetComponent<Image>();
                if (dim != null)
                    dim.color = new Color(0.03f, 0.02f, 0.04f, 0.78f);
                RectTransform settingsCard = FindDeep(_settings, "Card") as RectTransform;
                SkinCard(settingsCard, enlarge: false);
                _settingsGroup = EnsureGroup(_settings.gameObject);
            }

            SkinNamedChrome(_canvas.transform);
            SkinAllButtons(_canvas.transform);
            SkinAllText(_canvas.transform);
        }

        private void SkinCard(RectTransform card, bool enlarge)
        {
            if (card == null)
                return;

            if (enlarge && card.anchorMin == card.anchorMax)
            {
                float width = card.offsetMax.x - card.offsetMin.x;
                if (width > 1f && width < 520f)
                {
                    card.offsetMin = new Vector2(-280f, -340f);
                    card.offsetMax = new Vector2(280f, 340f);
                }
            }

            Image image = card.GetComponent<Image>();
            if (image != null && PauseMenuSkinLibrary.Velvet != null)
            {
                image.sprite = PauseMenuSkinLibrary.Velvet;
                image.type = Image.Type.Tiled;
                image.color = Color.white;
                image.pixelsPerUnitMultiplier = 1.15f;
            }

            EnsureLeatherWash(card);
            EnsureFrame(card);
            EnsureHeader(card);

            Transform rule = card.Find("GoldRule");
            if (rule != null)
            {
                Image ruleImage = rule.GetComponent<Image>();
                if (ruleImage != null && PauseMenuSkinLibrary.Rule != null)
                {
                    ruleImage.sprite = PauseMenuSkinLibrary.Rule;
                    ruleImage.type = Image.Type.Sliced;
                    ruleImage.color = Color.white;
                    ruleImage.raycastTarget = false;
                }
            }

            EnsureGroup(card.gameObject);
        }

        private void SkinNamedChrome(Transform root)
        {
            string[] headers = { "Header", "PauseHeader", "StatsHeader" };
            for (int i = 0; i < headers.Length; i++)
            {
                Transform header = FindDeep(root, headers[i]);
                if (header == null)
                    continue;
                Image image = header.GetComponent<Image>();
                if (image != null && PauseMenuSkinLibrary.Header != null)
                {
                    image.sprite = PauseMenuSkinLibrary.Header;
                    image.type = Image.Type.Sliced;
                    image.color = Color.white;
                }
                EnsureIcon(header, "header");
            }

            string[] sections =
            {
                "Map", "MapPanel", "BusinessList", "Businesses", "Players", "PlayerList",
                "Controls", "ControlsPanel", "SaveLoad", "Objective", "Cash", "NetWorth"
            };
            for (int i = 0; i < sections.Length; i++)
            {
                Transform section = FindDeep(root, sections[i]);
                if (section == null)
                    continue;
                string key = PauseMenuSkinLibrary.IconKeyForName(sections[i]);
                EnsureIcon(section, key);
            }
        }

        private void SkinAllButtons(Transform root)
        {
            Button[] buttons = root.GetComponentsInChildren<Button>(true);
            for (int i = 0; i < buttons.Length; i++)
            {
                Button button = buttons[i];
                if (button == null)
                    continue;

                Image image = button.GetComponent<Image>();
                bool danger = IsDanger(button.gameObject.name);
                if (image != null)
                {
                    Sprite sprite = danger ? PauseMenuSkinLibrary.Danger : PauseMenuSkinLibrary.Button;
                    if (sprite != null)
                    {
                        image.sprite = sprite;
                        image.type = Image.Type.Sliced;
                        image.color = Color.white;
                    }
                }

                var colors = button.colors;
                colors.normalColor = Color.white;
                colors.highlightedColor = Color.white;
                colors.pressedColor = Color.white;
                colors.selectedColor = Color.white;
                colors.disabledColor = new Color(1f, 1f, 1f, 0.55f);
                colors.fadeDuration = 0.08f;
                button.colors = colors;
                button.transition = Selectable.Transition.None;

                if (button.GetComponent<PauseMenuSkinButtonFx>() == null)
                {
                    var fx = button.gameObject.AddComponent<PauseMenuSkinButtonFx>();
                    fx.Danger = danger;
                }

                string key = PauseMenuSkinLibrary.IconKeyForName(button.gameObject.name);
                if (key != null)
                    EnsureButtonIcon(button.transform, key);
            }
        }

        private void SkinAllText(Transform root)
        {
            Text[] labels = root.GetComponentsInChildren<Text>(true);
            for (int i = 0; i < labels.Length; i++)
            {
                Text text = labels[i];
                if (text == null)
                    continue;

                bool title = IsTitle(text.gameObject.name) || IsTitle(text.text);
                Font font = title ? PauseMenuSkinLibrary.Display : (text.fontStyle == FontStyle.Bold ? PauseMenuSkinLibrary.UiBold : PauseMenuSkinLibrary.Ui);
                if (font != null)
                    text.font = font;

                if (title)
                {
                    text.color = PauseMenuSkinLibrary.Gold;
                    text.fontStyle = FontStyle.Bold;
                    if (text.fontSize < 30)
                        text.fontSize = 32;
                }
            }

            if (_card != null && _card.Find("SkinSubtitle") == null)
            {
                Transform title = _card.Find("Title");
                var go = new GameObject("SkinSubtitle", typeof(RectTransform), typeof(CanvasRenderer), typeof(Text), typeof(LayoutElement));
                var rect = go.GetComponent<RectTransform>();
                rect.SetParent(_card, false);
                rect.sizeDelta = new Vector2(0f, 22f);
                if (title != null)
                    rect.SetSiblingIndex(title.GetSiblingIndex() + 1);
                var text = go.GetComponent<Text>();
                text.font = PauseMenuSkinLibrary.Ui != null ? PauseMenuSkinLibrary.Ui : text.font;
                text.fontSize = 16;
                text.alignment = TextAnchor.MiddleCenter;
                text.color = PauseMenuSkinLibrary.Muted;
                text.text = "HIGH ROLLER  ·  LAS VEGAS";
                text.raycastTarget = false;
                var layout = go.GetComponent<LayoutElement>();
                layout.minHeight = 22f;
                layout.preferredHeight = 22f;
            }
        }

        private void EnsureButtonIcon(Transform button, string key)
        {
            if (button.Find("SkinIcon") != null)
                return;
            Sprite sprite = PauseMenuSkinLibrary.Icon(key);
            if (sprite == null)
                return;

            var go = new GameObject("SkinIcon", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(button, false);
            rect.anchorMin = new Vector2(0f, 0.5f);
            rect.anchorMax = new Vector2(0f, 0.5f);
            rect.pivot = new Vector2(0f, 0.5f);
            rect.sizeDelta = new Vector2(28f, 28f);
            rect.anchoredPosition = new Vector2(16f, 0f);
            var image = go.GetComponent<Image>();
            image.sprite = sprite;
            image.preserveAspect = true;
            image.raycastTarget = false;
            image.color = Color.white;

            Transform label = button.Find("Label");
            if (label != null)
            {
                var labelRect = label as RectTransform;
                if (labelRect != null)
                    labelRect.offsetMin = new Vector2(44f, labelRect.offsetMin.y);
            }
        }

        private void EnsureIcon(Transform parent, string key)
        {
            if (parent == null || string.IsNullOrEmpty(key) || parent.Find("SkinIcon") != null)
                return;
            Sprite sprite = PauseMenuSkinLibrary.Icon(key);
            if (sprite == null)
                return;

            var go = new GameObject("SkinIcon", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(0f, 1f);
            rect.pivot = new Vector2(0f, 1f);
            rect.sizeDelta = new Vector2(28f, 28f);
            rect.anchoredPosition = new Vector2(10f, -10f);
            var image = go.GetComponent<Image>();
            image.sprite = sprite;
            image.preserveAspect = true;
            image.raycastTarget = false;
        }

        private void EnsureFrame(RectTransform card)
        {
            if (card.Find("SkinFrame") != null || PauseMenuSkinLibrary.Frame == null)
                return;

            var go = new GameObject("SkinFrame", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(card, false);
            rect.SetAsLastSibling();
            Stretch(rect, -10f, -10f);
            var image = go.GetComponent<Image>();
            image.sprite = PauseMenuSkinLibrary.Frame;
            image.type = Image.Type.Sliced;
            image.color = Color.white;
            image.raycastTarget = false;
            var ignore = go.AddComponent<LayoutElement>();
            ignore.ignoreLayout = true;
        }

        private void EnsureHeader(RectTransform card)
        {
            if (card.Find("SkinHeaderBar") != null || PauseMenuSkinLibrary.Header == null)
                return;

            var go = new GameObject("SkinHeaderBar", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(LayoutElement));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(card, false);
            rect.SetAsFirstSibling();
            var image = go.GetComponent<Image>();
            image.sprite = PauseMenuSkinLibrary.Header;
            image.type = Image.Type.Sliced;
            image.color = Color.white;
            image.raycastTarget = false;
            var layout = go.GetComponent<LayoutElement>();
            layout.ignoreLayout = true;
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(1f, 1f);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.offsetMin = new Vector2(18f, -18f);
            rect.offsetMax = new Vector2(-18f, -8f);
        }

        private void EnsureLeatherWash(RectTransform card)
        {
            if (card.Find("SkinLeather") != null || PauseMenuSkinLibrary.Leather == null)
                return;

            var go = new GameObject("SkinLeather", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(LayoutElement));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(card, false);
            rect.SetAsFirstSibling();
            Stretch(rect);
            var image = go.GetComponent<Image>();
            image.sprite = PauseMenuSkinLibrary.Leather;
            image.type = Image.Type.Tiled;
            image.color = new Color(1f, 1f, 1f, 0.28f);
            image.raycastTarget = false;
            go.GetComponent<LayoutElement>().ignoreLayout = true;
        }

        private void EnsureVignette()
        {
            if (_backdrop == null || _backdrop.Find("SkinVignette") != null || PauseMenuSkinLibrary.Vignette == null)
                return;

            var go = new GameObject("SkinVignette", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(_backdrop, false);
            rect.SetAsFirstSibling();
            Stretch(rect);
            var image = go.GetComponent<Image>();
            image.sprite = PauseMenuSkinLibrary.Vignette;
            image.type = Image.Type.Simple;
            image.color = Color.white;
            image.raycastTarget = false;
        }

        private void EnsureBlurLayer()
        {
            if (_backdrop == null || _backdrop.Find("SkinBlur") != null)
                return;

            var go = new GameObject("SkinBlur", typeof(RectTransform), typeof(CanvasRenderer), typeof(RawImage));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(_backdrop, false);
            rect.SetAsFirstSibling();
            Stretch(rect);
            _blurImage = go.GetComponent<RawImage>();
            _blurImage.color = new Color(1f, 1f, 1f, 0.92f);
            _blurImage.raycastTarget = false;
            _blurImage.enabled = false;
        }

        private void BeginOpen()
        {
            _closing = false;
            _openT = 0f;
            CaptureBlur();
            if (_backdrop != null && !_backdrop.gameObject.activeSelf)
                _backdrop.gameObject.SetActive(true);
            if (_backdropGroup != null)
            {
                _backdropGroup.alpha = 0f;
                _backdropGroup.blocksRaycasts = true;
            }
            if (_card != null)
            {
                _cardGroup = EnsureGroup(_card.gameObject);
                _card.localScale = new Vector3(0.94f, 0.94f, 1f);
            }
        }

        private void BeginClose()
        {
            _closing = true;
            _closeT = 0f;
            if (_backdrop != null)
            {
                _backdrop.gameObject.SetActive(true);
                _backdropGroup = EnsureGroup(_backdrop.gameObject);
                _backdropGroup.blocksRaycasts = false;
                _backdropGroup.interactable = false;
            }
        }

        private void TickMotion(bool open)
        {
            float dt = Time.unscaledDeltaTime;
            if (open)
            {
                _openT = Mathf.Min(1f, _openT + dt / 0.22f);
                float e = Smooth(_openT);
                if (_backdropGroup != null)
                    _backdropGroup.alpha = e;
                if (_card != null)
                {
                    float s = Mathf.Lerp(0.94f, 1f, e);
                    _card.localScale = new Vector3(s, s, 1f);
                    if (_cardGroup != null)
                        _cardGroup.alpha = e;
                }
            }
            else if (_closing)
            {
                _closeT = Mathf.Min(1f, _closeT + dt / 0.16f);
                float e = 1f - Smooth(_closeT);
                if (_backdropGroup != null)
                    _backdropGroup.alpha = e;
                if (_card != null)
                {
                    float s = Mathf.Lerp(1f, 0.96f, Smooth(_closeT));
                    _card.localScale = new Vector3(s, s, 1f);
                }
                if (_closeT >= 1f)
                {
                    _closing = false;
                    if (_backdrop != null)
                        _backdrop.gameObject.SetActive(false);
                    if (_backdropGroup != null)
                    {
                        _backdropGroup.alpha = 1f;
                        _backdropGroup.blocksRaycasts = true;
                        _backdropGroup.interactable = true;
                    }
                    if (_card != null)
                        _card.localScale = Vector3.one;
                    if (_blurImage != null)
                        _blurImage.enabled = false;
                }
            }
        }

        private void TickPanels()
        {
            bool settingsOpen = _settings != null && _settings.gameObject.activeSelf;
            if (settingsOpen && !_settingsWasOpen && _settingsGroup != null)
                _settingsGroup.alpha = 0f;
            if (settingsOpen && _settingsGroup != null)
                _settingsGroup.alpha = Mathf.MoveTowards(_settingsGroup.alpha, 1f, Time.unscaledDeltaTime / 0.18f);
            _settingsWasOpen = settingsOpen;

            bool confirmOpen = _confirm != null && _confirm.gameObject.activeSelf;
            if (confirmOpen && !_confirmWasOpen)
            {
                _confirmGroup = EnsureGroup(_confirm.gameObject);
                _confirmGroup.alpha = 0f;
                _confirm.localScale = new Vector3(0.96f, 0.96f, 1f);
            }
            if (confirmOpen && _confirmGroup != null)
            {
                _confirmGroup.alpha = Mathf.MoveTowards(_confirmGroup.alpha, 1f, Time.unscaledDeltaTime / 0.16f);
                float s = Mathf.Lerp(_confirm.localScale.x, 1f, 1f - Mathf.Exp(-Time.unscaledDeltaTime * 14f));
                _confirm.localScale = new Vector3(s, s, 1f);
            }
            _confirmWasOpen = confirmOpen;

            // Richer pause menus may swap named tab panels; fade whichever panel just appeared.
            FadeActiveTab("MapPanel");
            FadeActiveTab("BusinessList");
            FadeActiveTab("Players");
            FadeActiveTab("ControlsPanel");
            FadeActiveTab("SaveLoad");
        }

        private readonly Dictionary<string, bool> _tabWasActive = new Dictionary<string, bool>();

        private void FadeActiveTab(string name)
        {
            if (_canvas == null)
                return;
            Transform tab = FindDeep(_canvas.transform, name);
            if (tab == null)
                return;

            bool active = tab.gameObject.activeSelf;
            bool was;
            _tabWasActive.TryGetValue(name, out was);
            CanvasGroup group = EnsureGroup(tab.gameObject);
            if (active && !was)
                group.alpha = 0f;
            if (active)
                group.alpha = Mathf.MoveTowards(group.alpha, 1f, Time.unscaledDeltaTime / 0.16f);
            _tabWasActive[name] = active;
        }

        private void CaptureBlur()
        {
            Camera cam = Camera.main;
            if (cam == null || _blurImage == null)
                return;

            int srcW = Mathf.Max(64, Screen.width);
            int srcH = Mathf.Max(64, Screen.height);
            RenderTexture src = RenderTexture.GetTemporary(srcW, srcH, 16, RenderTextureFormat.ARGB32);
            RenderTexture prev = cam.targetTexture;
            try
            {
                cam.targetTexture = src;
                cam.Render();
            }
            catch (System.Exception)
            {
                cam.targetTexture = prev;
                RenderTexture.ReleaseTemporary(src);
                return;
            }
            cam.targetTexture = prev;

            int w = Mathf.Max(32, srcW / 4);
            int h = Mathf.Max(32, srcH / 4);
            RenderTexture a = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32);
            a.filterMode = FilterMode.Bilinear;
            Graphics.Blit(src, a);
            RenderTexture.ReleaseTemporary(src);

            for (int i = 0; i < 3; i++)
            {
                int nw = Mathf.Max(16, w / 2);
                int nh = Mathf.Max(16, h / 2);
                RenderTexture b = RenderTexture.GetTemporary(nw, nh, 0, RenderTextureFormat.ARGB32);
                b.filterMode = FilterMode.Bilinear;
                Graphics.Blit(a, b);
                RenderTexture.ReleaseTemporary(a);
                a = b;
                w = nw;
                h = nh;
            }

            if (_blurRt == null || _blurRt.width != srcW || _blurRt.height != srcH)
            {
                ReleaseBlur();
                _blurRt = new RenderTexture(srcW, srcH, 0, RenderTextureFormat.ARGB32);
                _blurRt.filterMode = FilterMode.Bilinear;
                _blurRt.Create();
            }

            Graphics.Blit(a, _blurRt);
            RenderTexture.ReleaseTemporary(a);
            _blurImage.texture = _blurRt;
            _blurImage.enabled = true;
        }

        private void ReleaseBlur()
        {
            if (_blurRt != null)
            {
                _blurRt.Release();
                Destroy(_blurRt);
                _blurRt = null;
            }
        }

        private bool IsPauseOpen()
        {
            if (PauseMenuController.Instance != null)
                return PauseMenuController.Instance.IsOpen;
            return _backdrop != null && _backdrop.gameObject.activeSelf && !_closing;
        }

        private static bool IsDanger(string name)
        {
            if (string.IsNullOrEmpty(name))
                return false;
            string n = name.ToLowerInvariant();
            return n.Contains("mainmenu") || n.Contains("quit") || n.Contains("leave") || n.Contains("danger");
        }

        private static bool IsTitle(string value)
        {
            if (string.IsNullOrEmpty(value))
                return false;
            string n = value.Trim().ToLowerInvariant();
            return n == "title" || n == "confirmtitle" || n == "paused" || n == "settings" || n == "leave session?";
        }

        private static CanvasGroup EnsureGroup(GameObject go)
        {
            var group = go.GetComponent<CanvasGroup>();
            if (group == null)
                group = go.AddComponent<CanvasGroup>();
            return group;
        }

        private static RectTransform FindNamed(Transform root, string[] names)
        {
            for (int i = 0; i < names.Length; i++)
            {
                Transform found = FindDeep(root, names[i]);
                if (found != null)
                    return found as RectTransform;
            }
            return null;
        }

        private static Transform FindDeep(Transform root, string name)
        {
            if (root == null)
                return null;
            if (root.name == name)
                return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindDeep(root.GetChild(i), name);
                if (found != null)
                    return found;
            }
            return null;
        }

        private static void Stretch(RectTransform rect, float padX = 0f, float padY = 0f)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = new Vector2(padX, padY);
            rect.offsetMax = new Vector2(-padX, -padY);
        }

        private static float Smooth(float t)
        {
            t = Mathf.Clamp01(t);
            return t * t * (3f - 2f * t);
        }
    }
}
