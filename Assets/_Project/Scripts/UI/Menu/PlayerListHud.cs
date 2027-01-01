using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gabagool.Core;
using Gabagool.Player;

namespace Gabagool.UI
{
    public class PlayerListHud : MonoBehaviour
    {
        private Canvas _canvas;
        private Text _body;
        private float _nextRefresh;

        private void Awake()
        {
            DontDestroyOnLoad(gameObject);
            Build();
            SceneManager.sceneLoaded += OnSceneLoaded;
            RefreshVisibility(SceneManager.GetActiveScene());
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void Update()
        {
            if (_canvas != null)
            {
                bool show = GameFlow.IsPlayScene(SceneManager.GetActiveScene()) &&
                            Gabagool.Phone.PhoneHudGate.ShouldDrawLegacyPersistentHud;
                if (_canvas.gameObject.activeSelf != show)
                    _canvas.gameObject.SetActive(show);
            }

            if (_canvas == null || !_canvas.gameObject.activeSelf)
                return;

            if (Time.unscaledTime < _nextRefresh)
                return;

            _nextRefresh = Time.unscaledTime + 0.25f;
            RefreshList();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            RefreshVisibility(scene);
        }

        private void RefreshVisibility(Scene scene)
        {
            bool show = GameFlow.IsPlayScene(scene) && Gabagool.Phone.PhoneHudGate.ShouldDrawLegacyPersistentHud;
            if (_canvas != null)
                _canvas.gameObject.SetActive(show);
        }

        private void Build()
        {
            _canvas = VegasUi.CreateCanvas("PlayerListCanvas", 40);
            DontDestroyOnLoad(_canvas.gameObject);

            var panel = VegasUi.CreatePanel(
                _canvas.transform,
                "Panel",
                new Vector2(1f, 1f),
                new Vector2(1f, 1f),
                new Vector2(-340f, -210f),
                new Vector2(-20f, -20f),
                new Color(0.06f, 0.05f, 0.06f, 0.78f));

            var title = VegasUi.CreateText(panel, "Title", "PLAYERS", 16, VegasUi.Gold, TextAnchor.UpperLeft, FontStyle.Bold);
            title.rectTransform.offsetMin = new Vector2(14f, 0f);
            title.rectTransform.offsetMax = new Vector2(-14f, -10f);

            _body = VegasUi.CreateText(panel, "Body", string.Empty, 16, VegasUi.Cream, TextAnchor.UpperLeft);
            _body.rectTransform.offsetMin = new Vector2(14f, 12f);
            _body.rectTransform.offsetMax = new Vector2(-14f, -36f);
        }

        private void RefreshList()
        {
            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            if (players.Length == 0)
            {
                _body.text = "Waiting for players...";
                return;
            }

            System.Array.Sort(players, (a, b) => a.OwnerClientId.CompareTo(b.OwnerClientId));
            var builder = new System.Text.StringBuilder();
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                string name = player.GetDisplayName();
                string company = GameConfig.GetCompanyName(player.CompanyId.Value);
                if (player.IsOwner)
                    builder.Append("> ");
                builder.Append(name);
                builder.Append("  -  ");
                builder.Append(company);
                if (i < players.Length - 1)
                    builder.Append('\n');
            }

            _body.text = builder.ToString();
        }
    }
}
