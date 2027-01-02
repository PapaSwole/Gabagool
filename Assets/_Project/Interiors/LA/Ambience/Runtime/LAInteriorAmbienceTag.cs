using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Optional local tag so ambience can dress a kit even before Core
    /// ownership data is readable. Kit squads do not need to add this;
    /// the auto-placer and runtime bootstrap infer category from Core.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorAmbienceTag : MonoBehaviour
    {
        public string categoryName = "Retail";
        public string sizeName = "M";
        public Vector3 footprint = new Vector3(10f, 3.6f, 14f);
        public int seed;
    }
}
