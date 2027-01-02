using UnityEngine;

namespace Gabagool.Landmarks.LA.SetA
{
    /// <summary>
    /// Placement metadata baked onto each Set A landmark prefab.
    /// </summary>
    public sealed class LaLandmarkMarker : MonoBehaviour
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
