using Gabagool.Homes.LA;
using UnityEngine;

namespace Gabagool.Homes.Vegas.SetA
{
    /// <summary>
    /// Vegas Set A catalog record. Shared entry, lot, tint, and interior culling
    /// stay on the LA Core components referenced by the prefab.
    /// </summary>
    [CreateAssetMenu(menuName = "Gabagool/Vegas Homes/Set A Definition", fileName = "VegasHomeDefinition")]
    public class VegasHomeDefinition : ScriptableObject
    {
        public string homeId;
        public string displayName;
        public VegasHomeStyle style;
        public int variantIndex;
        public int bedrooms;
        public int bathrooms;
        public int stories;
        public float squareMeters;
        public float ceilingHeightMeters = LaHomeIds.TypicalCeilingMeters;
        public float doorWidthMeters = LaHomeIds.FrontDoorWidthMeters;
        public int suggestedBuyPrice;
        public int suggestedMonthlyRent;
        public VegasHomeRentTier[] rentTiers = new VegasHomeRentTier[0];
        public float lotWidthMeters = 16f;
        public float lotDepthMeters = 22f;
        public float heightMeters = 4.2f;
        public GameObject prefab;
        public string prefabPath;
        public int lod0Triangles;
        public int lod1Triangles;
        public int lod2Triangles;
        public int interiorTriangles;
        public string[] areas = new string[0];
        public bool canBuy = true;
        public bool canRent = true;

        public int RentForArea(string areaId)
        {
            if (rentTiers != null)
            {
                for (int i = 0; i < rentTiers.Length; i++)
                {
                    if (rentTiers[i] != null && rentTiers[i].areaId == areaId)
                        return rentTiers[i].monthlyRent;
                }
            }

            return suggestedMonthlyRent;
        }

        public int BuyPriceForArea(string areaId)
        {
            if (rentTiers != null)
            {
                for (int i = 0; i < rentTiers.Length; i++)
                {
                    if (rentTiers[i] != null && rentTiers[i].areaId == areaId)
                        return rentTiers[i].suggestedBuyPrice;
                }
            }

            return suggestedBuyPrice;
        }
    }
}
