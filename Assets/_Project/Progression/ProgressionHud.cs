using UnityEngine;
using UnityEngine.UI;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.Progression
{
    /// <summary>
    /// Self-contained Skills page opened from the phone, plus a level-up toast.
    /// PhoneUi has no app registration hook, so this overlay sits on the phone chrome.
    /// </summary>
    public sealed class ProgressionHud : MonoBehaviour
    {
        private static readonly Color Frame = new Color(0.07f, 0.07f, 0.09f, 0.98f);
        private static readonly Color Card = new Color(0.14f, 0.15f, 0.20f, 1f);
        private static readonly Color Gold = new Color(0.95f, 0.78f, 0.28f, 1f);
        private static readonly Color Cream = new Color(0.96f, 0.94f, 0.90f, 1f);
        private static readonly Color Muted = new Color(0.70f, 0.72f, 0.76f, 1f);
        private static readonly Color Accent = new Color(0.42f, 0.28f, 0.72f, 1f);

        private Canvas _canvas;
        private RectTransform _phoneAnchor;
        private GameObject _skillsButton;
        private GameObject _panel;
        private Text _header;
        private Text _effects;
        private Text _toast;
        private RectTransform _toastRoot;
        private readonly Text[] _skillLabels = new Text[ProgressionIds.SkillCount];
        private readonly Button[] _skillButtons = new Button[ProgressionIds.SkillCount];
        private readonly Button[] _perkButtons = new Button[ProgressionIds.PerkChoiceCount];
        private readonly Text[] _perkLabels = new Text[ProgressionIds.PerkChoiceCount];
        private GameObject _perkRoot;
        private float _toastUntil;
        private bool _panelOpen;
        private float _nextRefresh;

        private void Awake()
        {
            Build();
        }

        private void Update()
        {
            bool play = PlayerController.LocalPlayer != null;
            if (_canvas != null)
                _canvas.gameObject.SetActive(play);

            bool phoneOpen = PhoneHudGate.IsPhoneOpen;
            if (_skillsButton != null)
                _skillsButton.SetActive(play && phoneOpen);
            if (_phoneAnchor != null)
                _phoneAnchor.gameObject.SetActive(play && phoneOpen);

            if (!phoneOpen && _panelOpen)
                SetPanelOpen(false);

            if (ProgressionRuntime.TryConsumeLevelUp(out int newLevel))
                ShowToast("Level " + newLevel, "Skill point ready. Open Skills on your phone.");

            TickToast();

            if (_panelOpen && Time.unscaledTime >= _nextRefresh)
            {
                _nextRefresh = Time.unscaledTime + 0.15f;
                RefreshPanel();
            }
        }

        private void Build()
        {
            VegasUi.EnsureEventSystem();
            _canvas = VegasUi.CreateCanvas("ProgressionCanvas", 92);
            DontDestroyOnLoad(_canvas.gameObject);

            BuildToast();
            BuildPhoneChrome();
            BuildPanel();
            SetPanelOpen(false);
        }

        private void BuildToast()
        {
            var image = CreateImage(_canvas.transform, "LevelToast", new Color(0.10f, 0.08f, 0.16f, 0.94f));
            _toastRoot = image.rectTransform;
            _toastRoot.anchorMin = new Vector2(0.5f, 1f);
            _toastRoot.anchorMax = new Vector2(0.5f, 1f);
            _toastRoot.pivot = new Vector2(0.5f, 1f);
            _toastRoot.anchoredPosition = new Vector2(0f, -72f);
            _toastRoot.sizeDelta = new Vector2(520f, 52f);
            _toast = VegasUi.CreateText(_toastRoot, "ToastText", string.Empty, 18, Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            VegasUi.Stretch(_toast.rectTransform, 12f, 6f);
            _toastRoot.gameObject.SetActive(false);
        }

        private void BuildPhoneChrome()
        {
            var anchor = new GameObject("PhoneAnchor", typeof(RectTransform));
            _phoneAnchor = anchor.GetComponent<RectTransform>();
            _phoneAnchor.SetParent(_canvas.transform, false);
            _phoneAnchor.anchorMin = new Vector2(1f, 0f);
            _phoneAnchor.anchorMax = new Vector2(1f, 0f);
            _phoneAnchor.pivot = new Vector2(1f, 0f);
            _phoneAnchor.sizeDelta = new Vector2(390f, 760f);
            _phoneAnchor.anchoredPosition = new Vector2(-28f, 28f);

            var button = CreateButton(_phoneAnchor, "SkillsApp", "Skills", TogglePanel, Accent);
            var rect = button.GetComponent<RectTransform>();
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(0f, 1f);
            rect.pivot = new Vector2(0f, 1f);
            rect.sizeDelta = new Vector2(104f, 104f);
            rect.anchoredPosition = new Vector2(128f, -312f);
            _skillsButton = button.gameObject;
        }

        private void BuildPanel()
        {
            var frame = CreateImage(_phoneAnchor, "SkillsPanel", Frame);
            _panel = frame.gameObject;
            var rect = frame.rectTransform;
            rect.anchorMin = new Vector2(0f, 0f);
            rect.anchorMax = new Vector2(1f, 1f);
            rect.offsetMin = new Vector2(18f, 28f);
            rect.offsetMax = new Vector2(-18f, -52f);

            var back = CreateButton(rect, "Back", "Back", () => SetPanelOpen(false), Card);
            PlaceTop(back.GetComponent<RectTransform>(), -8f, 34f, 8f);

            _header = VegasUi.CreateText(rect, "Header", "Skills", 20, Cream, TextAnchor.UpperLeft, FontStyle.Bold);
            var headerRect = _header.rectTransform;
            headerRect.anchorMin = new Vector2(0f, 1f);
            headerRect.anchorMax = new Vector2(1f, 1f);
            headerRect.pivot = new Vector2(0f, 1f);
            headerRect.anchoredPosition = new Vector2(12f, -48f);
            headerRect.sizeDelta = new Vector2(-24f, 72f);

            float y = -128f;
            for (int i = 0; i < ProgressionIds.SkillCount; i++)
            {
                SkillId skill = (SkillId)i;
                SkillInfo info = ProgressionCatalog.GetSkillInfo(skill);
                var row = CreateImage(rect, "Skill_" + info.Name, Card);
                PlaceTop(row.rectTransform, y, 62f, 10f);

                _skillLabels[i] = VegasUi.CreateText(row.rectTransform, "Label", info.Name, 15, Cream, TextAnchor.MiddleLeft);
                var labelRect = _skillLabels[i].rectTransform;
                labelRect.anchorMin = Vector2.zero;
                labelRect.anchorMax = Vector2.one;
                labelRect.offsetMin = new Vector2(10f, 4f);
                labelRect.offsetMax = new Vector2(-78f, -4f);

                int captured = i;
                var plus = CreateButton(row.rectTransform, "Plus", "+", () => Spend((SkillId)captured), Accent);
                var plusRect = plus.GetComponent<RectTransform>();
                plusRect.anchorMin = new Vector2(1f, 0.5f);
                plusRect.anchorMax = new Vector2(1f, 0.5f);
                plusRect.pivot = new Vector2(1f, 0.5f);
                plusRect.anchoredPosition = new Vector2(-8f, 0f);
                plusRect.sizeDelta = new Vector2(56f, 40f);
                _skillButtons[i] = plus;
                y -= 68f;
            }

            _perkRoot = new GameObject("Perks", typeof(RectTransform));
            var perkRect = _perkRoot.GetComponent<RectTransform>();
            perkRect.SetParent(rect, false);
            perkRect.anchorMin = new Vector2(0f, 0f);
            perkRect.anchorMax = new Vector2(1f, 0f);
            perkRect.pivot = new Vector2(0.5f, 0f);
            perkRect.anchoredPosition = new Vector2(0f, 78f);
            perkRect.sizeDelta = new Vector2(-16f, 150f);

            var perkTitle = VegasUi.CreateText(perkRect, "PerkTitle", "Choose a perk", 15, Gold, TextAnchor.UpperLeft, FontStyle.Bold);
            var perkTitleRect = perkTitle.rectTransform;
            perkTitleRect.anchorMin = new Vector2(0f, 1f);
            perkTitleRect.anchorMax = new Vector2(1f, 1f);
            perkTitleRect.pivot = new Vector2(0f, 1f);
            perkTitleRect.anchoredPosition = Vector2.zero;
            perkTitleRect.sizeDelta = new Vector2(0f, 22f);

            for (int i = 0; i < ProgressionIds.PerkChoiceCount; i++)
            {
                int captured = i;
                var perkBtn = CreateButton(perkRect, "Perk" + i, "Perk", () => PickPerk(captured), Card);
                var perkBtnRect = perkBtn.GetComponent<RectTransform>();
                perkBtnRect.anchorMin = new Vector2(0f, 1f);
                perkBtnRect.anchorMax = new Vector2(1f, 1f);
                perkBtnRect.pivot = new Vector2(0.5f, 1f);
                perkBtnRect.anchoredPosition = new Vector2(0f, -26f - i * 40f);
                perkBtnRect.sizeDelta = new Vector2(0f, 36f);
                _perkButtons[i] = perkBtn;
                _perkLabels[i] = perkBtn.GetComponentInChildren<Text>();
            }

            _effects = VegasUi.CreateText(rect, "Effects", string.Empty, 13, Muted, TextAnchor.LowerLeft);
            var effectsRect = _effects.rectTransform;
            effectsRect.anchorMin = new Vector2(0f, 0f);
            effectsRect.anchorMax = new Vector2(1f, 0f);
            effectsRect.pivot = new Vector2(0f, 0f);
            effectsRect.anchoredPosition = new Vector2(10f, 8f);
            effectsRect.sizeDelta = new Vector2(-20f, 68f);
        }

        private void TogglePanel()
        {
            SetPanelOpen(!_panelOpen);
        }

        private void SetPanelOpen(bool open)
        {
            _panelOpen = open;
            if (_panel != null)
                _panel.SetActive(open);
            if (open)
                RefreshPanel();
        }

        private void RefreshPanel()
        {
            if (!ProgressionQuery.TryGetLocal(out PlayerProgressNet state))
            {
                if (_header != null)
                    _header.text = "Skills\nWaiting for server sync...";
                return;
            }

            int need = ProgressionCatalog.XpToNextLevel(state);
            string xpLine = state.Level >= ProgressionIds.MaxLevel
                ? "Max level"
                : "XP  " + state.Xp + " / " + need;
            _header.text = "Level " + state.Level + "   ·   " + xpLine +
                           "\nPoints " + state.UnspentSkillPoints +
                           "   Perk picks " + state.UnspentPerkPicks;

            for (int i = 0; i < ProgressionIds.SkillCount; i++)
            {
                SkillInfo info = ProgressionCatalog.GetSkillInfo(i);
                int rank = state.GetSkill(info.Id);
                if (_skillLabels[i] != null)
                    _skillLabels[i].text = info.Name + "  " + rank + "/" + ProgressionIds.MaxSkillRank + "\n" + info.Summary;
                if (_skillButtons[i] != null)
                    _skillButtons[i].interactable = state.UnspentSkillPoints > 0 && rank < ProgressionIds.MaxSkillRank;
            }

            bool showPerks = state.UnspentPerkPicks > 0;
            if (_perkRoot != null)
                _perkRoot.SetActive(showPerks);
            if (showPerks)
            {
                for (int i = 0; i < ProgressionIds.PerkChoiceCount; i++)
                {
                    int perkId = state.GetPendingPerk(i);
                    bool valid = perkId > 0;
                    if (_perkButtons[i] != null)
                        _perkButtons[i].gameObject.SetActive(valid);
                    if (valid && _perkLabels[i] != null)
                        _perkLabels[i].text = ProgressionCatalog.PerkName(perkId) + "  ·  " + ProgressionCatalog.PerkSummary(perkId);
                }
            }

            if (_effects != null)
                _effects.text = ProgressionQuery.DescribeLocalEffects();
        }

        private void Spend(SkillId skill)
        {
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub != null)
                hub.RequestSpendSkill(skill);
        }

        private void PickPerk(int choiceIndex)
        {
            if (!ProgressionQuery.TryGetLocal(out PlayerProgressNet state))
                return;
            int perkId = state.GetPendingPerk(choiceIndex);
            if (perkId <= 0)
                return;
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub != null)
                hub.RequestPickPerk(perkId);
        }

        private void ShowToast(string title, string body)
        {
            if (_toast == null || _toastRoot == null)
                return;
            _toast.text = title + "  ·  " + body;
            _toastRoot.gameObject.SetActive(true);
            _toastUntil = Time.unscaledTime + 3.2f;
        }

        private void TickToast()
        {
            if (_toastRoot != null && _toastRoot.gameObject.activeSelf && Time.unscaledTime > _toastUntil)
                _toastRoot.gameObject.SetActive(false);
        }

        private static void PlaceTop(RectTransform rect, float y, float height, float padX)
        {
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(1f, 1f);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.anchoredPosition = new Vector2(0f, y);
            rect.sizeDelta = new Vector2(-padX * 2f, height);
        }

        private static Image CreateImage(Transform parent, string name, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            var image = go.GetComponent<Image>();
            image.sprite = PhoneSprites.Round16;
            image.type = Image.Type.Sliced;
            image.color = color;
            image.raycastTarget = true;
            return image;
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
            var text = VegasUi.CreateText(rect, "Label", label, 16, Color.white, TextAnchor.MiddleCenter, FontStyle.Bold);
            VegasUi.Stretch(text.rectTransform, 6f, 4f);
            return button;
        }
    }
}
