using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB
{
    /// <summary>
    /// Hook point for the business system. Kota can attach BusinessProperty
    /// (or a later lease/buy component) to this object or its parent.
    /// This marker holds no gameplay, networking, or economy logic.
    /// </summary>
    public sealed class LaBusinessSlotMarker : MonoBehaviour
    {
        public string slotId;
        public string displayName;
        public string landmarkId;
        public bool leasable = true;
        public bool purchasable = true;
        public Transform doorway;
        public Transform registerPoint;
        public Vector3 interiorSize = new Vector3(8f, 4f, 10f);
    }
}
