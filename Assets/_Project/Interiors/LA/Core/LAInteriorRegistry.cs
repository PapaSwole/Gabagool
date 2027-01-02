using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Interiors.LA
{
    [CreateAssetMenu(menuName = "Gabagool/LA Interiors/Registry", fileName = "LAInteriorRegistry")]
    public class LAInteriorRegistry : ScriptableObject
    {
        public const string AssetPath = "Assets/_Project/Interiors/LA/Core/LAInteriorRegistry.asset";

        public List<LAInteriorKit> kits = new List<LAInteriorKit>();

        private static LAInteriorRegistry s_cached;

        public static LAInteriorRegistry Active
        {
            get { return s_cached; }
            set { s_cached = value; }
        }

        public static LAInteriorRegistry LoadDefault()
        {
            if (s_cached != null)
                return s_cached;

            s_cached = Resources.Load<LAInteriorRegistry>("LAInteriorRegistry");
            if (s_cached == null)
            {
                LAInteriorRegistry[] found = Resources.FindObjectsOfTypeAll<LAInteriorRegistry>();
                if (found != null && found.Length > 0)
                    s_cached = found[0];
            }

            return s_cached;
        }

        /// <summary>
        /// Picks the largest kit of <paramref name="c"/> whose footprint fits
        /// <paramref name="availableFootprint"/>. Ties break by variantId, then
        /// a deterministic index from <paramref name="seed"/>.
        /// </summary>
        public LAInteriorKit Pick(LAInteriorCategory c, Vector3 availableFootprint, int seed)
        {
            if (kits == null || kits.Count == 0)
                return null;

            LAInteriorSize? bestSize = null;
            for (int i = 0; i < kits.Count; i++)
            {
                LAInteriorKit kit = kits[i];
                if (kit == null || kit.category != c || kit.prefab == null)
                    continue;
                if (!LAInteriorMetrics.Fits(kit.footprint, availableFootprint))
                    continue;
                if (bestSize == null || kit.size > bestSize.Value)
                    bestSize = kit.size;
            }

            if (bestSize == null)
                return null;

            var matches = new List<LAInteriorKit>();
            for (int i = 0; i < kits.Count; i++)
            {
                LAInteriorKit kit = kits[i];
                if (kit == null || kit.category != c || kit.prefab == null)
                    continue;
                if (kit.size != bestSize.Value)
                    continue;
                if (!LAInteriorMetrics.Fits(kit.footprint, availableFootprint))
                    continue;
                matches.Add(kit);
            }

            if (matches.Count == 0)
                return null;

            matches.Sort(CompareKits);
            int index = seed % matches.Count;
            if (index < 0)
                index += matches.Count;
            return matches[index];
        }

        private static int CompareKits(LAInteriorKit a, LAInteriorKit b)
        {
            string av = a != null && a.variantId != null ? a.variantId : string.Empty;
            string bv = b != null && b.variantId != null ? b.variantId : string.Empty;
            int cmp = string.CompareOrdinal(av, bv);
            if (cmp != 0)
                return cmp;
            string an = a != null ? a.name : string.Empty;
            string bn = b != null ? b.name : string.Empty;
            return string.CompareOrdinal(an, bn);
        }
    }
}
