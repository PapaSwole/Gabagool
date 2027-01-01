using System;
using System.Collections.Generic;

namespace Gabagool.Save
{
    /// <summary>
    /// Maps a joining player onto a saved company.
    /// Steam ID wins when both sides have one; otherwise join order is used.
    /// </summary>
    public static class PlayerCompanyResolver
    {
        public static int ResolveCompanyId(
            PlayerCompanyBindingDto[] savedPlayers,
            string steamId,
            int joinOrder,
            ICollection<int> alreadyAssignedCompanyIds,
            int fallbackCompanyId,
            int maxCompanies)
        {
            if (maxCompanies <= 0)
                maxCompanies = 4;

            int steamMatch = FindBySteamId(savedPlayers, steamId);
            if (steamMatch >= 0 && !Contains(alreadyAssignedCompanyIds, steamMatch))
                return steamMatch;

            int orderMatch = FindByJoinOrder(savedPlayers, joinOrder);
            if (orderMatch >= 0 && !Contains(alreadyAssignedCompanyIds, orderMatch))
                return orderMatch;

            if (fallbackCompanyId >= 0 &&
                fallbackCompanyId < maxCompanies &&
                !Contains(alreadyAssignedCompanyIds, fallbackCompanyId))
            {
                return fallbackCompanyId;
            }

            for (int i = 0; i < maxCompanies; i++)
            {
                if (!Contains(alreadyAssignedCompanyIds, i))
                    return i;
            }

            int wrapped = fallbackCompanyId % maxCompanies;
            return wrapped < 0 ? wrapped + maxCompanies : wrapped;
        }

        public static int FindBySteamId(PlayerCompanyBindingDto[] savedPlayers, string steamId)
        {
            if (savedPlayers == null || string.IsNullOrEmpty(steamId) || steamId == "0")
                return -1;

            for (int i = 0; i < savedPlayers.Length; i++)
            {
                PlayerCompanyBindingDto binding = savedPlayers[i];
                if (binding == null)
                    continue;
                if (string.Equals(binding.steamId, steamId, StringComparison.Ordinal))
                    return binding.companyId;
            }

            return -1;
        }

        public static int FindByJoinOrder(PlayerCompanyBindingDto[] savedPlayers, int joinOrder)
        {
            if (savedPlayers == null)
                return -1;

            for (int i = 0; i < savedPlayers.Length; i++)
            {
                PlayerCompanyBindingDto binding = savedPlayers[i];
                if (binding != null && binding.joinOrder == joinOrder)
                    return binding.companyId;
            }

            return -1;
        }

        private static bool Contains(ICollection<int> values, int value)
        {
            if (values == null)
                return false;
            foreach (int item in values)
            {
                if (item == value)
                    return true;
            }

            return false;
        }
    }
}
