using Unity.Netcode;
using Gabagool.Player;

namespace Gabagool.Progression
{
    /// <summary>
    /// Read-only multipliers for economy, casino, NPC, rival, and movement systems.
    /// Missing progression data returns identity values so callers stay safe.
    /// </summary>
    public static class ProgressionQuery
    {
        public static bool TryGetLocal(out PlayerProgressNet state)
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local != null && local.IsSpawned)
                return TryGetForClient(local.OwnerClientId, out state);

            NetworkManager nm = NetworkManager.Singleton;
            if (nm != null)
                return TryGetForClient(nm.LocalClientId, out state);

            state = PlayerProgressNet.CreateDefault(0, 0);
            return false;
        }

        public static bool TryGetForClient(ulong clientId, out PlayerProgressNet state)
        {
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub != null && hub.TryGetByClient(clientId, out state))
                return true;

            state = PlayerProgressNet.CreateDefault(clientId, 0);
            return false;
        }

        public static bool TryGetForCompany(int companyId, out PlayerProgressNet state)
        {
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub != null && hub.TryGetRepresentativeForCompany(companyId, out state))
                return true;

            state = PlayerProgressNet.CreateDefault(0, companyId);
            return false;
        }

        public static float GetPriceMultiplier(ulong clientId)
        {
            return TryGetForClient(clientId, out PlayerProgressNet state)
                ? ProgressionCatalog.PriceMultiplier(state)
                : 1f;
        }

        public static float GetLocalPriceMultiplier()
        {
            return TryGetLocal(out PlayerProgressNet state)
                ? ProgressionCatalog.PriceMultiplier(state)
                : 1f;
        }

        public static int ApplyBuyPrice(int basePrice, ulong clientId)
        {
            return ProgressionCatalog.ApplyMultiplierToPrice(basePrice, GetPriceMultiplier(clientId));
        }

        public static float GetAffinityGainMultiplier(ulong clientId)
        {
            return TryGetForClient(clientId, out PlayerProgressNet state)
                ? ProgressionCatalog.AffinityGainMultiplier(state)
                : 1f;
        }

        public static float GetIncomeMultiplier(int companyId)
        {
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub == null)
                return 1f;
            return hub.AverageIncomeMultiplier(companyId);
        }

        public static float GetUpgradeCostMultiplier(int companyId)
        {
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub == null)
                return 1f;
            return hub.AverageUpgradeCostMultiplier(companyId);
        }

        public static int ApplyUpgradeCost(int baseCost, int companyId)
        {
            return ProgressionCatalog.ApplyMultiplierToPrice(baseCost, GetUpgradeCostMultiplier(companyId));
        }

        public static float GetCasinoOddsNudge(ulong clientId)
        {
            return TryGetForClient(clientId, out PlayerProgressNet state)
                ? ProgressionCatalog.CasinoOddsNudge(state)
                : 0f;
        }

        public static float ApplyCasinoRoll(ulong clientId, float fairRoll01)
        {
            return ProgressionCatalog.ApplyLuckToFairRoll(fairRoll01, GetCasinoOddsNudge(clientId));
        }

        public static float GetMoveSpeedMultiplier(ulong clientId)
        {
            return TryGetForClient(clientId, out PlayerProgressNet state)
                ? ProgressionCatalog.MoveSpeedMultiplier(state)
                : 1f;
        }

        public static float GetLocalMoveSpeedMultiplier()
        {
            return TryGetLocal(out PlayerProgressNet state)
                ? ProgressionCatalog.MoveSpeedMultiplier(state)
                : 1f;
        }

        public static float GetServeSpeedMultiplier(ulong clientId)
        {
            return TryGetForClient(clientId, out PlayerProgressNet state)
                ? ProgressionCatalog.ServeSpeedMultiplier(state)
                : 1f;
        }

        public static float GetDealCostMultiplier(ulong clientId)
        {
            return TryGetForClient(clientId, out PlayerProgressNet state)
                ? ProgressionCatalog.DealCostMultiplier(state)
                : 1f;
        }

        public static int ApplyDealCost(int baseCost, ulong clientId)
        {
            return ProgressionCatalog.ApplyMultiplierToPrice(baseCost, GetDealCostMultiplier(clientId));
        }

        public static float GetRivalResistance(ulong clientId)
        {
            return TryGetForClient(clientId, out PlayerProgressNet state)
                ? ProgressionCatalog.RivalResistance(state)
                : 0f;
        }

        public static float GetCompanyRivalResistance(int companyId)
        {
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub == null)
                return 0f;
            return hub.AverageRivalResistance(companyId);
        }

        public static int GetLocalLevel()
        {
            return TryGetLocal(out PlayerProgressNet state) ? state.Level : ProgressionIds.StartingLevel;
        }

        public static string DescribeLocalEffects()
        {
            if (!TryGetLocal(out PlayerProgressNet state))
                return "Progression sync pending.";

            return
                "Buy price x" + ProgressionCatalog.PriceMultiplier(state).ToString("0.00") +
                "   Affinity x" + ProgressionCatalog.AffinityGainMultiplier(state).ToString("0.00") +
                "\nIncome x" + ProgressionCatalog.IncomeMultiplier(state).ToString("0.00") +
                "   Upgrades x" + ProgressionCatalog.UpgradeCostMultiplier(state).ToString("0.00") +
                "\nCasino nudge +" + (ProgressionCatalog.CasinoOddsNudge(state) * 100f).ToString("0.0") + "%" +
                "   Move x" + ProgressionCatalog.MoveSpeedMultiplier(state).ToString("0.00") +
                "\nServe x" + ProgressionCatalog.ServeSpeedMultiplier(state).ToString("0.00") +
                "   Deals x" + ProgressionCatalog.DealCostMultiplier(state).ToString("0.00") +
                "   Rival resist " + (ProgressionCatalog.RivalResistance(state) * 100f).ToString("0") + "%";
        }
    }
}
