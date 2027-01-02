using UnityEngine;

namespace Gabagool.Progression
{
    public struct SkillInfo
    {
        public SkillId Id;
        public string Name;
        public string Summary;
    }

    public struct PerkInfo
    {
        public PerkId Id;
        public SkillId Skill;
        public string Name;
        public string Summary;
    }

    /// <summary>
    /// Skill/perk text, XP curve, and the only place multipliers are computed.
    /// </summary>
    public static class ProgressionCatalog
    {
        private static readonly SkillInfo[] Skills =
        {
            new SkillInfo { Id = SkillId.Charisma, Name = "Charisma", Summary = "Better prices and faster NPC affinity gain." },
            new SkillInfo { Id = SkillId.BusinessSavvy, Name = "Business Savvy", Summary = "Higher income and cheaper upgrades." },
            new SkillInfo { Id = SkillId.Luck, Name = "Luck", Summary = "Tiny casino odds nudge inside a fair cap." },
            new SkillInfo { Id = SkillId.Hustle, Name = "Hustle", Summary = "Faster movement and serving." },
            new SkillInfo { Id = SkillId.StreetSmarts, Name = "Street Smarts", Summary = "Cheaper deals and rival resistance." }
        };

        private static readonly PerkInfo[] Perks =
        {
            new PerkInfo { Id = PerkId.SilverTongue, Skill = SkillId.Charisma, Name = "Silver Tongue", Summary = "Another 2% off listed buy prices." },
            new PerkInfo { Id = PerkId.CrowdFavorite, Skill = SkillId.Charisma, Name = "Crowd Favorite", Summary = "Affinity gains rise by 8%." },
            new PerkInfo { Id = PerkId.LeanOperations, Skill = SkillId.BusinessSavvy, Name = "Lean Operations", Summary = "Income ticks pay 4% more." },
            new PerkInfo { Id = PerkId.BulkBuyer, Skill = SkillId.BusinessSavvy, Name = "Bulk Buyer", Summary = "Upgrade costs drop by 4%." },
            new PerkInfo { Id = PerkId.SoftTouch, Skill = SkillId.Luck, Name = "Soft Touch", Summary = "Adds 1.0% casino nudge, still capped." },
            new PerkInfo { Id = PerkId.LoadedDice, Skill = SkillId.Luck, Name = "House Courtesy", Summary = "Adds 0.8% casino nudge, still capped." },
            new PerkInfo { Id = PerkId.QuickStep, Skill = SkillId.Hustle, Name = "Quick Step", Summary = "Move speed rises by 4%." },
            new PerkInfo { Id = PerkId.FastHands, Skill = SkillId.Hustle, Name = "Fast Hands", Summary = "Serve speed rises by 6%." },
            new PerkInfo { Id = PerkId.HardBargain, Skill = SkillId.StreetSmarts, Name = "Hard Bargain", Summary = "Deal costs drop by 4%." },
            new PerkInfo { Id = PerkId.ThickSkin, Skill = SkillId.StreetSmarts, Name = "Thick Skin", Summary = "Rival resistance rises by 6%." }
        };

        public static int SkillInfoCount => Skills.Length;
        public static int PerkInfoCount => Perks.Length;

        public static SkillInfo GetSkillInfo(int index)
        {
            if (index < 0 || index >= Skills.Length)
                return Skills[0];
            return Skills[index];
        }

        public static SkillInfo GetSkillInfo(SkillId id)
        {
            return GetSkillInfo((int)id);
        }

        public static bool TryGetPerk(PerkId id, out PerkInfo info)
        {
            for (int i = 0; i < Perks.Length; i++)
            {
                if (Perks[i].Id == id)
                {
                    info = Perks[i];
                    return true;
                }
            }

            info = default;
            return false;
        }

        public static string PerkName(int perkId)
        {
            return TryGetPerk((PerkId)perkId, out PerkInfo info) ? info.Name : "Perk";
        }

        public static string PerkSummary(int perkId)
        {
            return TryGetPerk((PerkId)perkId, out PerkInfo info) ? info.Summary : string.Empty;
        }

        public static int XpRequiredForLevel(int level)
        {
            int clamped = Mathf.Clamp(level, ProgressionIds.StartingLevel, ProgressionIds.MaxLevel);
            return 80 + (clamped - 1) * 40;
        }

        public static int XpToNextLevel(in PlayerProgressNet state)
        {
            if (state.Level >= ProgressionIds.MaxLevel)
                return 0;
            return XpRequiredForLevel(state.Level);
        }

        public static int SkillPointsAwardedOnLevel(int newLevel)
        {
            return newLevel > ProgressionIds.StartingLevel ? 1 : 0;
        }

        public static int PerkPicksAwardedOnLevel(int newLevel)
        {
            if (newLevel <= ProgressionIds.StartingLevel)
                return 0;
            return newLevel % ProgressionIds.PerkPickEveryLevels == 0 ? 1 : 0;
        }

        public static void FillPerkChoices(in PlayerProgressNet state, int[] dest)
        {
            if (dest == null || dest.Length < ProgressionIds.PerkChoiceCount)
                return;

            for (int i = 0; i < dest.Length; i++)
                dest[i] = 0;

            int written = 0;
            int start = Mathf.Abs(state.Level * 3 + state.Charisma + state.Luck) % Perks.Length;
            for (int n = 0; n < Perks.Length && written < ProgressionIds.PerkChoiceCount; n++)
            {
                PerkInfo perk = Perks[(start + n) % Perks.Length];
                if (state.HasPerk(perk.Id))
                    continue;
                dest[written++] = (int)perk.Id;
            }
        }

        public static float PriceMultiplier(in PlayerProgressNet state)
        {
            float value = 1f - 0.010f * RankBonus(state.Charisma);
            if (state.HasPerk(PerkId.SilverTongue))
                value -= 0.02f;
            return Mathf.Clamp(value, ProgressionIds.MinPriceMultiplier, 1f);
        }

        public static float AffinityGainMultiplier(in PlayerProgressNet state)
        {
            float value = 1f + 0.040f * RankBonus(state.Charisma);
            if (state.HasPerk(PerkId.CrowdFavorite))
                value += 0.08f;
            return Mathf.Clamp(value, 1f, ProgressionIds.MaxAffinityMultiplier);
        }

        public static float IncomeMultiplier(in PlayerProgressNet state)
        {
            float value = 1f + 0.020f * RankBonus(state.BusinessSavvy);
            if (state.HasPerk(PerkId.LeanOperations))
                value += 0.04f;
            return Mathf.Clamp(value, 1f, ProgressionIds.MaxIncomeMultiplier);
        }

        public static float UpgradeCostMultiplier(in PlayerProgressNet state)
        {
            float value = 1f - 0.015f * RankBonus(state.BusinessSavvy);
            if (state.HasPerk(PerkId.BulkBuyer))
                value -= 0.04f;
            return Mathf.Clamp(value, ProgressionIds.MinCostMultiplier, 1f);
        }

        public static float CasinoOddsNudge(in PlayerProgressNet state)
        {
            float value = 0.004f * RankBonus(state.Luck);
            if (state.HasPerk(PerkId.SoftTouch))
                value += 0.010f;
            if (state.HasPerk(PerkId.LoadedDice))
                value += 0.008f;
            return Mathf.Clamp(value, 0f, ProgressionIds.MaxCasinoOddsNudge);
        }

        public static float MoveSpeedMultiplier(in PlayerProgressNet state)
        {
            float value = 1f + 0.015f * RankBonus(state.Hustle);
            if (state.HasPerk(PerkId.QuickStep))
                value += 0.04f;
            return Mathf.Clamp(value, 1f, ProgressionIds.MaxMoveMultiplier);
        }

        public static float ServeSpeedMultiplier(in PlayerProgressNet state)
        {
            float value = 1f + 0.030f * RankBonus(state.Hustle);
            if (state.HasPerk(PerkId.FastHands))
                value += 0.06f;
            return Mathf.Clamp(value, 1f, ProgressionIds.MaxServeMultiplier);
        }

        public static float DealCostMultiplier(in PlayerProgressNet state)
        {
            float value = 1f - 0.012f * RankBonus(state.StreetSmarts);
            if (state.HasPerk(PerkId.HardBargain))
                value -= 0.04f;
            return Mathf.Clamp(value, ProgressionIds.MinCostMultiplier, 1f);
        }

        public static float RivalResistance(in PlayerProgressNet state)
        {
            float value = 0.020f * RankBonus(state.StreetSmarts);
            if (state.HasPerk(PerkId.ThickSkin))
                value += 0.06f;
            return Mathf.Clamp(value, 0f, ProgressionIds.MaxRivalResistance);
        }

        public static int ApplyMultiplierToPrice(int basePrice, float multiplier)
        {
            if (basePrice <= 0)
                return 0;
            int priced = Mathf.RoundToInt(basePrice * multiplier);
            return Mathf.Max(1, priced);
        }

        /// <summary>
        /// Nudges a fair 0-1 roll toward success without leaving the published cap.
        /// Values stay in 0-1 so callers can keep using their own threshold checks.
        /// </summary>
        public static float ApplyLuckToFairRoll(float fairRoll01, float oddsNudge)
        {
            float roll = Mathf.Clamp01(fairRoll01);
            float nudge = Mathf.Clamp(oddsNudge, 0f, ProgressionIds.MaxCasinoOddsNudge);
            return Mathf.Clamp01(roll + nudge);
        }

        private static int RankBonus(int rank)
        {
            return Mathf.Max(0, PlayerProgressNet.ClampRank(rank) - ProgressionIds.StartingSkillRank);
        }
    }
}
