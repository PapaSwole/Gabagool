using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Gabagool.UI;

namespace Gabagool.Writing
{
    public sealed partial class TextIntegration
    {
        private static readonly Dictionary<string, string> MenuKeys = BuildMenuKeys();
        private static readonly System.Reflection.FieldInfo PauseCanvasField = typeof(PauseMenuController).GetField("_canvas", Private);
        private static readonly System.Reflection.FieldInfo PauseSettingsField = typeof(PauseMenuController).GetField("_settings", Private);
        private static readonly System.Reflection.FieldInfo SettingsRootField = typeof(SettingsPanel).GetField("_root", Private);

        private float _nextMenuScan;
        private SettingsPanel[] _settingsPanels = Array.Empty<SettingsPanel>();
        private readonly List<Text> _menuTexts = new List<Text>();
        private readonly HashSet<Text> _seenMenuTexts = new HashSet<Text>();
        private bool _pauseWasOpen;

        private static Dictionary<string, string> BuildMenuKeys()
        {
            var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            string[] pairs =
            {
                "PAUSED","pause_title",
                "Phone","pause_phone",
                "Resume","pause_resume",
                "Settings","pause_settings",
                "Save Game","pause_save_game",
                "Load Game","pause_load_game",
                "Quicksave","pause_save_game",
                "Quickload","pause_load_game",
                "Return to Main Menu","pause_quit_to_menu",
                "Quit to Menu","pause_quit_to_menu",
                "Quit Game","pause_quit_game",
                "Leave Session?","confirm_quit_to_menu.title",
                "Leaving the Table?","confirm_quit_to_menu.title",
                "Return to the main menu and disconnect from this session?","confirm_quit_to_menu.body",
                "Yes, return to menu","pause_quit_to_menu",
                "Quit to the main menu?","confirm_quit_to_menu",
                "Cancel","common_cancel",
                "Back","common_back",
                "Apply","common_apply",
                "Close","common_close",
                "Confirm","common_confirm",
                "Session saved!","notice_game_saved",
                "Game saved!","notice_game_saved",
                "Map","pause_map",
                "Businesses","pause_businesses",
                "Players","pause_players",
                "Controls","pause_controls",
                "Save/Load","pause_save_load",
                "Audio","settings_audio",
                "General","settings_general",
                "Display Name","settings_display_name",
                "Master Volume","audio_master_volume",
                "Music Volume","audio_music_volume",
                "SFX Volume","audio_sfx_volume",
                "Graphics","settings_graphics",
                "Display","graphics_display",
                "Window Mode","graphics_window_mode",
                "Resolution","graphics_resolution",
                "Mouse Sensitivity","controls_mouse_sensitivity",
                "Sensitivity","controls_sensitivity",
                "Invert Y look","controls_invert_y_look",
                "Invert Y","controls_invert_y",
                "Play streamed Vegas city","graphics_streamed_city",
                "Exclusive Fullscreen","graphics_exclusive_fullscreen",
                "Borderless Fullscreen","graphics_borderless_fullscreen",
                "Windowed","graphics_windowed",
                "Fullscreen","graphics_fullscreen",
                "Accessibility","settings_accessibility",
                "Language","settings_language",
                "VSync","graphics_vsync",
                "Frame Rate Cap","graphics_frame_rate_cap",
                "UI Scale","accessibility_ui_scale",
                "Reset to Defaults","common_reset_defaults"
            };
            for (int i = 0; i + 1 < pairs.Length; i += 2) map[pairs[i]] = pairs[i + 1];
            return map;
        }

        private void BindMenus()
        {
            PauseMenuController pause = PauseMenuController.Instance;
            bool open = pause != null && pause.IsOpen;
            float now = Time.unscaledTime;
            bool scan = now >= _nextMenuScan || (open && !_pauseWasOpen);
            _pauseWasOpen = open;
            if (!scan && !open && !_settingsShown) return;

            if (scan)
            {
                _nextMenuScan = now + 0.5f;
                _menuTexts.Clear();
                _seenMenuTexts.Clear();
                if (pause != null)
                {
                    Canvas canvas = PauseCanvasField != null ? PauseCanvasField.GetValue(pause) as Canvas : null;
                    if (canvas != null) CollectMenu(canvas.transform);
                    CollectMenu(pause.transform);
                    SettingsPanel settings = PauseSettingsField != null ? PauseSettingsField.GetValue(pause) as SettingsPanel : null;
                    CollectSettings(settings);
                }
                // Settings can also be opened from the main menu.
                if (_settingsPanels.Length == 0 || !_settingsFound)
                    _settingsPanels = FindObjectsByType<SettingsPanel>(FindObjectsInactive.Include);
                _settingsFound = _settingsPanels.Length > 0;
                _settingsShown = false;
                foreach (SettingsPanel s in _settingsPanels)
                {
                    if (s == null) { _settingsFound = false; continue; }
                    if (s.IsOpen) _settingsShown = true;
                    CollectSettings(s);
                }
                if (!open && !_settingsShown) _nextMenuScan = now + 1f;
            }

            for (int i = 0; i < _menuTexts.Count; i++)
            {
                Text t = _menuTexts[i];
                if (t == null || !t.gameObject.activeInHierarchy) continue;
                ApplyMenuLabel(t);
            }
        }

        private bool _settingsFound;
        private bool _settingsShown;

        private void CollectSettings(SettingsPanel settings)
        {
            if (settings == null) return;
            RectTransform root = SettingsRootField != null ? SettingsRootField.GetValue(settings) as RectTransform : null;
            CollectMenu(root != null ? root : settings.transform);
        }

        private void CollectMenu(Transform root)
        {
            if (root == null) return;
            foreach (Text t in root.GetComponentsInChildren<Text>(true))
            {
                if (t == null || t.GetComponentInParent<InputField>(true) != null) continue;
                if (_seenMenuTexts.Add(t)) _menuTexts.Add(t);
            }
        }

        private static void ApplyMenuLabel(Text t)
        {
            string current = t.text;
            if (string.IsNullOrEmpty(current)) return;

            string baseText = current;
            string suffix = "";
            int shortcut = current.LastIndexOf(" (F", StringComparison.Ordinal);
            if (shortcut > 0 && current.EndsWith(")", StringComparison.Ordinal))
            {
                baseText = current.Substring(0, shortcut);
                suffix = current.Substring(shortcut);
            }
            else if (current.StartsWith("Mouse Sensitivity  ", StringComparison.OrdinalIgnoreCase))
            {
                baseText = current.Substring(0, "Mouse Sensitivity".Length);
                suffix = current.Substring(baseText.Length);
            }

            if (!MenuKeys.TryGetValue(baseText, out string key)) return;
            if (key == "pause_settings" && (t.name == "Title")) key = "settings_title";

            string value = TextDB.Menu(key, baseText) + suffix;
            if (value != current) t.text = value;

            string tooltip = TextDB.Tooltip(key, "");
            if (string.IsNullOrEmpty(tooltip)) return;
            Button button = t.GetComponentInParent<Button>();
            if (button == null) return;
            TextTooltip tip = button.GetComponent<TextTooltip>();
            if (tip == null) tip = button.gameObject.AddComponent<TextTooltip>();
            tip.Content = tooltip;
        }
    }

    /// <summary>Shows the written tooltip when a pause or settings button is hovered.</summary>
    public sealed class TextTooltip : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
    {
        public string Content;
        private Text _tip;

        public void OnPointerEnter(PointerEventData eventData)
        {
            if (string.IsNullOrEmpty(Content)) return;
            Canvas canvas = GetComponentInParent<Canvas>();
            if (canvas == null) return;
            if (_tip == null)
            {
                _tip = VegasUi.CreateText(canvas.transform, "TextTooltip", Content, 20, VegasUi.Cream,
                    TextAnchor.MiddleCenter, FontStyle.Normal);
                _tip.gameObject.AddComponent<Outline>().effectColor = new Color(0f, 0f, 0f, 0.95f);
                RectTransform rect = _tip.rectTransform;
                rect.anchorMin = new Vector2(0.2f, 0f);
                rect.anchorMax = new Vector2(0.8f, 0f);
                rect.offsetMin = new Vector2(0f, 20f);
                rect.offsetMax = new Vector2(0f, 64f);
            }
            _tip.text = Content;
            _tip.gameObject.SetActive(true);
            _tip.transform.SetAsLastSibling();
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            Hide();
        }

        private void OnDisable()
        {
            Hide();
        }

        private void Hide()
        {
            if (_tip != null) _tip.gameObject.SetActive(false);
        }

        private void OnDestroy()
        {
            if (_tip != null) Destroy(_tip.gameObject);
        }
    }
}
