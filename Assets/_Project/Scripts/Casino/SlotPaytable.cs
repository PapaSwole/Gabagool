using UnityEngine;
using Gabagool.Casino.Math;

namespace Gabagool.Casino
{
    /// <summary>
    /// Designer-facing paytable. The server copies this into <see cref="SlotPaytableData"/>
    /// and evaluates outcomes with <see cref="SlotPaytableMath"/>.
    /// Default weights/payouts produce RTP 58/63 ≈ 92.06%.
    /// </summary>
    [CreateAssetMenu(fileName = "SlotPaytable_Default", menuName = "Gabagool/Slot Paytable", order = 20)]
    public class SlotPaytable : ScriptableObject
    {
        [Header("Reel weights (same strip on each reel)")]
        [Min(0)] public int cherryWeight = SlotPaytableDefaults.CherryWeight;
        [Min(0)] public int barWeight = SlotPaytableDefaults.BarWeight;
        [Min(0)] public int sevenWeight = SlotPaytableDefaults.SevenWeight;
        [Min(0)] public int diceWeight = SlotPaytableDefaults.DiceWeight;
        [Min(0)] public int chipWeight = SlotPaytableDefaults.ChipWeight;

        [Header("Gross payout multipliers (x bet returned)")]
        [Min(0)] public int threeCherryPayout = SlotPaytableDefaults.ThreeCherryPayout;
        [Min(0)] public int threeBarPayout = SlotPaytableDefaults.ThreeBarPayout;
        [Min(0)] public int threeSevenPayout = SlotPaytableDefaults.ThreeSevenPayout;
        [Min(0)] public int threeDicePayout = SlotPaytableDefaults.ThreeDicePayout;
        [Min(0)] public int threeChipPayout = SlotPaytableDefaults.ThreeChipPayout;
        [Min(0)] public int twoCherryPayout = SlotPaytableDefaults.TwoCherryPayout;
        [Min(0)] public int oneCherryPayout = SlotPaytableDefaults.OneCherryPayout;

        public SlotPaytableData ToData()
        {
            return new SlotPaytableData
            {
                ReelWeights = new[] { cherryWeight, barWeight, sevenWeight, diceWeight, chipWeight },
                ThreeOfAKindPayout = new[]
                {
                    threeCherryPayout,
                    threeBarPayout,
                    threeSevenPayout,
                    threeDicePayout,
                    threeChipPayout
                },
                TwoCherryPayout = twoCherryPayout,
                OneCherryPayout = oneCherryPayout
            };
        }

        public double TheoreticalRtp()
        {
            return SlotPaytableMath.TheoreticalRtp(ToData());
        }

        public void ApplyDefaults()
        {
            cherryWeight = SlotPaytableDefaults.CherryWeight;
            barWeight = SlotPaytableDefaults.BarWeight;
            sevenWeight = SlotPaytableDefaults.SevenWeight;
            diceWeight = SlotPaytableDefaults.DiceWeight;
            chipWeight = SlotPaytableDefaults.ChipWeight;
            threeCherryPayout = SlotPaytableDefaults.ThreeCherryPayout;
            threeBarPayout = SlotPaytableDefaults.ThreeBarPayout;
            threeSevenPayout = SlotPaytableDefaults.ThreeSevenPayout;
            threeDicePayout = SlotPaytableDefaults.ThreeDicePayout;
            threeChipPayout = SlotPaytableDefaults.ThreeChipPayout;
            twoCherryPayout = SlotPaytableDefaults.TwoCherryPayout;
            oneCherryPayout = SlotPaytableDefaults.OneCherryPayout;
        }

        private void OnValidate()
        {
            cherryWeight = Mathf.Max(0, cherryWeight);
            barWeight = Mathf.Max(0, barWeight);
            sevenWeight = Mathf.Max(0, sevenWeight);
            diceWeight = Mathf.Max(0, diceWeight);
            chipWeight = Mathf.Max(0, chipWeight);
            threeCherryPayout = Mathf.Max(0, threeCherryPayout);
            threeBarPayout = Mathf.Max(0, threeBarPayout);
            threeSevenPayout = Mathf.Max(0, threeSevenPayout);
            threeDicePayout = Mathf.Max(0, threeDicePayout);
            threeChipPayout = Mathf.Max(0, threeChipPayout);
            twoCherryPayout = Mathf.Max(0, twoCherryPayout);
            oneCherryPayout = Mathf.Max(0, oneCherryPayout);
        }
    }
}
