using UnityEngine;
using Gabagool.City;

namespace Gabagool.Characters.Lod
{
    /// <summary>
    /// Crowd counts, LOD distances, and animation strides for each city quality tier.
    /// Cull distance prefers the live <see cref="CityRenderBudget.characterCullMeters"/>
    /// so character pop-out stays aligned with camera layer culling.
    /// </summary>
    public static class CrowdLodBudgets
    {
        public const float NearbyUniquenessMeters = 16f;
        public const float Lod2StartMeters = 60f;

        public static int Density(CityQualityTier tier)
        {
            switch (tier)
            {
                case CityQualityTier.Potato:
                    return 8;
                case CityQualityTier.Low:
                    return 14;
                case CityQualityTier.Medium:
                    return 22;
                default:
                    return 36;
            }
        }

        public static int MaxDensity(CityQualityTier tier)
        {
            switch (tier)
            {
                case CityQualityTier.Potato:
                    return 12;
                case CityQualityTier.Low:
                    return 20;
                case CityQualityTier.Medium:
                    return 32;
                default:
                    return 48;
            }
        }

        public static float Lod0EndMeters(CityQualityTier tier)
        {
            switch (tier)
            {
                case CityQualityTier.Potato:
                    return 12f;
                case CityQualityTier.Low:
                    return 18f;
                case CityQualityTier.Medium:
                    return 24f;
                default:
                    return 30f;
            }
        }

        public static float Lod1EndMeters(CityQualityTier tier)
        {
            switch (tier)
            {
                case CityQualityTier.Potato:
                    return 28f;
                case CityQualityTier.Low:
                    return 42f;
                case CityQualityTier.Medium:
                    return 52f;
                default:
                    return Lod2StartMeters;
            }
        }

        public static float DefaultCullMeters(CityQualityTier tier)
        {
            switch (tier)
            {
                case CityQualityTier.Potato:
                    return 70f;
                case CityQualityTier.Low:
                    return 110f;
                case CityQualityTier.Medium:
                    return 150f;
                default:
                    return 180f;
            }
        }

        public static float CullMeters(CityQualityTier tier)
        {
            CityRenderBudget budget = Object.FindAnyObjectByType<CityRenderBudget>();
            if (budget != null && budget.characterCullMeters > 1f)
                return budget.characterCullMeters;
            return DefaultCullMeters(tier);
        }

        public static int AnimStride(CityQualityTier tier, int lod)
        {
            if (lod <= 0)
                return 1;
            if (lod >= 2)
                return 0;

            switch (tier)
            {
                case CityQualityTier.Potato:
                    return 4;
                case CityQualityTier.Low:
                    return 3;
                case CityQualityTier.Medium:
                    return 2;
                default:
                    return 2;
            }
        }

        public static bool CastShadows(CityQualityTier tier, int lod)
        {
            if (lod >= 2)
                return false;
            if (lod == 1 && (tier == CityQualityTier.Potato || tier == CityQualityTier.Low))
                return false;
            return lod == 0 || tier == CityQualityTier.High;
        }

        public static CityQualityTier ResolveTier()
        {
            CityQualityTier saved = CityQualityPresets.LoadSaved();
            CityQualityTier current = CityQualityPresets.Current;
            if (current == CityQualityTier.High && saved != CityQualityTier.High)
                return saved;
            return current;
        }
    }
}
