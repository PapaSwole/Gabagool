using System;

namespace Gabagool.Casino.Math
{
    /// <summary>
    /// Pure paytable evaluation and RTP math. No UnityEngine dependency so EditMode
    /// tests and editor validators can share the same rules the server uses.
    /// </summary>
    public static class SlotPaytableMath
    {
        public static bool TryValidate(SlotPaytableData data, out string error)
        {
            if (data == null)
            {
                error = "Paytable is null.";
                return false;
            }

            if (data.ReelWeights == null || data.ReelWeights.Length != SlotPaytableData.SymbolCount)
            {
                error = "ReelWeights must contain one weight per symbol (cherry, bar, seven, dice, chip).";
                return false;
            }

            if (data.ThreeOfAKindPayout == null || data.ThreeOfAKindPayout.Length != SlotPaytableData.SymbolCount)
            {
                error = "ThreeOfAKindPayout must contain one multiplier per symbol.";
                return false;
            }

            int totalWeight = 0;
            for (int i = 0; i < data.ReelWeights.Length; i++)
            {
                if (data.ReelWeights[i] < 0)
                {
                    error = "Symbol weights cannot be negative.";
                    return false;
                }

                totalWeight += data.ReelWeights[i];

                if (data.ThreeOfAKindPayout[i] < 0)
                {
                    error = "Payout multipliers cannot be negative.";
                    return false;
                }
            }

            if (totalWeight <= 0)
            {
                error = "At least one symbol weight must be positive.";
                return false;
            }

            if (data.TwoCherryPayout < 0 || data.OneCherryPayout < 0)
            {
                error = "Cherry consolation payouts cannot be negative.";
                return false;
            }

            error = null;
            return true;
        }

        public static int TotalWeight(SlotPaytableData data)
        {
            int total = 0;
            for (int i = 0; i < data.ReelWeights.Length; i++)
                total += data.ReelWeights[i];
            return total;
        }

        public static SlotSymbol RollSymbol(Random rng, SlotPaytableData data)
        {
            if (rng == null) throw new ArgumentNullException(nameof(rng));
            if (!TryValidate(data, out string error))
                throw new ArgumentException(error, nameof(data));

            int total = TotalWeight(data);
            int pick = rng.Next(total);
            int cumulative = 0;
            for (int i = 0; i < data.ReelWeights.Length; i++)
            {
                cumulative += data.ReelWeights[i];
                if (pick < cumulative)
                    return (SlotSymbol)i;
            }

            return (SlotSymbol)(data.ReelWeights.Length - 1);
        }

        public static void RollReels(Random rng, SlotPaytableData data, SlotSymbol[] destination)
        {
            if (destination == null || destination.Length < SlotPaytableData.ReelCount)
                throw new ArgumentException("Destination must hold 3 reel results.", nameof(destination));

            for (int reel = 0; reel < SlotPaytableData.ReelCount; reel++)
                destination[reel] = RollSymbol(rng, data);
        }

        /// <summary>
        /// Returns the gross payout multiplier for a landed line.
        /// Three of a kind wins first; otherwise cherry counts can pay a consolation.
        /// </summary>
        public static int EvaluateMultiplier(SlotSymbol reel0, SlotSymbol reel1, SlotSymbol reel2, SlotPaytableData data)
        {
            if (!TryValidate(data, out string error))
                throw new ArgumentException(error, nameof(data));

            if (reel0 == reel1 && reel1 == reel2)
                return data.ThreeOfAKindPayout[(int)reel0];

            int cherries = 0;
            if (reel0 == SlotSymbol.Cherry) cherries++;
            if (reel1 == SlotSymbol.Cherry) cherries++;
            if (reel2 == SlotSymbol.Cherry) cherries++;

            if (cherries == 2) return data.TwoCherryPayout;
            if (cherries == 1) return data.OneCherryPayout;
            return 0;
        }

        public static int EvaluatePayout(SlotSymbol reel0, SlotSymbol reel1, SlotSymbol reel2, int bet, SlotPaytableData data)
        {
            if (bet < 0) throw new ArgumentOutOfRangeException(nameof(bet));
            return bet * EvaluateMultiplier(reel0, reel1, reel2, data);
        }

        /// <summary>
        /// Exact RTP: expected gross return divided by the bet, assuming independent reels.
        /// Enumerates all 5^3 = 125 outcomes.
        /// </summary>
        public static double TheoreticalRtp(SlotPaytableData data)
        {
            if (!TryValidate(data, out string error))
                throw new ArgumentException(error, nameof(data));

            int total = TotalWeight(data);
            double rtp = 0.0;

            for (int a = 0; a < SlotPaytableData.SymbolCount; a++)
            {
                double pa = (double)data.ReelWeights[a] / total;
                if (pa <= 0.0) continue;

                for (int b = 0; b < SlotPaytableData.SymbolCount; b++)
                {
                    double pb = (double)data.ReelWeights[b] / total;
                    if (pb <= 0.0) continue;

                    for (int c = 0; c < SlotPaytableData.SymbolCount; c++)
                    {
                        double pc = (double)data.ReelWeights[c] / total;
                        if (pc <= 0.0) continue;

                        int multiplier = EvaluateMultiplier((SlotSymbol)a, (SlotSymbol)b, (SlotSymbol)c, data);
                        rtp += pa * pb * pc * multiplier;
                    }
                }
            }

            return rtp;
        }

        public static double HitFrequency(SlotPaytableData data)
        {
            if (!TryValidate(data, out string error))
                throw new ArgumentException(error, nameof(data));

            int total = TotalWeight(data);
            double hit = 0.0;

            for (int a = 0; a < SlotPaytableData.SymbolCount; a++)
            {
                double pa = (double)data.ReelWeights[a] / total;
                for (int b = 0; b < SlotPaytableData.SymbolCount; b++)
                {
                    double pb = (double)data.ReelWeights[b] / total;
                    for (int c = 0; c < SlotPaytableData.SymbolCount; c++)
                    {
                        double pc = (double)data.ReelWeights[c] / total;
                        if (EvaluateMultiplier((SlotSymbol)a, (SlotSymbol)b, (SlotSymbol)c, data) > 0)
                            hit += pa * pb * pc;
                    }
                }
            }

            return hit;
        }

        public static double SymbolProbability(SlotPaytableData data, SlotSymbol symbol)
        {
            if (!TryValidate(data, out string error))
                throw new ArgumentException(error, nameof(data));

            return (double)data.ReelWeights[(int)symbol] / TotalWeight(data);
        }
    }
}
