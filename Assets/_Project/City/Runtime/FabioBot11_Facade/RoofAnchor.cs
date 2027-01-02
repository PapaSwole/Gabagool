using UnityEngine;

namespace Gabagool.City
{
    /// <summary>
    /// Empty roof hook for the rooftop-props bot. This slice does not spawn
    /// HVAC, exhaust vents, water towers, or other roof clutter.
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
