using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Shared snap and clearance numbers for every LA interior kit.
    /// City storefront door anchors must match the doorway opening.
    /// </summary>
    public static class LAInteriorMetrics
    {
        public const float DoorWidth = 2.4f;
        public const float DoorHeight = 2.8f;
        public const float ClearZoneDepth = 1.5f;
        public const float ClearZoneWidth = 2.4f;
        public const float WalkPathWidth = 1.2f;
        public const float CeilingHeight = 3.6f;
        public const float LoftCeilingHeight = 7.2f;

        public static readonly Vector2 OpeningSize = new Vector2(DoorWidth, DoorHeight);

        public static Vector3 Footprint(LAInteriorSize size, bool lofted)
        {
            float height = lofted ? LoftCeilingHeight : CeilingHeight;
            switch (size)
            {
                case LAInteriorSize.S: return new Vector3(6f, height, 8f);
                case LAInteriorSize.M: return new Vector3(10f, height, 14f);
                default: return new Vector3(16f, height, 24f);
            }
        }

        public static bool Fits(Vector3 kitFootprint, Vector3 availableFootprint)
        {
            float availX = Mathf.Abs(availableFootprint.x);
            float availZ = Mathf.Abs(availableFootprint.z);
            float kitX = Mathf.Abs(kitFootprint.x);
            float kitZ = Mathf.Abs(kitFootprint.z);
            bool aligned = kitX <= availX + 0.001f && kitZ <= availZ + 0.001f;
            bool swapped = kitX <= availZ + 0.001f && kitZ <= availX + 0.001f;
            return aligned || swapped;
        }
    }
}
