using UnityEngine;

namespace Gabagool.Homes.LA
{
    /// <summary>
    /// Per-prefab hook for placement and the property system. Front door faces
    /// local -Z; pivot is the lot center at ground level (Y = 0).
    /// </summary>
    [DisallowMultipleComponent]
    public class LaHomeInstance : MonoBehaviour
    {
        public LaHomeDefinition definition;
        public string homeId;
        public LaHomeStyle style;
        public LaHomeKind kind;
        public int bedrooms;
        public int bathrooms;
        public float squareMeters;
        public int suggestedBuyPrice;
        public int suggestedMonthlyRent;
        public string neighborhoodId;
        public Transform entryMarker;
        public LaHomeEntryMarker entry;
        public Transform lotFootprintMarker;
        public LaHomeLotMarker lot;
        public Transform interiorRoot;
        public Vector2 lotSizeMeters = new Vector2(16f, 22f);
        public float doorWidthMeters = LaHomeIds.FrontDoorWidthMeters;
        public float ceilingHeightMeters = LaHomeIds.TypicalCeilingMeters;
        public bool canBuy = true;
        public bool canRent = true;
        public LaHomeRentTier[] rentTiers = new LaHomeRentTier[0];

        public Vector3 EntryWorldPosition =>
            entry != null ? entry.ThresholdPosition :
            entryMarker != null ? entryMarker.position : transform.position;

        public Quaternion EntryWorldRotation =>
            entry != null ? entry.transform.rotation :
            entryMarker != null ? entryMarker.rotation : transform.rotation;

        public Bounds LotWorldBounds
        {
            get
            {
                Vector3 size = new Vector3(lotSizeMeters.x, 8f, lotSizeMeters.y);
                return new Bounds(transform.position + Vector3.up * 4f, size);
            }
        }

        public int RentForNeighborhood(string id)
        {
            if (definition != null)
                return definition.RentForNeighborhood(id);
            if (rentTiers != null)
            {
                for (int i = 0; i < rentTiers.Length; i++)
                {
                    if (rentTiers[i] != null && rentTiers[i].neighborhoodId == id)
                        return rentTiers[i].monthlyRent;
                }
            }

            return suggestedMonthlyRent;
        }

        public void ApplyNeighborhood(string id)
        {
            neighborhoodId = id;
            if (definition == null)
                return;
            suggestedBuyPrice = definition.BuyPriceForNeighborhood(id);
            suggestedMonthlyRent = definition.RentForNeighborhood(id);
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(0.2f, 0.7f, 1f, 0.35f);
            Vector3 size = new Vector3(lotSizeMeters.x, 0.05f, lotSizeMeters.y);
            Gizmos.matrix = transform.localToWorldMatrix;
            Gizmos.DrawCube(Vector3.zero, size);
            Gizmos.color = Color.cyan;
            if (entryMarker != null)
            {
                Gizmos.matrix = Matrix4x4.identity;
                Gizmos.DrawSphere(entryMarker.position, 0.18f);
                Gizmos.DrawLine(entryMarker.position, entryMarker.position + entryMarker.forward * 1.2f);
            }
        }
    }
}
