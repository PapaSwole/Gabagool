using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.Rivals
{
    public sealed class RivalDefinition
    {
        public int Index;
        public string DisplayName;
        public string ShortName;
        public string Title;
        public RivalStrategy Strategy;
        public Color Accent;
        public string[] TrashTalk;
        public string[] OfferLines;
        public string[] ChallengeLines;
        public string[] BuyLines;
    }

    /// <summary>
    /// Four named rival tycoons. Names are original parody and stay distinct from
    /// story-cast casino moguls and mob bosses.
    /// </summary>
    public static class RivalCatalog
    {
        public static readonly RivalDefinition[] All =
        {
            new RivalDefinition
            {
                Index = 0,
                DisplayName = "Duke \"Cash Cannon\" Harlan",
                ShortName = "Duke Harlan",
                Title = "Aggressive buyer",
                Strategy = RivalStrategy.AggressiveBuyer,
                Accent = new Color(0.86f, 0.22f, 0.18f),
                TrashTalk = new[]
                {
                    "Move it. I'm buying this block before lunch.",
                    "Your little shop looks nervous. Good.",
                    "Cash talks. You whisper."
                },
                OfferLines = new[]
                {
                    "I'll take {0} off your hands for ${1:N0}. Clock's ticking.",
                    "Sell me {0} for ${1:N0} or watch me buy the rest of the street."
                },
                ChallengeLines = new[]
                {
                    "Own more storefronts than me by the next bell or stop talking big.",
                    "Race me: first to lock another deed wins the sidewalk."
                },
                BuyLines = new[]
                {
                    "Bought {0}. Try to keep up.",
                    "{0} is mine. Next."
                }
            },
            new RivalDefinition
            {
                Index = 1,
                DisplayName = "Marnie \"Half-Off\" Keene",
                ShortName = "Marnie Keene",
                Title = "Cheap discounter",
                Strategy = RivalStrategy.CheapDiscounter,
                Accent = new Color(0.22f, 0.62f, 0.48f),
                TrashTalk = new[]
                {
                    "Why pay Strip prices? I don't.",
                    "Cute markup. Shame nobody will pay it.",
                    "I sell cheaper. That's the whole trick, sugar."
                },
                OfferLines = new[]
                {
                    "I'll buy {0} for ${1:N0}. That's already generous.",
                    "Take ${1:N0} for {0} before I open a cheaper shop next door."
                },
                ChallengeLines = new[]
                {
                    "Keep your prices high. I'll keep mine low. We'll see who still has customers.",
                    "Bet you can't match my asking price on a single door."
                },
                BuyLines = new[]
                {
                    "Snagged {0} under asking. That's the game.",
                    "{0} just got cheaper. You're welcome, Vegas."
                }
            },
            new RivalDefinition
            {
                Index = 2,
                DisplayName = "Vito \"Velvet Rope\" Santoro",
                ShortName = "Vito Santoro",
                Title = "Flashy casino expander",
                Strategy = RivalStrategy.FlashyCasinoExpander,
                Accent = new Color(0.78f, 0.42f, 0.92f),
                TrashTalk = new[]
                {
                    "If it doesn't glow, I don't want it.",
                    "You're running a shop. I'm building a skyline.",
                    "Step aside. The velvet rope is for people who matter."
                },
                OfferLines = new[]
                {
                    "I'll pay ${1:N0} for {0} if you walk away smiling for the cameras.",
                    "{0} would look better with my lights. ${1:N0}."
                },
                ChallengeLines = new[]
                {
                    "Put a brighter box on the street than I do. I'll wait.",
                    "Highest income on the block by tonight. Loser buys dinner at a diner."
                },
                BuyLines = new[]
                {
                    "{0} just got a marquee. Mine.",
                    "Another room for the empire: {0}."
                }
            },
            new RivalDefinition
            {
                Index = 3,
                DisplayName = "Nix \"Side Door\" Calder",
                ShortName = "Nix Calder",
                Title = "Shady operator",
                Strategy = RivalStrategy.ShadyOperator,
                Accent = new Color(0.42f, 0.38f, 0.34f),
                TrashTalk = new[]
                {
                    "Nice books. Shame if someone read the other set.",
                    "You saw me. No you didn't.",
                    "Deeds slip. Mine don't."
                },
                OfferLines = new[]
                {
                    "Quiet offer: ${1:N0} for {0}. No parade, no questions.",
                    "I can make {0} disappear into my pocket for ${1:N0}."
                },
                ChallengeLines = new[]
                {
                    "Keep your doors locked. I'll still find a cheaper way in.",
                    "Count your shops tonight. Then count them again."
                },
                BuyLines = new[]
                {
                    "{0} changed hands. Paperwork optional.",
                    "Don't look for a ribbon cutting at {0}."
                }
            }
        };

        public static RivalDefinition Get(int index)
        {
            if (index < 0 || index >= All.Length)
                return All[0];
            return All[index];
        }

        public static string NameForCompany(int companyId)
        {
            int index = RivalIds.IndexFromCompany(companyId);
            if (index < 0)
                return null;
            return Get(index).ShortName;
        }

        public static Color? ColorForCompany(int companyId)
        {
            int index = RivalIds.IndexFromCompany(companyId);
            if (index < 0)
                return null;
            return Get(index).Accent;
        }

        public static CharacterAppearance BuildLook(int rivalIndex, CharacterCatalog catalog)
        {
            RivalDefinition def = Get(rivalIndex);
            int seed = CharacterSeed.HashString("rival:" + def.DisplayName, 17);
            CharacterAppearance look = CharacterAppearanceBuilder.FromSeed(seed, catalog);
            look.DisplayName = def.DisplayName;
            look.Tagline = def.Title;
            look.HasCompanyTint = true;
            look.CompanyTint = def.Accent;
            look.Accent = def.Accent;
            look.Barks = def.TrashTalk;

            switch (def.Strategy)
            {
                case RivalStrategy.AggressiveBuyer:
                    look.Gender = CharacterGender.Male;
                    look.BodyType = "muscular";
                    look.HeightScale = 1.04f;
                    look.WidthScale = 1.08f;
                    look.UseCompleteOutfit = false;
                    look.HeadSourceId = "men_suit";
                    look.BodySourceId = "men_suit";
                    look.LegsSourceId = "men_suit";
                    look.FeetSourceId = "men_suit";
                    look.HairStyle = "short";
                    look.FacialHair = "stubble";
                    look.Headwear = "none";
                    look.Eyewear = "none";
                    look.Skin = new Color(0.80f, 0.58f, 0.40f);
                    look.Hair = new Color(0.12f, 0.08f, 0.06f);
                    look.Primary = new Color(0.18f, 0.16f, 0.18f);
                    look.Secondary = new Color(0.55f, 0.12f, 0.12f);
                    break;
                case RivalStrategy.CheapDiscounter:
                    look.Gender = CharacterGender.Female;
                    look.BodyType = "slim";
                    look.HeightScale = 0.98f;
                    look.WidthScale = 0.92f;
                    look.UseCompleteOutfit = false;
                    look.HeadSourceId = "women_casual";
                    look.BodySourceId = "women_worker";
                    look.LegsSourceId = "women_casual";
                    look.FeetSourceId = "women_worker";
                    look.HairStyle = "ponytail";
                    look.FacialHair = "none";
                    look.Headwear = "none";
                    look.Eyewear = "glasses";
                    look.Skin = new Color(0.93f, 0.76f, 0.60f);
                    look.Hair = new Color(0.72f, 0.55f, 0.28f);
                    look.Primary = new Color(0.22f, 0.48f, 0.38f);
                    look.Secondary = new Color(0.86f, 0.82f, 0.70f);
                    break;
                case RivalStrategy.FlashyCasinoExpander:
                    look.Gender = CharacterGender.Male;
                    look.BodyType = "tall";
                    look.HeightScale = 1.06f;
                    look.WidthScale = 0.98f;
                    look.UseCompleteOutfit = true;
                    look.CompleteSourceId = "Suit_Male";
                    look.HairStyle = "slick";
                    look.FacialHair = "none";
                    look.Headwear = "none";
                    look.Eyewear = "sunglasses";
                    look.Skin = new Color(0.62f, 0.42f, 0.28f);
                    look.Hair = new Color(0.08f, 0.06f, 0.05f);
                    look.Primary = new Color(0.28f, 0.10f, 0.38f);
                    look.Secondary = new Color(0.92f, 0.78f, 0.28f);
                    break;
                default:
                    look.Gender = CharacterGender.Male;
                    look.BodyType = "average";
                    look.HeightScale = 1.00f;
                    look.WidthScale = 1.00f;
                    look.UseCompleteOutfit = true;
                    look.CompleteSourceId = "Casual_Bald";
                    look.HairStyle = "none";
                    look.FacialHair = "goatee";
                    look.Headwear = "none";
                    look.Eyewear = "none";
                    look.Skin = new Color(0.45f, 0.29f, 0.19f);
                    look.Hair = new Color(0.08f, 0.06f, 0.05f);
                    look.Primary = new Color(0.16f, 0.16f, 0.18f);
                    look.Secondary = new Color(0.28f, 0.26f, 0.22f);
                    break;
            }

            look.Primary = Color.Lerp(look.Primary, def.Accent, 0.35f);
            return look;
        }
    }
}
