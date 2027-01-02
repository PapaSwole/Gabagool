using System;
using System.Collections.Generic;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Economy;
using Gabagool.Player;
using Gabagool.World;

namespace Gabagool.PelicanMeals
{
    public struct PelicanCarry : INetworkSerializable, IEquatable<PelicanCarry>
    {
        public ulong ClientId;
        public byte Kind; // 0 none, 1 cold meal, 2 hot order (unwarmed), 3 tray, 4 warm hot order
        public float Heat;
        public double HeatTime;

        public void NetworkSerialize<T>(BufferSerializer<T> s) where T : IReaderWriter
        {
            s.SerializeValue(ref ClientId);
            s.SerializeValue(ref Kind);
            s.SerializeValue(ref Heat);
            s.SerializeValue(ref HeatTime);
        }

        public bool Equals(PelicanCarry o)
        {
            return ClientId == o.ClientId && Kind == o.Kind && Mathf.Approximately(Heat, o.Heat) && HeatTime.Equals(o.HeatTime);
        }
    }

    public struct PelicanBuff : INetworkSerializable, IEquatable<PelicanBuff>
    {
        public ulong ClientId;
        public double EndTime;

        public void NetworkSerialize<T>(BufferSerializer<T> s) where T : IReaderWriter
        {
            s.SerializeValue(ref ClientId);
            s.SerializeValue(ref EndTime);
        }

        public bool Equals(PelicanBuff o)
        {
            return ClientId == o.ClientId && EndTime.Equals(o.EndTime);
        }
    }

    /// <summary>
    /// Server-authoritative Pelican Meals gameplay: purchase via BusinessProperty (E),
    /// grab-and-go fridges with restocking, hot orders warmed at the warming station,
    /// delivery runs whose payout drops as the meal cools, tier upgrades, and the
    /// Sunset Honey Chicken speed buff. State is replicated with NetworkVariables/Lists.
    /// </summary>
    public class PelicanMealsBusiness : NetworkBehaviour
    {
        public static PelicanMealsBusiness Instance { get; private set; }

        public const int PurchasePrice = 6000;
        public const byte ActTakeOrder = 1;
        public const byte ActWarm = 2;
        public const byte ActPickupWarm = 3;
        public const byte ActDeliver = 4;
        public const byte ActBuyCold = 5;
        public const byte ActTakeTray = 6;
        public const byte ActStockFridge = 7;
        public const byte ActUpgrade = 8;
        public const byte ActEat = 9;
        public const byte ActBuyFridge = 10;
        public const byte ActBuyWarmer = 11;

        public static readonly int[] TierDailyIncome = { 2400, 4800, 8640, 14400, 24000 };
        public static readonly int[] TierUpgradeCost = { 0, 4800, 9600, 19200, 38400 };
        public static readonly float[] TierWarmSeconds = { 12f, 10f, 8f, 6f, 4f };
        public static readonly float[] TierDecayPerSecond = { 0.5f, 0.4f, 0.3f, 0.25f, 0.2f };
        public static readonly string[] TierNames = { "Desert Kitchen", "Orange Neon Kitchen", "Double Kitchen", "Rooftop Food Hall", "Pelican Vegas Grand" };
        public const float DaySeconds = 24f * 60f;
        // R&D balance (design/content/pelican_meals.md): a full 4-meal delivery costs $24 and pays $80 fresh at tier 1.
        public static readonly int[] MealCost = { 6, 10, 17, 29, 50 };
        public static readonly int[] MealValue = { 20, 34, 58, 98, 167 };
        public const int DeliveryMeals = 4;
        public static readonly int[] FridgeCost = { 200, 270, 340, 430, 520, 630, 740, 870, 1000, 1150, 1300, 1470, 1640, 1830, 2020, 2230, 2440, 2670 };
        public static readonly int[] FridgeTier = { 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 5 };
        public static readonly int[] FridgeAddedCapacity = { 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 46 };
        public static readonly int[] WarmerCost = { 120, 150, 190, 240, 290, 350, 410, 480, 550, 630, 720, 810, 910, 1020, 1130, 1250, 1370, 1500 };
        public static readonly int[] WarmerTier = { 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 5 };
        public const int ColdMealPrice = 20;

        public NetworkVariable<int> Tier = new NetworkVariable<int>(1);
        public NetworkVariable<int> FridgeStock = new NetworkVariable<int>(120);
        public NetworkVariable<int> StagedTrays = new NetworkVariable<int>(2);
        public NetworkVariable<int> OrdersWaiting = new NetworkVariable<int>(3);
        public NetworkVariable<int> OvenOrders = new NetworkVariable<int>(0);
        public NetworkVariable<double> OvenDoneTime = new NetworkVariable<double>(0);
        public NetworkVariable<int> WarmReady = new NetworkVariable<int>(0);
        public NetworkVariable<int> DeliveriesCompleted = new NetworkVariable<int>(0);
        public NetworkVariable<int> LastDeliveryPayout = new NetworkVariable<int>(0);
        public NetworkVariable<int> PassiveIncomePaid = new NetworkVariable<int>(0);
        public NetworkVariable<int> BoughtFridges = new NetworkVariable<int>(0);
        public NetworkVariable<int> BoughtWarmers = new NetworkVariable<int>(0);
        public NetworkVariable<int> LastDeliveryCost = new NetworkVariable<int>(0);
        public NetworkVariable<int> ActionCounter = new NetworkVariable<int>(0);
        public NetworkVariable<int> LastActionKind = new NetworkVariable<int>(0); // 1 fridge opened, 2 fridge stocked, 3 warming started, 4 delivery done
        private NetworkList<PelicanCarry> _carries;
        private NetworkList<PelicanBuff> _buffs;

        public BusinessProperty Property { get; private set; }
        public PelicanMealsVisuals Visuals { get; private set; }

        private float _incomeCarry;
        private float _npcTimer;
        private float _trayTimer;
        private string _prompt = string.Empty;
        private string _feedback = string.Empty;
        private string _textFeedbackSource;
        private float _textFeedbackUntil;
        private string _textFeedbackDisplay;
        private float _feedbackUntil;
        private readonly Dictionary<int, float> _baseWalk = new Dictionary<int, float>();
        private readonly Dictionary<int, float> _baseSprint = new Dictionary<int, float>();
        private GUIStyle _style;
        private GUIStyle _small;

        // Station positions in local space.
        public static readonly Vector3 LocalOrderBoard = new Vector3(3.5f, 0f, 10.5f);
        public static readonly Vector3 LocalWarming = new Vector3(-8.5f, 0f, 6f);
        public static readonly Vector3 LocalWarmerPickup = new Vector3(3.5f, 0f, 5.8f);
        public static readonly Vector3 LocalStaging = new Vector3(-12.5f, 0f, -8f);
        public static readonly Vector3 LocalUpgrade = new Vector3(3.5f, 0f, -10.5f);
        public static readonly Vector3 LocalFridgeFront = new Vector3(9.6f, 0f, 0f);

        private void Awake()
        {
            _carries = new NetworkList<PelicanCarry>();
            _buffs = new NetworkList<PelicanBuff>();
            Property = GetComponentInChildren<BusinessProperty>();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            Instance = this;
            Visuals = GetComponent<PelicanMealsVisuals>();
            Debug.Log("[Pelican] Spawned at " + transform.position + " server=" + IsServer + " owner=" + (Property != null ? Property.OwnerCompanyId.Value : -99));
        }

        public override void OnNetworkDespawn()
        {
            if (Instance == this) Instance = null;
            base.OnNetworkDespawn();
        }

        public override void OnDestroy()
        {
            _carries?.Dispose();
            _buffs?.Dispose();
            base.OnDestroy();
        }

        public bool IsOwned => Property != null && Property.OwnerCompanyId.Value >= 0;
        public int OwnerCompany => Property != null ? Property.OwnerCompanyId.Value : -1;
        public int FridgeCapacityTotal
        {
            get
            {
                int cap = FridgeCountForTier(Tier.Value) * PelicanMealsVisuals.FridgeCapacity;
                for (int i = 0; i < BoughtFridges.Value && i < FridgeAddedCapacity.Length; i++) cap += FridgeAddedCapacity[i];
                return cap;
            }
        }
        public int DeliveryCost => DeliveryMeals * MealCost[Mathf.Clamp(Tier.Value - 1, 0, 4)];
        public int NextFridgeCost => BoughtFridges.Value < FridgeCost.Length ? FridgeCost[BoughtFridges.Value] : -1;
        public int NextWarmerCost => BoughtWarmers.Value < WarmerCost.Length ? WarmerCost[BoughtWarmers.Value] : -1;
        public static int FridgeCountForTier(int tier) => tier <= 1 ? 10 : Mathf.Min(PelicanMealsVisuals.MaxFridges, 10 + (tier - 1) * 2);

        private double Now => NetworkManager != null ? NetworkManager.ServerTime.Time : Time.timeAsDouble;

        // ------------------------------------------------------------ server sim
        private void Update()
        {
            if (IsSpawned && IsServer)
                ServerTick(Time.deltaTime);

            if (IsSpawned)
            {
                UpdateVisuals();
                ApplyBuffs();
                HandleLocalInput();
            }
        }

        private void ServerTick(float dt)
        {
            double now = Now;

            // Oven finishes -> display warmer.
            if (OvenOrders.Value > 0 && now >= OvenDoneTime.Value)
            {
                OvenOrders.Value = OvenOrders.Value - 1;
                WarmReady.Value = WarmReady.Value + 1;
                if (OvenOrders.Value > 0)
                    OvenDoneTime.Value = now + TierWarmSeconds[Mathf.Clamp(Tier.Value - 1, 0, 4)];
                Debug.Log("[Pelican] OrderWarmed ready=" + WarmReady.Value + " oven=" + OvenOrders.Value);
            }

            if (!IsOwned) return;
            int owner = OwnerCompany;
            int tierIdx = Mathf.Clamp(Tier.Value - 1, 0, 4);

            // Passive income: daily income spread over a 24 minute day.
            var economy = CompanyEconomyManager.Instance;
            if (economy != null && economy.IsSpawned)
            {
                _incomeCarry += TierDailyIncome[tierIdx] / DaySeconds * dt;
                if (_incomeCarry >= 1f)
                {
                    int whole = Mathf.FloorToInt(_incomeCarry);
                    _incomeCarry -= whole;
                    economy.Credit(owner, whole);
                    PassiveIncomePaid.Value = PassiveIncomePaid.Value + whole;
                }
            }

            // NPC grab-and-go customers.
            float npcInterval = new[] { 24f, 20f, 15f, 12f, 8f }[tierIdx];
            _npcTimer += dt;
            if (_npcTimer >= npcInterval)
            {
                _npcTimer = 0f;
                if (FridgeStock.Value > 0)
                {
                    FridgeStock.Value = FridgeStock.Value - 1;
                    if (economy != null && economy.IsSpawned) economy.Credit(owner, ColdMealPrice);
                    Debug.Log("[Pelican] NpcGrabAndGo stock=" + FridgeStock.Value + " owner=" + owner);
                }
            }

            // Kitchen makes restock trays.
            _trayTimer += dt;
            float trayInterval = tierIdx >= 4 ? 80f : (tierIdx >= 2 ? 96f : 120f);
            if (_trayTimer >= trayInterval)
            {
                _trayTimer = 0f;
                if (StagedTrays.Value < 4) StagedTrays.Value = StagedTrays.Value + 1;
            }

            // Tier 3+ conveyor auto-restocks; tiers 1-2 get a slow staff restock so shelves never stay empty.
            if (StagedTrays.Value > 0 && FridgeStock.Value < FridgeCapacityTotal)
            {
                if (Tier.Value >= 3 || FridgeStock.Value < FridgeCapacityTotal / 4)
                {
                    StagedTrays.Value = StagedTrays.Value - 1;
                    FridgeStock.Value = Mathf.Min(FridgeCapacityTotal, FridgeStock.Value + TraySize());
                    Debug.Log("[Pelican] AutoRestock stock=" + FridgeStock.Value);
                }
            }

            // Keep some orders on the board.
            if (OrdersWaiting.Value < 3 && UnityEngine.Random.value < dt / 20f)
                OrdersWaiting.Value = OrdersWaiting.Value + 1;
        }

        private int TraySize()
        {
            int t = Mathf.Clamp(Tier.Value - 1, 0, 4);
            return new[] { 6, 8, 8, 10, 12 }[t];
        }

        // ------------------------------------------------------------ carry state
        private int FindCarry(ulong clientId)
        {
            for (int i = 0; i < _carries.Count; i++)
                if (_carries[i].ClientId == clientId) return i;
            return -1;
        }

        public PelicanCarry GetCarry(ulong clientId)
        {
            int i = FindCarry(clientId);
            return i >= 0 ? _carries[i] : new PelicanCarry { ClientId = clientId, Kind = 0 };
        }

        private void SetCarry(ulong clientId, byte kind, float heat)
        {
            var c = new PelicanCarry { ClientId = clientId, Kind = kind, Heat = heat, HeatTime = Now };
            int i = FindCarry(clientId);
            if (i >= 0) _carries[i] = c;
            else _carries.Add(c);
        }

        public float CurrentHeat(PelicanCarry c)
        {
            if (c.Kind != 4) return c.Heat;
            float decay = TierDecayPerSecond[Mathf.Clamp(Tier.Value - 1, 0, 4)];
            // Each bought warmer adds 6 s of freshness on top of 60 s (R&D balance).
            float window = 60f + 6f * BoughtWarmers.Value;
            decay *= 60f / window;
            float elapsed = (float)(Now - c.HeatTime);
            return Mathf.Max(0f, c.Heat - decay * Mathf.Max(0f, elapsed));
        }

        public int DeliveryPayout(float heat, out string label)
        {
            int t = Mathf.Clamp(Tier.Value - 1, 0, 4);
            int basePay = DeliveryMeals * MealValue[t];
            int fresh = Mathf.FloorToInt(basePay * (100 + 3 * BoughtWarmers.Value) / 100f);
            if (heat >= 80f) { label = "Hot & Steamy"; return fresh; }
            if (heat >= 50f) { label = "Warm"; return Mathf.FloorToInt(Mathf.Lerp(basePay, fresh, 0.5f)); }
            if (heat >= 20f) { label = "Lukewarm"; return Mathf.FloorToInt(basePay * 0.9f); }
            label = "Cooled Down";
            return Mathf.FloorToInt(basePay * 0.75f);
        }

        public bool HasBuff(ulong clientId)
        {
            for (int i = 0; i < _buffs.Count; i++)
                if (_buffs[i].ClientId == clientId) return Now < _buffs[i].EndTime;
            return false;
        }

        // ------------------------------------------------------------ requests
        public void RequestAction(byte action)
        {
            if (!IsSpawned) return;
            ActionRpc(action);
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void ActionRpc(byte action, RpcParams rpcParams = default)
        {
            if (!IsServer) return;
            ulong sender = rpcParams.Receive.SenderClientId;
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.ConnectedClients.TryGetValue(sender, out var client) || client.PlayerObject == null) return;
            var pc = client.PlayerObject.GetComponent<PlayerController>();
            if (pc == null) return;
            int company = pc.CompanyId.Value;
            Vector3 pos = pc.transform.position;
            var economy = CompanyEconomyManager.Instance;
            PelicanCarry carry = GetCarry(sender);

            switch (action)
            {
                case ActTakeOrder:
                    if (!Near(pos, LocalOrderBoard, 3f)) { Reject(sender, "TooFar order"); return; }
                    if (carry.Kind != 0) { Feedback(sender, "You're already carrying something."); return; }
                    if (OrdersWaiting.Value <= 0) { Feedback(sender, "No orders right now."); return; }
                    OrdersWaiting.Value = OrdersWaiting.Value - 1;
                    SetCarry(sender, 2, 0f);
                    Feedback(sender, "Order picked up. Take it to the warming station.");
                    Debug.Log("[Pelican] OrderTaken client=" + sender);
                    break;

                case ActWarm:
                    if (!Near(pos, LocalWarming, 3.5f)) { Reject(sender, "TooFar warm"); return; }
                    if (carry.Kind == 2)
                    {
                        SetCarry(sender, 0, 0f);
                    }
                    else if (carry.Kind == 4)
                    {
                        SetCarry(sender, 0, 0f); // rewarm
                    }
                    else if (carry.Kind != 0)
                    {
                        Feedback(sender, "Put down what you're carrying first.");
                        return;
                    }
                    else if (OrdersWaiting.Value > 0)
                    {
                        OrdersWaiting.Value = OrdersWaiting.Value - 1;
                    }
                    else
                    {
                        Feedback(sender, "No hot orders to warm.");
                        return;
                    }
                    if (OvenOrders.Value == 0)
                        OvenDoneTime.Value = Now + TierWarmSeconds[Mathf.Clamp(Tier.Value - 1, 0, 4)];
                    OvenOrders.Value = OvenOrders.Value + 1;
                    Feedback(sender, "Warming... pick it up at the display warmer.");
                    NoteAction(3);
                    Debug.Log("[Pelican] WarmingStarted client=" + sender + " oven=" + OvenOrders.Value);
                    break;

                case ActPickupWarm:
                    if (!Near(pos, LocalWarmerPickup, 3f) && !Near(pos, LocalWarming, 3.5f)) { Reject(sender, "TooFar pickup"); return; }
                    if (carry.Kind != 0) { Feedback(sender, "You're already carrying something."); return; }
                    if (WarmReady.Value <= 0) { Feedback(sender, "Nothing warm yet. Warm an order first."); return; }
                    int dcost = DeliveryCost;
                    if (IsOwned && economy != null && economy.IsSpawned)
                    {
                        if (!economy.TrySpendCashServer(OwnerCompany, dcost))
                        {
                            Feedback(sender, "Not enough play money: the delivery costs $" + dcost + " for ingredients and fuel.");
                            return;
                        }
                        LastDeliveryCost.Value = dcost;
                    }
                    WarmReady.Value = WarmReady.Value - 1;
                    SetCarry(sender, 4, 100f);
                    Feedback(sender, "Hot order collected! Deliver it to the orange drop-off marker.");
                    Debug.Log("[Pelican] WarmOrderCollected client=" + sender + " ready=" + WarmReady.Value);
                    break;

                case ActDeliver:
                {
                    Vector3 drop = DropOffPosition;
                    float dx = pos.x - drop.x, dz = pos.z - drop.z;
                    if (dx * dx + dz * dz > 5f * 5f) { Reject(sender, "TooFar deliver"); return; }
                    if (carry.Kind == 2) { Feedback(sender, "Warm me first! This order wasn't warmed."); return; }
                    if (carry.Kind != 4) { Feedback(sender, "Pick up a warm order first."); return; }
                    float heat = CurrentHeat(carry);
                    string label;
                    int payout = DeliveryPayout(heat, out label);
                    int owner = OwnerCompany;
                    if (economy != null && economy.IsSpawned)
                    {
                        if (owner < 0)
                        {
                            economy.Credit(company, Mathf.FloorToInt(payout * 0.4f));
                        }
                        else if (company == owner)
                        {
                            economy.Credit(company, payout);
                        }
                        else
                        {
                            int helper = Mathf.FloorToInt(payout * 0.4f);
                            economy.Credit(company, helper);
                            economy.Credit(owner, payout - helper);
                        }
                    }
                    SetCarry(sender, 0, 0f);
                    DeliveriesCompleted.Value = DeliveriesCompleted.Value + 1;
                    LastDeliveryPayout.Value = payout;
                    Feedback(sender, "Delivered! " + label + " (" + Mathf.RoundToInt(heat) + " heat) +$" + payout);
                    NoteAction(4);
                    Debug.Log("[Pelican] DeliveryCompleted client=" + sender + " company=" + company + " heat=" + heat.ToString("F1") + " label=" + label + " payout=" + payout + " cost=" + LastDeliveryCost.Value + " owner=" + owner + " total=" + DeliveriesCompleted.Value);
                    break;
                }

                case ActBuyCold:
                    if (!NearFridge(pos)) { Reject(sender, "TooFar fridge"); return; }
                    if (carry.Kind != 0) { Feedback(sender, "You're already carrying something."); return; }
                    if (FridgeStock.Value <= 0) { Feedback(sender, "More meals coming!"); return; }
                    bool ownerTaking = IsOwned && company == OwnerCompany;
                    if (!ownerTaking)
                    {
                        if (economy == null || !economy.TrySpendCashServer(company, ColdMealPrice)) { Feedback(sender, "Need $20 for a cold meal."); return; }
                        if (IsOwned && economy != null) economy.Credit(OwnerCompany, ColdMealPrice);
                    }
                    FridgeStock.Value = FridgeStock.Value - 1;
                    SetCarry(sender, 1, 0f);
                    Feedback(sender, ownerTaking ? "Took a cold meal (owner). Press F to eat it." : "Bought a cold meal for $20. Press F to eat it.");
                    NoteAction(1);
                    Debug.Log("[Pelican] ColdMealTaken client=" + sender + " stock=" + FridgeStock.Value + " ownerTaking=" + ownerTaking);
                    break;

                case ActTakeTray:
                    if (!Near(pos, LocalStaging, 3f)) { Reject(sender, "TooFar staging"); return; }
                    if (carry.Kind != 0) { Feedback(sender, "You're already carrying something."); return; }
                    if (StagedTrays.Value <= 0) { Feedback(sender, "No restock trays ready yet."); return; }
                    StagedTrays.Value = StagedTrays.Value - 1;
                    SetCarry(sender, 3, 0f);
                    Feedback(sender, "Tray picked up. Take it to the fridge wall.");
                    break;

                case ActStockFridge:
                {
                    Vector3 lp = transform.InverseTransformPoint(pos);
                    if (Mathf.Abs(lp.x - 9.6f) > 4f || Mathf.Abs(lp.z) > 12f) { Reject(sender, "TooFar stock"); return; }
                    if (carry.Kind != 3) { Feedback(sender, "Grab a restock tray from the staging counter."); return; }
                    FridgeStock.Value = Mathf.Min(FridgeCapacityTotal, FridgeStock.Value + TraySize());
                    SetCarry(sender, 0, 0f);
                    Feedback(sender, "Fridges restocked.");
                    NoteAction(2);
                    Debug.Log("[Pelican] FridgeRestocked client=" + sender + " stock=" + FridgeStock.Value);
                    break;
                }

                case ActUpgrade:
                    if (!Near(pos, LocalUpgrade, 3f)) { Reject(sender, "TooFar upgrade"); return; }
                    if (!IsOwned || company != OwnerCompany) { Feedback(sender, "Only the owner can upgrade Pelican Meals."); return; }
                    if (Tier.Value >= 5) { Feedback(sender, "Pelican Meals is fully upgraded."); return; }
                    int cost = TierUpgradeCost[Tier.Value];
                    if (economy == null || !economy.TrySpendCashServer(company, cost)) { Feedback(sender, "Need $" + cost.ToString("N0") + " to upgrade."); return; }
                    Tier.Value = Tier.Value + 1;
                    FridgeStock.Value = Mathf.Min(FridgeCapacityTotal, FridgeStock.Value + 2 * PelicanMealsVisuals.FridgeCapacity);
                    Feedback(sender, "Upgraded to tier " + Tier.Value + ": " + TierNames[Tier.Value - 1]);
                    Debug.Log("[Pelican] Upgraded tier=" + Tier.Value + " cost=" + cost);
                    break;

                case ActBuyFridge:
                {
                    if (!NearFridge(pos)) { Reject(sender, "TooFar fridgebuy"); return; }
                    if (!IsOwned || company != OwnerCompany) { Feedback(sender, "Only the owner can buy fridges."); return; }
                    int n = BoughtFridges.Value;
                    if (n >= FridgeCost.Length) { Feedback(sender, "All 18 extra fridges bought."); return; }
                    if (Tier.Value < FridgeTier[n]) { Feedback(sender, "Fridge " + (n + 1) + " needs tier " + FridgeTier[n] + "."); return; }
                    if (economy == null || !economy.TrySpendCashServer(company, FridgeCost[n])) { Feedback(sender, "Need $" + FridgeCost[n].ToString("N0") + " for fridge " + (n + 1) + "."); return; }
                    BoughtFridges.Value = n + 1;
                    NoteAction(1);
                    Feedback(sender, "Bought fridge upgrade " + (n + 1) + " for $" + FridgeCost[n].ToString("N0") + ". Capacity " + FridgeCapacityTotal + ".");
                    Debug.Log("[Pelican] FridgeBought n=" + (n + 1) + " cost=" + FridgeCost[n] + " capacity=" + FridgeCapacityTotal);
                    break;
                }

                case ActBuyWarmer:
                {
                    if (!Near(pos, LocalWarming, 4f) && !Near(pos, LocalWarmerPickup, 3.5f)) { Reject(sender, "TooFar warmerbuy"); return; }
                    if (!IsOwned || company != OwnerCompany) { Feedback(sender, "Only the owner can buy warmers."); return; }
                    int n = BoughtWarmers.Value;
                    if (n >= WarmerCost.Length) { Feedback(sender, "All 18 warmers bought."); return; }
                    if (Tier.Value < WarmerTier[n]) { Feedback(sender, "Warmer " + (n + 1) + " needs tier " + WarmerTier[n] + "."); return; }
                    if (economy == null || !economy.TrySpendCashServer(company, WarmerCost[n])) { Feedback(sender, "Need $" + WarmerCost[n].ToString("N0") + " for warmer " + (n + 1) + "."); return; }
                    BoughtWarmers.Value = n + 1;
                    NoteAction(3);
                    Feedback(sender, "Bought warmer " + (n + 1) + " for $" + WarmerCost[n].ToString("N0") + ". Fresh bonus +" + (3 * (n + 1)) + "%, freshness " + (60 + 6 * (n + 1)) + " s.");
                    Debug.Log("[Pelican] WarmerBought n=" + (n + 1) + " cost=" + WarmerCost[n]);
                    break;
                }

                case ActEat:
                    if (carry.Kind != 1 && carry.Kind != 4) { Feedback(sender, "Nothing to eat. Grab a meal from the fridges."); return; }
                    SetCarry(sender, 0, 0f);
                    SetBuff(sender, Now + 90.0);
                    Feedback(sender, "Ate Sunset Honey Chicken: +20% speed for 90 s!");
                    Debug.Log("[Pelican] MealEaten client=" + sender);
                    break;
            }
        }

        private void NoteAction(int kind)
        {
            LastActionKind.Value = kind;
            ActionCounter.Value = ActionCounter.Value + 1;
        }

        private void SetBuff(ulong clientId, double end)
        {
            for (int i = 0; i < _buffs.Count; i++)
            {
                if (_buffs[i].ClientId == clientId)
                {
                    _buffs[i] = new PelicanBuff { ClientId = clientId, EndTime = end };
                    return;
                }
            }
            _buffs.Add(new PelicanBuff { ClientId = clientId, EndTime = end });
        }

        private bool NearFridge(Vector3 pos)
        {
            Vector3 lp = transform.InverseTransformPoint(pos);
            return lp.x > 8.6f && lp.x < 13.5f && Mathf.Abs(lp.z) < 12f;
        }

        private bool Near(Vector3 pos, Vector3 local, float range)
        {
            Vector3 w = transform.TransformPoint(local);
            float dx = pos.x - w.x, dz = pos.z - w.z;
            return dx * dx + dz * dz <= range * range;
        }

        private void Reject(ulong sender, string reason)
        {
            Debug.Log("[Pelican] ActionRejected client=" + sender + " reason=" + reason);
        }

        private void Feedback(ulong clientId, string message)
        {
            FeedbackRpc(message, RpcTarget.Single(clientId, RpcTargetUse.Temp));
        }

        [Rpc(SendTo.SpecifiedInParams)]
        private void FeedbackRpc(string message, RpcParams rpcParams = default)
        {
            _feedback = message;
            _feedbackUntil = Time.time + 4f;
            Debug.Log("[Pelican] Feedback: " + message);
        }

        public Vector3 DropOffPosition
        {
            get
            {
                Vector3 p = PelicanMealsLayout.DropOff;
                p.y = _dropY;
                return p;
            }
        }
        private float _dropY;

        public void SetDropOffHeight(float y) { _dropY = y; }

        // ------------------------------------------------------------ visuals
        private void UpdateVisuals()
        {
            if (Visuals == null) Visuals = GetComponent<PelicanMealsVisuals>();
            if (Visuals == null) return;
            float night = 0.5f;
            var tod = TimeOfDayManager.Instance;
            if (tod != null) night = tod.NightFactor;
            Visuals.ApplyNight(night, Time.time);
            Visuals.ApplyTier(Tier.Value);
            Visuals.ApplyStock(FridgeStock.Value, Tier.Value);
        }

        private void ApplyBuffs()
        {
            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            foreach (var p in players)
            {
                if (p == null || !p.IsSpawned) continue;
                int id = p.GetHashCode();
                if (!_baseWalk.ContainsKey(id))
                {
                    _baseWalk[id] = p.walkSpeed;
                    _baseSprint[id] = p.sprintSpeed;
                }
                bool buff = HasBuff(p.OwnerClientId);
                p.walkSpeed = _baseWalk[id] * (buff ? 1.2f : 1f);
                p.sprintSpeed = _baseSprint[id] * (buff ? 1.2f : 1f);
            }
        }

        // ------------------------------------------------------------ local input
        private byte _pendingAction;
        private string _pendingPrompt;

        private void HandleLocalInput()
        {
            _pendingAction = 0;
            _pendingPrompt = string.Empty;
            var local = PlayerController.LocalPlayer;
            if (local == null || !local.IsSpawned) return;
            Vector3 pos = local.transform.position;
            Vector3 lp = transform.InverseTransformPoint(pos);
            PelicanCarry carry = GetCarry(local.OwnerClientId);
            var kb = Keyboard.current;

            bool inside = Mathf.Abs(lp.x) < PelicanMealsLayout.HalfDepth && Mathf.Abs(lp.z) < PelicanMealsLayout.HalfWidth;
            if (inside || carry.Kind != 0)
            {
                if (carry.Kind == 3 && Mathf.Abs(lp.x - 9.6f) <= 4f && Mathf.Abs(lp.z) <= 12f)
                    SetPrompt(ActStockFridge, "E: Stock the fridges");
                else if (Near(pos, LocalWarming, 3.5f) && carry.Kind != 1 && carry.Kind != 3)
                    SetPrompt(ActWarm, carry.Kind == 4 ? "E: Rewarm this order" : "E: Warm a hot order");
                else if (Near(pos, LocalWarmerPickup, 3f))
                    SetPrompt(ActPickupWarm, "E: Pick up warm order (" + WarmReady.Value + " ready)");
                else if (Near(pos, LocalOrderBoard, 3f) && carry.Kind == 0)
                    SetPrompt(ActTakeOrder, "E: Take a delivery order (" + OrdersWaiting.Value + " waiting)");
                else if (Near(pos, LocalStaging, 3f) && carry.Kind == 0)
                    SetPrompt(ActTakeTray, "E: Pick up restock tray (" + StagedTrays.Value + ")");
                else if (Near(pos, LocalUpgrade, 3f))
                    SetPrompt(ActUpgrade, Tier.Value < 5 ? "E: Upgrade Pelican Meals ($" + TierUpgradeCost[Mathf.Clamp(Tier.Value, 1, 4)].ToString("N0") + ")" : "Pelican Meals fully upgraded");
                else if (Mathf.Abs(lp.x - 9.6f) <= 3.5f && Mathf.Abs(lp.z) <= 11f && carry.Kind == 0)
                    SetPrompt(ActBuyCold, "E: Grab a cold meal ($20)");
            }

            Vector3 drop = DropOffPosition;
            float ddx = pos.x - drop.x, ddz = pos.z - drop.z;
            if (carry.Kind == 4 && ddx * ddx + ddz * ddz <= 5f * 5f)
                SetPrompt(ActDeliver, "E: Deliver hot order (" + Mathf.RoundToInt(CurrentHeat(carry)) + " heat)");
            else if (carry.Kind == 2 && ddx * ddx + ddz * ddz <= 5f * 5f)
                _pendingPrompt = "Warm me first! Take this order back to the warming station.";

            if (kb != null && kb.rKey.wasPressedThisFrame && inside && carry.Kind == 0 && IsOwned && local.CompanyId.Value == OwnerCompany)
            {
                if (NearFridge(pos) && NextFridgeCost >= 0) RequestAction(ActBuyFridge);
                else if ((Near(pos, LocalWarming, 4f) || Near(pos, LocalWarmerPickup, 3.5f)) && NextWarmerCost >= 0) RequestAction(ActBuyWarmer);
            }

            if (kb != null)
            {
                if (kb.eKey.wasPressedThisFrame && _pendingAction != 0)
                    RequestAction(_pendingAction);
                if (kb.fKey.wasPressedThisFrame && (carry.Kind == 1 || carry.Kind == 4))
                    RequestAction(ActEat);
            }
            var pad = Gamepad.current;
            if (pad != null && pad.buttonWest.wasPressedThisFrame && _pendingAction != 0)
                RequestAction(_pendingAction);
        }

        private void SetPrompt(byte action, string prompt)
        {
            _pendingAction = action;
            _pendingPrompt = prompt;
        }

        private void OnGUI()
        {
            if (!IsSpawned) return;
            var local = PlayerController.LocalPlayer;
            if (local == null) return;
            if (_style == null)
            {
                _style = new GUIStyle(GUI.skin.box) { fontSize = 16, alignment = TextAnchor.MiddleCenter, wordWrap = true };
                _style.normal.textColor = Color.white;
                _small = new GUIStyle(GUI.skin.box) { fontSize = 13, alignment = TextAnchor.MiddleLeft };
                _small.normal.textColor = Color.white;
            }

            Vector3 lp = transform.InverseTransformPoint(local.transform.position);
            float dist = new Vector2(lp.x, lp.z).magnitude;
            PelicanCarry carry = GetCarry(local.OwnerClientId);
            Vector3 pos = local.transform.position;
            bool inside = Mathf.Abs(lp.x) < PelicanMealsLayout.HalfDepth && Mathf.Abs(lp.z) < PelicanMealsLayout.HalfWidth;

            if (dist < 45f)
            {
                string owner = IsOwned ? "Owned" : "For sale: $6,000 (press E at the podium)";
                string info = "PELICAN MEALS  |  " + owner + "  |  Tier " + Tier.Value + " " + TierNames[Mathf.Clamp(Tier.Value - 1, 0, 4)]
                    + "\nFridge stock " + FridgeStock.Value + "/" + FridgeCapacityTotal + "  |  Warm orders ready " + WarmReady.Value
                    + "  |  Deliveries " + DeliveriesCompleted.Value;
                GUI.Box(new Rect(Screen.width * 0.5f - 260f, Screen.height - 120f, 520f, 48f), info, _small);
            }

            string line = _pendingPrompt;
            if (!string.IsNullOrEmpty(_feedback) && Time.time < _feedbackUntil)
            {
                if (_textFeedbackSource != _feedback || _textFeedbackUntil != _feedbackUntil)
                {
                    _textFeedbackSource = _feedback;
                    _textFeedbackUntil = _feedbackUntil;
                    _textFeedbackDisplay = Gabagool.Writing.PelicanText.Feedback(this, _feedback);
                }
                line = _textFeedbackDisplay;
            }
            else if (!string.IsNullOrEmpty(_pendingPrompt))
            {
                string extra = _pendingPrompt.StartsWith("Warm me first", StringComparison.Ordinal)
                    ? Gabagool.Writing.TextDB.Get("r4_pelican_meals_order_texts_prep_needs_warming", "")
                    : Gabagool.Writing.PelicanText.PromptExtra(this, _pendingAction);
                if (!string.IsNullOrEmpty(extra)) line = _pendingPrompt + "\n" + extra;
            }
            if (carry.Kind != 0)
            {
                string c = carry.Kind == 1 ? "Carrying: cold meal (F to eat)" : carry.Kind == 3 ? "Carrying: restock tray" : carry.Kind == 2 ? "Carrying: hot order - NOT WARMED" : "Carrying: hot order  Heat " + Mathf.RoundToInt(CurrentHeat(carry));
                GUI.Box(new Rect(Screen.width * 0.5f - 180f, Screen.height - 160f, 360f, 28f), c, _style);
            }
            if (!string.IsNullOrEmpty(line))
            {
                if (line.IndexOf('\n') >= 0)
                    GUI.Box(new Rect(Screen.width * 0.5f - 380f, Screen.height - 320f, 760f, 84f), line, _style);
                else
                    GUI.Box(new Rect(Screen.width * 0.5f - 230f, Screen.height - 190f, 460f, 28f), line, _style);
            }
            if (inside && IsOwned && local.CompanyId.Value == OwnerCompany && carry.Kind == 0)
            {
                string eq = null;
                if (NearFridge(pos) && NextFridgeCost >= 0) eq = "R: Buy fridge upgrade " + (BoughtFridges.Value + 1) + " ($" + NextFridgeCost.ToString("N0") + ")";
                else if ((Near(pos, LocalWarming, 4f) || Near(pos, LocalWarmerPickup, 3.5f)) && NextWarmerCost >= 0) eq = "R: Buy warmer " + (BoughtWarmers.Value + 1) + " ($" + NextWarmerCost.ToString("N0") + ")";
                if (eq != null)
                {
                    int equipmentTier = Mathf.Clamp(Tier.Value, 1, 5);
                    string equipmentKey = NearFridge(pos) && NextFridgeCost >= 0
                        ? "r4_pelican.fridges.tiers." : "r4_pelican.warmers.tiers.";
                    string equipmentText = Gabagool.Writing.TextDB.Get(equipmentKey + equipmentTier, "");
                    string equipmentLine = eq + "   [fridges +" + BoughtFridges.Value + ", warmers " + BoughtWarmers.Value + "]";
                    if (!string.IsNullOrEmpty(equipmentText))
                        GUI.Box(new Rect(Screen.width * 0.5f - 380f, Screen.height - 368f, 760f, 46f),
                            equipmentLine + "\n" + equipmentText, _style);
                    else
                        GUI.Box(new Rect(Screen.width * 0.5f - 230f, Screen.height - 220f, 460f, 26f), equipmentLine, _style);
                }
            }
        }
    }
}
