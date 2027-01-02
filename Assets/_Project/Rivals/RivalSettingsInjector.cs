using UnityEngine;
using UnityEngine.UI;
using Gabagool.UI;

namespace Gabagool.Rivals
{
    /// <summary>
    /// Adds rival toggle and difficulty to the existing main-menu Settings card
    /// without editing SettingsPanel.
    /// </summary>
    public sealed class RivalSettingsInjector : MonoBehaviour
    {
        private bool _injected;
        private Text _difficultyLabel;
        private Toggle _enabledToggle;

        private void Update()
        {
            if (_injected)
            {
                Refresh();
                return;
            }

            TryInject();
        }

        private void TryInject()
        {
            Transform panel = FindNamed("SettingsPanel");
            if (panel == null)
                return;

            Transform card = panel.Find("Card");
            if (card == null)
                return;

            RivalSettings.EnsureLoaded();

            var title = VegasUi.CreateText(card, "RivalSettingsTitle", "RIVAL TYCOONS", 18, VegasUi.Gold, TextAnchor.MiddleLeft, FontStyle.Bold);
            VegasUi.SetHeight(title, 24f);
            title.transform.SetSiblingIndex(Mathf.Max(0, card.childCount - 2));

            _enabledToggle = VegasUi.CreateToggle(card, "RivalsEnabled", "Rival tycoons active", RivalSettings.Enabled);
            VegasUi.SetHeight(_enabledToggle, 36f);
            _enabledToggle.transform.SetSiblingIndex(Mathf.Max(0, card.childCount - 2));
            _enabledToggle.onValueChanged.AddListener(RivalSettings.SetEnabled);

            var caption = VegasUi.CreateText(card, "RivalDiffLabel", "Rival difficulty", 18, VegasUi.Muted, TextAnchor.MiddleLeft);
            VegasUi.SetHeight(caption, 22f);
            caption.transform.SetSiblingIndex(Mathf.Max(0, card.childCount - 2));

            var row = VegasUi.CreatePanel(card, "RivalDiffRow", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, Color.clear);
            VegasUi.SetHeight(row, 48f);
            row.GetComponent<Image>().raycastTarget = false;
            row.transform.SetSiblingIndex(Mathf.Max(0, card.childCount - 2));

            var prev = VegasUi.CreateButton(row, "Prev", "<", () => RivalSettings.CycleDifficulty(-1));
            var prevRect = prev.GetComponent<RectTransform>();
            prevRect.anchorMin = new Vector2(0f, 0f);
            prevRect.anchorMax = new Vector2(0f, 1f);
            prevRect.pivot = new Vector2(0f, 0.5f);
            prevRect.sizeDelta = new Vector2(56f, 0f);
            prevRect.anchoredPosition = Vector2.zero;

            var next = VegasUi.CreateButton(row, "Next", ">", () => RivalSettings.CycleDifficulty(1));
            var nextRect = next.GetComponent<RectTransform>();
            nextRect.anchorMin = new Vector2(1f, 0f);
            nextRect.anchorMax = new Vector2(1f, 1f);
            nextRect.pivot = new Vector2(1f, 0.5f);
            nextRect.sizeDelta = new Vector2(56f, 0f);
            nextRect.anchoredPosition = Vector2.zero;

            _difficultyLabel = VegasUi.CreateText(row, "Value", RivalSettings.DifficultyLabel(RivalSettings.Difficulty), 20, VegasUi.Cream, TextAnchor.MiddleCenter, FontStyle.Bold);
            var valueRect = _difficultyLabel.rectTransform;
            valueRect.anchorMin = Vector2.zero;
            valueRect.anchorMax = Vector2.one;
            valueRect.offsetMin = new Vector2(64f, 0f);
            valueRect.offsetMax = new Vector2(-64f, 0f);

            var cardRect = card as RectTransform;
            if (cardRect != null)
            {
                cardRect.offsetMin = new Vector2(cardRect.offsetMin.x, cardRect.offsetMin.y - 90f);
                cardRect.offsetMax = new Vector2(cardRect.offsetMax.x, cardRect.offsetMax.y + 20f);
            }

            _injected = true;
            Refresh();
        }

        private static Transform FindNamed(string name)
        {
            Transform[] all = FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < all.Length; i++)
            {
                if (all[i] != null && all[i].name == name)
                    return all[i];
            }

            return null;
        }

        private void Refresh()
        {
            RivalSettings.EnsureLoaded();
            if (_difficultyLabel != null)
                _difficultyLabel.text = RivalSettings.DifficultyLabel(RivalSettings.Difficulty);
            if (_enabledToggle != null && _enabledToggle.isOn != RivalSettings.Enabled)
                _enabledToggle.SetIsOnWithoutNotify(RivalSettings.Enabled);
        }
    }
}
