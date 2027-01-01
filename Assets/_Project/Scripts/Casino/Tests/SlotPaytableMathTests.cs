using NUnit.Framework;
using Gabagool.Casino.Math;

namespace Gabagool.Casino.Tests
{
    public class SlotPaytableMathTests
    {
        [Test]
        public void DefaultPaytable_TheoreticalRtp_IsExactlyFiftyEightSixtyThirds()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            double rtp = SlotPaytableMath.TheoreticalRtp(data);

            Assert.AreEqual(58.0 / 63.0, rtp, 1e-12);
            Assert.AreEqual(SlotPaytableDefaults.TargetRtp, rtp, 1e-12);
            Assert.Greater(rtp, 0.91);
            Assert.Less(rtp, 0.93);
        }

        [Test]
        public void DefaultPaytable_HitFrequency_MatchesEnumeratedOdds()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            double hit = SlotPaytableMath.HitFrequency(data);
            Assert.AreEqual(125.0 / 441.0, hit, 1e-12);
        }

        [Test]
        public void DefaultPaytable_SymbolProbabilities_MatchWeightsOverTwentyOne()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            Assert.AreEqual(21, SlotPaytableMath.TotalWeight(data));
            Assert.AreEqual(7.0 / 21.0, SlotPaytableMath.SymbolProbability(data, SlotSymbol.Cherry), 1e-12);
            Assert.AreEqual(5.0 / 21.0, SlotPaytableMath.SymbolProbability(data, SlotSymbol.Bar), 1e-12);
            Assert.AreEqual(2.0 / 21.0, SlotPaytableMath.SymbolProbability(data, SlotSymbol.Seven), 1e-12);
            Assert.AreEqual(4.0 / 21.0, SlotPaytableMath.SymbolProbability(data, SlotSymbol.Dice), 1e-12);
            Assert.AreEqual(3.0 / 21.0, SlotPaytableMath.SymbolProbability(data, SlotSymbol.Chip), 1e-12);
        }

        [Test]
        public void EvaluateMultiplier_ThreeOfAKind_PaysConfiguredMultiplier()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            Assert.AreEqual(6, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Cherry, SlotSymbol.Cherry, SlotSymbol.Cherry, data));
            Assert.AreEqual(10, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Bar, SlotSymbol.Bar, SlotSymbol.Bar, data));
            Assert.AreEqual(40, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Seven, SlotSymbol.Seven, SlotSymbol.Seven, data));
            Assert.AreEqual(8, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Dice, SlotSymbol.Dice, SlotSymbol.Dice, data));
            Assert.AreEqual(10, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Chip, SlotSymbol.Chip, SlotSymbol.Chip, data));
        }

        [Test]
        public void EvaluateMultiplier_ExactlyTwoCherries_PaysConsolation_ThreeCherriesDoNotDoubleDip()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            Assert.AreEqual(2, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Cherry, SlotSymbol.Cherry, SlotSymbol.Bar, data));
            Assert.AreEqual(2, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Cherry, SlotSymbol.Seven, SlotSymbol.Cherry, data));
            Assert.AreEqual(2, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Dice, SlotSymbol.Cherry, SlotSymbol.Cherry, data));
            Assert.AreEqual(6, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Cherry, SlotSymbol.Cherry, SlotSymbol.Cherry, data));
        }

        [Test]
        public void EvaluateMultiplier_LosingLines_PayZero()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            Assert.AreEqual(0, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Bar, SlotSymbol.Dice, SlotSymbol.Chip, data));
            Assert.AreEqual(0, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Cherry, SlotSymbol.Bar, SlotSymbol.Seven, data));
            Assert.AreEqual(0, SlotPaytableMath.EvaluateMultiplier(SlotSymbol.Seven, SlotSymbol.Seven, SlotSymbol.Bar, data));
        }

        [Test]
        public void EvaluatePayout_MultipliesBetByGrossMultiplier()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            Assert.AreEqual(400, SlotPaytableMath.EvaluatePayout(SlotSymbol.Seven, SlotSymbol.Seven, SlotSymbol.Seven, 10, data));
            Assert.AreEqual(20, SlotPaytableMath.EvaluatePayout(SlotSymbol.Cherry, SlotSymbol.Bar, SlotSymbol.Cherry, 10, data));
            Assert.AreEqual(0, SlotPaytableMath.EvaluatePayout(SlotSymbol.Bar, SlotSymbol.Chip, SlotSymbol.Dice, 10, data));
        }

        [Test]
        public void TryValidate_RejectsEmptyOrNegativeTables()
        {
            Assert.IsFalse(SlotPaytableMath.TryValidate(null, out _));

            var zero = SlotPaytableDefaults.CreateData();
            zero.ReelWeights = new[] { 0, 0, 0, 0, 0 };
            Assert.IsFalse(SlotPaytableMath.TryValidate(zero, out _));

            var negative = SlotPaytableDefaults.CreateData();
            negative.ReelWeights = new[] { 7, -1, 2, 4, 3 };
            Assert.IsFalse(SlotPaytableMath.TryValidate(negative, out _));

            var badPayout = SlotPaytableDefaults.CreateData();
            badPayout.TwoCherryPayout = -2;
            Assert.IsFalse(SlotPaytableMath.TryValidate(badPayout, out _));
        }

        [Test]
        public void TheoreticalRtp_IgnoresZeroWeightSymbols()
        {
            var data = SlotPaytableDefaults.CreateData();
            data.ReelWeights = new[] { 1, 0, 0, 0, 0 };
            data.ThreeOfAKindPayout = new[] { 3, 99, 99, 99, 99 };
            data.TwoCherryPayout = 0;
            data.OneCherryPayout = 0;

            // Only cherry can land, so every spin is three cherries paying 3x.
            Assert.AreEqual(3.0, SlotPaytableMath.TheoreticalRtp(data), 1e-12);
        }

        [Test]
        public void MonteCarlo_DefaultPaytable_ConvergesNearTheoreticalRtp()
        {
            SlotPaytableData data = SlotPaytableDefaults.CreateData();
            var rng = new System.Random(20270101);
            var reels = new SlotSymbol[3];
            const int spins = 400000;
            long returned = 0;
            const int bet = 10;

            for (int i = 0; i < spins; i++)
            {
                SlotPaytableMath.RollReels(rng, data, reels);
                returned += SlotPaytableMath.EvaluatePayout(reels[0], reels[1], reels[2], bet, data);
            }

            double observed = (double)returned / (spins * bet);
            double theoretical = SlotPaytableMath.TheoreticalRtp(data);
            Assert.AreEqual(theoretical, observed, 0.015);
        }

        [Test]
        public void RollSymbol_NeverReturnsZeroWeightSymbol()
        {
            var data = SlotPaytableDefaults.CreateData();
            data.ReelWeights = new[] { 4, 0, 1, 0, 0 };
            var rng = new System.Random(7);

            for (int i = 0; i < 500; i++)
            {
                SlotSymbol symbol = SlotPaytableMath.RollSymbol(rng, data);
                Assert.IsTrue(symbol == SlotSymbol.Cherry || symbol == SlotSymbol.Seven);
            }
        }
    }
}
