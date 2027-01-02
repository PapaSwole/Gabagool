using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Casino;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.NPC;
using Gabagool.Player;

namespace Gabagool.Progression
{
    /// <summary>
    /// Awards XP from existing public economy, casino, and customer-visit state.
    /// Polls instead of editing Kota gameplay scripts.
    /// </summary>
    public sealed class ProgressionXpTracker : MonoBehaviour
    {
        private readonly Dictionary<int, int> _lastOwnerByBusiness = new Dictionary<int, int>();
        private readonly Dictionary<int, int> _lastIncomeByBusiness = new Dictionary<int, int>();
        private readonly Dictionary<int, int> _lastSpinByMachine = new Dictionary<int, int>();
        private readonly int[] _ownedCount = new int[GameConfig.MaxPlayers];
        private readonly float[] _incomeTimers = new float[GameConfig.MaxPlayers];
        private bool _visitHooked;
        private bool _primed;

        private void OnEnable()
        {
            TryHookVisits();
            ProgressionRuntime.Restored += HandleRestored;
        }

        private void OnDisable()
        {
            UnhookVisits();
            ProgressionRuntime.Restored -= HandleRestored;
        }

        private void HandleRestored()
        {
            _primed = false;
            _lastOwnerByBusiness.Clear();
            _lastIncomeByBusiness.Clear();
            _lastSpinByMachine.Clear();
            for (int i = 0; i < _incomeTimers.Length; i++)
                _incomeTimers[i] = 0f;
        }

        private void Update()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer || !nm.IsListening)
                return;

            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub == null || !hub.IsSpawned)
                return;

            TryHookVisits();
            TrackBusinesses(hub);
            TrackIncomeTicks(hub);
            TrackCasinoWins(hub);
        }

        private void TryHookVisits()
        {
            if (_visitHooked)
                return;
            CustomerVisitEvents.OnCustomerVisit += HandleCustomerVisit;
            _visitHooked = true;
        }

        private void UnhookVisits()
        {
            if (!_visitHooked)
                return;
            CustomerVisitEvents.OnCustomerVisit -= HandleCustomerVisit;
            _visitHooked = false;
        }

        private void HandleCustomerVisit(string buildingId)
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer)
                return;

            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub == null || !hub.IsSpawned)
                return;

            int owner = ResolveVisitOwner(buildingId);
            if (owner < 0)
                return;

            hub.ServerAwardXpToCompany(owner, ProgressionIds.XpCustomerServed, XpSource.CustomerServed);
        }

        private static int ResolveVisitOwner(string buildingId)
        {
            if (string.IsNullOrEmpty(buildingId))
                return -1;

            int targetIndex = -1;
            if (buildingId.StartsWith("Building_", System.StringComparison.OrdinalIgnoreCase))
            {
                if (int.TryParse(buildingId.Substring("Building_".Length), out int parsed) && parsed >= 1)
                    targetIndex = parsed - 1;
            }

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business == null || !business.IsSpawned)
                    continue;
                if (targetIndex >= 0 && business.businessIndex == targetIndex)
                    return business.OwnerCompanyId.Value;
                if (business.businessName == buildingId || business.name == buildingId)
                    return business.OwnerCompanyId.Value;
            }

            return -1;
        }

        private void TrackBusinesses(ProgressionNetworkHub hub)
        {
            var businesses = BusinessProperty.All;
            int[] ownedNow = new int[GameConfig.MaxPlayers];

            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business == null || !business.IsSpawned)
                    continue;

                int index = business.businessIndex;
                int owner = business.OwnerCompanyId.Value;
                int income = business.incomePerTick;

                if (!_primed)
                {
                    _lastOwnerByBusiness[index] = owner;
                    _lastIncomeByBusiness[index] = income;
                    if (owner >= 0 && owner < ownedNow.Length)
                        ownedNow[owner]++;
                    continue;
                }

                int previousOwner = _lastOwnerByBusiness.TryGetValue(index, out int storedOwner)
                    ? storedOwner
                    : BusinessProperty.UnownedCompanyId;
                int previousIncome = _lastIncomeByBusiness.TryGetValue(index, out int storedIncome)
                    ? storedIncome
                    : income;

                if (previousOwner < 0 && owner >= 0)
                {
                    ulong buyer = FindBuyerClient(business, owner);
                    if (buyer != ulong.MaxValue)
                        hub.ServerAwardXpToClient(buyer, ProgressionIds.XpBusinessPurchase, XpSource.BusinessPurchase);
                    else
                        hub.ServerAwardXpToCompany(owner, ProgressionIds.XpBusinessPurchase, XpSource.BusinessPurchase);
                }
                else if (owner >= 0 && income > previousIncome)
                {
                    hub.ServerAwardXpToCompany(owner, ProgressionIds.XpBusinessUpgrade, XpSource.BusinessUpgrade);
                }

                _lastOwnerByBusiness[index] = owner;
                _lastIncomeByBusiness[index] = income;
                if (owner >= 0 && owner < ownedNow.Length)
                    ownedNow[owner]++;
            }

            for (int i = 0; i < _ownedCount.Length; i++)
                _ownedCount[i] = ownedNow[i];

            _primed = true;
        }

        private void TrackIncomeTicks(ProgressionNetworkHub hub)
        {
            float interval = GameConfig.IncomeTickIntervalSeconds;
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (economy != null && economy.incomeTickInterval > 0.1f)
                interval = economy.incomeTickInterval;

            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
            {
                int owned = economy != null ? economy.GetOwnedBusinessCount(companyId) : _ownedCount[companyId];
                if (owned <= 0)
                {
                    _incomeTimers[companyId] = 0f;
                    continue;
                }

                _incomeTimers[companyId] += Time.deltaTime;
                if (_incomeTimers[companyId] < interval)
                    continue;

                _incomeTimers[companyId] -= interval;
                int xp = ProgressionIds.XpIncomeTickBase + owned;
                hub.ServerAwardXpToCompany(companyId, xp, XpSource.IncomeTick);
            }
        }

        private void TrackCasinoWins(ProgressionNetworkHub hub)
        {
            SlotMachine[] machines = FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            for (int i = 0; i < machines.Length; i++)
            {
                SlotMachine machine = machines[i];
                if (machine == null || !machine.IsSpawned)
                    continue;

                int id = machine.GetHashCode();
                int sequence = machine.SpinSequence.Value;
                if (!_lastSpinByMachine.TryGetValue(id, out int previous))
                {
                    _lastSpinByMachine[id] = sequence;
                    continue;
                }

                if (sequence == previous)
                    continue;

                _lastSpinByMachine[id] = sequence;
                int payout = machine.LastPayout.Value;
                int companyId = machine.LastCompanyId.Value;
                if (payout <= 0 || companyId < 0)
                    continue;

                int xp = ProgressionIds.XpCasinoWinBase + Mathf.Min(ProgressionIds.XpCasinoWinCap - ProgressionIds.XpCasinoWinBase, payout / 20);
                ulong spinner = FindNearestCompanyPlayer(companyId, machine.transform.position);
                if (spinner != ulong.MaxValue)
                    hub.ServerAwardXpToClient(spinner, xp, XpSource.CasinoWin);
                else
                    hub.ServerAwardXpToCompany(companyId, xp, XpSource.CasinoWin);
            }
        }

        private static ulong FindBuyerClient(BusinessProperty business, int companyId)
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            ulong best = ulong.MaxValue;
            float bestDist = float.MaxValue;
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null || !player.IsSpawned || player.CompanyId.Value != companyId)
                    continue;

                float dist = business.HorizontalDistanceTo(player.transform.position);
                if (dist < bestDist)
                {
                    bestDist = dist;
                    best = player.OwnerClientId;
                }
            }

            return best;
        }

        private static ulong FindNearestCompanyPlayer(int companyId, Vector3 position)
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            ulong best = ulong.MaxValue;
            float bestDist = float.MaxValue;
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null || !player.IsSpawned || player.CompanyId.Value != companyId)
                    continue;

                float dist = Vector3.Distance(player.transform.position, position);
                if (dist < bestDist)
                {
                    bestDist = dist;
                    best = player.OwnerClientId;
                }
            }

            return best;
        }
    }
}
