using System;
using UnityEngine;

namespace Gabagool.Homes.Vegas.SetA
{
    public enum VegasHomeStyle
    {
        SummerlinTract = 0,
        HendersonMediterranean = 1,
        MidCenturyRanch = 2
    }

    [Serializable]
    public class VegasHomeRentTier
    {
        public string areaId;
        public string displayName;
        public int monthlyRent;
        public int suggestedBuyPrice;
    }

    [Serializable]
    public class VegasClearFootprint
    {
        public Vector2[] xz = new Vector2[0];
    }
}
