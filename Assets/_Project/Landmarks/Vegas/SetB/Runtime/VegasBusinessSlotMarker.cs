using UnityEngine;

namespace Gabagool.Landmarks.Vegas.SetB
{
    /// <summary>
    /// Hook for casino, hotel, or retail slots. Kota can attach BusinessProperty
    /// or a casino component here. This marker has no gameplay logic.
    /// </summary>
    public sealed class VegasBusinessSlotMarker : MonoBehaviour
    {
        public string slotId;
        public string displayName;
        public string landmarkId;
        public string slotKind = "casino";
        public bool leasable = true;
        public bool purchasable = true;
        public Transform doorway;
        public Transform registerPoint;
    }
}
