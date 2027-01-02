using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.Rivals
{
    /// <summary>
    /// Local overlay for rival status, buyouts, offers, and in-session toggles.
    /// </summary>
    public sealed class RivalHud : MonoBehaviour
    {
        public static RivalHud Instance { get; private set; }

        private Canvas _canvas;
        private Text _status;
        private Text _prompt;
        private Text _banner;
        private RectTransform _offerRoot;
        private Text _offerBody;
        private float _bannerUntil;
        private RivalDirector.PendingOffer _offer;
        private bool _built;

        private void Awake()
        {
            Instance = this;
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            EnsureBuilt();
            bool play = IsPlayContext();
            if (_canvas != null)
                _canvas.gameObject.SetActive(play);

            if (!play)
                return;

            RefreshStatus();
            RefreshPrompt();
            HandleBuyoutInput();
            HandleOfferInput();

            if (_banner != null && Time.unscaledTime >= _bannerUntil)
                _banner.gameObject.SetActive(false);
        }

        public static void ShowBanner(string title, string body)
        {
            if (Instance == null)
                return;
            Instance.EnsureBuilt();
            if (Instance._banner == null)
                return;
            Instance._banner.text = string.IsNullOrEmpty(title) ? body : title + "  ·  " + body;
            Instance._banner.gameObject.SetActive(true);
            Instance._bannerUntil = Time.unscaledTime + 3.2f;
        }

        public static void ShowOffer(RivalDirector.PendingOffer offer)
        {
            if (Instance == null)
                return;
            Instance._offer = offer;
            Instance.EnsureBuilt();
            if (Instance._offerRoot == null)
                return;
            RivalDefinition def = RivalCatalog.Get(offer.RivalIndex);
            Instance._offerBody.text = def.ShortName + "\n" + offer.Body + "\n\nY / Accept    N / Decline";
            Instance._offerRoot.gameObject.SetActive(true);
        }

        public static void HideOffer()
        {
            if (Instance == null)
                return;
            Instance._offer = default;
            if (Instance._offerRoot != null)
                Instance._offerRoot.gameObject.SetActive(false);
        }

        private void RefreshStatus()
        {
            if (_status == null)
                return;

            RivalDirector director = RivalDirector.Instance;
            bool enabled = director != null ? director.SessionEnabled.Value : RivalSettings.Enabled;
            RivalDifficulty difficulty = director != null
                ? (RivalDifficulty)Mathf.Clamp(director.SessionDifficulty.Value, 0, 2)
                : RivalSettings.Difficulty;
            _status.text = enabled
                ? "Rivals on  ·  " + RivalSettings.DifficultyLabel(difficulty)
                : "Rivals off";
        }

        private void RefreshPrompt()
        {
            if (_prompt == null)
                return;

            BusinessProperty shop = FindRivalShopInRange();
            if (shop == null || RivalDirector.Instance == null || !RivalDirector.Instance.SessionEnabled.Value)
            {
                _prompt.gameObject.SetActive(false);
                return;
            }

            int price = RivalDirector.Instance.GetAskingPrice(shop);
            string owner = GameConfig.GetCompanyName(shop.OwnerCompanyId.Value);
            _prompt.text = owner + " is asking $" + price.ToString("N0") + " for " + shop.businessName + "   ·   F to buy";
            _prompt.gameObject.SetActive(true);
        }

        private void HandleBuyoutInput()
        {
            Keyboard kb = Keyboard.current;
            if (kb == null || !kb.fKey.wasPressedThisFrame)
                return;
            BusinessProperty shop = FindRivalShopInRange();
            if (shop == null || RivalDirector.Instance == null)
                return;
            RivalDirector.Instance.RequestBuyout(shop.businessIndex);
        }

        private void HandleOfferInput()
        {
            if (_offer.Serial <= 0)
                return;
            Keyboard kb = Keyboard.current;
            if (kb == null)
                return;
            if (kb.yKey.wasPressedThisFrame)
            {
                RivalDirector.Instance?.RequestRespondToOffer(_offer.Serial, true);
                HideOffer();
            }
            else if (kb.nKey.wasPressedThisFrame)
            {
                RivalDirector.Instance?.RequestRespondToOffer(_offer.Serial, false);
                HideOffer();
            }
        }

        private static BusinessProperty FindRivalShopInRange()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return null;

            BusinessProperty closest = null;
            float best = float.MaxValue;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned)
                    continue;
                if (!RivalIds.IsRivalCompany(b.OwnerCompanyId.Value))
                    continue;
                if (!b.IsPlayerInRange(local.transform.position, 1.2f))
                    continue;
                float d = b.HorizontalDistanceTo(local.transform.position);
                if (d < best)
                {
                    best = d;
                    closest = b;
                }
            }

            return closest;
        }

        private void EnsureBuilt()
        {
            if (_built)
                return;
            _built = true;

            _canvas = VegasUi.CreateCanvas("RivalHudCanvas", 70);
            DontDestroyOnLoad(_canvas.gameObject);

            _status = VegasUi.CreateText(_canvas.transform, "RivalStatus", "Rivals", 16, VegasUi.Gold, TextAnchor.MiddleRight, FontStyle.Bold);
            var statusRect = _status.rectTransform;
            statusRect.anchorMin = new Vector2(1f, 1f);
            statusRect.anchorMax = new Vector2(1f, 1f);
            statusRect.pivot = new Vector2(1f, 1f);
            statusRect.sizeDelta = new Vector2(360f, 28f);
            statusRect.anchoredPosition = new Vector2(-24f, -18f);

            _prompt = VegasUi.CreateText(_canvas.transform, "RivalPrompt", string.Empty, 18, VegasUi.Cream, TextAnchor.MiddleCenter, FontStyle.Bold);
            var promptRect = _prompt.rectTransform;
            promptRect.anchorMin = new Vector2(0.5f, 0f);
            promptRect.anchorMax = new Vector2(0.5f, 0f);
            promptRect.pivot = new Vector2(0.5f, 0f);
            promptRect.sizeDelta = new Vector2(820f, 32f);
            promptRect.anchoredPosition = new Vector2(0f, 86f);
            _prompt.gameObject.SetActive(false);

            _banner = VegasUi.CreateText(_canvas.transform, "RivalBanner", string.Empty, 18, Color.white, TextAnchor.MiddleCenter);
            var bannerRect = _banner.rectTransform;
            bannerRect.anchorMin = new Vector2(0.5f, 1f);
            bannerRect.anchorMax = new Vector2(0.5f, 1f);
            bannerRect.pivot = new Vector2(0.5f, 1f);
            bannerRect.sizeDelta = new Vector2(760f, 36f);
            bannerRect.anchoredPosition = new Vector2(0f, -64f);
            _banner.gameObject.SetActive(false);

            _offerRoot = VegasUi.CreatePanel(_canvas.transform, "RivalOffer", new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f),
                new Vector2(-280f, -120f), new Vector2(280f, 120f), VegasUi.Panel);
            _offerBody = VegasUi.CreateText(_offerRoot, "Body", string.Empty, 18, VegasUi.Cream, TextAnchor.MiddleCenter);
            VegasUi.Stretch(_offerBody.rectTransform, 16f, 16f);

            var accept = VegasUi.CreateButton(_offerRoot, "Accept", "ACCEPT", () =>
            {
                if (_offer.Serial > 0)
                    RivalDirector.Instance?.RequestRespondToOffer(_offer.Serial, true);
                HideOffer();
            });
            var acceptRect = accept.GetComponent<RectTransform>();
            acceptRect.anchorMin = new Vector2(0f, 0f);
            acceptRect.anchorMax = new Vector2(0.5f, 0f);
            acceptRect.pivot = new Vector2(0.5f, 0f);
            acceptRect.sizeDelta = new Vector2(-24f, 36f);
            acceptRect.anchoredPosition = new Vector2(0f, 12f);

            var decline = VegasUi.CreateButton(_offerRoot, "Decline", "DECLINE", () =>
            {
                if (_offer.Serial > 0)
                    RivalDirector.Instance?.RequestRespondToOffer(_offer.Serial, false);
                HideOffer();
            }, VegasUi.Danger);
            var declineRect = decline.GetComponent<RectTransform>();
            declineRect.anchorMin = new Vector2(0.5f, 0f);
            declineRect.anchorMax = new Vector2(1f, 0f);
            declineRect.pivot = new Vector2(0.5f, 0f);
            declineRect.sizeDelta = new Vector2(-24f, 36f);
            declineRect.anchoredPosition = new Vector2(0f, 12f);

            _offerRoot.gameObject.SetActive(false);

            BuildHostSettingsChip();
        }

        private void BuildHostSettingsChip()
        {
            var toggle = VegasUi.CreateButton(_canvas.transform, "RivalToggle", "RIVALS", () =>
            {
                var nm = Unity.Netcode.NetworkManager.Singleton;
                if (nm != null && nm.IsListening && !nm.IsServer)
                    return;
                RivalSettings.SetEnabled(!RivalSettings.Enabled);
            });
            var toggleRect = toggle.GetComponent<RectTransform>();
            toggleRect.anchorMin = new Vector2(1f, 1f);
            toggleRect.anchorMax = new Vector2(1f, 1f);
            toggleRect.pivot = new Vector2(1f, 1f);
            toggleRect.sizeDelta = new Vector2(110f, 28f);
            toggleRect.anchoredPosition = new Vector2(-24f, -48f);

            var difficulty = VegasUi.CreateButton(_canvas.transform, "RivalDifficulty", "DIFF", () =>
            {
                var nm = Unity.Netcode.NetworkManager.Singleton;
                if (nm != null && nm.IsListening && !nm.IsServer)
                    return;
                RivalSettings.CycleDifficulty(1);
            });
            var diffRect = difficulty.GetComponent<RectTransform>();
            diffRect.anchorMin = new Vector2(1f, 1f);
            diffRect.anchorMax = new Vector2(1f, 1f);
            diffRect.pivot = new Vector2(1f, 1f);
            diffRect.sizeDelta = new Vector2(110f, 28f);
            diffRect.anchoredPosition = new Vector2(-142f, -48f);
        }

        private static bool IsPlayContext()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (GameFlow.IsPlayScene(scene))
                return true;
            return PlayerController.LocalPlayer != null;
        }
    }
}
