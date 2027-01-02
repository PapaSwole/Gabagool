using UnityEngine;

namespace Gabagool.City
{
    /// <summary>
    /// Roof hook for PR #49. FacadeModuleSystem calls
    /// RooftopPropPlacer.PlaceOnRoof on this transform when the rooftop
    /// dresser has not already placed props for the building.
    /// </summary>
    public class RoofAnchor : MonoBehaviour
    {
        public float width;
        public float depth;
        public float height;
        public string archetype;
        public bool enterable;
        public string buildingId;
    }
}
