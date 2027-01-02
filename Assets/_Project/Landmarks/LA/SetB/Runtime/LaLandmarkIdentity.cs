using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB
{
    /// <summary>
    /// Placement identity written onto each Set B landmark root.
    /// Pivot is ground center. Local +Z is the documented heading axis.
    /// </summary>
    public sealed class LaLandmarkIdentity : MonoBehaviour
    {
        public string landmarkId;
        public string displayName;
        public double latitude;
        public double longitude;
        public float headingDeg;
        public Vector2 footprintMeters;
        public float heightMeters;
    }
}
