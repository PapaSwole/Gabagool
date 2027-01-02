using UnityEngine;
using UnityEngine.UI;
using Gabagool.UI;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Simple local dialogue panel. Lines come from JSON banks.
    /// </summary>
    public sealed class NpcDialogueUi : MonoBehaviour
    {
        private Canvas _canvas;
        private RectTransform _root;
        private Text _speaker;
        private Text _meta;
        private Text _body;
        private Text _affinity;
        private Button _chat;
        private Button _gossip;
        private Button _tip;
        private Button _ask;
        private Button _bye;
        private bool _built;
        private CursorLockMode _savedLock;
        private bool _savedVisible;
        private bool _open;

        public bool IsOpen => _open;

        public System.Action<string> OnChoice;

        private void Awake()
        {
            Build();
            SetOpen(false, restoreCursor: false);
        }

        public void Show(NpcPersona persona, string line, int affinity)
        {
            Build();
            _speaker.text = persona != null ? persona.DisplayName : "Local";
            string traits = persona != null && persona.Traits != null ? string.Join(", ", persona.Traits) : "";
            _meta.text = persona != null
                ? persona.Job + "  ·  " + persona.HomeDistrict + (string.IsNullOrEmpty(traits) ? "" : "  ·  " + traits)
                : "";
            _body.text = line ?? "";
            _affinity.text = "Affinity  " + affinity + AffinityPerkLabel(affinity);
            SetOpen(true, restoreCursor: false);
        }

        public void SetLine(string line, int affinity)
        {
            if (_body != null)
                _body.text = line ?? "";
            if (_affinity != null)
                _affinity.text = "Affinity  " + affinity + AffinityPerkLabel(affinity);
        }

        public void Close()
        {
            SetOpen(false, restoreCursor: true);
        }

        private void SetOpen(bool open, bool restoreCursor)
        {
            _open = open;
            if (_root != null)
                _root.gameObject.SetActive(open);

            if (open)
            {
                _savedLock = Cursor.lockState;
                _savedVisible = Cursor.visible;
                Cursor.lockState = CursorLockMode.None;
                Cursor.visible = true;
            }
            else if (restoreCursor)
            {
                Cursor.lockState = _savedLock;
                Cursor.visible = _savedVisible;
            }
        }

        private void Build()
        {
            if (_built)
                return;

            _canvas = VegasUi.CreateCanvas("NpcDialogueCanvas", 95);
            Object.DontDestroyOnLoad(_canvas.gameObject);

            _root = VegasUi.CreatePanel(_canvas.transform, "Dialogue",
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(-420f, 36f), new Vector2(420f, 340f),
                new Color(0.08f, 0.06f, 0.07f, 0.96f));

            _speaker = VegasUi.CreateText(_root, "Speaker", "", 28, VegasUi.Gold, TextAnchor.UpperLeft, FontStyle.Bold);
            Place(_speaker.rectTransform, 18f, -16f, -18f, -52f);

            _meta = VegasUi.CreateText(_root, "Meta", "", 16, VegasUi.Muted, TextAnchor.UpperLeft);
            Place(_meta.rectTransform, 18f, -52f, -18f, -78f);

            _body = VegasUi.CreateText(_root, "Body", "", 22, VegasUi.Cream, TextAnchor.UpperLeft);
            Place(_body.rectTransform, 18f, -86f, -18f, -188f);

            _affinity = VegasUi.CreateText(_root, "Affinity", "", 16, VegasUi.GoldDim, TextAnchor.UpperLeft);
            Place(_affinity.rectTransform, 18f, -188f, -18f, -214f);

            _chat = MakeButton("Chat", "Chat", new Vector2(18f, 18f), "greetings");
            _gossip = MakeButton("Gossip", "Gossip", new Vector2(178f, 18f), "gossip");
            _tip = MakeButton("Tip", "Tip", new Vector2(338f, 18f), "tips");
            _ask = MakeButton("Ask", "Ask favor", new Vector2(498f, 18f), "requests");
            _bye = MakeButton("Bye", "Goodbye", new Vector2(658f, 18f), "farewells");

            _built = true;
        }

        private Button MakeButton(string name, string label, Vector2 anchored, string choice)
        {
            Button button = VegasUi.CreateButton(_root, name, label, () => OnChoice?.Invoke(choice));
            var rect = button.GetComponent<RectTransform>();
            rect.anchorMin = new Vector2(0f, 0f);
            rect.anchorMax = new Vector2(0f, 0f);
            rect.pivot = new Vector2(0f, 0f);
            rect.anchoredPosition = anchored;
            rect.sizeDelta = new Vector2(148f, 44f);
            return button;
        }

        private static void Place(RectTransform rect, float left, float top, float right, float bottom)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(1f, 1f);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.offsetMin = new Vector2(left, bottom);
            rect.offsetMax = new Vector2(right, top);
        }

        private static string AffinityPerkLabel(int affinity)
        {
            if (affinity >= 60)
                return "  ·  regular customer tips";
            if (affinity >= 40)
                return "  ·  regular customer";
            if (affinity >= 20)
                return "  ·  warming up";
            return "";
        }
    }
}
