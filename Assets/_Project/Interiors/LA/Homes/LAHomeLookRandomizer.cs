using UnityEngine;

namespace Gabagool.Interiors.LA.Homes
{
    /// <summary>
    /// Picks one of three dressed looks from LAStorefrontInteriorSlot.seed.
    /// Falls back to a stable position hash when the kit is placed without a slot.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAHomeLookRandomizer : MonoBehaviour
    {
        public GameObject[] looks = new GameObject[0];
        public Renderer[] tintTargets = new Renderer[0];
        public int fallbackSeed;

        private void Awake()
        {
            Apply(ResolveSeed());
        }

        public int ResolveSeed()
        {
            LAStorefrontInteriorSlot slot = GetComponentInParent<LAStorefrontInteriorSlot>();
            if (slot != null)
                return slot.seed;
            if (fallbackSeed != 0)
                return fallbackSeed;

            Vector3 p = transform.position;
            int x = Mathf.RoundToInt(p.x * 10f);
            int z = Mathf.RoundToInt(p.z * 10f);
            return x * 73856093 ^ z * 19349663 ^ name.GetHashCode();
        }

        public void Apply(int seed)
        {
            if (looks != null && looks.Length > 0)
            {
                int pick = Mathf.Abs(seed) % looks.Length;
                for (int i = 0; i < looks.Length; i++)
                {
                    if (looks[i] != null)
                        looks[i].SetActive(i == pick);
                }
            }

            if (tintTargets == null)
                return;

            float wear = ((seed >> 4) & 255) / 255f;
            Color tint = Color.Lerp(new Color(1f, 0.98f, 0.94f), new Color(0.86f, 0.80f, 0.72f), wear * 0.45f);
            var block = new MaterialPropertyBlock();
            for (int i = 0; i < tintTargets.Length; i++)
            {
                Renderer renderer = tintTargets[i];
                if (renderer == null)
                    continue;
                renderer.GetPropertyBlock(block);
                block.SetColor("_BaseColor", tint);
                renderer.SetPropertyBlock(block);
            }
        }
    }
}
