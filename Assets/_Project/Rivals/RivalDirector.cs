using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.NPC;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.Rivals
{
    /// <summary>
    /// Server-authoritative rival tycoon simulation. Slow tick, saved on the host.
    /// Purchases write BusinessProperty.OwnerCompanyId through the public server
    /// NetworkVariable; player cash still goes through CompanyEconomyManager.
    /// </summary>
    public sealed class RivalDirector : NetworkBehaviour, ISaveable
    {
        public static RivalDirector Instance { get; private set; }

        public NetworkVariable<bool> SessionEnabled = new NetworkVariable<bool>(
            true,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server);

        public NetworkVariable<int> SessionDifficulty = new NetworkVariable<int>(
            (int)RivalDifficulty.Normal,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server);

        public string SaveKey => "rivals.tycoons";
        public int RestoreOrder => 20;

        private readonly int[] _cash = new int[RivalIds.Count];
        private readonly NetworkList<int> _syncedCash = new NetworkList<int>();
        private readonly NetworkList<long> _askingPrice = new NetworkList<long>();
        private readonly Dictionary<int, int> _askingByBusiness = new Dictionary<int, int>();
        private readonly List<RivalAgent> _agents = new List<RivalAgent>();

        private float _tickTimer;
        private int _offerSerial;
        private PendingOffer _pending;
        private bool _visitHooked;
        private bool _settingsHooked;
        private System.Random _rng;

        public struct PendingOffer
        {
            public int Serial;
            public int RivalIndex;
            public int TargetCompanyId;
            public int BusinessIndex;
            public int Amount;
            public bool IsChallenge;
            public string BusinessName;
            public string Body;
        }

        private void Awake()
        {
            Instance = this;
        }

        public override void OnDestroy()
        {
            Unhook();
            _askingPrice.OnListChanged -= OnAskingChanged;
            _syncedCash.Dispose();
            _askingPrice.Dispose();
            if (Instance == this)
                Instance = null;
            base.OnDestroy();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            RivalSettings.EnsureLoaded();
            GameConfig.ExtraCompanyNameLookup = RivalCatalog.NameForCompany;
            GameConfig.ExtraCompanyColorLookup = RivalCatalog.ColorForCompany;

            _askingPrice.OnListChanged += OnAskingChanged;
            OnAskingChanged(default);

            if (IsServer)
            {
                _rng = new System.Random(unchecked(Environment.TickCount * 397) ^ 0x51F15E);
                ApplyHostSettingsToSession();
                ResetCashIfEmpty();
                EnsureCashList();
                Hook();
                _tickTimer = 8f;
                Debug.Log("[Gabagool][Rivals] Director spawned enabled=" + SessionEnabled.Value +
                          " difficulty=" + (RivalDifficulty)SessionDifficulty.Value);
            }

            RegisterSave();
        }

        public override void OnNetworkDespawn()
        {
            Unhook();
            _askingPrice.OnListChanged -= OnAskingChanged;
            UnregisterSave();
            base.OnNetworkDespawn();
        }

        private void Update()
        {
            ApplyLocalVisibility();

            if (!IsServer || !IsSpawned)
                return;

            if (HostSettingsDiffer())
                ApplyHostSettingsToSession();

            if (!SessionEnabled.Value)
                return;

            CreditVisitIncome();
            _tickTimer -= Time.deltaTime;
            if (_tickTimer > 0f)
                return;

            RivalDifficulty difficulty = CurrentDifficulty();
            _tickTimer = RivalSettings.TickSeconds(difficulty);
            RunSlowTick(difficulty);
        }

        public int GetCash(int rivalIndex)
        {
            if (rivalIndex < 0 || rivalIndex >= RivalIds.Count)
                return 0;
            if (IsServer)
                return _cash[rivalIndex];
            if (rivalIndex < _syncedCash.Count)
                return _syncedCash[rivalIndex];
            return 0;
        }

        public int GetAskingPrice(BusinessProperty business)
        {
            if (business == null)
                return 0;
            int owner = business.OwnerCompanyId.Value;
            if (!RivalIds.IsRivalCompany(owner))
                return business.purchasePrice;

            if (_askingByBusiness.TryGetValue(business.businessIndex, out int local) && local > 0)
                return local;

            int packed = FindAskingPacked(business.businessIndex);
            if (packed > 0)
                return packed;

            return Mathf.Max(1, business.purchasePrice);
        }

        public bool TryGetPendingOffer(out PendingOffer offer)
        {
            offer = _pending;
            return _pending.Serial > 0;
        }

        public void ClearPendingOffer()
        {
            _pending = default;
        }

        public void RegisterAgent(RivalAgent agent)
        {
            if (agent != null && !_agents.Contains(agent))
                _agents.Add(agent);
        }

        public void UnregisterAgent(RivalAgent agent)
        {
            _agents.Remove(agent);
        }

        public RivalAgent FindAgent(int rivalIndex)
        {
            for (int i = 0; i < _agents.Count; i++)
            {
                if (_agents[i] != null && _agents[i].RivalIndex.Value == rivalIndex)
                    return _agents[i];
            }

            RivalAgent[] found = FindObjectsByType<RivalAgent>(FindObjectsSortMode.None);
            for (int i = 0; i < found.Length; i++)
            {
                if (found[i] != null && found[i].RivalIndex.Value == rivalIndex)
                    return found[i];
            }

            return null;
        }

        public void RequestBuyout(int businessIndex)
        {
            RequestBuyoutRpc(businessIndex);
        }

        public void RequestRespondToOffer(int serial, bool accept)
        {
            RespondToOfferRpc(serial, accept);
        }

        public string CaptureJson()
        {
            var dto = new RivalSaveDto();
            dto.enabled = SessionEnabled.Value;
            dto.difficulty = SessionDifficulty.Value;
            dto.tickTimer = _tickTimer;
            dto.cash = new int[RivalIds.Count];
            for (int i = 0; i < RivalIds.Count; i++)
                dto.cash[i] = _cash[i];

            var businesses = BusinessProperty.All;
            var owners = new List<RivalOwnerEntry>();
            var prices = new List<RivalPriceEntry>();
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null)
                    continue;
                owners.Add(new RivalOwnerEntry
                {
                    businessIndex = b.businessIndex,
                    ownerCompanyId = b.OwnerCompanyId.Value
                });
                if (_askingByBusiness.TryGetValue(b.businessIndex, out int ask) && ask > 0)
                {
                    prices.Add(new RivalPriceEntry
                    {
                        businessIndex = b.businessIndex,
                        askingPrice = ask
                    });
                }
            }

            dto.owners = owners.ToArray();
            dto.prices = prices.ToArray();

            var positions = new List<RivalPoseEntry>();
            for (int i = 0; i < RivalIds.Count; i++)
            {
                RivalAgent agent = FindAgent(i);
                Vector3 p = agent != null ? agent.transform.position : Vector3.zero;
                positions.Add(new RivalPoseEntry
                {
                    rivalIndex = i,
                    x = p.x,
                    y = p.y,
                    z = p.z
                });
            }

            dto.poses = positions.ToArray();
            dto.pendingSerial = _pending.Serial;
            dto.pendingRival = _pending.RivalIndex;
            dto.pendingCompany = _pending.TargetCompanyId;
            dto.pendingBusiness = _pending.BusinessIndex;
            dto.pendingAmount = _pending.Amount;
            dto.pendingChallenge = _pending.IsChallenge;
            dto.pendingBody = _pending.Body ?? string.Empty;
            dto.pendingName = _pending.BusinessName ?? string.Empty;
            return JsonUtility.ToJson(dto);
        }

        public void RestoreJson(string json)
        {
            if (!IsServer || !IsSpawned || string.IsNullOrEmpty(json))
                return;

            RivalSaveDto dto = JsonUtility.FromJson<RivalSaveDto>(json);
            if (dto == null)
                return;

            if (dto.cash != null)
            {
                int n = Mathf.Min(dto.cash.Length, _cash.Length);
                for (int i = 0; i < n; i++)
                    _cash[i] = Mathf.Max(0, dto.cash[i]);
                SyncCash();
            }

            if (dto.owners != null)
            {
                var businesses = BusinessProperty.All;
                for (int i = 0; i < dto.owners.Length; i++)
                {
                    RivalOwnerEntry entry = dto.owners[i];
                    if (!RivalIds.IsRivalCompany(entry.ownerCompanyId) && entry.ownerCompanyId >= 0)
                        continue;
                    for (int j = 0; j < businesses.Count; j++)
                    {
                        if (businesses[j] != null && businesses[j].businessIndex == entry.businessIndex)
                        {
                            if (RivalIds.IsRivalCompany(entry.ownerCompanyId) ||
                                RivalIds.IsRivalCompany(businesses[j].OwnerCompanyId.Value))
                            {
                                businesses[j].OwnerCompanyId.Value = entry.ownerCompanyId;
                            }
                            break;
                        }
                    }
                }
            }

            _askingByBusiness.Clear();
            if (dto.prices != null)
            {
                for (int i = 0; i < dto.prices.Length; i++)
                    _askingByBusiness[dto.prices[i].businessIndex] = dto.prices[i].askingPrice;
            }
            SyncAsking();

            if (dto.poses != null)
            {
                for (int i = 0; i < dto.poses.Length; i++)
                {
                    RivalAgent agent = FindAgent(dto.poses[i].rivalIndex);
                    if (agent == null)
                        continue;
                    agent.WarpServer(new Vector3(dto.poses[i].x, dto.poses[i].y, dto.poses[i].z));
                }
            }

            _tickTimer = Mathf.Max(4f, dto.tickTimer);
            if (dto.pendingSerial > 0)
            {
                _pending = new PendingOffer
                {
                    Serial = dto.pendingSerial,
                    RivalIndex = dto.pendingRival,
                    TargetCompanyId = dto.pendingCompany,
                    BusinessIndex = dto.pendingBusiness,
                    Amount = dto.pendingAmount,
                    IsChallenge = dto.pendingChallenge,
                    Body = dto.pendingBody,
                    BusinessName = dto.pendingName
                };
                BroadcastOfferRpc(_pending.Serial, _pending.RivalIndex, _pending.TargetCompanyId,
                    _pending.BusinessIndex, _pending.Amount, _pending.IsChallenge,
                    _pending.BusinessName ?? string.Empty, _pending.Body ?? string.Empty);
            }

            Debug.Log("[Gabagool][Rivals] Restored rival cash, prices, and poses.");
        }

        private void RunSlowTick(RivalDifficulty difficulty)
        {
            PayRivalIncome(difficulty);
            RefreshAskingPrices();

            int start = _rng.Next(0, RivalIds.Count);
            for (int n = 0; n < RivalIds.Count; n++)
            {
                int rivalIndex = (start + n) % RivalIds.Count;
                TryBuyForRival(rivalIndex, difficulty);
                SteerAgent(rivalIndex);
            }

            MaybeSendOfferOrChallenge(difficulty);
            SyncCash();
            SyncAsking();
        }

        private void TryBuyForRival(int rivalIndex, RivalDifficulty difficulty)
        {
            RivalDefinition def = RivalCatalog.Get(rivalIndex);
            BusinessProperty target = PickPurchaseTarget(def, rivalIndex);
            if (target == null)
                return;

            float chance = BaseBuyChance(def.Strategy) * RivalSettings.BuyChanceScale(difficulty);
            if (_rng.NextDouble() > chance)
                return;

            int price = Mathf.Max(1, target.purchasePrice);
            if (def.Strategy == RivalStrategy.CheapDiscounter && price > _cash[rivalIndex] * 0.55f)
                return;
            if (_cash[rivalIndex] < price)
                return;
            if (target.OwnerCompanyId.Value != BusinessProperty.UnownedCompanyId)
                return;

            _cash[rivalIndex] -= price;
            target.OwnerCompanyId.Value = RivalIds.CompanyId(rivalIndex);
            int ask = ComputeAskingPrice(def, target);
            _askingByBusiness[target.businessIndex] = ask;
            target.purchasePrice = ask;

            string line = Pick(def.BuyLines, target.businessName);
            NotifyAllClientsRpc(def.ShortName, line);
            Debug.Log("[Gabagool][Rivals] Bought business=" + target.businessName +
                      " rival=" + def.ShortName + " price=" + price + " ask=" + ask +
                      " cash=" + _cash[rivalIndex]);
        }

        private BusinessProperty PickPurchaseTarget(RivalDefinition def, int rivalIndex)
        {
            var businesses = BusinessProperty.All;
            BusinessProperty best = null;
            float bestScore = float.MinValue;
            int cash = _cash[rivalIndex];

            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned)
                    continue;
                if (b.OwnerCompanyId.Value != BusinessProperty.UnownedCompanyId)
                    continue;
                if (b.purchasePrice > cash)
                    continue;

                float score = ScoreTarget(def, b);
                if (score > bestScore)
                {
                    bestScore = score;
                    best = b;
                }
            }

            return best;
        }

        private static float ScoreTarget(RivalDefinition def, BusinessProperty b)
        {
            string name = (b.businessName ?? string.Empty).ToLowerInvariant();
            bool flashy = name.Contains("casino") || name.Contains("slot") || name.Contains("club") ||
                          b.incomePerTick >= 300;
            switch (def.Strategy)
            {
                case RivalStrategy.AggressiveBuyer:
                    return 1000f - b.businessIndex + b.incomePerTick * 0.2f;
                case RivalStrategy.CheapDiscounter:
                    return 1000f - b.purchasePrice + b.incomePerTick * 0.05f;
                case RivalStrategy.FlashyCasinoExpander:
                    return (flashy ? 800f : 0f) + b.incomePerTick * 2f + b.purchasePrice * 0.05f;
                default:
                    return 400f - Mathf.Abs(b.purchasePrice - 2500) * 0.05f + (b.businessIndex % 2) * 40f;
            }
        }

        private static float BaseBuyChance(RivalStrategy strategy)
        {
            switch (strategy)
            {
                case RivalStrategy.AggressiveBuyer: return 0.92f;
                case RivalStrategy.CheapDiscounter: return 0.70f;
                case RivalStrategy.FlashyCasinoExpander: return 0.62f;
                default: return 0.58f;
            }
        }

        private void RefreshAskingPrices()
        {
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null)
                    continue;
                int rivalIndex = RivalIds.IndexFromCompany(b.OwnerCompanyId.Value);
                if (rivalIndex < 0)
                    continue;
                int ask = ComputeAskingPrice(RivalCatalog.Get(rivalIndex), b);
                _askingByBusiness[b.businessIndex] = ask;
                b.purchasePrice = ask;
            }
        }

        private static int ComputeAskingPrice(RivalDefinition def, BusinessProperty b)
        {
            int basis = Mathf.Max(500, EstimateBasis(b));
            switch (def.Strategy)
            {
                case RivalStrategy.AggressiveBuyer:
                    return Mathf.RoundToInt(basis * 1.35f);
                case RivalStrategy.CheapDiscounter:
                    return Mathf.Max(400, Mathf.RoundToInt(basis * 0.72f));
                case RivalStrategy.FlashyCasinoExpander:
                    return Mathf.RoundToInt(basis * 1.65f);
                default:
                    return Mathf.RoundToInt(basis * 0.90f);
            }
        }

        private static int EstimateBasis(BusinessProperty b)
        {
            if (b.purchasePrice > 0 && !RivalIds.IsRivalCompany(b.OwnerCompanyId.Value))
                return b.purchasePrice;
            return Mathf.Max(b.purchasePrice, 1500 + b.incomePerTick * 6);
        }

        private void PayRivalIncome(RivalDifficulty difficulty)
        {
            float tick = RivalSettings.TickSeconds(difficulty);
            float playerTick = Mathf.Max(1f, GameConfig.IncomeTickIntervalSeconds);
            int steps = Mathf.Max(1, Mathf.RoundToInt(tick / playerTick));

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned)
                    continue;
                int rivalIndex = RivalIds.IndexFromCompany(b.OwnerCompanyId.Value);
                if (rivalIndex < 0)
                    continue;
                _cash[rivalIndex] += b.incomePerTick * steps;
            }
        }

        private void CreditVisitIncome()
        {
            // Visit payouts are applied from the event hook; this keeps a subscribe alive.
        }

        private void HandleCustomerVisit(string buildingId)
        {
            if (!IsServer || !SessionEnabled.Value || string.IsNullOrEmpty(buildingId))
                return;
            if (!buildingId.StartsWith("Building_", StringComparison.OrdinalIgnoreCase))
                return;
            if (!int.TryParse(buildingId.Substring("Building_".Length), out int parsed) || parsed < 1)
                return;

            int targetIndex = parsed - 1;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || b.businessIndex != targetIndex)
                    continue;
                int rivalIndex = RivalIds.IndexFromCompany(b.OwnerCompanyId.Value);
                if (rivalIndex >= 0)
                {
                    _cash[rivalIndex] += CompanyEconomyManager.CustomerVisitPayout;
                    SyncCash();
                }
                break;
            }
        }

        private void MaybeSendOfferOrChallenge(RivalDifficulty difficulty)
        {
            if (_pending.Serial > 0)
                return;
            if (_rng.NextDouble() > 0.45 * RivalSettings.BuyChanceScale(difficulty))
                return;

            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            if (players.Length == 0)
                return;

            PlayerController targetPlayer = players[_rng.Next(0, players.Length)];
            if (targetPlayer == null || !targetPlayer.IsSpawned)
                return;

            int companyId = targetPlayer.CompanyId.Value;
            int rivalIndex = _rng.Next(0, RivalIds.Count);
            RivalDefinition def = RivalCatalog.Get(rivalIndex);
            bool challenge = _rng.NextDouble() < 0.4;

            if (challenge)
            {
                _offerSerial++;
                string body = Pick(def.ChallengeLines, null);
                _pending = new PendingOffer
                {
                    Serial = _offerSerial,
                    RivalIndex = rivalIndex,
                    TargetCompanyId = companyId,
                    BusinessIndex = -1,
                    Amount = 0,
                    IsChallenge = true,
                    BusinessName = string.Empty,
                    Body = body
                };
                BroadcastOfferRpc(_pending.Serial, rivalIndex, companyId, -1, 0, true, string.Empty, body);
                return;
            }

            BusinessProperty shop = FindPlayerBusiness(companyId);
            if (shop == null)
                return;

            int offer = OfferAmount(def, shop, difficulty);
            if (_cash[rivalIndex] < offer)
                return;

            _offerSerial++;
            string offerBody = string.Format(Pick(def.OfferLines, shop.businessName), shop.businessName, offer);
            _pending = new PendingOffer
            {
                Serial = _offerSerial,
                RivalIndex = rivalIndex,
                TargetCompanyId = companyId,
                BusinessIndex = shop.businessIndex,
                Amount = offer,
                IsChallenge = false,
                BusinessName = shop.businessName,
                Body = offerBody
            };
            BroadcastOfferRpc(_pending.Serial, rivalIndex, companyId, shop.businessIndex, offer, false,
                shop.businessName ?? string.Empty, offerBody);
        }

        private static int OfferAmount(RivalDefinition def, BusinessProperty shop, RivalDifficulty difficulty)
        {
            int basis = Mathf.Max(800, shop.incomePerTick * 8 + 1200);
            float mul = 1f;
            switch (def.Strategy)
            {
                case RivalStrategy.AggressiveBuyer: mul = 1.25f; break;
                case RivalStrategy.CheapDiscounter: mul = 0.70f; break;
                case RivalStrategy.FlashyCasinoExpander: mul = 1.45f; break;
                default: mul = 0.85f; break;
            }

            if (difficulty == RivalDifficulty.Hard)
                mul *= 0.92f;
            if (difficulty == RivalDifficulty.Easy)
                mul *= 1.12f;
            return Mathf.Max(500, Mathf.RoundToInt(basis * mul));
        }

        private static BusinessProperty FindPlayerBusiness(int companyId)
        {
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b != null && b.OwnerCompanyId.Value == companyId)
                    return b;
            }

            return null;
        }

        private void SteerAgent(int rivalIndex)
        {
            RivalAgent agent = FindAgent(rivalIndex);
            if (agent == null)
                return;

            Vector3 dest = PickWanderTarget(rivalIndex);
            agent.SetDestinationServer(dest);
        }

        private Vector3 PickWanderTarget(int rivalIndex)
        {
            int companyId = RivalIds.CompanyId(rivalIndex);
            var businesses = BusinessProperty.All;
            BusinessProperty owned = null;
            BusinessProperty unowned = null;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null)
                    continue;
                if (b.OwnerCompanyId.Value == companyId)
                    owned = b;
                else if (b.OwnerCompanyId.Value == BusinessProperty.UnownedCompanyId)
                    unowned = b;
            }

            BusinessProperty focus = owned != null && _rng.NextDouble() < 0.55 ? owned : unowned;
            if (focus == null && businesses.Count > 0)
                focus = businesses[_rng.Next(0, businesses.Count)];
            if (focus == null)
                return new Vector3(rivalIndex * 2.2f, 0f, 4f);

            Vector3 p = focus.transform.position;
            p.x += (float)(_rng.NextDouble() * 3.0 - 1.5);
            p.z += 1.6f + rivalIndex * 0.35f;
            return p;
        }

        private void ApplyHostSettingsToSession()
        {
            RivalSettings.EnsureLoaded();
            SessionEnabled.Value = RivalSettings.Enabled;
            SessionDifficulty.Value = (int)RivalSettings.Difficulty;
            RivalBootstrap.SyncAgentsWithSession(SessionEnabled.Value);
        }

        private bool HostSettingsDiffer()
        {
            RivalSettings.EnsureLoaded();
            return SessionEnabled.Value != RivalSettings.Enabled ||
                   SessionDifficulty.Value != (int)RivalSettings.Difficulty;
        }

        private RivalDifficulty CurrentDifficulty()
        {
            int value = SessionDifficulty.Value;
            if (value < 0 || value > 2)
                return RivalDifficulty.Normal;
            return (RivalDifficulty)value;
        }

        private void ResetCashIfEmpty()
        {
            bool any = false;
            for (int i = 0; i < _cash.Length; i++)
            {
                if (_cash[i] > 0)
                    any = true;
            }

            if (any)
                return;

            int start = RivalSettings.StartingCash(RivalSettings.Difficulty);
            for (int i = 0; i < _cash.Length; i++)
                _cash[i] = start;
        }

        private void EnsureCashList()
        {
            while (_syncedCash.Count < RivalIds.Count)
                _syncedCash.Add(0);
            SyncCash();
        }

        private void SyncCash()
        {
            if (!IsServer)
                return;
            while (_syncedCash.Count < RivalIds.Count)
                _syncedCash.Add(0);
            for (int i = 0; i < RivalIds.Count; i++)
                _syncedCash[i] = _cash[i];
        }

        private void SyncAsking()
        {
            if (!IsServer)
                return;

            _askingPrice.Clear();
            foreach (var pair in _askingByBusiness)
            {
                _askingPrice.Add(PackAsking(pair.Key, pair.Value));
            }

            _askingByBusiness.Clear();
            for (int i = 0; i < _askingPrice.Count; i++)
            {
                UnpackAsking(_askingPrice[i], out int index, out int price);
                _askingByBusiness[index] = price;
            }
        }

        private int FindAskingPacked(int businessIndex)
        {
            for (int i = 0; i < _askingPrice.Count; i++)
            {
                UnpackAsking(_askingPrice[i], out int index, out int price);
                if (index == businessIndex)
                    return price;
            }

            return 0;
        }

        // Asking prices sync as one long per business: business id in the low 24 bits
        // (ids up to 16,777,215, valley ids reach 9090+), price in the next 21 bits.
        private const int AskingIndexBits = 24;
        private const long AskingIndexMask = (1L << AskingIndexBits) - 1L;
        private const int AskingMaxPrice = 2000000;

        private static long PackAsking(int businessIndex, int price)
        {
            int clampedPrice = Mathf.Clamp(price, 0, AskingMaxPrice);
            return ((long)businessIndex & AskingIndexMask) | ((long)clampedPrice << AskingIndexBits);
        }

        private static void UnpackAsking(long packed, out int businessIndex, out int price)
        {
            businessIndex = (int)(packed & AskingIndexMask);
            price = (int)((packed >> AskingIndexBits) & 0x1FFFFF);
        }

        private void ApplyLocalVisibility()
        {
            bool visible = SessionEnabled.Value;
            RivalAgent[] agents = FindObjectsByType<RivalAgent>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < agents.Length; i++)
            {
                if (agents[i] != null)
                    agents[i].SetWorldVisible(visible);
            }
        }

        private void Hook()
        {
            if (!_visitHooked)
            {
                CustomerVisitEvents.OnCustomerVisit += HandleCustomerVisit;
                _visitHooked = true;
            }

            if (!_settingsHooked)
            {
                RivalSettings.Changed += OnLocalSettingsChanged;
                _settingsHooked = true;
            }
        }

        private void Unhook()
        {
            if (_visitHooked)
            {
                CustomerVisitEvents.OnCustomerVisit -= HandleCustomerVisit;
                _visitHooked = false;
            }

            if (_settingsHooked)
            {
                RivalSettings.Changed -= OnLocalSettingsChanged;
                _settingsHooked = false;
            }
        }

        private void OnLocalSettingsChanged()
        {
            if (IsServer && IsSpawned)
                ApplyHostSettingsToSession();
        }

        private void OnAskingChanged(NetworkListEvent<long> changeEvent)
        {
            _askingByBusiness.Clear();
            for (int i = 0; i < _askingPrice.Count; i++)
            {
                UnpackAsking(_askingPrice[i], out int index, out int price);
                _askingByBusiness[index] = price;
            }
        }

        private void RegisterSave()
        {
            if (SaveManager.Instance != null)
                SaveManager.Instance.Register(this);
        }

        private void UnregisterSave()
        {
            if (SaveManager.Instance != null)
                SaveManager.Instance.Unregister(this);
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void RequestBuyoutRpc(int businessIndex, RpcParams rpcParams = default)
        {
            if (!IsServer || !SessionEnabled.Value)
                return;

            ulong sender = rpcParams.Receive.SenderClientId;
            if (!TryGetPlayer(sender, out PlayerController player))
                return;

            BusinessProperty shop = FindBusiness(businessIndex);
            if (shop == null)
                return;
            int rivalIndex = RivalIds.IndexFromCompany(shop.OwnerCompanyId.Value);
            if (rivalIndex < 0)
                return;
            if (!shop.IsPlayerInRange(player.transform.position, 1.6f))
                return;

            int price = GetAskingPrice(shop);
            var economy = CompanyEconomyManager.Instance;
            if (economy == null || !economy.TrySpendCashServer(player.CompanyId.Value, price))
                return;

            _cash[rivalIndex] += price;
            shop.OwnerCompanyId.Value = player.CompanyId.Value;
            _askingByBusiness.Remove(shop.businessIndex);
            SyncCash();
            SyncAsking();
            NotifyClientRpc(sender, RivalCatalog.Get(rivalIndex).ShortName,
                "Fine. " + shop.businessName + " is yours for $" + price.ToString("N0") + ".",
                RpcTarget.Single(sender, RpcTargetUse.Temp));
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void RespondToOfferRpc(int serial, bool accept, RpcParams rpcParams = default)
        {
            if (!IsServer || _pending.Serial != serial)
                return;

            ulong sender = rpcParams.Receive.SenderClientId;
            if (!TryGetPlayer(sender, out PlayerController player))
                return;
            if (player.CompanyId.Value != _pending.TargetCompanyId)
                return;

            RivalDefinition def = RivalCatalog.Get(_pending.RivalIndex);
            if (!accept)
            {
                NotifyClientRpc(sender, def.ShortName, "Your loss.", RpcTarget.Single(sender, RpcTargetUse.Temp));
                _pending = default;
                ClearOfferRpc();
                return;
            }

            if (_pending.IsChallenge)
            {
                NotifyClientRpc(sender, def.ShortName, "Then prove it on the street.", RpcTarget.Single(sender, RpcTargetUse.Temp));
                _pending = default;
                ClearOfferRpc();
                return;
            }

            BusinessProperty shop = FindBusiness(_pending.BusinessIndex);
            if (shop == null || shop.OwnerCompanyId.Value != player.CompanyId.Value)
            {
                _pending = default;
                ClearOfferRpc();
                return;
            }

            if (_cash[_pending.RivalIndex] < _pending.Amount)
            {
                NotifyClientRpc(sender, def.ShortName, "Offer expired. Books are thin.", RpcTarget.Single(sender, RpcTargetUse.Temp));
                _pending = default;
                ClearOfferRpc();
                return;
            }

            var economy = CompanyEconomyManager.Instance;
            if (economy == null)
                return;

            _cash[_pending.RivalIndex] -= _pending.Amount;
            economy.Credit(player.CompanyId.Value, _pending.Amount);
            shop.OwnerCompanyId.Value = RivalIds.CompanyId(_pending.RivalIndex);
            _askingByBusiness[shop.businessIndex] = ComputeAskingPrice(def, shop);
            SyncCash();
            SyncAsking();
            NotifyClientRpc(sender, def.ShortName, "Pleasure doing business. " + shop.businessName + " is mine.",
                RpcTarget.Single(sender, RpcTargetUse.Temp));
            _pending = default;
            ClearOfferRpc();
        }

        [Rpc(SendTo.Everyone)]
        private void BroadcastOfferRpc(int serial, int rivalIndex, int companyId, int businessIndex, int amount,
            bool challenge, string businessName, string body)
        {
            _pending = new PendingOffer
            {
                Serial = serial,
                RivalIndex = rivalIndex,
                TargetCompanyId = companyId,
                BusinessIndex = businessIndex,
                Amount = amount,
                IsChallenge = challenge,
                BusinessName = businessName,
                Body = body
            };

            PlayerController local = PlayerController.LocalPlayer;
            if (local != null && local.CompanyId.Value == companyId)
            {
                RivalPhoneBridge.ToastLocal(RivalCatalog.Get(rivalIndex).ShortName, body);
                RivalHud.ShowOffer(_pending);
            }
        }

        [Rpc(SendTo.Everyone)]
        private void ClearOfferRpc()
        {
            _pending = default;
            RivalHud.HideOffer();
        }

        [Rpc(SendTo.Everyone)]
        private void NotifyAllClientsRpc(string title, string body)
        {
            RivalPhoneBridge.ToastLocal(title, body);
        }

        [Rpc(SendTo.SpecifiedInParams)]
        private void NotifyClientRpc(ulong clientId, string title, string body, RpcParams rpcParams = default)
        {
            _ = clientId;
            RivalPhoneBridge.ToastLocal(title, body);
        }

        private static BusinessProperty FindBusiness(int businessIndex)
        {
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].businessIndex == businessIndex)
                    return businesses[i];
            }

            return null;
        }

        private static bool TryGetPlayer(ulong clientId, out PlayerController player)
        {
            player = null;
            if (NetworkManager.Singleton == null)
                return false;
            if (!NetworkManager.Singleton.ConnectedClients.TryGetValue(clientId, out var client) ||
                client.PlayerObject == null)
                return false;
            player = client.PlayerObject.GetComponent<PlayerController>();
            return player != null;
        }

        private string Pick(string[] lines, string businessName)
        {
            if (lines == null || lines.Length == 0)
                return businessName ?? string.Empty;
            string line = lines[_rng != null ? _rng.Next(0, lines.Length) : 0];
            if (!string.IsNullOrEmpty(businessName) && line.Contains("{0}") && !line.Contains("{1}"))
                return string.Format(line, businessName);
            if (!string.IsNullOrEmpty(businessName) && !line.Contains("{0}"))
                return line.Replace("{0}", businessName);
            if (!string.IsNullOrEmpty(businessName) && line.Contains("{0}") && !line.Contains("{1:"))
                return string.Format(line, businessName);
            return line;
        }

        [Serializable]
        private class RivalSaveDto
        {
            public bool enabled;
            public int difficulty;
            public float tickTimer;
            public int[] cash;
            public RivalOwnerEntry[] owners;
            public RivalPriceEntry[] prices;
            public RivalPoseEntry[] poses;
            public int pendingSerial;
            public int pendingRival;
            public int pendingCompany;
            public int pendingBusiness;
            public int pendingAmount;
            public bool pendingChallenge;
            public string pendingBody;
            public string pendingName;
        }

        [Serializable]
        private class RivalOwnerEntry
        {
            public int businessIndex;
            public int ownerCompanyId;
        }

        [Serializable]
        private class RivalPriceEntry
        {
            public int businessIndex;
            public int askingPrice;
        }

        [Serializable]
        private class RivalPoseEntry
        {
            public int rivalIndex;
            public float x;
            public float y;
            public float z;
        }
    }
}
