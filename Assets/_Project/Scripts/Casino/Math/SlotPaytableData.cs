using System;

namespace Gabagool.Casino.Math
{
    /// <summary>
    /// Configurable 3-reel paytable. Payouts are gross multipliers of the bet:
    /// 0 keeps the stake, 2 returns twice the bet, and so on.
    /// </summary>
    [Serializable]
    public sealed class SlotPaytableData
    {
        public const int ReelCount = 3;
        public const int SymbolCount = 5;

        /// <summary>Per-reel symbol weights. Length must be <see cref="SymbolCount"/>.</summary>
        public int[] ReelWeights = SlotPaytableDefaults.CreateWeights();

        /// <summary>Gross payout multiplier for three matching symbols, indexed by <see cref="SlotSymbol"/>.</summary>
        public int[] ThreeOfAKindPayout = SlotPaytableDefaults.CreateThreeOfAKindPayouts();

        /// <summary>Gross payout multiplier when exactly two reels show Cherry.</summary>
        public int TwoCherryPayout = SlotPaytableDefaults.TwoCherryPayout;

        /// <summary>Gross payout multiplier when exactly one reel shows Cherry.</summary>
        public int OneCherryPayout = SlotPaytableDefaults.OneCherryPayout;

        public SlotPaytableData Clone()
        {
            return new SlotPaytableData
            {
                ReelWeights = ReelWeights != null ? (int[])ReelWeights.Clone() : null,
                ThreeOfAKindPayout = ThreeOfAKindPayout != null ? (int[])ThreeOfAKindPayout.Clone() : null,
                TwoCherryPayout = TwoCherryPayout,
                OneCherryPayout = OneCherryPayout
            };
        }
    }

    /// <summary>
    /// Default machine tuned to 58/63 ≈ 92.0635% RTP.
    /// See Docs/SLOT_MACHINE.md for the derivation.
    /// </summary>
    public static class SlotPaytableDefaults
    {
        public const int CherryWeight = 7;
        public const int BarWeight = 5;
        public const int SevenWeight = 2;
        public const int DiceWeight = 4;
        public const int ChipWeight = 3;
        public const int TotalWeight = CherryWeight + BarWeight + SevenWeight + DiceWeight + ChipWeight; // 21

        public const int ThreeCherryPayout = 6;
        public const int ThreeBarPayout = 10;
        public const int ThreeSevenPayout = 40;
        public const int ThreeDicePayout = 8;
        public const int ThreeChipPayout = 10;
        public const int TwoCherryPayout = 2;
        public const int OneCherryPayout = 0;

        /// <summary>Exact theoretical RTP of the default table: 58/63.</summary>
        public const double TargetRtp = 58.0 / 63.0;

        public static int[] CreateWeights()
        {
            return new[] { CherryWeight, BarWeight, SevenWeight, DiceWeight, ChipWeight };
        }

        public static int[] CreateThreeOfAKindPayouts()
        {
            return new[]
            {
                ThreeCherryPayout,
                ThreeBarPayout,
                ThreeSevenPayout,
                ThreeDicePayout,
                ThreeChipPayout
            };
        }

        public static SlotPaytableData CreateData()
        {
            return new SlotPaytableData
            {
                ReelWeights = CreateWeights(),
                ThreeOfAKindPayout = CreateThreeOfAKindPayouts(),
                TwoCherryPayout = TwoCherryPayout,
                OneCherryPayout = OneCherryPayout
            };
        }
    }
}
