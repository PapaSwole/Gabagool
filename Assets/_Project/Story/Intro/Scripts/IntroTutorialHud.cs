using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;
using Gabagool.UI;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Local dialogue panel. Sorting sits under the phone so Wallet stays usable.
    /// </summary>
    public sealed class IntroTutorialHud
    {
        private Canvas _canvas;
        private RectTransform _panel;
        private Text _speaker;
        private Text _body;
        private Text _hint;
        private Text _progress;
        private Button _continue;
        private Button _skip;
        private bool _built;

        public Canvas Canvas => _canvas;
        public bool IsBuilt => _built;

        public void Build(UnityAction onContinue, UnityAction onSkip)
        {
            if (_built)
                return;

            VegasUi.EnsureEventSystem();
            _canvas = VegasUi.CreateCanvas("IntroTutorialCanvas", 80);
            Object.DontDestroyOnLoad(_canvas.gameObject);

            _panel = VegasUi.CreatePanel(_canvas.transform, "Dialogue",
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(-420f, 28f), new Vector2(420f, 248f),
                VegasUi.Panel);

            var border = VegasUi.CreatePanel(_panel, "GoldLine",
                new Vector2(0f, 1f), new Vector2(1f, 1f),
                new Vector2(0f, -4f), new Vector2(0f, 0f),
                VegasUi.Gold);
            border.GetComponent<Image>().raycastTarget = false;

            _speaker = VegasUi.CreateText(_panel, "Speaker", IntroTutorialIds.MentorName, 22, VegasUi.Gold, TextAnchor.UpperLeft, FontStyle.Bold);
            StretchBand(_speaker.rectTransform, 18f, 16f, 200f, 32f, topAnchor: true);

            _progress = VegasUi.CreateText(_panel, "Progress", "", 16, VegasUi.Muted, TextAnchor.UpperRight);
            StretchBand(_progress.rectTransform, 18f, 16f, 200f, 32f, topAnchor: true);

            _body = VegasUi.CreateText(_panel, "Body", "", 20, VegasUi.Cream, TextAnchor.UpperLeft);
            var bodyRect = _body.rectTransform;
            bodyRect.anchorMin = Vector2.zero;
            bodyRect.anchorMax = Vector2.one;
            bodyRect.offsetMin = new Vector2(18f, 78f);
            bodyRect.offsetMax = new Vector2(-18f, -52f);

            _hint = VegasUi.CreateText(_panel, "Hint", "", 16, VegasUi.GoldDim, TextAnchor.MiddleLeft);
            var hintRect = _hint.rectTransform;
            hintRect.anchorMin = new Vector2(0f, 0f);
            hintRect.anchorMax = new Vector2(1f, 0f);
            hintRect.pivot = new Vector2(0.5f, 0f);
            hintRect.anchoredPosition = new Vector2(0f, 56f);
            hintRect.sizeDelta = new Vector2(-36f, 22f);

            _continue = VegasUi.CreateButton(_panel, "Continue", "Continue", onContinue, VegasUi.Button);
            var continueRect = _continue.GetComponent<RectTransform>();
            continueRect.anchorMin = new Vector2(1f, 0f);
            continueRect.anchorMax = new Vector2(1f, 0f);
            continueRect.pivot = new Vector2(1f, 0f);
            continueRect.anchoredPosition = new Vector2(-18f, 14f);
            continueRect.sizeDelta = new Vector2(160f, 40f);

            _skip = VegasUi.CreateButton(_panel, "Skip", "Skip tutorial  (F8)", onSkip, VegasUi.Button);
            var skipRect = _skip.GetComponent<RectTransform>();
            skipRect.anchorMin = new Vector2(0f, 0f);
            skipRect.anchorMax = new Vector2(0f, 0f);
            skipRect.pivot = new Vector2(0f, 0f);
            skipRect.anchoredPosition = new Vector2(18f, 14f);
            skipRect.sizeDelta = new Vector2(210f, 40f);

            _built = true;
            SetVisible(false);
        }

        public void SetVisible(bool visible)
        {
            if (_canvas != null)
                _canvas.gameObject.SetActive(visible);
        }

        public void Show(string body, string hint, int stepIndex, int stepCount, bool showContinue)
        {
            if (!_built)
                return;

            SetVisible(true);
            _speaker.text = IntroTutorialIds.MentorName;
            _body.text = body ?? string.Empty;
            _hint.text = hint ?? string.Empty;
            _progress.text = stepCount > 0 ? (stepIndex + 1) + " / " + stepCount : string.Empty;
            if (_continue != null)
                _continue.gameObject.SetActive(showContinue);
        }

        public void DestroyHud()
        {
            if (_canvas != null)
                Object.Destroy(_canvas.gameObject);
            _canvas = null;
            _built = false;
        }

        private static void StretchBand(RectTransform rect, float padX, float top, float width, float height, bool topAnchor)
        {
            rect.anchorMin = topAnchor ? new Vector2(0f, 1f) : Vector2.zero;
            rect.anchorMax = topAnchor ? new Vector2(1f, 1f) : new Vector2(1f, 0f);
            rect.pivot = topAnchor ? new Vector2(0.5f, 1f) : new Vector2(0.5f, 0f);
            rect.anchoredPosition = new Vector2(0f, topAnchor ? -top : top);
            rect.sizeDelta = new Vector2(-padX * 2f, height);
            _ = width;
        }
    }
}
