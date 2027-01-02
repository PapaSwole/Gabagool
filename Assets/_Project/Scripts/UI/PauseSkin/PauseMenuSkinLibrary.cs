using UnityEngine;

namespace Gabagool.UI
{
    /// <summary>
    /// Runtime loader for the premium pause-menu art kit. Visual assets only.
    /// </summary>
    public static class PauseMenuSkinLibrary
    {
        public const string Root = "GabagoolPauseSkin/";

        public static readonly Color Gold = new Color(0.95f, 0.78f, 0.35f, 1f);
        public static readonly Color Cream = new Color(0.96f, 0.93f, 0.86f, 1f);
        public static readonly Color Muted = new Color(0.72f, 0.68f, 0.60f, 1f);
        public static readonly Color Ink = new Color(0.04f, 0.03f, 0.04f, 0.82f);

        private static bool _loaded;
        private static Font _display;
        private static Font _displayRegular;
        private static Font _ui;
        private static Font _uiBold;
        private static Sprite _velvet;
        private static Sprite _leather;
        private static Sprite _vignette;
        private static Sprite _frame;
        private static Sprite _header;
        private static Sprite _rule;
        private static Sprite _button;
        private static Sprite _buttonHover;
        private static Sprite _buttonPress;
        private static Sprite _buttonDisabled;
        private static Sprite _danger;
        private static Sprite _dangerHover;

        public static Font Display { get { Ensure(); return _display; } }
        public static Font DisplayRegular { get { Ensure(); return _displayRegular; } }
        public static Font Ui { get { Ensure(); return _ui; } }
        public static Font UiBold { get { Ensure(); return _uiBold; } }
        public static Sprite Velvet { get { Ensure(); return _velvet; } }
        public static Sprite Leather { get { Ensure(); return _leather; } }
        public static Sprite Vignette { get { Ensure(); return _vignette; } }
        public static Sprite Frame { get { Ensure(); return _frame; } }
        public static Sprite Header { get { Ensure(); return _header; } }
        public static Sprite Rule { get { Ensure(); return _rule; } }
        public static Sprite Button { get { Ensure(); return _button; } }
        public static Sprite ButtonHover { get { Ensure(); return _buttonHover; } }
        public static Sprite ButtonPress { get { Ensure(); return _buttonPress; } }
        public static Sprite ButtonDisabled { get { Ensure(); return _buttonDisabled; } }
        public static Sprite Danger { get { Ensure(); return _danger; } }
        public static Sprite DangerHover { get { Ensure(); return _dangerHover; } }

        public static bool Ready
        {
            get
            {
                Ensure();
                return _display != null && _ui != null && _velvet != null && _frame != null && _button != null;
            }
        }

        public static Sprite Icon(string key)
        {
            if (string.IsNullOrEmpty(key))
                return null;
            return Resources.Load<Sprite>(Root + "Icons/icon_" + key);
        }

        public static string IconKeyForName(string objectName)
        {
            if (string.IsNullOrEmpty(objectName))
                return null;

            string n = objectName.Replace(" ", string.Empty).ToLowerInvariant();
            if (n.Contains("resume") || n == "play") return "resume";
            if (n.Contains("setting")) return "settings";
            if (n.Contains("control")) return "controls";
            if (n.Contains("quicksave") || n == "save" || n.Contains("saveload")) return "save";
            if (n.Contains("quickload") || n == "load") return "load";
            if (n.Contains("quit") || n.Contains("mainmenu") || n.Contains("leave") || n.Contains("confirmleave")) return "quit";
            if (n.Contains("cancel")) return "resume";
            if (n.Contains("map")) return "map";
            if (n.Contains("business")) return "businesses";
            if (n.Contains("player")) return "players";
            if (n.Contains("cash") || n.Contains("money")) return "cash";
            if (n.Contains("networth") || n.Contains("worth")) return "networth";
            if (n.Contains("objective") || n.Contains("goal")) return "objective";
            if (n.Contains("confirm")) return "confirm";
            if (n.Contains("header")) return "header";
            return null;
        }

        private static void Ensure()
        {
            if (_loaded)
                return;
            _loaded = true;

            _display = Resources.Load<Font>(Root + "Fonts/Cinzel-Bold");
            _displayRegular = Resources.Load<Font>(Root + "Fonts/Cinzel-Regular");
            _ui = Resources.Load<Font>(Root + "Fonts/SourceSans3-Regular");
            _uiBold = Resources.Load<Font>(Root + "Fonts/SourceSans3-Semibold");
            if (_uiBold == null)
                _uiBold = Resources.Load<Font>(Root + "Fonts/SourceSans3-Bold");

            _velvet = Resources.Load<Sprite>(Root + "Textures/velvet");
            _leather = Resources.Load<Sprite>(Root + "Textures/leather");
            _vignette = Resources.Load<Sprite>(Root + "Textures/vignette");
            _frame = Resources.Load<Sprite>(Root + "Textures/deco_frame");
            _header = Resources.Load<Sprite>(Root + "Textures/header_bar");
            _rule = Resources.Load<Sprite>(Root + "Textures/gold_rule");
            _button = Resources.Load<Sprite>(Root + "Textures/button_normal");
            _buttonHover = Resources.Load<Sprite>(Root + "Textures/button_hover");
            _buttonPress = Resources.Load<Sprite>(Root + "Textures/button_press");
            _buttonDisabled = Resources.Load<Sprite>(Root + "Textures/button_disabled");
            _danger = Resources.Load<Sprite>(Root + "Textures/button_danger");
            _dangerHover = Resources.Load<Sprite>(Root + "Textures/button_danger_hover");
        }
    }
}
