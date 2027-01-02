using System;
using System.Collections.Generic;

namespace Gabagool.City.FabioBot15
{
    /// <summary>
    /// Downtown Ring 0 building-type selection. Gameplay archetypes stay unchanged.
    /// </summary>
    public static class FabioBot15DowntownSelect
    {
        public const string HallSceneName = "Bld_relation_18772105";
        public const float MinDecoHeight = 7.0f;
        public const float TowerHeight = 28.0f;

        public enum Style
        {
            Skip = 0,
            DecoMidrise = 1,
            GlassTower = 2
        }

        static readonly HashSet<string> ProtectedIds = new HashSet<string>
        {
            "Bld_relation_18772105",
            "Bld_way_206151453",
            "Bld_way_316174415",
            "Bld_way_316174413",
            "Bld_way_316174408",
            "Bld_way_544016653",
            "Bld_way_206291994",
            "Bld_way_206291995",
            "Bld_way_699874292",
            "Bld_way_257865725",
            "Bld_way_316174410",
            "Bld_way_902340300",
            "Bld_way_204346639",
            "Bld_way_227014225",
            "Bld_ms_ms_023013100.csv_301",
            "Bld_way_33967431",
            "Bld_way_132157010",
            "Bld_way_544016661",
            "Bld_way_206128520",
            "Bld_way_106228873",
            "Bld_relation_7774302",
            "Bld_way_106086432",
            "Bld_way_204714494",
            "Bld_way_204714499",
            "Bld_way_207127674",
            "Bld_way_544016654"
        };

        public static bool IsDowntownCell(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && sceneName.StartsWith("Vegas_R00_Cell_", StringComparison.Ordinal);
        }

        public static bool IsProtected(string buildingName)
        {
            if (string.IsNullOrEmpty(buildingName))
                return true;
            if (ProtectedIds.Contains(buildingName))
                return true;
            string lower = buildingName.ToLowerInvariant();
            if (lower.Contains("parking"))
                return true;
            return false;
        }

        public static Style Pick(string buildingName, float height, int storiesHint)
        {
            if (IsProtected(buildingName))
                return Style.Skip;
            if (height >= TowerHeight || storiesHint >= 8)
                return Style.GlassTower;
            if (height >= MinDecoHeight || storiesHint >= 3)
                return Style.DecoMidrise;
            return Style.Skip;
        }

        public static int StoriesFromHeight(float height)
        {
            return Math.Max(1, (int)Math.Round(height / 3.4f));
        }
    }
}
