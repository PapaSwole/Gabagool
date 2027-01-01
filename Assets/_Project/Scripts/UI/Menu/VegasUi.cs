using UnityEngine;
using UnityEngine.Events;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace Gabagool.UI
{
    public static class VegasUi
    {
        public static readonly Color Backdrop = new Color(0.05f, 0.04f, 0.06f, 0.94f);
        public static readonly Color Panel = new Color(0.09f, 0.07f, 0.08f, 0.96f);
        public static readonly Color PanelBorder = new Color(0.78f, 0.62f, 0.22f, 1f);
        public static readonly Color Gold = new Color(0.95f, 0.78f, 0.28f, 1f);
        public static readonly Color GoldDim = new Color(0.72f, 0.56f, 0.18f, 1f);
        public static readonly Color Cream = new Color(0.96f, 0.93f, 0.86f, 1f);
        public static readonly Color Muted = new Color(0.72f, 0.68f, 0.60f, 1f);
        public static readonly Color Button = new Color(0.16f, 0.12f, 0.10f, 1f);
        public static readonly Color ButtonHover = new Color(0.28f, 0.20f, 0.10f, 1f);
        public static readonly Color Danger = new Color(0.72f, 0.22f, 0.22f, 1f);
        public static readonly Color Field = new Color(0.07f, 0.06f, 0.07f, 1f);

        private static Font _font;
        private static Sprite _whiteSprite;

        public static Font Font
        {
            get
            {
                if (_font == null)
                {
                    _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                    if (_font == null)
                        _font = Resources.GetBuiltinResource<Font>("Arial.ttf");
                }
                return _font;
            }
        }

        public static Sprite WhiteSprite
        {
            get
            {
                if (_whiteSprite == null)
                {
                    var tex = Texture2D.whiteTexture;
                    _whiteSprite = Sprite.Create(tex, new Rect(0f, 0f, tex.width, tex.height), new Vector2(0.5f, 0.5f), 100f);
                }
                return _whiteSprite;
            }
        }

        public static void EnsureEventSystem()
        {
            if (EventSystem.current != null)
                return;

            var es = new GameObject("EventSystem");
            es.AddComponent<EventSystem>();
            es.AddComponent<InputSystemUIInputModule>();
        }

        public static Canvas CreateCanvas(string name, int sortingOrder)
        {
            EnsureEventSystem();

            var go = new GameObject(name);
            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = sortingOrder;
            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;
            go.AddComponent<GraphicRaycaster>();
            return canvas;
        }

        public static RectTransform CreatePanel(Transform parent, string name, Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = anchorMin;
            rect.anchorMax = anchorMax;
            rect.offsetMin = offsetMin;
            rect.offsetMax = offsetMax;
            var image = go.GetComponent<Image>();
            image.sprite = WhiteSprite;
            image.color = color;
            image.raycastTarget = true;
            return rect;
        }

        public static Text CreateText(Transform parent, string name, string content, int size, Color color, TextAnchor anchor, FontStyle style = FontStyle.Normal)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Text));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            Stretch(rect);
            var text = go.GetComponent<Text>();
            text.font = Font;
            text.fontSize = size;
            text.color = color;
            text.alignment = anchor;
            text.fontStyle = style;
            text.text = content;
            text.horizontalOverflow = HorizontalWrapMode.Wrap;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            text.raycastTarget = false;
            return text;
        }

        public static Button CreateButton(Transform parent, string name, string label, UnityAction onClick, Color? background = null)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(Button));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.sizeDelta = new Vector2(0f, 52f);

            var image = go.GetComponent<Image>();
            image.sprite = WhiteSprite;
            image.color = background ?? Button;

            var button = go.GetComponent<Button>();
            var colors = button.colors;
            colors.normalColor = Color.white;
            colors.highlightedColor = new Color(1.15f, 1.08f, 0.85f, 1f);
            colors.pressedColor = new Color(0.85f, 0.75f, 0.45f, 1f);
            colors.disabledColor = new Color(0.45f, 0.45f, 0.45f, 0.7f);
            colors.fadeDuration = 0.08f;
            button.colors = colors;
            button.targetGraphic = image;
            if (onClick != null)
                button.onClick.AddListener(onClick);

            var text = CreateText(rect, "Label", label, 22, Gold, TextAnchor.MiddleCenter, FontStyle.Bold);
            Stretch(text.rectTransform, 12f, 4f);
            return button;
        }

        public static InputField CreateInput(Transform parent, string name, string placeholder, string value)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(InputField));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.sizeDelta = new Vector2(0f, 44f);

            var image = go.GetComponent<Image>();
            image.sprite = WhiteSprite;
            image.color = Field;

            var text = CreateText(rect, "Text", value ?? string.Empty, 20, Cream, TextAnchor.MiddleLeft);
            Stretch(text.rectTransform, 12f, 6f);
            text.supportRichText = false;
            text.raycastTarget = true;

            var placeholderText = CreateText(rect, "Placeholder", placeholder, 20, Muted, TextAnchor.MiddleLeft, FontStyle.Italic);
            Stretch(placeholderText.rectTransform, 12f, 6f);

            var input = go.GetComponent<InputField>();
            input.textComponent = text;
            input.placeholder = placeholderText;
            input.text = value ?? string.Empty;
            input.caretColor = Gold;
            input.selectionColor = new Color(Gold.r, Gold.g, Gold.b, 0.35f);
            return input;
        }

        public static Slider CreateSlider(Transform parent, string name, float min, float max, float value)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Slider));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.sizeDelta = new Vector2(0f, 28f);

            var background = CreatePanel(rect, "Background", Vector2.zero, Vector2.one, new Vector2(0f, 10f), new Vector2(0f, -10f), Field);
            background.GetComponent<Image>().raycastTarget = true;

            var fillArea = CreatePanel(rect, "Fill Area", Vector2.zero, Vector2.one, new Vector2(6f, 10f), new Vector2(-6f, -10f), Color.clear);
            fillArea.GetComponent<Image>().raycastTarget = false;
            var fill = CreatePanel(fillArea, "Fill", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, Gold);
            fill.GetComponent<Image>().raycastTarget = false;

            var handleArea = CreatePanel(rect, "Handle Slide Area", Vector2.zero, Vector2.one, new Vector2(8f, 0f), new Vector2(-8f, 0f), Color.clear);
            handleArea.GetComponent<Image>().raycastTarget = false;
            var handle = CreatePanel(handleArea, "Handle", new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(-10f, 2f), new Vector2(10f, -2f), Cream);

            var slider = go.GetComponent<Slider>();
            slider.minValue = min;
            slider.maxValue = max;
            slider.value = value;
            slider.fillRect = fill;
            slider.handleRect = handle;
            slider.targetGraphic = handle.GetComponent<Image>();
            slider.direction = Slider.Direction.LeftToRight;
            return slider;
        }

        public static Toggle CreateToggle(Transform parent, string name, string label, bool isOn)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(Toggle));
            var rect = go.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.sizeDelta = new Vector2(0f, 36f);

            var box = CreatePanel(rect, "Background", new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, -14f), new Vector2(28f, 14f), Field);
            var check = CreatePanel(box, "Checkmark", Vector2.zero, Vector2.one, new Vector2(5f, 5f), new Vector2(-5f, -5f), Gold);

            var text = CreateText(rect, "Label", label, 20, Cream, TextAnchor.MiddleLeft);
            var textRect = text.rectTransform;
            textRect.anchorMin = Vector2.zero;
            textRect.anchorMax = Vector2.one;
            textRect.offsetMin = new Vector2(40f, 0f);
            textRect.offsetMax = Vector2.zero;

            var toggle = go.GetComponent<Toggle>();
            toggle.targetGraphic = box.GetComponent<Image>();
            toggle.graphic = check.GetComponent<Image>();
            toggle.isOn = isOn;
            return toggle;
        }

        public static VerticalLayoutGroup AddVerticalLayout(RectTransform rect, int padding, float spacing)
        {
            var layout = rect.gameObject.AddComponent<VerticalLayoutGroup>();
            layout.padding = new RectOffset(padding, padding, padding, padding);
            layout.spacing = spacing;
            layout.childAlignment = TextAnchor.UpperCenter;
            layout.childControlWidth = true;
            layout.childControlHeight = false;
            layout.childForceExpandWidth = true;
            layout.childForceExpandHeight = false;
            return layout;
        }

        public static LayoutElement SetHeight(Component component, float height)
        {
            var element = component.gameObject.GetComponent<LayoutElement>();
            if (element == null)
                element = component.gameObject.AddComponent<LayoutElement>();
            element.minHeight = height;
            element.preferredHeight = height;
            return element;
        }

        public static void Stretch(RectTransform rect, float padX = 0f, float padY = 0f)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = new Vector2(padX, padY);
            rect.offsetMax = new Vector2(-padX, -padY);
        }
    }
}
