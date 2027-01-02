using System.Collections.Generic;
using UnityEngine;
using Gabagool.Player;

namespace Gabagool.Economy
{
    /// <summary>
    /// On-screen celebration toast for milestones. Created at runtime; no scene changes.
    /// </summary>
    public class MilestoneToastHud : MonoBehaviour
    {
        private struct Toast
        {
            public string Title;
            public string Body;
            public float Until;
            public bool Mine;
        }

        private static MilestoneToastHud _instance;
        private readonly Queue<Toast> _queue = new Queue<Toast>();
        private Toast _current;
        private bool _hasCurrent;
        private GUIStyle _titleStyle;
        private GUIStyle _bodyStyle;
        private Texture2D _bg;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null) return;
            var go = new GameObject("MilestoneToastHud");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<MilestoneToastHud>();
        }

        public static void Show(int companyId, int milestoneId, int bonus)
        {
            if (_instance == null) Bootstrap();
            if (_instance == null) return;

            MilestoneDef m = milestoneId >= 0 && milestoneId < MilestoneCatalog.All.Length ? MilestoneCatalog.All[milestoneId] : null;
            PlayerController local = PlayerController.LocalPlayer;
            int localCompany = local != null ? local.CompanyId.Value : -1;
            bool mine = localCompany == companyId;
            string name = m != null ? m.Name : "Milestone";

            string title = mine ? "MILESTONE: " + name + "!"
                                : Gabagool.Core.GameConfig.GetCompanyName(companyId) + " reached " + name + "!";
            string body = m != null ? m.Description : string.Empty;
            if (bonus > 0) body += (body.Length > 0 ? "   " : "") + "+$" + bonus.ToString("N0") + " bonus";

            _instance._queue.Enqueue(new Toast { Title = title, Body = body, Until = 0f, Mine = mine });
        }

        private void Update()
        {
            if (_hasCurrent && Time.unscaledTime >= _current.Until)
                _hasCurrent = false;

            if (!_hasCurrent && _queue.Count > 0)
            {
                _current = _queue.Dequeue();
                _current.Until = Time.unscaledTime + 5f;
                _hasCurrent = true;
            }
        }

        private void OnGUI()
        {
            if (!_hasCurrent) return;
            EnsureStyles();

            float w = 520f;
            float h = 84f;
            float x = (Screen.width - w) * 0.5f;
            float y = 70f;
            GUI.DrawTexture(new Rect(x, y, w, h), _bg);
            GUI.Label(new Rect(x + 12f, y + 8f, w - 24f, 38f), _current.Title, _titleStyle);
            GUI.Label(new Rect(x + 12f, y + 46f, w - 24f, 30f), _current.Body, _bodyStyle);
        }

        private void EnsureStyles()
        {
            if (_titleStyle != null) return;
            _bg = new Texture2D(1, 1);
            _bg.SetPixel(0, 0, new Color(0.08f, 0.05f, 0.12f, 0.88f));
            _bg.Apply();

            _titleStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 26,
                fontStyle = FontStyle.Bold,
                alignment = TextAnchor.MiddleCenter
            };
            _titleStyle.normal.textColor = new Color(1f, 0.84f, 0.25f);

            _bodyStyle = new GUIStyle(GUI.skin.label)
            {
                fontSize = 17,
                alignment = TextAnchor.MiddleCenter
            };
            _bodyStyle.normal.textColor = Color.white;
        }
    }
}
