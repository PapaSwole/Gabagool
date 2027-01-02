using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using Gabagool.Core;

namespace Gabagool.UI
{
    public class SettingsPanel : MonoBehaviour
    {
        private RectTransform _root;
        private Text _resolutionLabel;
        private Text _fullscreenLabel;
        private Text _sensitivityLabel;
        private readonly List<Vector2Int> _resolutions = new List<Vector2Int>();
        private int _resolutionIndex;
        private int _fullscreenIndex;
        private Text _vsyncLabel;
        private Text _frameCapLabel;
        private readonly FullScreenMode[] _fullscreenModes =
        {
            FullScreenMode.FullScreenWindow,
            FullScreenMode.ExclusiveFullScreen,
            FullScreenMode.Windowed
        };

        public bool IsOpen => _root != null && _root.gameObject.activeSelf;

        public void Build(Transform canvas)
        {
            GameSettings.EnsureLoaded();
            CollectResolutions();

            _root = VegasUi.CreatePanel(canvas, "SettingsPanel", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, VegasUi.Backdrop);
            var card = VegasUi.CreatePanel(_root, "Card", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-340f, -450f), new Vector2(340f, 450f), VegasUi.Panel);
            var border = VegasUi.CreatePanel(card, "GoldRule", new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0f, -6f), Vector2.zero, VegasUi.Gold);
            border.GetComponent<Image>().raycastTarget = false;

            VegasUi.AddVerticalLayout(card, 28, 10f);

            var title = VegasUi.CreateText(card, "Title", "SETTINGS", 32, VegasUi.Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            VegasUi.SetHeight(title, 42f);

            AddNameRow(card);
            AddSliderRow(card, "Master Volume", GameSettings.MasterVolume, v => GameSettings.SetMasterVolume(v));
            AddSliderRow(card, "Music Volume", GameSettings.MusicVolume, v => GameSettings.SetMusicVolume(v));
            AddSliderRow(card, "SFX Volume", GameSettings.SfxVolume, v => GameSettings.SetSfxVolume(v));
            AddSensitivityRow(card);

            var invert = VegasUi.CreateToggle(card, "InvertY", "Invert Y look", GameSettings.InvertY);
            VegasUi.SetHeight(invert, 36f);
            invert.onValueChanged.AddListener(GameSettings.SetInvertY);

            var vegasCity = VegasUi.CreateToggle(card, "UseVegasCity", "Play streamed Vegas city", GameSettings.UseVegasCity);
            VegasUi.SetHeight(vegasCity, 36f);
            vegasCity.onValueChanged.AddListener(GameSettings.SetUseVegasCity);

            AddCycleRow(card, "Resolution", out _resolutionLabel, () => CycleResolution(-1), () => CycleResolution(1));
            AddCycleRow(card, "Display", out _fullscreenLabel, () => CycleFullscreen(-1), () => CycleFullscreen(1));
            RefreshResolutionLabel();
            RefreshFullscreenLabel();

            AddCycleRow(card, "VSync", out _vsyncLabel, ToggleVSync, ToggleVSync);
            AddCycleRow(card, "Frame Rate Cap", out _frameCapLabel, () => CycleFrameCap(-1), () => CycleFrameCap(1));
            RefreshDisplayOptionsLabels();

            var close = VegasUi.CreateButton(card, "Close", "BACK", Hide);
            VegasUi.SetHeight(close, 50f);

            Hide();
        }

        public void Show()
        {
            if (_root != null)
                _root.gameObject.SetActive(true);
        }

        public void Hide()
        {
            if (_root != null)
                _root.gameObject.SetActive(false);
        }

        private void AddNameRow(Transform parent)
        {
            var label = VegasUi.CreateText(parent, "NameLabel", "Display Name", 18, VegasUi.Muted, TextAnchor.MiddleLeft);
            VegasUi.SetHeight(label, 24f);
            var input = VegasUi.CreateInput(parent, "NameInput", "Boss", GameSettings.DisplayName);
            VegasUi.SetHeight(input, 44f);
            input.characterLimit = GameSettings.MaxDisplayNameChars;
            input.onEndEdit.AddListener(GameSettings.SetDisplayName);
        }

        private void AddSliderRow(Transform parent, string label, float value, UnityEngine.Events.UnityAction<float> onChanged)
        {
            var caption = VegasUi.CreateText(parent, label + "Label", label, 18, VegasUi.Muted, TextAnchor.MiddleLeft);
            VegasUi.SetHeight(caption, 22f);
            var slider = VegasUi.CreateSlider(parent, label + "Slider", 0f, 1f, value);
            VegasUi.SetHeight(slider, 28f);
            slider.onValueChanged.AddListener(onChanged);
        }

        private void AddSensitivityRow(Transform parent)
        {
            _sensitivityLabel = VegasUi.CreateText(parent, "SensLabel", SensitivityCaption(GameSettings.MouseSensitivity), 18, VegasUi.Muted, TextAnchor.MiddleLeft);
            VegasUi.SetHeight(_sensitivityLabel, 22f);
            var slider = VegasUi.CreateSlider(parent, "SensSlider", GameSettings.MinMouseSensitivity, GameSettings.MaxMouseSensitivity, GameSettings.MouseSensitivity);
            VegasUi.SetHeight(slider, 28f);
            slider.onValueChanged.AddListener(v =>
            {
                GameSettings.SetMouseSensitivity(v);
                _sensitivityLabel.text = SensitivityCaption(GameSettings.MouseSensitivity);
            });
        }

        private void AddCycleRow(Transform parent, string label, out Text valueLabel, UnityEngine.Events.UnityAction onPrev, UnityEngine.Events.UnityAction onNext)
        {
            var caption = VegasUi.CreateText(parent, "Label", label, 18, VegasUi.Muted, TextAnchor.MiddleLeft);
            VegasUi.SetHeight(caption, 22f);

            var row = VegasUi.CreatePanel(parent, label + "Row", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, Color.clear);
            VegasUi.SetHeight(row, 48f);
            row.GetComponent<Image>().raycastTarget = false;

            var prev = VegasUi.CreateButton(row, "Prev", "<", onPrev);
            var prevRect = prev.GetComponent<RectTransform>();
            prevRect.anchorMin = new Vector2(0f, 0f);
            prevRect.anchorMax = new Vector2(0f, 1f);
            prevRect.pivot = new Vector2(0f, 0.5f);
            prevRect.sizeDelta = new Vector2(56f, 0f);
            prevRect.anchoredPosition = Vector2.zero;

            var next = VegasUi.CreateButton(row, "Next", ">", onNext);
            var nextRect = next.GetComponent<RectTransform>();
            nextRect.anchorMin = new Vector2(1f, 0f);
            nextRect.anchorMax = new Vector2(1f, 1f);
            nextRect.pivot = new Vector2(1f, 0.5f);
            nextRect.sizeDelta = new Vector2(56f, 0f);
            nextRect.anchoredPosition = Vector2.zero;

            valueLabel = VegasUi.CreateText(row, "Value", string.Empty, 20, VegasUi.Cream, TextAnchor.MiddleCenter, FontStyle.Bold);
            var valueRect = valueLabel.rectTransform;
            valueRect.anchorMin = Vector2.zero;
            valueRect.anchorMax = Vector2.one;
            valueRect.offsetMin = new Vector2(64f, 0f);
            valueRect.offsetMax = new Vector2(-64f, 0f);
        }

        private void ToggleVSync()
        {
            Gabagool.Performance.DisplayOptions.SetVSync(Gabagool.Performance.DisplayOptions.VSync == 0);
            RefreshDisplayOptionsLabels();
        }

        private void CycleFrameCap(int delta)
        {
            int[] caps = Gabagool.Performance.DisplayOptions.FrameCaps;
            int current = Gabagool.Performance.DisplayOptions.FrameCap;
            int idx = System.Array.IndexOf(caps, current);
            if (idx < 0)
                idx = caps.Length - 1;
            idx = (idx + delta + caps.Length) % caps.Length;
            Gabagool.Performance.DisplayOptions.SetFrameCap(caps[idx]);
            RefreshDisplayOptionsLabels();
        }

        private void RefreshDisplayOptionsLabels()
        {
            if (_vsyncLabel != null)
                _vsyncLabel.text = Gabagool.Performance.DisplayOptions.VSync > 0 ? "On" : "Off";
            if (_frameCapLabel != null)
            {
                int cap = Gabagool.Performance.DisplayOptions.FrameCap;
                _frameCapLabel.text = cap <= 0 ? "Unlimited" : cap + " FPS";
            }
        }

        private void CycleResolution(int delta)
        {
            if (_resolutions.Count == 0)
                return;
            _resolutionIndex = (_resolutionIndex + delta + _resolutions.Count) % _resolutions.Count;
            ApplyCurrentDisplay();
        }

        private void CycleFullscreen(int delta)
        {
            _fullscreenIndex = (_fullscreenIndex + delta + _fullscreenModes.Length) % _fullscreenModes.Length;
            ApplyCurrentDisplay();
        }

        private void ApplyCurrentDisplay()
        {
            Vector2Int res = _resolutions.Count > 0 ? _resolutions[_resolutionIndex] : new Vector2Int(Screen.width, Screen.height);
            GameSettings.SetResolution(res.x, res.y, _fullscreenModes[_fullscreenIndex]);
            RefreshResolutionLabel();
            RefreshFullscreenLabel();
        }

        private void CollectResolutions()
        {
            _resolutions.Clear();
            Resolution[] found = Screen.resolutions;
            for (int i = 0; i < found.Length; i++)
            {
                var size = new Vector2Int(found[i].width, found[i].height);
                if (!_resolutions.Contains(size))
                    _resolutions.Add(size);
            }

            if (_resolutions.Count == 0)
                _resolutions.Add(new Vector2Int(Screen.width, Screen.height));

            _resolutionIndex = 0;
            var current = new Vector2Int(
                GameSettings.ResolutionWidth > 0 ? GameSettings.ResolutionWidth : Screen.width,
                GameSettings.ResolutionHeight > 0 ? GameSettings.ResolutionHeight : Screen.height);
            for (int i = 0; i < _resolutions.Count; i++)
            {
                if (_resolutions[i] == current)
                {
                    _resolutionIndex = i;
                    break;
                }
            }

            _fullscreenIndex = 0;
            for (int i = 0; i < _fullscreenModes.Length; i++)
            {
                if (_fullscreenModes[i] == GameSettings.FullScreenMode)
                {
                    _fullscreenIndex = i;
                    break;
                }
            }
        }

        private void RefreshResolutionLabel()
        {
            if (_resolutionLabel == null || _resolutions.Count == 0)
                return;
            Vector2Int res = _resolutions[_resolutionIndex];
            _resolutionLabel.text = res.x + " x " + res.y;
        }

        private void RefreshFullscreenLabel()
        {
            if (_fullscreenLabel == null)
                return;

            switch (_fullscreenModes[_fullscreenIndex])
            {
                case FullScreenMode.ExclusiveFullScreen:
                    _fullscreenLabel.text = "Exclusive Fullscreen";
                    break;
                case FullScreenMode.Windowed:
                    _fullscreenLabel.text = "Windowed";
                    break;
                default:
                    _fullscreenLabel.text = "Borderless Fullscreen";
                    break;
            }
        }

        private static string SensitivityCaption(float value)
        {
            return "Mouse Sensitivity  " + value.ToString("0.00");
        }
    }
}
