using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB
{
    /// <summary>
    /// Local-space XZ polygon of the landmark volume that must stay off roads.
    /// Points are meters relative to the ground-center pivot, before heading yaw.
    /// </summary>
    public sealed class LaClearFootprint : MonoBehaviour
    {
        public Vector2[] localPolygonXZ;
        public float roadClearanceMeters = 2f;
    }
}
