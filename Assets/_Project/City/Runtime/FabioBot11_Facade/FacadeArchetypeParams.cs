using System;
using UnityEngine;

namespace Gabagool.City
{
    /// <summary>
    /// Per-archetype facade numbers. Archetype bots can copy a preset and
    /// override fields, then pass the result to FacadeModuleSystem.Apply.
    /// Distances are meters.
    /// </summary>
    [Serializable]
    public class FacadeArchetypeParams
    {
        public string archetype = "solid";
        public float floorHeight = 3.4f;
        public float windowWidth = 1.15f;
        public float windowHeight = 1.55f;
        public float windowSill = 0.9f;
        public float windowGap = 0.72f;
        public float recessDepth = 0.16f;
        public float frameThickness = 0.07f;
        public float sillDepth = 0.12f;
        public float sillHeight = 0.07f;
        public float ledgeDepth = 0.14f;
        public float ledgeHeight = 0.12f;
        public float corniceOverhang = 0.22f;
        public float corniceHeight = 0.2f;
        public float parapetHeight = 0.55f;
        public float storefrontRecess = 0.42f;
        public float storefrontHeight = 2.55f;
        public float storefrontBulkhead = 0.38f;
        public int maxColsLod0 = 12;
        public int maxColsLod1 = 8;
        public int maxColsLod2 = 4;
        public int maxRowsLod0 = 28;
        public bool hasStorefront = true;
        public bool punchedWindows = true;
        public bool curtainWall;

        public FacadeArchetypeParams Clone()
        {
            return (FacadeArchetypeParams)MemberwiseClone();
        }

        public static FacadeArchetypeParams For(string archetype)
        {
            string key = string.IsNullOrEmpty(archetype) ? "solid" : archetype.Trim().ToLowerInvariant();
            switch (key)
            {
                case "commercial":
                    return new FacadeArchetypeParams
                    {
                        archetype = "commercial",
                        floorHeight = 3.5f,
                        windowWidth = 1.2f,
                        windowHeight = 1.6f,
                        recessDepth = 0.18f,
                        ledgeDepth = 0.16f,
                        corniceOverhang = 0.24f,
                        storefrontRecess = 0.45f,
                        hasStorefront = true
                    };
                case "tower":
                    return new FacadeArchetypeParams
                    {
                        archetype = "tower",
                        floorHeight = 3.6f,
                        windowWidth = 1.55f,
                        windowHeight = 2.05f,
                        windowSill = 0.7f,
                        windowGap = 0.28f,
                        recessDepth = 0.1f,
                        frameThickness = 0.05f,
                        ledgeDepth = 0.18f,
                        ledgeHeight = 0.16f,
                        corniceOverhang = 0.16f,
                        corniceHeight = 0.18f,
                        parapetHeight = 0.7f,
                        storefrontRecess = 0.38f,
                        storefrontHeight = 2.7f,
                        maxColsLod0 = 14,
                        hasStorefront = true,
                        curtainWall = true
                    };
                case "resort":
                    return new FacadeArchetypeParams
                    {
                        archetype = "resort",
                        floorHeight = 3.7f,
                        windowWidth = 1.4f,
                        windowHeight = 1.8f,
                        recessDepth = 0.2f,
                        ledgeDepth = 0.2f,
                        corniceOverhang = 0.32f,
                        corniceHeight = 0.28f,
                        parapetHeight = 0.75f,
                        storefrontRecess = 0.5f,
                        storefrontHeight = 2.8f,
                        maxColsLod0 = 14,
                        hasStorefront = true
                    };
                case "residential":
                    return new FacadeArchetypeParams
                    {
                        archetype = "residential",
                        floorHeight = 3.15f,
                        windowWidth = 1.05f,
                        windowHeight = 1.35f,
                        windowSill = 0.95f,
                        windowGap = 0.85f,
                        recessDepth = 0.14f,
                        ledgeDepth = 0.1f,
                        corniceOverhang = 0.28f,
                        corniceHeight = 0.16f,
                        parapetHeight = 0.28f,
                        hasStorefront = false,
                        maxColsLod0 = 8
                    };
                case "downtown_deco":
                    return new FacadeArchetypeParams
                    {
                        archetype = "downtown_deco",
                        floorHeight = 3.55f,
                        windowWidth = 1.25f,
                        windowHeight = 1.85f,
                        windowSill = 0.85f,
                        recessDepth = 0.22f,
                        frameThickness = 0.09f,
                        ledgeDepth = 0.2f,
                        ledgeHeight = 0.16f,
                        corniceOverhang = 0.36f,
                        corniceHeight = 0.32f,
                        parapetHeight = 0.85f,
                        storefrontRecess = 0.48f,
                        hasStorefront = true
                    };
                case "downtown_glass_tower":
                    return new FacadeArchetypeParams
                    {
                        archetype = "downtown_glass_tower",
                        floorHeight = 3.65f,
                        windowWidth = 1.7f,
                        windowHeight = 2.2f,
                        windowSill = 0.55f,
                        windowGap = 0.18f,
                        recessDepth = 0.08f,
                        frameThickness = 0.045f,
                        ledgeDepth = 0.16f,
                        corniceOverhang = 0.12f,
                        parapetHeight = 0.65f,
                        storefrontRecess = 0.35f,
                        curtainWall = true,
                        hasStorefront = true,
                        maxColsLod0 = 16
                    };
                case "strip_mall":
                    return new FacadeArchetypeParams
                    {
                        archetype = "strip_mall",
                        floorHeight = 3.4f,
                        windowWidth = 1.3f,
                        windowHeight = 1.45f,
                        recessDepth = 0.16f,
                        ledgeDepth = 0.18f,
                        corniceOverhang = 0.2f,
                        storefrontRecess = 0.55f,
                        storefrontHeight = 2.65f,
                        storefrontBulkhead = 0.42f,
                        hasStorefront = true,
                        maxColsLod0 = 10
                    };
                case "spanish_colonial":
                    return new FacadeArchetypeParams
                    {
                        archetype = "spanish_colonial",
                        floorHeight = 3.2f,
                        windowWidth = 0.95f,
                        windowHeight = 1.4f,
                        windowSill = 1f,
                        windowGap = 0.95f,
                        recessDepth = 0.2f,
                        frameThickness = 0.08f,
                        ledgeDepth = 0.08f,
                        corniceOverhang = 0.3f,
                        corniceHeight = 0.14f,
                        parapetHeight = 0.22f,
                        hasStorefront = false,
                        maxColsLod0 = 7
                    };
                case "midcentury":
                    return new FacadeArchetypeParams
                    {
                        archetype = "midcentury",
                        floorHeight = 3.05f,
                        windowWidth = 1.8f,
                        windowHeight = 1.7f,
                        windowSill = 0.75f,
                        windowGap = 0.4f,
                        recessDepth = 0.12f,
                        frameThickness = 0.04f,
                        ledgeDepth = 0.26f,
                        ledgeHeight = 0.1f,
                        corniceOverhang = 0.34f,
                        corniceHeight = 0.12f,
                        parapetHeight = 0.18f,
                        hasStorefront = false,
                        maxColsLod0 = 8
                    };
                default:
                    return new FacadeArchetypeParams
                    {
                        archetype = "solid",
                        floorHeight = 3.3f,
                        windowWidth = 1.1f,
                        windowHeight = 1.4f,
                        recessDepth = 0.12f,
                        ledgeDepth = 0.12f,
                        corniceOverhang = 0.18f,
                        hasStorefront = false
                    };
            }
        }

        public static string Infer(bool enterable, float height, bool hasUpperFacade)
        {
            if (enterable && (hasUpperFacade || height >= 40f))
                return height >= 40f ? "tower" : "resort";
            if (enterable)
                return height >= 20f ? "resort" : "commercial";
            if (height >= 28f)
                return "tower";
            if (height >= 12f)
                return "solid";
            return "residential";
        }
    }

    public struct FacadeBuildingSpec
    {
        public string id;
        public float width;
        public float depth;
        public float height;
        public int stories;
        public bool enterable;
        public string archetype;
        public float doorWidth;
        public float doorHeight;
    }
}
