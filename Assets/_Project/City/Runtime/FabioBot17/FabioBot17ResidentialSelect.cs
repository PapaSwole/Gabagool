using System;
using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.City.FabioBot17
{
    /// <summary>
    /// Residential cell building-type selection. Gameplay archetypes stay unchanged.
    /// </summary>
    public static class FabioBot17ResidentialSelect
    {
        public const float MaxHouseHeight = 14.0f;
        public const float MinHouseSpan = 4.5f;
        public const float MaxHouseSpan = 48.0f;

        public enum Style
        {
            Skip = 0,
            SpanishColonial = 1,
            Midcentury = 2
        }

        static Dictionary<string, Style> _catalog;
        static bool _catalogTried;

        public static bool IsResidentialCell(string sceneName)
        {
            if (string.IsNullOrEmpty(sceneName))
                return false;
            return sceneName.StartsWith("Vegas_R00_Cell_", StringComparison.Ordinal)
                || sceneName.StartsWith("Vegas_R01_Cell_", StringComparison.Ordinal)
                || sceneName.StartsWith("Vegas_R02_Cell_", StringComparison.Ordinal)
                || sceneName.StartsWith("Fremont_Cell_", StringComparison.Ordinal);
        }

        public static bool IsProtected(string buildingName)
        {
            if (string.IsNullOrEmpty(buildingName))
                return true;
            string lower = buildingName.ToLowerInvariant();
            if (lower.Contains("parking"))
                return true;
            if (buildingName == "Bld_relation_18772105")
                return true;
            return false;
        }

        public static Style Pick(string buildingName, float width, float depth, float height, int seed)
        {
            if (IsProtected(buildingName))
                return Style.Skip;

            EnsureCatalog();
            if (_catalog != null)
            {
                Style catalogStyle;
                if (_catalog.TryGetValue(buildingName, out catalogStyle))
                    return catalogStyle;
                return Style.Skip;
            }

            if (height > MaxHouseHeight || height < 2.8f)
                return Style.Skip;
            if (Mathf.Min(width, depth) < MinHouseSpan || Mathf.Max(width, depth) > MaxHouseSpan)
                return Style.Skip;

            int stories = StoriesFromHeight(height);
            bool ranch = stories <= 1 && Mathf.Max(width, depth) >= 13f && Mathf.Min(width, depth) >= 7.5f;
            int roll = Math.Abs(seed) % 100;
            if (ranch && roll < 58)
                return Style.Midcentury;
            if (roll < 32)
                return Style.Midcentury;
            return Style.SpanishColonial;
        }

        public static int StoriesFromHeight(float height)
        {
            return Math.Max(1, (int)Math.Round(height / 3.4f));
        }

        static void EnsureCatalog()
        {
            if (_catalogTried)
                return;
            _catalogTried = true;
            TextAsset asset = Resources.Load<TextAsset>("FabioBot17Residential/residential_catalog");
            if (asset == null || string.IsNullOrEmpty(asset.text))
                return;
            CatalogRoot root = JsonUtility.FromJson<CatalogRoot>(asset.text);
            if (root == null || root.buildings == null)
                return;
            _catalog = new Dictionary<string, Style>(root.buildings.Length);
            for (int i = 0; i < root.buildings.Length; i++)
            {
                CatalogRow row = root.buildings[i];
                if (row == null || string.IsNullOrEmpty(row.sceneName))
                    continue;
                _catalog[row.sceneName] = ParseStyle(row.style);
            }
        }

        static Style ParseStyle(string style)
        {
            if (style == "midcentury")
                return Style.Midcentury;
            if (style == "spanish_colonial")
                return Style.SpanishColonial;
            return Style.Skip;
        }

        [Serializable]
        class CatalogRoot
        {
            public CatalogRow[] buildings;
        }

        [Serializable]
        class CatalogRow
        {
            public string sceneName;
            public string style;
        }
    }
}
