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
        private readonly NetworkList<int> _milestoneMask = new NetworkList<int>();
        private readonly NetworkList<int> _incomeTickCount = new NetworkList<int>();
        private readonly double[] _incomeCarry = new double[GameConfig.MaxPlayers];
        private float _tickTimer;
        private int _incomeTickCountTotal;

        /// <summary>Number of economy income ticks processed by the server since the session started.</summary>
        public int IncomeTickCount => _incomeTickCountTotal;

        /// <summary>Current in-game day index (0-based), derived from income ticks (240 ticks per 24-minute day).</summary>
        public int DayIndex => _incomeTickCountTotal / EconomyCatalog.TicksPerDay;

        /// <summary>Server-side event fired after each economy income tick, with the tick index (starting at 1).</summary>
        public static event Action<int> OnIncomeTick;
        private float _milestoneTimer;
        private bool _checkingMilestones;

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
            _milestoneMask.Dispose();
            _incomeTickCount.Dispose();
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
                _milestoneMask.Clear();
                for (int i = 0; i < GameConfig.MaxPlayers; i++)
                {
                    _companyCash.Add(startingCash);
                    _milestoneMask.Add(0);
                    _incomeTickCount.Add(0);
                    _incomeCarry[i] = 0.0;
                }
                _tickTimer = 0f;
                _incomeTickCountTotal = 0;
                // Design: income tick every 6 real seconds (240 ticks per 24-minute day).
                incomeTickInterval = EconomyCatalog.TickSeconds;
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
                _incomeTickCountTotal++;
                try { OnIncomeTick?.Invoke(_incomeTickCountTotal); }
                catch (Exception ex) { Debug.LogException(ex); }
            }

            _milestoneTimer += Time.deltaTime;
            if (_milestoneTimer >= 1f)
            {
                _milestoneTimer = 0f;
                for (int c = 0; c < GameConfig.MaxPlayers; c++)
                    CheckMilestonesServer(c);
            }
        }

        private void PayIncomeTickServer()
        {
            double[] earned = new double[GameConfig.MaxPlayers];
            int[] counts = new int[GameConfig.MaxPlayers];

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned) continue;

                int owner = b.OwnerCompanyId.Value;
                if (owner >= 0 && owner < GameConfig.MaxPlayers)
                {
                    earned[owner] += b.IncomePerDay / (double)EconomyCatalog.TicksPerDay;
                    counts[owner]++;
                }
            }

            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
            {
                if (earned[companyId] <= 0.0 || companyId >= _companyCash.Count)
                    continue;

                // Fractional carry keeps the daily total exact even though cash is whole dollars.
                _incomeCarry[companyId] += earned[companyId];
                int payout = (int)System.Math.Floor(_incomeCarry[companyId] + 1e-6);
                if (payout <= 0)
                    continue;
                _incomeCarry[companyId] -= payout;

                if (companyId < _incomeTickCount.Count)
                    _incomeTickCount[companyId] = _incomeTickCount[companyId] + 1;
                int newCash = _companyCash[companyId] + payout;
                _companyCash[companyId] = newCash;
                IncomeSoundRpc(companyId);
                Debug.Log($"[Gabagool][Economy] IncomeTick companyId={companyId} payout={payout} owned={counts[companyId]} newCash={newCash} earnedExact={earned[companyId]:F3}");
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

        // ---- Milestones (server-authoritative, mask synced to all clients) ----

        /// <summary>How many passive income payouts this company has received (synced).</summary>
        public int GetIncomeTickCount(int companyId)
        {
            if (companyId < 0 || companyId >= _incomeTickCount.Count) return 0;
            return _incomeTickCount[companyId];
        }

        public int GetMilestoneMask(int companyId)
        {
            if (companyId < 0 || companyId >= _milestoneMask.Count) return 0;
            return _milestoneMask[companyId];
        }

        public bool HasMilestone(int companyId, int milestoneId)
        {
            return (GetMilestoneMask(companyId) & (1 << milestoneId)) != 0;
        }

        private bool OwnsBusiness(int companyId, int businessIndex, int minTier = 1)
        {
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b != null && b.businessIndex == businessIndex && b.OwnerCompanyId.Value == companyId && b.CurrentTier >= minTier)
                    return true;
            }
            return false;
        }

        private bool MilestoneReached(int companyId, int id)
        {
            switch (id)
            {
                case MilestoneCatalog.FirstBuck: return GetOwnedBusinessCount(companyId) >= 1;
                case MilestoneCatalog.DinerDynasty: return OwnsBusiness(companyId, 0, EconomyCatalog.MaxTier);
                case MilestoneCatalog.NeonNights: return GetOwnedBusinessCount(companyId) >= 3;
                case MilestoneCatalog.HighRoller: return GetCash(companyId) >= 50000;
                case MilestoneCatalog.FremontFamous: return OwnsBusiness(companyId, 4) && OwnsBusiness(companyId, 5) && OwnsBusiness(companyId, 6) && OwnsBusiness(companyId, 7);
                case MilestoneCatalog.StripStar: return OwnsBusiness(companyId, 8) && OwnsBusiness(companyId, 9) && OwnsBusiness(companyId, 10) && OwnsBusiness(companyId, 11);
                case MilestoneCatalog.SphereOfInfluence: return OwnsBusiness(companyId, 12);
                case MilestoneCatalog.CasinoKing: return OwnsBusiness(companyId, 13);
                case MilestoneCatalog.GabagoolLegend: return OwnsBusiness(companyId, 13, EconomyCatalog.MaxTier);
                default: return false;
            }
        }

        public void CheckMilestonesServer(int companyId)
        {
            if (!IsServer || !IsSpawned || _checkingMilestones) return;
            if (companyId < 0 || companyId >= _milestoneMask.Count || companyId >= _companyCash.Count) return;

            _checkingMilestones = true;
            try
            {
                for (int pass = 0; pass < 3; pass++)
                {
                    bool awardedAny = false;
                    for (int id = 0; id < MilestoneCatalog.All.Length; id++)
                    {
                        int bit = 1 << id;
                        if ((_milestoneMask[companyId] & bit) != 0) continue;
                        if (!MilestoneReached(companyId, id)) continue;

                        _milestoneMask[companyId] = _milestoneMask[companyId] | bit;
                        MilestoneDef m = MilestoneCatalog.All[id];
                        if (m.Bonus > 0)
                            _companyCash[companyId] = _companyCash[companyId] + m.Bonus;
                        awardedAny = true;
                        Debug.Log($"[Gabagool][Milestone] Awarded companyId={companyId} id={id} name=\"{m.Name}\" bonus={m.Bonus} cash={_companyCash[companyId]}");
                        MilestoneToastRpc(companyId, id, m.Bonus);
                    }
                    if (!awardedAny) break;
                }
            }
            finally
            {
                _checkingMilestones = false;
            }
        }

        [Rpc(SendTo.Everyone)]
        private void MilestoneToastRpc(int companyId, int milestoneId, int bonus)
        {
            MilestoneDef m = milestoneId >= 0 && milestoneId < MilestoneCatalog.All.Length ? MilestoneCatalog.All[milestoneId] : null;
            string name = m != null ? m.Name : "Milestone";
            Debug.Log($"[Gabagool][Milestone] ToastReceived companyId={companyId} id={milestoneId} name=\"{name}\" bonus={bonus} localCompany={(Player.PlayerController.LocalPlayer != null ? Player.PlayerController.LocalPlayer.CompanyId.Value : -1)}");
            MilestoneToastHud.Show(companyId, milestoneId, bonus);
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

        public int GetTotalIncomePerDay(int companyId)
        {
            if (companyId < 0) return 0;
            int total = 0;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].OwnerCompanyId.Value == companyId)
                    total += businesses[i].IncomePerDay;
            }
            return total;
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

            var tiers = new List<BusinessTierEntry>(businesses.Count);
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null)
                    tiers.Add(new BusinessTierEntry { businessIndex = businesses[i].businessIndex, tier = businesses[i].CurrentTier });
            }
            dto.businessTiers = tiers.ToArray();
            dto.milestoneMasks = new int[_milestoneMask.Count];
            for (int i = 0; i < _milestoneMask.Count; i++)
                dto.milestoneMasks[i] = _milestoneMask[i];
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
            if (dto.businessTiers != null)
            {
                var businesses = BusinessProperty.All;
                for (int i = 0; i < dto.businessTiers.Length; i++)
                {
                    var entry = dto.businessTiers[i];
                    for (int j = 0; j < businesses.Count; j++)
                    {
                        if (businesses[j] != null && businesses[j].businessIndex == entry.businessIndex)
                        {
                            businesses[j].SetTierServer(entry.tier <= 0 ? 1 : entry.tier);
                            break;
                        }
                    }
                }
            }

            if (dto.milestoneMasks != null)
            {
                int count = Mathf.Min(dto.milestoneMasks.Length, _milestoneMask.Count);
                for (int i = 0; i < count; i++)
                    _milestoneMask[i] = dto.milestoneMasks[i];
            }
            Debug.Log("[Gabagool][Economy] Restored company cash and business ownership from save.");
        }

        [Serializable]
        private class EconomySaveDto
        {
            public int[] companyCash;
            public BusinessOwnerEntry[] businesses;
            public BusinessTierEntry[] businessTiers;
            public int[] milestoneMasks;
        }

        [Serializable]
        private class BusinessTierEntry
        {
            public int businessIndex;
            public int tier;
        }

        [Serializable]
        private class BusinessOwnerEntry
        {
            public int businessIndex;
            public int ownerCompanyId;
        }
    }
}
