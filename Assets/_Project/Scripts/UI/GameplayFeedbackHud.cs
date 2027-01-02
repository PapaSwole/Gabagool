using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Player;

namespace Gabagool.UI
{
    /// <summary>
    /// Non-intrusive gameplay feedback HUD: cash delta popups (+$250 / -$2,500)
    /// and action confirmation toasts so every purchase, payout, and save gives clear feedback.
    /// </summary>
    public sealed class GameplayFeedbackHud : MonoBehaviour
    {
        public enum ToastKind
        {
            Info,
            Positive,
            Warning
        }

        private struct ToastEntry
        {
            public string Text;
            public ToastKind Kind;
            public float ExpiresAt;
        }

        private struct CashDeltaEntry
        {
            public int Delta;
            public float SpawnedAt;
            public float Duration;
        }

        public static GameplayFeedbackHud Instance { get; private set; }

        private readonly List<ToastEntry> _toasts = new List<ToastEntry>(6);
        private readonly List<CashDeltaEntry> _cashDeltas = new List<CashDeltaEntry>(8);
        private CompanyEconomyManager _hookedEconomy;
        private int _lastKnownCash = int.MinValue;
        private int _lastCompanyId = -1;

        private GUIStyle _toastBox;
        private GUIStyle _toastText;
        private GUIStyle _deltaText;
        private Texture2D _bgTex;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (Instance != null)
                return;

            var go = new GameObject("GameplayFeedbackHud");
            DontDestroyOnLoad(go);
            Instance = go.AddComponent<GameplayFeedbackHud>();
        }

        private void OnDestroy()
        {
            UnhookEconomy();
            if (_bgTex != null)
                Destroy(_bgTex);
            if (Instance == this)
                Instance = null;
        }

        public static void ShowToast(string message, ToastKind kind = ToastKind.Info, float duration = 2.8f)
        {
            if (Instance == null || string.IsNullOrWhiteSpace(message))
                return;

            Instance._toasts.Add(new ToastEntry
            {
                Text = message,
                Kind = kind,
                ExpiresAt = Time.unscaledTime + duration
            });

            if (Instance._toasts.Count > 4)
                Instance._toasts.RemoveAt(0);
        }

        private void Update()
        {
            float now = Time.unscaledTime;
            for (int i = _toasts.Count - 1; i >= 0; i--)
            {
                if (now >= _toasts[i].ExpiresAt)
                    _toasts.RemoveAt(i);
            }

            for (int i = _cashDeltas.Count - 1; i >= 0; i--)
            {
                if (now - _cashDeltas[i].SpawnedAt >= _cashDeltas[i].Duration)
                    _cashDeltas.RemoveAt(i);
            }

            CompanyEconomyManager econ = CompanyEconomyManager.Instance;
            if (econ != _hookedEconomy)
            {
                UnhookEconomy();
                if (econ != null)
                {
                    _hookedEconomy = econ;
                    _hookedEconomy.OnCompanyCashChanged += HandleCashChanged;
                }
            }

            PlayerController local = PlayerController.LocalPlayer;
            if (local != null && local.IsSpawned && _hookedEconomy != null && _hookedEconomy.IsSpawned)
            {
                int cid = local.CompanyId.Value;
                if (cid != _lastCompanyId)
                {
                    _lastCompanyId = cid;
                    _lastKnownCash = _hookedEconomy.GetCash(cid);
                }
            }
            else
            {
                _lastCompanyId = -1;
                _lastKnownCash = int.MinValue;
            }
        }

        private void UnhookEconomy()
        {
            if (_hookedEconomy != null)
            {
                _hookedEconomy.OnCompanyCashChanged -= HandleCashChanged;
                _hookedEconomy = null;
            }
        }

        private void HandleCashChanged(int companyId, int newCash)
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null || !local.IsSpawned)
                return;

            if (companyId != local.CompanyId.Value)
                return;

            if (_lastKnownCash != int.MinValue)
            {
                int delta = newCash - _lastKnownCash;
                if (delta != 0)
                {
                    _cashDeltas.Add(new CashDeltaEntry
                    {
                        Delta = delta,
                        SpawnedAt = Time.unscaledTime,
                        Duration = 2.0f
                    });
                    if (_cashDeltas.Count > 6)
                        _cashDeltas.RemoveAt(0);
                }
            }

            _lastKnownCash = newCash;
        }

        private void EnsureStyles()
        {
            if (_toastBox != null) return;

            _bgTex = new Texture2D(1, 1);
            _bgTex.SetPixel(0, 0, new Color(0.06f, 0.05f, 0.08f, 0.86f));
            _bgTex.Apply();

            _toastBox = new GUIStyle(GUI.skin.box)
            {
                normal = { background = _bgTex },
                padding = new RectOffset(14, 14, 7, 7)
            };
            _toastText = new GUIStyle(GUI.skin.label)
            {
                fontSize = 15,
                fontStyle = FontStyle.Bold,
                alignment = TextAnchor.MiddleCenter,
                normal = { textColor = Color.white }
            };
            _deltaText = new GUIStyle(GUI.skin.label)
            {
                fontSize = 18,
                fontStyle = FontStyle.Bold,
                alignment = TextAnchor.MiddleLeft,
                normal = { textColor = Color.white }
            };
        }

        private void OnGUI()
        {
            if (GameFlow.IsMainMenuScene(SceneManager.GetActiveScene()))
                return;

            if (_toasts.Count == 0 && _cashDeltas.Count == 0)
                return;

            EnsureStyles();

            // Draw top-center toasts
            float y = 20f;
            float w = Mathf.Min(480f, Screen.width - 40f);
            float x = (Screen.width - w) * 0.5f;
            for (int i = 0; i < _toasts.Count; i++)
            {
                ToastEntry t = _toasts[i];
                Color textColor = t.Kind == ToastKind.Positive
                    ? new Color(0.32f, 0.96f, 0.56f)
                    : (t.Kind == ToastKind.Warning ? new Color(1f, 0.78f, 0.28f) : Color.white);

                _toastText.normal.textColor = textColor;
                GUI.Box(new Rect(x, y, w, 34f), GUIContent.none, _toastBox);
                GUI.Label(new Rect(x, y, w, 34f), t.Text, _toastText);
                y += 40f;
            }

            // Draw floating cash deltas near top-left cash chip
            float now = Time.unscaledTime;
            for (int i = 0; i < _cashDeltas.Count; i++)
            {
                CashDeltaEntry d = _cashDeltas[i];
                float t = Mathf.Clamp01((now - d.SpawnedAt) / d.Duration);
                float alpha = 1f - t;
                float dy = 74f + i * 24f - t * 28f;
                string label = d.Delta > 0 ? $"+${d.Delta:N0}" : $"-${Mathf.Abs(d.Delta):N0}";
                Color c = d.Delta > 0
                    ? new Color(0.28f, 0.98f, 0.52f, alpha)
                    : new Color(1f, 0.42f, 0.42f, alpha);
                _deltaText.normal.textColor = c;
                GUI.Label(new Rect(24f, dy, 220f, 28f), label, _deltaText);
            }
        }
    }
}
