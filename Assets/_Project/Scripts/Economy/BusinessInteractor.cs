using System;
using System.Collections;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Core;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.Economy
{
    public class BusinessInteractor : MonoBehaviour
    {
        public static BusinessInteractor LocalInstance { get; private set; }

        public BusinessProperty FocusedBusiness { get; private set; }
        public string FeedbackMessage { get; private set; }

        private PlayerController _player;
        private float _feedbackClearTime;
        private bool _subscribedToCash;

        private void Awake()
        {
            _player = GetComponent<PlayerController>();
        }

        private void OnEnable()
        {
            LocalInstance = this;
        }

        private void Start()
        {
            if (TryGetAutoBuyArg(out int requestedIndex))
            {
                StartCoroutine(RunAutoBuyRoutine(requestedIndex));
            }
        }

        private void OnDisable()
        {
            if (_subscribedToCash && CompanyEconomyManager.Instance != null)
            {
                CompanyEconomyManager.Instance.OnCompanyCashChanged -= HandleAutoBuyCashChanged;
                _subscribedToCash = false;
            }
            if (LocalInstance == this)
                LocalInstance = null;
        }

        private void Update()
        {
            if (_player == null || !_player.IsOwner || !_player.IsSpawned)
            {
                FocusedBusiness = null;
                return;
            }

            if (!string.IsNullOrEmpty(FeedbackMessage) && Time.time >= _feedbackClearTime)
            {
                FeedbackMessage = string.Empty;
            }

            UpdateFocusedBusiness();
            HandleInteractInput();
        }

        public const float FocusHysteresisMeters = 0.4f;

        private void UpdateFocusedBusiness()
        {
            Vector3 pos = transform.position;
            var businesses = BusinessProperty.All;
            int count = businesses.Count;
            if (count == 0)
            {
                FocusedBusiness = null;
                return;
            }

            int currentIdx = -1;
            float[] distances = new float[count];
            bool[] inRange = new bool[count];
            for (int i = 0; i < count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned)
                {
                    distances[i] = float.MaxValue;
                    continue;
                }

                if (b == FocusedBusiness)
                    currentIdx = i;

                float extra = (b == FocusedBusiness) ? FocusHysteresisMeters : 0f;
                inRange[i] = b.IsPlayerInRange(pos, extra);
                distances[i] = b.HorizontalDistanceTo(pos);
            }

            int bestIdx = SelectFocusedIndex(currentIdx, distances, inRange, FocusHysteresisMeters);
            FocusedBusiness = bestIdx >= 0 ? businesses[bestIdx] : null;
        }

        /// <summary>Pure hysteresis selector so prompts never flicker between nearby interactables.</summary>
        public static int SelectFocusedIndex(int currentIdx, float[] distances, bool[] inRange, float hysteresis)
        {
            int bestIdx = -1;
            float bestDist = float.MaxValue;
            for (int i = 0; i < distances.Length; i++)
            {
                if (!inRange[i]) continue;
                float effectiveDist = (i == currentIdx) ? distances[i] - hysteresis : distances[i];
                if (effectiveDist < bestDist)
                {
                    bestDist = effectiveDist;
                    bestIdx = i;
                }
            }
            return bestIdx;
        }

        private void HandleInteractInput()
        {
            if (GameplayInputGate.BlocksGameplayInput) return;
            if (FocusedBusiness == null) return;

            bool interactPressed = false;
            var kb = Keyboard.current;
            if (kb != null && kb.eKey.wasPressedThisFrame)
                interactPressed = true;

            var pad = Gamepad.current;
            if (pad != null && pad.buttonWest.wasPressedThisFrame)
                interactPressed = true;

            if (!interactPressed) return;

            if (FocusedBusiness.IsOwned)
            {
                if (_player.CompanyId.Value == FocusedBusiness.OwnerCompanyId.Value)
                {
                    TryUpgradeFocused();
                }
                else
                {
                    SetFeedback($"Already owned by {GameConfig.GetCompanyName(FocusedBusiness.OwnerCompanyId.Value)}");
                }
                return;
            }

            var economy = CompanyEconomyManager.Instance;
            int companyId = _player.CompanyId.Value;
            if (economy != null)
            {
                int cash = economy.GetCash(companyId);
                if (cash < FocusedBusiness.purchasePrice)
                {
                    SetFeedback($"Need ${FocusedBusiness.purchasePrice - cash:N0} more to buy {FocusedBusiness.businessName}");
                    return;
                }
            }

            FocusedBusiness.RequestPurchase();
        }

        private void TryUpgradeFocused()
        {
            BusinessProperty b = FocusedBusiness;
            if (b.IsMaxTier)
            {
                SetFeedback($"{b.businessName} is at max Tier {EconomyCatalog.MaxTier}!");
                return;
            }

            var economy = CompanyEconomyManager.Instance;
            int companyId = _player.CompanyId.Value;
            int cost = b.NextUpgradeCost;
            if (economy != null)
            {
                int cash = economy.GetCash(companyId);
                if (cash < cost)
                {
                    SetFeedback($"Need ${cost - cash:N0} more to upgrade {b.businessName} to Tier {b.CurrentTier + 1}");
                    return;
                }
            }

            SetFeedback($"Upgrading {b.businessName} to Tier {b.CurrentTier + 1}...");
            b.RequestUpgrade();
        }

        public void SetFeedback(string message)
        {
            FeedbackMessage = message;
            _feedbackClearTime = Time.time + 2.5f;
            GameplayFeedbackHud.ShowToast(message, GameplayFeedbackHud.ToastKind.Warning);
        }

        private static bool TryGetAutoBuyArg(out int requestedIndex)
        {
            requestedIndex = -1;
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], "-autobuy", StringComparison.OrdinalIgnoreCase))
                {
                    if (i + 1 < args.Length && int.TryParse(args[i + 1], out int parsed))
                    {
                        requestedIndex = parsed;
                    }
                    return true;
                }
            }
            return false;
        }

        private void HandleAutoBuyCashChanged(int companyId, int newCash)
        {
            if (_player == null || !_player.IsSpawned) return;
            if (companyId == _player.CompanyId.Value)
            {
                Debug.Log($"[Gabagool][AutoBuy] CashSynced clientId={_player.OwnerClientId} companyId={companyId} cash={newCash}");
            }
        }

        private IEnumerator RunAutoBuyRoutine(int requestedIndex)
        {
            float deadline = Time.realtimeSinceStartup + 15f;
            while (Time.realtimeSinceStartup < deadline)
            {
                if (_player != null && _player.IsSpawned &&
                    CompanyEconomyManager.Instance != null && CompanyEconomyManager.Instance.IsSpawned &&
                    BusinessProperty.All.Count > 0)
                {
                    break;
                }
                yield return new WaitForSeconds(0.25f);
            }

            if (_player == null || !_player.IsSpawned ||
                CompanyEconomyManager.Instance == null || !CompanyEconomyManager.Instance.IsSpawned ||
                BusinessProperty.All.Count == 0)
            {
                Debug.LogWarning("[Gabagool][AutoBuy] Timed out waiting for economy/businesses to spawn.");
                yield break;
            }

            CompanyEconomyManager.Instance.OnCompanyCashChanged += HandleAutoBuyCashChanged;
            _subscribedToCash = true;

            yield return new WaitForSeconds(1.5f);

            int companyId = _player.CompanyId.Value;
            int idx = requestedIndex >= 0
                ? Mathf.Clamp(requestedIndex, 0, BusinessProperty.All.Count - 1)
                : companyId % BusinessProperty.All.Count;

            BusinessProperty target = BusinessProperty.All[idx];
            int cashBefore = CompanyEconomyManager.Instance.GetCash(companyId);

            Debug.Log($"[Gabagool][AutoBuy] BeforePurchase clientId={_player.OwnerClientId} companyId={companyId} cash={cashBefore} target=\"{target.businessName}\" businessIndex={target.businessIndex} price={target.purchasePrice} currentOwner={target.OwnerCompanyId.Value}");

            // Move player beside the register so the server-side distance check validates genuinely.
            Vector3 standPos = target.transform.position + target.transform.forward * 0.8f;
            standPos.y = _player.transform.position.y;
            var cc = _player.GetComponent<CharacterController>();
            if (cc != null) cc.enabled = false;
            _player.transform.position = standPos;
            if (cc != null) cc.enabled = true;
            var nt = _player.GetComponent<NetworkTransform>();
            if (nt != null)
                nt.Teleport(standPos, _player.transform.rotation, _player.transform.localScale);

            yield return new WaitForSeconds(0.5f);

            target.RequestPurchase();

            yield return new WaitForSeconds(1.0f);

            int cashAfter = CompanyEconomyManager.Instance.GetCash(companyId);
            int ownedCount = CompanyEconomyManager.Instance.GetOwnedBusinessCount(companyId);
            int incomePerTick = CompanyEconomyManager.Instance.GetTotalIncomePerTick(companyId);
            Debug.Log($"[Gabagool][AutoBuy] AfterPurchase clientId={_player.OwnerClientId} companyId={companyId} cash={cashAfter} target=\"{target.businessName}\" owner={target.OwnerCompanyId.Value} ownedCount={ownedCount} incomePerTick={incomePerTick}");
        }
    }
}
