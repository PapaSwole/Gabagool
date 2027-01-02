namespace Gabagool.Progression
{
    public enum SkillId
    {
        Charisma = 0,
        BusinessSavvy = 1,
        Luck = 2,
        Hustle = 3,
        StreetSmarts = 4
    }

    public enum PerkId
    {
        None = 0,
        SilverTongue = 1,
        CrowdFavorite = 2,
        LeanOperations = 3,
        BulkBuyer = 4,
        SoftTouch = 5,
        LoadedDice = 6,
        QuickStep = 7,
        FastHands = 8,
        HardBargain = 9,
        ThickSkin = 10
    }

    public enum XpSource
    {
        BusinessPurchase = 0,
        BusinessUpgrade = 1,
        IncomeTick = 2,
        CasinoWin = 3,
        CustomerServed = 4
    }

    /// <summary>
    /// Tunable, intentionally modest progression constants.
    /// Other systems should read live effects through <see cref="ProgressionQuery"/>.
    /// </summary>
    public static class ProgressionIds
    {
        public const int SkillCount = 5;
        public const int StartingSkillRank = 1;
        public const int MaxSkillRank = 15;
        public const int StartingLevel = 1;
        public const int MaxLevel = 30;
        public const int PerkPickEveryLevels = 2;
        public const int PerkChoiceCount = 3;
        public const int MaxPerkId = 10;

        public const int XpBusinessPurchase = 40;
        public const int XpBusinessUpgrade = 25;
        public const int XpIncomeTickBase = 4;
        public const int XpCasinoWinBase = 8;
        public const int XpCasinoWinCap = 25;
        public const int XpCustomerServed = 6;

        public const float MaxCasinoOddsNudge = 0.03f;
        public const float MinPriceMultiplier = 0.88f;
        public const float MinCostMultiplier = 0.88f;
        public const float MaxIncomeMultiplier = 1.28f;
        public const float MaxMoveMultiplier = 1.18f;
        public const float MaxServeMultiplier = 1.30f;
        public const float MaxAffinityMultiplier = 1.40f;
        public const float MaxRivalResistance = 0.30f;
    }
}
