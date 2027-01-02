using UnityEngine;

namespace Gabagool.Economy
{
    /// <summary>
    /// Economy and progression numbers from the R&amp;D design (economy-and-progression.md).
    /// Income is per in-game day (24 real minutes). A tick is every 6 real seconds, 240 ticks per day.
    /// Tier tables are the explicit values from the design tables.
    /// </summary>
    public static class EconomyCatalog
    {
        public const int StartingCash = 10000;
        public const float DaySeconds = 1440f;
        public const int TicksPerDay = 240;
        public const float TickSeconds = DaySeconds / TicksPerDay; // 6 s
        public const int SlotBet = 10;
        public const int MaxTier = 5;
        public const int ExistingBusinessCount = 4;

        public sealed class BusinessDef
        {
            public readonly int Index;
            public readonly string Name;
            public readonly string Inspiration;
            public readonly int BuyCost;
            public readonly int[] IncomePerDay;   // tier 1..5
            public readonly int[] UpgradeCost;    // [0] = tier1->2 ... [3] = tier4->5

            public BusinessDef(int index, string name, string inspiration, int buyCost, int[] incomePerDay, int[] upgradeCost)
            {
                Index = index;
                Name = name;
                Inspiration = inspiration;
                BuyCost = buyCost;
                IncomePerDay = incomePerDay;
                UpgradeCost = upgradeCost;
            }

            public int GetIncomePerDay(int tier)
            {
                int t = Mathf.Clamp(tier, 1, MaxTier);
                return IncomePerDay[t - 1];
            }

            /// <summary>Cost to go from currentTier to currentTier+1, or 0 at max tier.</summary>
            public int GetUpgradeCost(int currentTier)
            {
                if (currentTier < 1 || currentTier >= MaxTier) return 0;
                return UpgradeCost[currentTier - 1];
            }
        }

        // The four businesses already in the game (businessIndex 0..3).
        public static readonly BusinessDef[] Existing =
        {
            new BusinessDef(0, "Lucky 7 Diner", "Fremont diner", 2500,
                new[] { 1000, 2000, 3600, 6000, 10000 }, new[] { 2000, 4000, 8000, 16000 }),
            new BusinessDef(1, "Neon Lounge", "Fremont lounge", 4000,
                new[] { 1600, 3200, 5800, 9600, 16000 }, new[] { 3200, 6400, 12800, 25600 }),
            new BusinessDef(2, "High Roller Pawn", "Fremont pawn shop", 6000,
                new[] { 2400, 4800, 8600, 14400, 24000 }, new[] { 4800, 9600, 19200, 38400 }),
            new BusinessDef(3, "Golden Gabagool Club", "Fremont casino club", 8000,
                new[] { 3200, 6400, 11500, 19200, 32000 }, new[] { 6400, 12800, 25600, 51200 }),
        };

        /// <summary>
        /// The next 10 buildings (#5..#14), data only for now; not placed in the world yet.
        /// Same 5-tier structure: tier-1 income/day = buy x 0.40; first upgrade = buy x 0.8, then each
        /// upgrade doubles (matches the four existing tables); income multipliers 1, 2, 3.6, 6, 10.
        /// They unlock in order.
        /// </summary>
        public static readonly BusinessDef[] Future = BuildFuture();

        private static BusinessDef[] BuildFuture()
        {
            string[] names =
            {
                "The Fremont Fryer", "Binion's Baloney Hall", "Circus Circus Gabagool", "Flaming-Off Hotel",
                "Caesar's Salad Palace", "The Vanetian Canals", "Mirage-aroni Resort", "Bell-Appetito Casino",
                "The Sopran-Sphere", "Gabagool Grand Megacasino"
            };
            string[] inspiration =
            {
                "Fremont Street / Golden Nugget", "Binion's", "Circus Circus", "Flamingo",
                "Caesars Palace", "The Venetian", "The Mirage", "Bellagio",
                "The Sphere", "MGM Grand (the win)"
            };
            int[] costs = { 12000, 18000, 28000, 45000, 70000, 110000, 170000, 260000, 400000, 650000 };
            float[] incomeMult = { 1f, 2f, 3.6f, 6f, 10f };

            var result = new BusinessDef[names.Length];
            for (int i = 0; i < names.Length; i++)
            {
                int buy = costs[i];
                int tier1 = Mathf.RoundToInt(buy * 0.40f);
                var income = new int[MaxTier];
                for (int t = 0; t < MaxTier; t++)
                    income[t] = Mathf.RoundToInt(tier1 * incomeMult[t]);

                int first = Mathf.RoundToInt(buy * 0.8f);
                var upgrades = new[] { first, first * 2, first * 4, first * 8 };
                result[i] = new BusinessDef(ExistingBusinessCount + i, names[i], inspiration[i], buy, income, upgrades);
            }
            return result;
        }

        public static BusinessDef Find(int businessIndex)
        {
            if (businessIndex >= 0 && businessIndex < Existing.Length) return Existing[businessIndex];
            int f = businessIndex - ExistingBusinessCount;
            if (f >= 0 && f < Future.Length) return Future[f];
            return null;
        }

        public static int IncomePerDay(int businessIndex, int tier, int fallbackPerTick)
        {
            BusinessDef def = Find(businessIndex);
            if (def != null) return def.GetIncomePerDay(tier);
            return fallbackPerTick * TicksPerDay;
        }

        public static int UpgradeCost(int businessIndex, int currentTier)
        {
            BusinessDef def = Find(businessIndex);
            return def != null ? def.GetUpgradeCost(currentTier) : 0;
        }
    }

    public sealed class MilestoneDef
    {
        public readonly int Id;
        public readonly string Name;
        public readonly string Description;
        public readonly int Bonus;

        public MilestoneDef(int id, string name, string description, int bonus)
        {
            Id = id;
            Name = name;
            Description = description;
            Bonus = bonus;
        }
    }

    public static class MilestoneCatalog
    {
        public const int FirstBuck = 0;
        public const int DinerDynasty = 1;
        public const int NeonNights = 2;
        public const int HighRoller = 3;
        public const int FremontFamous = 4;
        public const int StripStar = 5;
        public const int SphereOfInfluence = 6;
        public const int CasinoKing = 7;
        public const int GabagoolLegend = 8;

        public static readonly MilestoneDef[] All =
        {
            new MilestoneDef(FirstBuck, "First Buck", "Own any business", 500),
            new MilestoneDef(DinerDynasty, "Diner Dynasty", "Lucky 7 Diner to Tier 5", 3000),
            new MilestoneDef(NeonNights, "Neon Nights", "Own 3 businesses", 5000),
            new MilestoneDef(HighRoller, "High Roller", "Cash on hand hits $50,000", 10000),
            new MilestoneDef(FremontFamous, "Fremont Famous", "Own buildings #5-#8", 20000),
            new MilestoneDef(StripStar, "Strip Star", "Own buildings #9-#12", 50000),
            new MilestoneDef(SphereOfInfluence, "Sphere of Influence", "Own The Sopran-Sphere", 0),
            new MilestoneDef(CasinoKing, "Casino King", "Own Gabagool Grand Megacasino", 0),
            new MilestoneDef(GabagoolLegend, "Gabagool Legend", "Megacasino to Tier 5", 0),
        };
    }
}
