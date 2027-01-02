using UnityEngine;

namespace Gabagool.Interiors.LA
{
    [CreateAssetMenu(menuName = "Gabagool/LA Interiors/Kit", fileName = "LAInteriorKit")]
    public class LAInteriorKit : ScriptableObject
    {
        public LAInteriorCategory category;
        public LAInteriorSize size;
        public string variantId;
        public GameObject prefab;
        public Vector3 footprint;
        public int defaultLeasePerDay;
        public int defaultPurchasePrice;
        public string[] mapMarkers;
    }
}
