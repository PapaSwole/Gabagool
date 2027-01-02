using UnityEngine;
using Gabagool.Interiors.LA;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Applies one of three dressed looks from the storefront seed so repeated
    /// kits do not read as clones. Looks live as children named Look_0..Look_2.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorSeedDresser : MonoBehaviour
    {
        public int lookCount = 3;

        private void Start()
        {
            Apply(FindSeed());
        }

        public void Apply(int seed)
        {
            int count = Mathf.Max(1, lookCount);
            int look = seed % count;
            if (look < 0)
                look += count;

            for (int i = 0; i < count; i++)
            {
                Transform child = transform.Find("Look_" + i);
                if (child != null)
                    child.gameObject.SetActive(i == look);
            }

            Transform card = transform.Find("WindowCard");
            if (card != null)
                card.gameObject.SetActive(false);
        }

        private int FindSeed()
        {
            LAStorefrontInteriorSlot slot = GetComponentInParent<LAStorefrontInteriorSlot>();
            if (slot != null)
                return slot.seed;
            return Mathf.Abs(transform.position.GetHashCode());
        }
    }
}
