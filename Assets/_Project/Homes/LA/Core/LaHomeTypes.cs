using System;
using UnityEngine;

namespace Gabagool.Homes.LA
{
    public enum LaHomeStyle
    {
        SpanishColonialRevival = 0,
        CraftsmanBungalow = 1,
        MidCenturyModern = 2,
        HollywoodHillsEstate = 3,
        WestsideCondo = 4,
        KoreatownApartment = 5
    }

    public enum LaHomeKind
    {
        SingleFamily = 0,
        Estate = 1,
        CondoBuilding = 2,
        ApartmentBuilding = 3
    }

    [Serializable]
    public class LaHomeRentTier
    {
        public string neighborhoodId;
        public string displayName;
        public int monthlyRent;
        public int suggestedBuyPrice;
    }

    [Serializable]
    public class LaHomeLotFootprint
    {
        public float widthMeters = 16f;
        public float depthMeters = 22f;
        public float yawDegrees;
    }

    public static class LaHomeIds
    {
        public const string CatalogResource = "Assets/_Project/Homes/LA/la_homes_catalog.json";
        public const float TypicalCeilingMeters = 2.7f;
        public const float MinDoorWidthMeters = 0.9f;
        public const float FrontDoorWidthMeters = 1.0f;
        public const float FrontDoorHeightMeters = 2.1f;
    }
}
