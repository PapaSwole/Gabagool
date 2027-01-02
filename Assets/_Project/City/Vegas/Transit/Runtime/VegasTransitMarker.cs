using UnityEngine;

namespace Gabagool.City.Vegas.Transit
{
    /// <summary>
    /// Placement metadata baked onto each Vegas transit prefab.
    /// headingDeg is Unity yaw and the compass heading of local +Z.
    /// </summary>
    public sealed class VegasTransitMarker : MonoBehaviour
    {
        public string id;
        public string displayName;
        public double lat;
        public double lon;
        public float headingDeg;
        public float heightM;
        public Vector2 footprintM;
    }
}
