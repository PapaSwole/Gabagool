using UnityEngine;

namespace Gabagool.City.FabioBot16
{
    /// <summary>
    /// Runtime building-type selection for commercial strip malls.
    /// Mirrors Tools/CityPipeline/fabio_bot_16/select_commercial_strip.py.
    /// Downtown / Fremont and the Strip casino corridor stay on their own looks.
    /// </summary>
    public static class CommercialStripSelector
    {
        public const string VisualArchetype = "commercial_strip";
        public const float DoorWidth = 2.4f;
        public const float DoorHeight = 2.8f;
        public const float DowntownRadius = 800f;
        public const float StripCorridorZMax = -1400f;
        public const float MaxHeight = 12f;
        public const float MinHeight = 3f;
        public const float MinSpan = 8f;

        public static bool IsVegasCell(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && sceneName.StartsWith("Vegas_R") && sceneName.Contains("_Cell_");
        }

        public static bool IsDowntown(Vector3 worldPos)
        {
            return Mathf.Sqrt(worldPos.x * worldPos.x + worldPos.z * worldPos.z) < DowntownRadius;
        }

        public static bool IsStripCorridor(Vector3 worldPos)
        {
            if (worldPos.z > StripCorridorZMax)
                return false;
            return worldPos.x < -1800f && Mathf.Abs(worldPos.x + 2700f) < 420f;
        }

        public static bool LooksLikeStripMall(Transform building, Bounds localBounds)
        {
            if (building == null)
                return false;
            if (building.Find("Doorway") == null)
                return false;
            Vector3 pos = building.position;
            if (IsDowntown(pos) || IsStripCorridor(pos))
                return false;
            float height = Mathf.Max(localBounds.size.y, 0.1f);
            if (height < MinHeight || height > MaxHeight)
                return false;
            float span = Mathf.Max(localBounds.size.x, localBounds.size.z);
            return span >= MinSpan;
        }

        public static bool ShouldDress(Transform building, Bounds localBounds, out CommercialStripCatalog.Entry entry)
        {
            entry = null;
            if (building == null)
                return false;
            string id = CommercialStripCatalog.IdFromBuildingName(building.name);
            if (CommercialStripCatalog.TryGetNear(id, building.position, out entry))
                return true;
            if (LooksLikeStripMall(building, localBounds))
            {
                entry = new CommercialStripCatalog.Entry
                {
                    id = id,
                    x = building.position.x,
                    z = building.position.z,
                    yaw = building.eulerAngles.y,
                    w = Mathf.Max(4f, localBounds.size.x),
                    d = Mathf.Max(4f, localBounds.size.z),
                    h = Mathf.Max(MinHeight, localBounds.size.y),
                    s = localBounds.size.y >= 5.4f ? 2 : 1,
                    seed = StableHash(building.name),
                    street = 1
                };
                return true;
            }
            return false;
        }

        public static int StableHash(string s)
        {
            unchecked
            {
                int h = (int)2166136261;
                if (s != null)
                {
                    for (int i = 0; i < s.Length; i++)
                    {
                        h ^= s[i];
                        h *= 16777619;
                    }
                }
                return h;
            }
        }
    }
}
