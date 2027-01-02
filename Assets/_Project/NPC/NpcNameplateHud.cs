using UnityEngine;
using UnityEngine.UI;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Shows name + short tag when the local player looks at an NPC up close.
    /// One overlay, nearest match only.
    /// </summary>
    public sealed class NpcNameplateHud : MonoBehaviour
    {
        public float lookRange = 6.5f;
        public float lookDot = 0.72f;

        private Canvas _canvas;
        private RectTransform _root;
        private Text _name;
        private Text _tag;
        private Text _prompt;
        private NpcPersonaTag _focused;

        public NpcPersonaTag Focused => _focused;

        private void Awake()
        {
            Build();
        }

        private void LateUpdate()
        {
            _focused = FindLookTarget();
            bool show = _focused != null && _focused.Persona != null &&
                        PlayerController.LocalPlayer != null &&
                        !Gabagool.Phone.PhoneHudGate.IsPhoneOpen &&
                        (NpcLifeRuntime.Instance == null || !NpcLifeRuntime.Instance.DialogueOpen);

            if (_root != null)
                _root.gameObject.SetActive(show);
            if (!show)
                return;

            _name.text = _focused.Persona.DisplayName;
            _tag.text = NpcPersonaCatalog.ShortTagFor(_focused.Persona);
            _prompt.text = "Press E to talk";
        }

        private NpcPersonaTag FindLookTarget()
        {
            PlayerController player = PlayerController.LocalPlayer;
            Camera cam = Camera.main;
            if (player == null || cam == null)
                return null;

            Vector3 origin = cam.transform.position;
            Vector3 forward = cam.transform.forward;
            NpcPersonaTag best = null;
            float bestScore = float.NegativeInfinity;

            var tags = FindObjectsByType<NpcPersonaTag>(FindObjectsSortMode.None);
            for (int i = 0; i < tags.Length; i++)
            {
                NpcPersonaTag tag = tags[i];
                if (tag == null || tag.Persona == null)
                    continue;

                Vector3 to = (tag.transform.position + Vector3.up * 1.5f) - origin;
                float dist = to.magnitude;
                if (dist > lookRange || dist < 0.2f)
                    continue;

                float dot = Vector3.Dot(forward, to / dist);
                if (dot < lookDot)
                    continue;

                float score = dot * 4f - dist;
                if (score > bestScore)
                {
                    bestScore = score;
                    best = tag;
                }
            }

            return best;
        }

        private void Build()
        {
            _canvas = VegasUi.CreateCanvas("NpcNameplateCanvas", 70);
            Object.DontDestroyOnLoad(_canvas.gameObject);

            _root = VegasUi.CreatePanel(_canvas.transform, "Nameplate",
                new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(-220f, 118f), new Vector2(220f, 198f),
                new Color(0.07f, 0.06f, 0.08f, 0.88f));
            _root.pivot = new Vector2(0.5f, 0f);

            _name = VegasUi.CreateText(_root, "Name", "", 26, VegasUi.Gold, TextAnchor.UpperCenter, FontStyle.Bold);
            _name.rectTransform.offsetMin = new Vector2(12f, 42f);
            _name.rectTransform.offsetMax = new Vector2(-12f, -8f);

            _tag = VegasUi.CreateText(_root, "Tag", "", 18, VegasUi.Cream, TextAnchor.MiddleCenter);
            _tag.rectTransform.offsetMin = new Vector2(12f, 22f);
            _tag.rectTransform.offsetMax = new Vector2(-12f, -36f);

            _prompt = VegasUi.CreateText(_root, "Prompt", "Press E to talk", 16, VegasUi.Muted, TextAnchor.LowerCenter);
            _prompt.rectTransform.offsetMin = new Vector2(12f, 6f);
            _prompt.rectTransform.offsetMax = new Vector2(-12f, -58f);

            _root.gameObject.SetActive(false);
        }
    }
}
