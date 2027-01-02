using UnityEngine;

namespace Gabagool.Landmarks.Vegas.SetB
{
    public sealed class VegasLandmarkIdentity : MonoBehaviour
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
