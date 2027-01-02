using Gabagool.Homes.LA;
using UnityEngine;

namespace Gabagool.Homes.Vegas.SetA
{
    /// <summary>
    /// Per-prefab Vegas home hook. Entry, lot, tint, and interior culling come
    /// from LA Core components on the same prefab.
    /// </summary>
    [DisallowMultipleComponent]
    public class VegasHomeInstance : MonoBehaviour
    {
        public VegasHomeDefinition definition;
        public string homeId;
        public VegasHomeStyle style;
        public int bedrooms;
        public int bathrooms;
        public float squareMeters;
        public int suggestedBuyPrice;
        public int suggestedMonthlyRent;
        public string areaId;
        public LaHomeEntryMarker entry;
        public LaHomeLotMarker lot;
        public LaHomeInteriorCuller interiorCuller;
        public LaHomeTint tint;
        public bool canBuy = true;
        public bool canRent = true;
        public VegasHomeRentTier[] rentTiers = new VegasHomeRentTier[0];

        public Vector3 EntryWorldPosition =>
            entry != null ? entry.ThresholdPosition : transform.position;

        public int RentForArea(string id)
        {
            if (definition != null)
                return definition.RentForArea(id);
            if (rentTiers != null)
            {
                for (int i = 0; i < rentTiers.Length; i++)
                {
                    if (rentTiers[i] != null && rentTiers[i].areaId == id)
                        return rentTiers[i].monthlyRent;
                }
            }

            return suggestedMonthlyRent;
        }

        public void ApplyArea(string id)
        {
            areaId = id;
            if (definition == null)
                return;
            suggestedBuyPrice = definition.BuyPriceForArea(id);
            suggestedMonthlyRent = definition.RentForArea(id);
        }
    }
}
