using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Core;
using Gabagool.Networking;
using Gabagool.Player;
using Gabagool.UI;

namespace Gabagool.Economy
{
    public class BusinessProperty : NetworkBehaviour
    {
        public const int UnownedCompanyId = -1;
        private static readonly Color UnownedBeaconColor = new Color(0.72f, 0.72f, 0.76f);

        private static readonly List<BusinessProperty> s_all = new List<BusinessProperty>();
        public static IReadOnlyList<BusinessProperty> All => s_all;

        [Header("Business Config")]
        public int businessIndex;
        public string businessName = "Business";
        public int purchasePrice = 2500;
        public int incomePerTick = 250;
        public float interactRange = GameConfig.BusinessInteractRange;

        [Header("Visuals")]
        public Renderer ownerBeaconRenderer;

        public NetworkVariable<int> OwnerCompanyId = new NetworkVariable<int>(
            UnownedCompanyId,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server
        );

        public bool IsOwned => OwnerCompanyId.Value >= 0;

        private Material _beaconMaterial;

        private void OnEnable()
        {
            if (!s_all.Contains(this))
            {
                s_all.Add(this);
                s_all.Sort((a, b) => a.businessIndex.CompareTo(b.businessIndex));
            }
        }

        private void OnDisable()
        {
            s_all.Remove(this);
        }

        public override void OnDestroy()
        {
            if (_beaconMaterial != null)
                Destroy(_beaconMaterial);
            base.OnDestroy();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            OwnerCompanyId.OnValueChanged += OnOwnerChanged;
            ApplyOwnerVisual(OwnerCompanyId.Value);
        }

        public override void OnNetworkDespawn()
        {
            OwnerCompanyId.OnValueChanged -= OnOwnerChanged;
            base.OnNetworkDespawn();
        }

        [Rpc(SendTo.Everyone)]
        private void PurchaseSoundRpc(int buyerCompanyId)
        {
            Gabagool.Audio.GameSoundManager.NotifyPurchase(buyerCompanyId);
        }

        private void OnOwnerChanged(int previousValue, int newValue)
        {
            ApplyOwnerVisual(newValue);
        }

        private void ApplyOwnerVisual(int ownerCompanyId)
        {
            if (ownerBeaconRenderer == null)
            {
                Transform beacon = transform.Find("OwnerBeacon");
                if (beacon != null) ownerBeaconRenderer = beacon.GetComponent<Renderer>();
            }
            if (ownerBeaconRenderer == null) return;

            Color tint = ownerCompanyId >= 0
                ? GameConfig.GetCompanyColor(ownerCompanyId)
                : UnownedBeaconColor;

            if (_beaconMaterial == null)
            {
                _beaconMaterial = new Material(ownerBeaconRenderer.sharedMaterial);
                ownerBeaconRenderer.material = _beaconMaterial;
            }

            if (_beaconMaterial.HasProperty("_BaseColor"))
                _beaconMaterial.SetColor("_BaseColor", tint);
            else if (_beaconMaterial.HasProperty("_Color"))
                _beaconMaterial.SetColor("_Color", tint);
        }

        public float HorizontalDistanceTo(Vector3 worldPos)
        {
            Vector3 p = transform.position;
            float dx = worldPos.x - p.x;
            float dz = worldPos.z - p.z;
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        public bool IsPlayerInRange(Vector3 playerPos, float extraTolerance = 0f)
        {
            float dy = Mathf.Abs(playerPos.y - transform.position.y);
            if (dy > 3.5f) return false;
            return HorizontalDistanceTo(playerPos) <= (interactRange + extraTolerance);
        }

        public void RequestPurchase()
        {
            if (!IsSpawned) return;
            RequestPurchaseRpc();
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void RequestPurchaseRpc(RpcParams rpcParams = default)
        {
            if (!IsServer || !IsSpawned) return;

            ulong senderClientId = rpcParams.Receive.SenderClientId;
            var economy = CompanyEconomyManager.Instance;
            if (economy == null || !economy.IsSpawned)
            {
                Debug.LogWarning($"[Gabagool][Economy] PurchaseRejected reason=NoEconomyManager business={businessName} clientId={senderClientId}");
                return;
            }

            if (OwnerCompanyId.Value != UnownedCompanyId)
            {
                Debug.Log($"[Gabagool][Economy] PurchaseRejected reason=AlreadyOwned business={businessName} owner={OwnerCompanyId.Value} clientId={senderClientId}");
                NotifyPurchaseResultRpc(false, $"Already owned by {GameConfig.GetCompanyName(OwnerCompanyId.Value)}", RpcTarget.Single(senderClientId, RpcTargetUse.Temp));
                return;
            }

            int buyerCompanyId = -1;
            Vector3 buyerPos = Vector3.zero;
            bool foundPlayer = false;

            if (NetworkManager.Singleton != null &&
                NetworkManager.Singleton.ConnectedClients.TryGetValue(senderClientId, out var client) &&
                client.PlayerObject != null)
            {
                var pc = client.PlayerObject.GetComponent<PlayerController>();
                if (pc != null)
                {
                    buyerCompanyId = pc.CompanyId.Value;
                    buyerPos = pc.transform.position;
                    foundPlayer = true;
                }
            }

            if (!foundPlayer)
            {
                buyerCompanyId = GabagoolNetworkController.Instance != null
                    ? GabagoolNetworkController.Instance.GetAssignedSlot(senderClientId)
                    : (int)(senderClientId % (ulong)GameConfig.MaxPlayers);
            }
            else if (!IsPlayerInRange(buyerPos, 2.0f))
            {
                float dist = HorizontalDistanceTo(buyerPos);
                Debug.Log($"[Gabagool][Economy] PurchaseRejected reason=OutOfRange business={businessName} clientId={senderClientId} dist={dist:F2}");
                NotifyPurchaseResultRpc(false, $"Move closer to {businessName}", RpcTarget.Single(senderClientId, RpcTargetUse.Temp));
                return;
            }

            if (!economy.TrySpendCashServer(buyerCompanyId, purchasePrice))
            {
                int currentCash = economy.GetCash(buyerCompanyId);
                Debug.Log($"[Gabagool][Economy] PurchaseRejected reason=InsufficientFunds business={businessName} companyId={buyerCompanyId} cash={currentCash} price={purchasePrice}");
                NotifyPurchaseResultRpc(false, $"Need ${purchasePrice - currentCash:N0} more for {businessName}", RpcTarget.Single(senderClientId, RpcTargetUse.Temp));
                return;
            }

            OwnerCompanyId.Value = buyerCompanyId;
            PurchaseSoundRpc(buyerCompanyId);
            int remainingCash = economy.GetCash(buyerCompanyId);
            Debug.Log($"[Gabagool][Economy] BusinessPurchased businessIndex={businessIndex} name=\"{businessName}\" companyId={buyerCompanyId} clientId={senderClientId} price={purchasePrice} incomePerTick={incomePerTick} remainingCash={remainingCash}");
            NotifyPurchaseResultRpc(true, $"Purchased {businessName}! (+${incomePerTick}/5s)", RpcTarget.Single(senderClientId, RpcTargetUse.Temp));
        }

        [Rpc(SendTo.SpecifiedInParams)]
        private void NotifyPurchaseResultRpc(bool success, string message, RpcParams rpcParams = default)
        {
            GameplayFeedbackHud.ShowToast(message, success ? GameplayFeedbackHud.ToastKind.Positive : GameplayFeedbackHud.ToastKind.Warning);
        }
    }
}
