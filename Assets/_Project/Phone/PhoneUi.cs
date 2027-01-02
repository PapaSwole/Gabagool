using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.UI;
using Gabagool.Audio;
using Gabagool.Characters;
using Gabagool.City;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Networking;
using Gabagool.Player;
using Gabagool.Save;
using Gabagool.UI;
using Gabagool.Writing;
using Gabagool.World;

namespace Gabagool.Phone
{
    public enum PhoneAppId
    {
        Home = 0,
        Wallet = 1,
        Businesses = 2,
        Map = 3,
        Clock = 4,
        Players = 5,
        Messages = 6,
        Settings = 7
    }

    /// <summary>
    /// Builds the smartphone overlay, glance strip, and toast banner in uGUI.
    /// </summary>
    public sealed class PhoneUi
    {
        private static readonly Color Frame = new Color(0.07f, 0.07f, 0.09f, 0.98f);
        private static readonly Color Bezel = new Color(0.12f, 0.12f, 0.15f, 1f);
        private static readonly Color ScreenBg = new Color(0.09f, 0.10f, 0.14f, 1f);
        private static readonly Color Card = new Color(0.14f, 0.15f, 0.20f, 1f);
        private static readonly Color Gold = new Color(0.95f, 0.78f, 0.28f, 1f);
        private static readonly Color Cream = new Color(0.96f, 0.94f, 0.90f, 1f);
        private static readonly Color Muted = new Color(0.70f, 0.72f, 0.76f, 1f);

        private Canvas _canvas;
        private RectTransform _phoneRoot;
        private RectTransform _homeRoot;
        private RectTransform _appRoot;
        private Text _statusTime;
        private Text _appTitle;
        private Text _appBody;
        private Text _glance;
        private Text _toast;
        private RectTransform _toastRoot;
        private RectTransform _mapRoot;
        private RectTransform _settingsRoot;
        private readonly List<Image> _mapDots = new List<Image>();
        private readonly List<GameObject> _appExtras = new List<GameObject>();
        private PhoneAppId _app = PhoneAppId.Home;
        private float _openT;
        private bool _open;
        private float _toastUntil;
        private Slider _masterSlider;
        private Slider _musicSlider;
        private Slider _sfxSlider;
        private Text _qualityLabel;
        private Text _languageLabel;
        private bool _built;
        private float _nextRefresh;
        private float _nextMarkerScan;
        private readonly List<Transform> _fastTravelMarkers = new List<Transform>();

        public PhoneAppId CurrentApp => _app;
        public bool IsBuilt => _built;

        public void Build()
        {
            if (_built)
                return;

            VegasUi.EnsureEventSystem();
            _canvas = VegasUi.CreateCanvas("PhoneCanvas", 90);
            Object.DontDestroyOnLoad(_canvas.gameObject);

            BuildGlance();
            BuildToast();
            BuildPhone();
            _built = true;
            SetOpen(false, instant: true);
        }

        public void SetVisibleForPlay(bool play)
        {
            if (_canvas != null)
                _canvas.gameObject.SetActive(play);
        }

        public void SetOpen(bool open, bool instant = false)
        {
            _open = open;
            if (_phoneRoot == null)
                return;

            _phoneRoot.gameObject.SetActive(true);
            if (instant)
            {
                _openT = open ? 1f : 0f;
                ApplySlide();
                if (!open)
                    _phoneRoot.gameObject.SetActive(false);
            }

            if (open)
                ShowApp(PhoneAppId.Home);
        }

        public void Tick(PhoneFeed feed)
        {
            if (!_built)
                return;

            float target = _open ? 1f : 0f;
            _openT = Mathf.MoveTowards(_openT, target, Time.unscaledDeltaTime * 6f);
            ApplySlide();
            if (!_open && _openT <= 0.001f && _phoneRoot != null)
                _phoneRoot.gameObject.SetActive(false);

            RefreshGlance();
            TickToast(feed);

            if (_open && Time.unscaledTime >= _nextRefresh)
            {
                _nextRefresh = Time.unscaledTime + 0.2f;
                RefreshApp(feed);
            }
        }

        public void ShowApp(PhoneAppId app)
        {
            _app = app;
            bool home = app == PhoneAppId.Home;
            if (_homeRoot != null)
                _homeRoot.gameObject.SetActive(home);
            if (_appRoot != null)
                _appRoot.gameObject.SetActive(!home);
            if (_appTitle != null)
                _appTitle.text = TitleFor(app);
            ClearExtras();
            if (_mapRoot != null)
                _mapRoot.gameObject.SetActive(app == PhoneAppId.Map);
            if (_settingsRoot != null)
                _settingsRoot.gameObject.SetActive(app == PhoneAppId.Settings);
            if (app == PhoneAppId.Settings)
                SyncSettingsWidgets();
            if (_appBody != null)
                _appBody.gameObject.SetActive(app != PhoneAppId.Map && app != PhoneAppId.Settings && !home);
        }

        public void ShowToast(string title, string body)
        {
            if (_toast == null || _toastRoot == null)
                return;
            _toast.text = string.IsNullOrEmpty(title) ? body : title + "  ·  " + body;
            _toastRoot.gameObject.SetActive(true);
            _toastUntil = Time.unscaledTime + 2.8f;
        }

        private void ApplySlide()
        {
            if (_phoneRoot == null)
                return;
            float hidden = -820f;
            float shown = 28f;
            float y = Mathf.Lerp(hidden, shown, Smooth(_openT));
            _phoneRoot.anchoredPosition = new Vector2(-28f, y);
        }

        private static float Smooth(float t)
        {
            return t * t * (3f - 2f * t);
        }

        private void BuildGlance()
        {
            var panel = CreateImage(_canvas.transform, "GlanceStrip", PhoneSprites.Round16, new Color(0.05f, 0.05f, 0.07f, 0.72f));
            var rect = panel.rectTransform;
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(0f, 1f);
            rect.pivot = new Vector2(0f, 1f);
            rect.anchoredPosition = new Vector2(18f, -16f);
            rect.sizeDelta = new Vector2(280f, 40f);
            _glance = CreateLabel(rect, "GlanceText", "$0   ·   --:--", 18, Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            Stretch(_glance.rectTransform, 12f, 4f);
        }

        private void BuildToast()
        {
            var image = CreateImage(_canvas.transform, "PhoneToast", PhoneSprites.Round16, new Color(0.08f, 0.09f, 0.12f, 0.92f));
            _toastRoot = image.rectTransform;
            _toastRoot.anchorMin = new Vector2(0.5f, 0f);
            _toastRoot.anchorMax = new Vector2(0.5f, 0f);
            _toastRoot.pivot = new Vector2(0.5f, 0f);
            _toastRoot.anchoredPosition = new Vector2(0f, 118f);
            _toastRoot.sizeDelta = new Vector2(560f, 46f);
            _toast = CreateLabel(_toastRoot, "ToastText", string.Empty, 16, Cream, TextAnchor.MiddleCenter);
            Stretch(_toast.rectTransform, 12f, 4f);
            _toastRoot.gameObject.SetActive(false);
        }

        private void BuildPhone()
        {
            var frame = CreateImage(_canvas.transform, "PhoneFrame", PhoneSprites.Round28, Frame);
            _phoneRoot = frame.rectTransform;
            _phoneRoot.anchorMin = new Vector2(1f, 0f);
            _phoneRoot.anchorMax = new Vector2(1f, 0f);
            _phoneRoot.pivot = new Vector2(1f, 0f);
            _phoneRoot.sizeDelta = new Vector2(390f, 760f);
            _phoneRoot.anchoredPosition = new Vector2(-28f, 28f);

            var bezel = CreateImage(_phoneRoot, "Bezel", PhoneSprites.Round28, Bezel);
            Stretch(bezel.rectTransform, 10f, 10f);

            var screen = CreateImage(bezel.rectTransform, "Screen", PhoneSprites.Round16, ScreenBg);
            Stretch(screen.rectTransform, 8f, 8f);

            var status = CreateImage(screen.rectTransform, "StatusBar", PhoneSprites.Round16, new Color(0.07f, 0.08f, 0.11f, 1f));
            var statusRect = status.rectTransform;
            statusRect.anchorMin = new Vector2(0f, 1f);
            statusRect.anchorMax = new Vector2(1f, 1f);
            statusRect.pivot = new Vector2(0.5f, 1f);
            statusRect.anchoredPosition = Vector2.zero;
            statusRect.sizeDelta = new Vector2(0f, 36f);
            _statusTime = CreateLabel(statusRect, "StatusTime", "6:00 PM", 14, Cream, TextAnchor.MiddleLeft, FontStyle.Bold);
            Stretch(_statusTime.rectTransform, 14f, 4f);
            var carrier = CreateLabel(statusRect, "Carrier", "GABAGOOL  5G", 12, Muted, TextAnchor.MiddleRight);
            Stretch(carrier.rectTransform, 14f, 4f);

            _homeRoot = CreateEmpty(screen.rectTransform, "Home");
            Stretch(_homeRoot, 12f, 12f);
            _homeRoot.offsetMax = new Vector2(-12f, -44f);
            BuildHomeGrid(_homeRoot);

            _appRoot = CreateEmpty(screen.rectTransform, "App");
            Stretch(_appRoot, 12f, 12f);
            _appRoot.offsetMax = new Vector2(-12f, -44f);
            BuildAppChrome(_appRoot);

            var homeBtn = CreateButton(screen.rectTransform, "HomeIndicator", "", () => ShowApp(PhoneAppId.Home), new Color(0.85f, 0.85f, 0.88f, 0.9f));
            var homeRect = homeBtn.GetComponent<RectTransform>();
            homeRect.anchorMin = new Vector2(0.5f, 0f);
            homeRect.anchorMax = new Vector2(0.5f, 0f);
            homeRect.pivot = new Vector2(0.5f, 0f);
            homeRect.anchoredPosition = new Vector2(0f, 10f);
            homeRect.sizeDelta = new Vector2(92f, 8f);

            _appRoot.gameObject.SetActive(false);
        }

        private void BuildHomeGrid(RectTransform parent)
        {
            var hello = CreateLabel(parent, "Hello", "Home", 26, Cream, TextAnchor.UpperLeft, FontStyle.Bold);
            var helloRect = hello.rectTransform;
            helloRect.anchorMin = new Vector2(0f, 1f);
            helloRect.anchorMax = new Vector2(1f, 1f);
            helloRect.pivot = new Vector2(0f, 1f);
            helloRect.anchoredPosition = new Vector2(8f, -8f);
            helloRect.sizeDelta = new Vector2(-16f, 36f);

            string[] names = { "Wallet", "Business", "Map", "Clock", "Players", "Messages", "Settings" };
            PhoneAppId[] ids =
            {
                PhoneAppId.Wallet, PhoneAppId.Businesses, PhoneAppId.Map, PhoneAppId.Clock,
                PhoneAppId.Players, PhoneAppId.Messages, PhoneAppId.Settings
            };
            Color[] colors =
            {
                new Color(0.20f, 0.62f, 0.38f),
                new Color(0.78f, 0.52f, 0.18f),
                new Color(0.22f, 0.48f, 0.82f),
                new Color(0.55f, 0.32f, 0.72f),
                new Color(0.18f, 0.62f, 0.70f),
                new Color(0.78f, 0.28f, 0.38f),
                new Color(0.38f, 0.40f, 0.46f)
            };

            for (int i = 0; i < names.Length; i++)
            {
                int col = i % 3;
                int row = i / 3;
                PhoneAppId id = ids[i];
                string displayName = TextDB.Get(AppTextKey(id), names[i]);
                var btn = CreateButton(parent, "App_" + names[i], displayName, () => ShowApp(id), colors[i]);
                var rect = btn.GetComponent<RectTransform>();
                rect.anchorMin = new Vector2(0f, 1f);
                rect.anchorMax = new Vector2(0f, 1f);
                rect.pivot = new Vector2(0f, 1f);
                rect.sizeDelta = new Vector2(104f, 104f);
                rect.anchoredPosition = new Vector2(12f + col * 116f, -64f - row * 124f);
                var label = btn.GetComponentInChildren<Text>();
                if (label != null)
                {
                    label.fontSize = 16;
                    label.alignment = TextAnchor.LowerCenter;
                    label.color = Color.white;
                }
            }
        }

        private void BuildAppChrome(RectTransform parent)
        {
            var back = CreateButton(parent, "Back", TextDB.Get("common_back", "Back"), () => ShowApp(PhoneAppId.Home), Card);
            var backRect = back.GetComponent<RectTransform>();
            backRect.anchorMin = new Vector2(0f, 1f);
            backRect.anchorMax = new Vector2(0f, 1f);
            backRect.pivot = new Vector2(0f, 1f);
            backRect.anchoredPosition = new Vector2(0f, 0f);
            backRect.sizeDelta = new Vector2(84f, 36f);

            _appTitle = CreateLabel(parent, "AppTitle", "App", 22, Cream, TextAnchor.MiddleLeft, FontStyle.Bold);
            var titleRect = _appTitle.rectTransform;
            titleRect.anchorMin = new Vector2(0f, 1f);
            titleRect.anchorMax = new Vector2(1f, 1f);
            titleRect.pivot = new Vector2(0f, 1f);
            titleRect.anchoredPosition = new Vector2(96f, 0f);
            titleRect.sizeDelta = new Vector2(-96f, 36f);

            _appBody = CreateLabel(parent, "AppBody", string.Empty, 16, Cream, TextAnchor.UpperLeft);
            var bodyRect = _appBody.rectTransform;
            bodyRect.anchorMin = Vector2.zero;
            bodyRect.anchorMax = Vector2.one;
            bodyRect.offsetMin = new Vector2(4f, 28f);
            bodyRect.offsetMax = new Vector2(-4f, -48f);

            _mapRoot = CreateEmpty(parent, "MapRoot");
            _mapRoot.anchorMin = Vector2.zero;
            _mapRoot.anchorMax = Vector2.one;
            _mapRoot.offsetMin = new Vector2(4f, 28f);
            _mapRoot.offsetMax = new Vector2(-4f, -48f);
            var mapBg = CreateImage(_mapRoot, "MapBg", PhoneSprites.Round16, new Color(0.12f, 0.16f, 0.14f, 1f));
            Stretch(mapBg.rectTransform, 0f, 24f);
            mapBg.rectTransform.offsetMax = new Vector2(0f, 0f);
            var mapHint = CreateLabel(_mapRoot, "MapHint", TextDB.Get("map_hint", "Players, businesses, spawns, taxi markers"), 12, Muted, TextAnchor.LowerCenter);
            var hintRect = mapHint.rectTransform;
            hintRect.anchorMin = new Vector2(0f, 0f);
            hintRect.anchorMax = new Vector2(1f, 0f);
            hintRect.pivot = new Vector2(0.5f, 0f);
            hintRect.sizeDelta = new Vector2(0f, 22f);
            _mapRoot.gameObject.SetActive(false);

            _settingsRoot = CreateEmpty(parent, "SettingsRoot");
            _settingsRoot.anchorMin = Vector2.zero;
            _settingsRoot.anchorMax = Vector2.one;
            _settingsRoot.offsetMin = new Vector2(4f, 28f);
            _settingsRoot.offsetMax = new Vector2(-4f, -48f);
            BuildSettings(_settingsRoot);
            _settingsRoot.gameObject.SetActive(false);
        }

        private void BuildSettings(RectTransform parent)
        {
            GameSettings.EnsureLoaded();
            float y = -4f;
            _qualityLabel = AddSettingsLabel(parent, "Graphics", ref y, "settings_graphics");
            AddQualityButton(parent, "Potato", CityQualityTier.Potato, ref y, "settings_value_potato");
            AddQualityButton(parent, "Low", CityQualityTier.Low, ref y, "value_low");
            AddQualityButton(parent, "Medium", CityQualityTier.Medium, ref y, "value_medium");
            AddQualityButton(parent, "High", CityQualityTier.High, ref y, "value_high");

            AddSettingsLabel(parent, "Master volume", ref y, "audio_master_volume");
            _masterSlider = AddSlider(parent, GameSettings.MasterVolume, v =>
            {
                GameSettings.SetMasterVolume(v);
                PlayerPrefs.SetFloat(AudioVolumeKeys.Master, v);
            }, ref y);

            AddSettingsLabel(parent, "Music volume", ref y, "audio_music_volume");
            _musicSlider = AddSlider(parent, GameSettings.MusicVolume, v =>
            {
                GameSettings.SetMusicVolume(v);
                PlayerPrefs.SetFloat(AudioVolumeKeys.Music, v);
            }, ref y);

            AddSettingsLabel(parent, "SFX volume", ref y, "audio_sfx_volume");
            _sfxSlider = AddSlider(parent, GameSettings.SfxVolume, v =>
            {
                GameSettings.SetSfxVolume(v);
                PlayerPrefs.SetFloat(AudioVolumeKeys.Sfx, v);
            }, ref y);

            var language = CreateButton(parent, "TextLanguage", PhoneLanguageText(), () =>
            {
                TextDB.SetClean(!TextDB.IsClean);
                SyncLanguageLabel();
            }, Card);
            _languageLabel = language.GetComponentInChildren<Text>(true);
            if (_languageLabel != null)
            {
                _languageLabel.resizeTextForBestFit = true;
                _languageLabel.resizeTextMinSize = 10;
                _languageLabel.resizeTextMaxSize = 14;
            }
            PlaceTop(language.GetComponent<RectTransform>(), ref y, 34f);

            var glance = CreateButton(parent, "GlanceToggle", TextDB.Get("settings_toggle_glance", "Toggle glance strip"), () =>
            {
                PhoneHudGate.ShowGlanceStrip = !PhoneHudGate.ShowGlanceStrip;
            }, Card);
            PlaceTop(glance.GetComponent<RectTransform>(), ref y, 34f);

            var save = CreateButton(parent, "Save", TextDB.Get("settings_save_host", "Save (host, F5)"), () =>
            {
                if (SaveManager.Instance != null)
                    SaveManager.Instance.SaveQuicksave();
            }, new Color(0.20f, 0.46f, 0.32f));
            PlaceTop(save.GetComponent<RectTransform>(), ref y, 34f);

            var load = CreateButton(parent, "Load", TextDB.Get("settings_load_host", "Load latest (host, F9)"), () =>
            {
                if (SaveManager.Instance != null)
                    SaveManager.Instance.LoadMostRecent();
            }, new Color(0.28f, 0.34f, 0.52f));
            PlaceTop(load.GetComponent<RectTransform>(), ref y, 34f);

            var disconnect = CreateButton(parent, "Disconnect", TextDB.Get("r3_confirm_disconnect_confirm", "Disconnect"), () =>
            {
                var net = GabagoolNetworkController.Instance;
                if (net == null)
                    return;
                net.DisconnectSession();
                if (GameFlow.ProductFlowActive)
                    GameFlow.ReturnToMainMenu();
            }, new Color(0.52f, 0.20f, 0.22f));
            PlaceTop(disconnect.GetComponent<RectTransform>(), ref y, 34f);
        }

        private Text AddSettingsLabel(RectTransform parent, string text, ref float y, string key = null)
        {
            var label = CreateLabel(parent, text, TextDB.Get(key, text), 14, Muted, TextAnchor.MiddleLeft);
            PlaceTop(label.rectTransform, ref y, 22f);
            return label;
        }

        private void AddQualityButton(RectTransform parent, string name, CityQualityTier tier, ref float y, string key = null)
        {
            var btn = CreateButton(parent, "Q_" + name, TextDB.Get(key, name), () => CityQualityPresets.Apply(tier), Card);
            PlaceTop(btn.GetComponent<RectTransform>(), ref y, 30f);
        }

        private Slider AddSlider(RectTransform parent, float value, UnityEngine.Events.UnityAction<float> onChanged, ref float y)
        {
            var slider = VegasUi.CreateSlider(parent, "Slider", 0f, 1f, value);
            PlaceTop(slider.GetComponent<RectTransform>(), ref y, 26f);
            slider.onValueChanged.AddListener(onChanged);
            return slider;
        }

        private static void PlaceTop(RectTransform rect, ref float y, float height)
        {
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(1f, 1f);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.anchoredPosition = new Vector2(0f, y);
            rect.sizeDelta = new Vector2(0f, height);
            y -= height + 6f;
        }

        private static string PhoneLanguageText()
        {
            return TextDB.Get("settings_text_language", "Language: Uncensored / Clean") +
                   " [" + (TextDB.IsClean ? "Clean" : "Uncensored") + "]";
        }

        private void SyncLanguageLabel()
        {
            if (_languageLabel != null) _languageLabel.text = PhoneLanguageText();
        }

        private void SyncSettingsWidgets()
        {
            GameSettings.EnsureLoaded();
            SyncLanguageLabel();
            if (_masterSlider != null)
                _masterSlider.SetValueWithoutNotify(GameSettings.MasterVolume);
            if (_musicSlider != null)
                _musicSlider.SetValueWithoutNotify(GameSettings.MusicVolume);
            if (_sfxSlider != null)
                _sfxSlider.SetValueWithoutNotify(GameSettings.SfxVolume);
        }

        private void RefreshGlance()
        {
            if (_glance == null)
                return;

            bool show = PhoneHudGate.ShowGlanceStrip && PlayerController.LocalPlayer != null;
            _glance.transform.parent.gameObject.SetActive(show);
            if (!show)
                return;

            int cash = ReadCash();
            string clock = TimeOfDayManager.Instance != null ? TimeOfDayManager.Instance.FormatClock() : "--:--";
            _glance.text = "$" + cash.ToString("N0") + "    " + clock;
            if (_statusTime != null)
                _statusTime.text = clock;
        }

        private void TickToast(PhoneFeed feed)
        {
            if (feed != null && feed.TryConsumeToast(out PhoneNotice notice))
                ShowToast(notice.Title, notice.Body);

            if (_toastRoot != null && _toastRoot.gameObject.activeSelf && Time.unscaledTime > _toastUntil)
                _toastRoot.gameObject.SetActive(false);
        }

        private void RefreshApp(PhoneFeed feed)
        {
            SyncLanguageLabel();
            if (_qualityLabel != null)
                _qualityLabel.text = TextDB.Get("settings_graphics", "Graphics") + "  ·  " +
                    QualityText(CityQualityPresets.Current.ToString());

            switch (_app)
            {
                case PhoneAppId.Wallet:
                    _appBody.text = BuildWallet(feed);
                    break;
                case PhoneAppId.Businesses:
                    _appBody.text = BuildBusinesses();
                    break;
                case PhoneAppId.Map:
                    RefreshMap();
                    break;
                case PhoneAppId.Clock:
                    _appBody.text = BuildClock();
                    break;
                case PhoneAppId.Players:
                    _appBody.text = BuildPlayers();
                    break;
                case PhoneAppId.Messages:
                    _appBody.text = BuildMessages(feed);
                    break;
            }
        }

        private string BuildWallet(PhoneFeed feed)
        {
            PlayerController local = PlayerController.LocalPlayer;
            int companyId = local != null ? local.CompanyId.Value : -1;
            var economy = CompanyEconomyManager.Instance;
            int cash = ReadCash();
            int owned = economy != null && companyId >= 0 ? economy.GetOwnedBusinessCount(companyId) : 0;
            int income = economy != null && companyId >= 0 ? economy.GetTotalIncomePerTick(companyId) : 0;

            var sb = new StringBuilder();
            sb.AppendLine(companyId >= 0 ? GameConfig.GetCompanyName(companyId) : "Spawning...");
            sb.AppendLine(TextDB.Format("bank_balance_value", "Balance  ${amount}", "amount", cash.ToString("N0")));
            sb.AppendLine(TextDB.Format("r5_phone_apps_businesses_income_summary_businesses_owned_count", "Owned businesses  {count}", "count", owned.ToString()));
            sb.AppendLine(TextDB.Format("r5_phone_apps_businesses_income_summary_businesses_income_tick", "Income  +${amount} / {seconds}s",
                    "amount", income.ToString("N0"), "seconds", GameConfig.IncomeTickIntervalSeconds.ToString("0")));
            sb.AppendLine();
            sb.AppendLine(TextDB.Get("bank_recent_activity", "Recent activity"));
            if (feed == null || feed.Ledger.Count == 0)
            {
                sb.AppendLine(TextDB.Get("r5_phone_apps_bank_empty_states_bank_empty", "No transactions yet."));
            }
            else
            {
                int n = Mathf.Min(10, feed.Ledger.Count);
                for (int i = 0; i < n; i++)
                {
                    PhoneLedgerEntry e = feed.Ledger[i];
                    string sign = e.Delta > 0 ? "+" : "";
                    sb.AppendLine(e.Label + "  " + sign + "$" + e.Delta.ToString("N0") + "   →  $" + e.Balance.ToString("N0"));
                }
            }

            return sb.ToString();
        }

        private string BuildBusinesses()
        {
            PlayerController local = PlayerController.LocalPlayer;
            int companyId = local != null ? local.CompanyId.Value : -1;
            var sb = new StringBuilder();
            var businesses = BusinessProperty.All;
            if (businesses.Count == 0)
            {
                sb.AppendLine(TextDB.Get("r5_phone_apps_businesses_empty_states_businesses_none_spawned", "No businesses spawned yet."));
                return sb.ToString();
            }

            sb.AppendLine(TextDB.Get("businesses_buy_hint", "Walk up and press E to buy."));
            sb.AppendLine("Hire / upgrade hooks will land here later.");
            sb.AppendLine();
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null)
                    continue;
                int owner = b.OwnerCompanyId.Value;
                string ownerLabel = owner < 0
                    ? TextDB.Format("businesses_for_sale", "For sale  ${amount}", "amount", b.purchasePrice.ToString("N0")) :
                    (owner == companyId ? TextDB.Get("businesses_owned_by_you", "Owned by you") :
                    TextDB.Format("businesses_owned_by_other", "{name}", "name", GameConfig.GetCompanyName(owner)));
                sb.AppendLine(b.businessName);
                sb.AppendLine("  " + ownerLabel + "   +$" + b.incomePerTick.ToString("N0") + " / tick");
            }

            return sb.ToString();
        }

        private string BuildClock()
        {
            TimeOfDayManager clock = TimeOfDayManager.Instance;
            if (clock == null)
                return "Clock is not running yet.";

            string phase = clock.IsNight ? "Night" : (clock.IsDusk ? "Dusk" : "Day");
            var sb = new StringBuilder();
            sb.AppendLine(clock.FormatClock());
            sb.AppendLine("Day " + (clock.DayIndex + 1));
            sb.AppendLine(phase + " in Las Vegas");
            sb.AppendLine("Night factor  " + clock.NightFactor.ToString("0.00"));
            sb.AppendLine();
            sb.AppendLine("A full game day lasts " + clock.RealMinutesPerGameDay.ToString("0") + " real minutes.");
            sb.AppendLine("Weather stays tied to the day/night cycle for now.");
            return sb.ToString();
        }

        private string BuildPlayers()
        {
            var players = Object.FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            var sb = new StringBuilder();
            var net = GabagoolNetworkController.Instance;
            if (net != null)
                sb.AppendLine(net.StatusMessage);
            sb.AppendLine();
            if (players.Length == 0)
            {
                sb.AppendLine("Waiting for players...");
                return sb.ToString();
            }

            System.Array.Sort(players, (a, b) => a.OwnerClientId.CompareTo(b.OwnerClientId));
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController p = players[i];
                string you = p.IsOwner ? "  (you)" : string.Empty;
                sb.AppendLine(p.GetDisplayName() + you);
                sb.AppendLine("  " + GameConfig.GetCompanyName(p.CompanyId.Value));
            }

            return sb.ToString();
        }

        private string BuildMessages(PhoneFeed feed)
        {
            var sb = new StringBuilder();
            sb.AppendLine("Notifications");
            if (feed == null || feed.Notices.Count == 0)
                sb.AppendLine("No messages yet.");
            else
            {
                int n = Mathf.Min(8, feed.Notices.Count);
                for (int i = 0; i < n; i++)
                {
                    PhoneNotice notice = feed.Notices[i];
                    sb.AppendLine(notice.Title + "  ·  " + notice.Body);
                }
            }

            sb.AppendLine();
            if (Gabagool.NpcLife.NpcLifeRuntime.Instance != null)
            {
                Gabagool.NpcLife.NpcLifeRuntime.Instance.AppendPhoneMessages(sb);
            }
            else
            {
                sb.AppendLine("Contacts");
                sb.AppendLine("NPC life systems are still starting.");
            }

            return sb.ToString();
        }

        private void RefreshMap()
        {
            if (_mapRoot == null)
                return;

            var points = new List<MapPoint>();
            var players = Object.FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController p = players[i];
                if (p == null)
                    continue;
                points.Add(new MapPoint
                {
                    Position = p.transform.position,
                    Color = GameConfig.GetCompanyColor(p.CompanyId.Value),
                    Size = p.IsOwner ? 16f : 12f
                });
            }

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null)
                    continue;
                Color c = b.IsOwned ? GameConfig.GetCompanyColor(b.OwnerCompanyId.Value) : new Color(0.75f, 0.75f, 0.78f);
                points.Add(new MapPoint { Position = b.transform.position, Color = c, Size = 10f });
            }

            var spawns = Object.FindObjectsByType<SpawnPoint>(FindObjectsSortMode.None);
            for (int i = 0; i < spawns.Length; i++)
            {
                if (spawns[i] == null)
                    continue;
                points.Add(new MapPoint
                {
                    Position = spawns[i].transform.position,
                    Color = new Color(0.35f, 0.85f, 0.45f),
                    Size = 8f
                });
            }

            RefreshFastTravelMarkers();
            for (int i = 0; i < _fastTravelMarkers.Count; i++)
            {
                Transform marker = _fastTravelMarkers[i];
                if (marker == null)
                    continue;
                points.Add(new MapPoint
                {
                    Position = marker.position,
                    Color = new Color(0.95f, 0.82f, 0.28f),
                    Size = 11f
                });
            }

            EnsureDots(points.Count);
            if (points.Count == 0)
                return;

            float minX = points[0].Position.x, maxX = minX;
            float minZ = points[0].Position.z, maxZ = minZ;
            for (int i = 1; i < points.Count; i++)
            {
                minX = Mathf.Min(minX, points[i].Position.x);
                maxX = Mathf.Max(maxX, points[i].Position.x);
                minZ = Mathf.Min(minZ, points[i].Position.z);
                maxZ = Mathf.Max(maxZ, points[i].Position.z);
            }

            float pad = 12f;
            minX -= pad;
            maxX += pad;
            minZ -= pad;
            maxZ += pad;
            float spanX = Mathf.Max(8f, maxX - minX);
            float spanZ = Mathf.Max(8f, maxZ - minZ);

            RectTransform mapBg = _mapRoot.Find("MapBg") as RectTransform;
            Vector2 size = mapBg != null ? mapBg.rect.size : new Vector2(320f, 420f);
            for (int i = 0; i < _mapDots.Count; i++)
            {
                Image dot = _mapDots[i];
                if (i >= points.Count)
                {
                    dot.gameObject.SetActive(false);
                    continue;
                }

                MapPoint pt = points[i];
                float nx = (pt.Position.x - minX) / spanX;
                float nz = (pt.Position.z - minZ) / spanZ;
                var rect = dot.rectTransform;
                rect.SetParent(mapBg != null ? mapBg : _mapRoot, false);
                rect.anchorMin = new Vector2(nx, nz);
                rect.anchorMax = new Vector2(nx, nz);
                rect.pivot = new Vector2(0.5f, 0.5f);
                rect.sizeDelta = new Vector2(pt.Size, pt.Size);
                rect.anchoredPosition = Vector2.zero;
                dot.color = pt.Color;
                dot.gameObject.SetActive(true);
            }
        }

        private void RefreshFastTravelMarkers()
        {
            if (Time.unscaledTime < _nextMarkerScan)
                return;
            _nextMarkerScan = Time.unscaledTime + 1.5f;
            _fastTravelMarkers.Clear();

            var transforms = Object.FindObjectsByType<Transform>(FindObjectsSortMode.None);
            for (int i = 0; i < transforms.Length; i++)
            {
                Transform t = transforms[i];
                if (t == null)
                    continue;
                if (t.name == "FastTravelPoint" || t.name == "FastTravel_Marker")
                    _fastTravelMarkers.Add(t);
            }
        }

        private void EnsureDots(int count)
        {
            while (_mapDots.Count < count)
            {
                var img = CreateImage(_mapRoot, "Dot" + _mapDots.Count, PhoneSprites.Circle, Color.white);
                img.raycastTarget = false;
                _mapDots.Add(img);
            }
        }

        private void ClearExtras()
        {
            for (int i = 0; i < _appExtras.Count; i++)
            {
                if (_appExtras[i] != null)
                    Object.Destroy(_appExtras[i]);
            }
            _appExtras.Clear();
        }

        private static int ReadCash()
        {
            PlayerController local = PlayerController.LocalPlayer;
            var economy = CompanyEconomyManager.Instance;
            if (local == null || economy == null)
                return 0;
            return economy.GetCash(local.CompanyId.Value);
        }

        private static string TitleFor(PhoneAppId app)
        {
            switch (app)
            {
                case PhoneAppId.Wallet: return TextDB.Get("bank_title", "Wallet");
                case PhoneAppId.Businesses: return TextDB.Get("pause_businesses", "Businesses");
                case PhoneAppId.Map: return TextDB.Get("pause_map", "Map");
                case PhoneAppId.Clock: return "Clock";
                case PhoneAppId.Players: return "Players";
                case PhoneAppId.Messages: return "Messages";
                case PhoneAppId.Settings: return TextDB.Get("pause_settings", "Settings");
                default: return "Home";
            }
        }

        private static string AppTextKey(PhoneAppId id)
        {
            switch (id)
            {
                case PhoneAppId.Wallet: return "bank_title";
                case PhoneAppId.Businesses: return "pause_businesses";
                case PhoneAppId.Map: return "pause_map";
                case PhoneAppId.Settings: return "pause_settings";
                default: return null;
            }
        }

        private static string QualityText(string quality)
        {
            switch (quality)
            {
                case "Potato": return TextDB.Get("settings_value_potato", quality);
                case "Low": return TextDB.Get("value_low", quality);
                case "Medium": return TextDB.Get("value_medium", quality);
                case "High": return TextDB.Get("value_high", quality);
                default: return quality;
            }
        }

        private static Image CreateImage(Transform parent, string name, Sprite sprite, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            var image = go.GetComponent<Image>();
            image.sprite = sprite;
            image.type = Image.Type.Sliced;
            image.color = color;
            image.raycastTarget = true;
            return image;
        }

        private static Text CreateLabel(Transform parent, string name, string content, int size, Color color, TextAnchor anchor, FontStyle style = FontStyle.Normal)
        {
            return VegasUi.CreateText(parent, name, content, size, color, anchor, style);
        }

        private static RectTransform CreateEmpty(Transform parent, string name)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            return rect;
        }

        private static Button CreateButton(Transform parent, string name, string label, UnityEngine.Events.UnityAction onClick, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(Button));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            var image = go.GetComponent<Image>();
            image.sprite = PhoneSprites.Round16;
            image.type = Image.Type.Sliced;
            image.color = color;
            var button = go.GetComponent<Button>();
            button.targetGraphic = image;
            if (onClick != null)
                button.onClick.AddListener(onClick);
            if (!string.IsNullOrEmpty(label))
            {
                var text = VegasUi.CreateText(rect, "Label", label, 16, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);
                VegasUi.Stretch(text.rectTransform, 6f, 4f);
            }
            return button;
        }

        private static void Stretch(RectTransform rect, float padX, float padY)
        {
            VegasUi.Stretch(rect, padX, padY);
        }

        private struct MapPoint
        {
            public Vector3 Position;
            public Color Color;
            public float Size;
        }
    }
}
