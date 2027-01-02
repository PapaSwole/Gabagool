using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Per-instance seeded dressing. The storefront slot seed picks one of at
    /// least three look sets, then toggles clutter, signage, and wear so
    /// repeated kits do not read as clones.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorLookRandomizer : MonoBehaviour
    {
        public GameObject[] lookSets;
        public GameObject[] clutter;
        public Renderer[] tintRenderers;
        public int appliedSeed;
        public int appliedLook;

        public void Apply(int seed)
        {
            appliedSeed = seed;
            int lookCount = lookSets != null ? lookSets.Length : 0;
            appliedLook = lookCount > 0 ? Abs(seed) % lookCount : 0;

            if (lookSets != null)
            {
                for (int i = 0; i < lookSets.Length; i++)
                {
                    if (lookSets[i] != null)
                        lookSets[i].SetActive(i == appliedLook);
                }
            }

            if (clutter != null)
            {
                for (int i = 0; i < clutter.Length; i++)
                {
                    if (clutter[i] == null)
                        continue;
                    int hash = Hash(seed, i + 17);
                    clutter[i].SetActive((hash % 3) != 0);
                    float yaw = ((hash % 21) - 10) * 1.5f;
                    clutter[i].transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
                }
            }

            if (tintRenderers != null)
            {
                float wear = 0.82f + (Abs(Hash(seed, 91)) % 18) * 0.01f;
                var block = new MaterialPropertyBlock();
                Color tint = new Color(wear, wear * 0.98f, wear * 0.94f, 1f);
                for (int i = 0; i < tintRenderers.Length; i++)
                {
                    Renderer renderer = tintRenderers[i];
                    if (renderer == null)
                        continue;
                    renderer.GetPropertyBlock(block);
                    block.SetColor("_BaseColor", tint);
                    block.SetColor("_Color", tint);
                    renderer.SetPropertyBlock(block);
                }
            }
        }

        private static int Abs(int value)
        {
            return value == int.MinValue ? int.MaxValue : (value < 0 ? -value : value);
        }

        private static int Hash(int seed, int salt)
        {
            unchecked
            {
                int h = seed * 73856093 ^ salt * 19349663;
                h ^= h >> 13;
                return h;
            }
        }
    }
}
