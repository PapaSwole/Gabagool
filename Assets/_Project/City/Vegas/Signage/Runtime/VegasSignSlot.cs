using UnityEngine;

namespace Gabagool.City.Vegas.Signage
{
    /// <summary>
    /// Data hook for an ownable business sign. Gameplay can write ownerName later.
    /// </summary>
    public sealed class VegasSignSlot : MonoBehaviour
    {
        public string slotId;
        public string businessId;
        public string ownerName;
        public string defaultLabel;
        public string category;
        public bool ownable;

        public string DisplayLabel =>
            string.IsNullOrEmpty(ownerName) ? defaultLabel : ownerName;
    }
}
