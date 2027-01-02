using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Casino;
using Gabagool.Core;
using Gabagool.NPC;
using Gabagool.Save;

namespace Gabagool.Economy
{
    public class CompanyEconomyManager : NetworkBehaviour, ICasinoWallet, ISaveable
    {
        public static CompanyEconomyManager Instance { get; private set; }

        public const int CustomerVisitPayout = 25;

        [Header("Economy Settings")]
        public int startingCash = GameConfig.StartingCash;
        public float incomeTickInterval = GameConfig.IncomeTickIntervalSeconds;

        private readonly NetworkList<int> _companyCash = new NetworkList<int>();
        private float _tickTimer;

        public event Action<int, int> OnCompanyCashChanged;

        public string SaveKey => "economy.companies";
        public int RestoreOrder => 10;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
        }

        public override void OnDestroy()
        {
            CustomerVisitEvents.OnCustomerVisit -= HandleCustomerVisit;
            CasinoWallet.Unbind(this);
            _companyCash.OnListChanged -= HandleCashListChanged;
            _companyCash.Dispose();
            if (Instance == this)
                Instance = null;
            base.OnDestroy();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            _companyCash.OnListChanged += HandleCashListChanged;

            if (IsServer)
            {
                _companyCash.Clear();
                for (int i = 0; i < GameConfig.MaxPlayers; i++)
                {
                    _companyCash.Add(startingCash);
                }
                _tickTimer = 0f;
                CasinoWallet.Bind(this);
                CustomerVisitEvents.OnCustomerVisit += HandleCustomerVisit;
                Debug.Log($"[Gabagool][Economy] ServerInitialized companies={GameConfig.MaxPlayers} startingCash={startingCash} tickInterval={incomeTickInterval}s");
            }
        }

        public override void OnNetworkDespawn()
        {
            CustomerVisitEvents.OnCustomerVisit -= HandleCustomerVisit;
            CasinoWallet.Unbind(this);
            _companyCash.OnListChanged -= HandleCashListChanged;
            base.OnNetworkDespawn();
        }

        private void HandleCashListChanged(NetworkListEvent<int> changeEvent)
        {
            if (changeEvent.Index >= 0 && changeEvent.Index < _companyCash.Count)
            {
                OnCompanyCashChanged?.Invoke(changeEvent.Index, _companyCash[changeEvent.Index]);
            }
        }

        private void HandleCustomerVisit(string buildingId)
        {
            if (!IsServer || !IsSpawned || string.IsNullOrEmpty(buildingId))
                return;

            // Map Building_01..Building_04 -> businessIndex 0..3
            int targetIndex = -1;
            if (buildingId.StartsWith("Building_", StringComparison.OrdinalIgnoreCase))
            {
                if (int.TryParse(buildingId.Substring("Building_".Length), out int parsed) && parsed >= 1)
                    targetIndex = parsed - 1;
            }
            if (targetIndex < 0)
                return;

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b != null && b.IsSpawned && b.businessIndex == targetIndex)
                {
                    int owner = b.OwnerCompanyId.Value;
                    if (owner >= 0 && owner < _companyCash.Count)
                    {
                        Credit(owner, CustomerVisitPayout);
                        IncomeSoundRpc(owner);
                        Debug.Log($"[Gabagool][Economy] CustomerVisitPayout buildingId={buildingId} owner={owner} payout={CustomerVisitPayout} newCash={_companyCash[owner]}");
                    }
                    break;
                }
            }
        }

        private void Update()
        {
            if (!IsServer || !IsSpawned) return;

            _tickTimer += Time.deltaTime;
            if (_tickTimer >= incomeTickInterval)
            {
                _tickTimer -= incomeTickInterval;
                PayIncomeTickServer();
            }
        }

        private void PayIncomeTickServer()
        {
            int[] payouts = new int[GameConfig.MaxPlayers];
            int[] counts = new int[GameConfig.MaxPlayers];

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned) continue;

                int owner = b.OwnerCompanyId.Value;
                if (owner >= 0 && owner < GameConfig.MaxPlayers)
                {
                    payouts[owner] += b.incomePerTick;
                    counts[owner]++;
                }
            }

            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
            {
                if (payouts[companyId] <= 0 || companyId >= _companyCash.Count)
                    continue;

                int newCash = _companyCash[companyId] + payouts[companyId];
                _companyCash[companyId] = newCash;
                IncomeSoundRpc(companyId);
                Debug.Log($"[Gabagool][Economy] IncomeTick companyId={companyId} payout={payouts[companyId]} owned={counts[companyId]} newCash={newCash}");
            }
        }

        [Rpc(SendTo.Everyone)]
        private void IncomeSoundRpc(int companyId)
        {
            Gabagool.Audio.GameSoundManager.NotifyIncome(companyId);
        }

        public int GetCash(int companyId)
        {
            if (companyId < 0 || companyId >= _companyCash.Count)
                return 0;
            return _companyCash[companyId];
        }

        public bool TrySpendCashServer(int companyId, int amount)
        {
            if (!IsServer || !IsSpawned) return false;
            if (amount < 0) return false;
            if (companyId < 0 || companyId >= _companyCash.Count) return false;

            int current = _companyCash[companyId];
            if (current < amount) return false;

            _companyCash[companyId] = current - amount;
            return true;
        }

        // ICasinoWallet implementation
        public int GetBalance(int companyId) => GetCash(companyId);

        public bool TryDebit(int companyId, int amount)
        {
            if (amount <= 0) return false;
            return TrySpendCashServer(companyId, amount);
        }

        public void Credit(int companyId, int amount)
        {
            if (!IsServer || !IsSpawned) return;
            if (amount <= 0) return;
            if (companyId < 0 || companyId >= _companyCash.Count) return;

            _companyCash[companyId] = _companyCash[companyId] + amount;
        }

        public int GetOwnedBusinessCount(int companyId)
        {
            if (companyId < 0) return 0;
            int count = 0;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].OwnerCompanyId.Value == companyId)
                    count++;
            }
            return count;
        }

        public int GetTotalIncomePerTick(int companyId)
        {
            if (companyId < 0) return 0;
            int total = 0;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].OwnerCompanyId.Value == companyId)
                    total += businesses[i].incomePerTick;
            }
            return total;
        }

        // ISaveable implementation (host only)
        public string CaptureJson()
        {
            var dto = new EconomySaveDto();
            dto.companyCash = new int[_companyCash.Count];
            for (int i = 0; i < _companyCash.Count; i++)
                dto.companyCash[i] = _companyCash[i];

            var businesses = BusinessProperty.All;
            var owners = new List<BusinessOwnerEntry>(businesses.Count);
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null)
                {
                    owners.Add(new BusinessOwnerEntry
                    {
                        businessIndex = businesses[i].businessIndex,
                        ownerCompanyId = businesses[i].OwnerCompanyId.Value
                    });
                }
            }
            dto.businesses = owners.ToArray();
            return JsonUtility.ToJson(dto);
        }

        public void RestoreJson(string json)
        {
            if (!IsServer || !IsSpawned || string.IsNullOrEmpty(json))
                return;

            var dto = JsonUtility.FromJson<EconomySaveDto>(json);
            if (dto == null) return;

            if (dto.companyCash != null)
            {
                int count = Mathf.Min(dto.companyCash.Length, _companyCash.Count);
                for (int i = 0; i < count; i++)
                    _companyCash[i] = dto.companyCash[i];
            }

            if (dto.businesses != null)
            {
                var businesses = BusinessProperty.All;
                for (int i = 0; i < dto.businesses.Length; i++)
                {
                    var entry = dto.businesses[i];
                    for (int j = 0; j < businesses.Count; j++)
                    {
                        if (businesses[j] != null && businesses[j].businessIndex == entry.businessIndex)
                        {
                            businesses[j].OwnerCompanyId.Value = entry.ownerCompanyId;
                            break;
                        }
                    }
                }
            }
            Debug.Log("[Gabagool][Economy] Restored company cash and business ownership from save.");
        }

        [Serializable]
        private class EconomySaveDto
        {
            public int[] companyCash;
            public BusinessOwnerEntry[] businesses;
        }

        [Serializable]
        private class BusinessOwnerEntry
        {
            public int businessIndex;
            public int ownerCompanyId;
        }
    }
}
