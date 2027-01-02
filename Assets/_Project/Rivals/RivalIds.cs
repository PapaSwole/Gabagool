using UnityEngine;

namespace Gabagool.Rivals
{
    public enum RivalStrategy
    {
        AggressiveBuyer = 0,
        CheapDiscounter = 1,
        FlashyCasinoExpander = 2,
        ShadyOperator = 3
    }

    public enum RivalDifficulty
    {
        Easy = 0,
        Normal = 1,
        Hard = 2
    }

    /// <summary>
    /// Reserved company ids for AI rival tycoons. Player companies stay 0-3.
    /// </summary>
    public static class RivalIds
    {
        public const int CompanyIdBase = 100;
        public const int Count = 4;

        public static int CompanyId(int rivalIndex)
        {
            return CompanyIdBase + rivalIndex;
        }

        public static bool IsRivalCompany(int companyId)
        {
            return companyId >= CompanyIdBase && companyId < CompanyIdBase + Count;
        }

        public static int IndexFromCompany(int companyId)
        {
            if (!IsRivalCompany(companyId))
                return -1;
            return companyId - CompanyIdBase;
        }
    }
}
