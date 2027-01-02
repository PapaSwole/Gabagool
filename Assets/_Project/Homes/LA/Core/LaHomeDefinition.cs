using UnityEngine;

namespace Gabagool.Homes.LA
{
    /// <summary>
    /// Catalog record for one LA home prefab. The city pipeline and property
    /// system read style, size, prices, entry, and lot footprint from here.
    /// </summary>
    [CreateAssetMenu(menuName = "Gabagool/LA Homes/Definition", fileName = "LaHomeDefinition")]
    public class LaHomeDefinition : ScriptableObject
    {
        public string homeId;
        public string displayName;
        public LaHomeStyle style;
        public LaHomeKind kind;
        public int variantIndex;
        public int bedrooms;
        public int bathrooms;
        public int stories;
        public int unitCount = 1;
        public float squareMeters;
        public float ceilingHeightMeters = LaHomeIds.TypicalCeilingMeters;
        public float doorWidthMeters = LaHomeIds.FrontDoorWidthMeters;
        public int suggestedBuyPrice;
        public int suggestedMonthlyRent;
        public LaHomeRentTier[] rentTiers = new LaHomeRentTier[0];
        public LaHomeLotFootprint lotFootprint = new LaHomeLotFootprint();
        public GameObject prefab;
        public string prefabPath;
        public int lod0Triangles;
        public int lod1Triangles;
        public int lod2Triangles;
        public int interiorTriangles;
        public string[] neighborhoods = new string[0];
        public bool canBuy = true;
        public bool canRent = true;

        public int RentForNeighborhood(string neighborhoodId)
        {
            if (rentTiers != null)
            {
                for (int i = 0; i < rentTiers.Length; i++)
                {
                    LaHomeRentTier tier = rentTiers[i];
                    if (tier != null && tier.neighborhoodId == neighborhoodId)
                        return tier.monthlyRent;
                }
            }

            return suggestedMonthlyRent;
        }

        public int BuyPriceForNeighborhood(string neighborhoodId)
        {
            if (rentTiers != null)
            {
                for (int i = 0; i < rentTiers.Length; i++)
                {
                    LaHomeRentTier tier = rentTiers[i];
                    if (tier != null && tier.neighborhoodId == neighborhoodId)
                        return tier.suggestedBuyPrice;
                }
            }

            return suggestedBuyPrice;
        }
    }
}
