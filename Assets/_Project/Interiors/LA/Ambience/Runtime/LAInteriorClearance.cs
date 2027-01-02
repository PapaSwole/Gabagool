using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Door clear zones and walk-path tests used by the auto-placer and the
    /// runtime fallback. Staff points must never sit in these volumes.
    /// </summary>
    public static class LAInteriorClearance
    {
        public const float DoorWidth = LAInteriorMetrics.DoorWidth;
        public const float DoorHeight = LAInteriorMetrics.DoorHeight;
        public const float ClearDepth = LAInteriorMetrics.ClearZoneDepth;
        public const float ClearWidth = LAInteriorMetrics.ClearZoneWidth;
        public const float WalkWidth = LAInteriorMetrics.WalkPathWidth;
        public const float BodyRadius = 0.38f;
        public const float CeilingHeight = LAInteriorMetrics.CeilingHeight;

        public struct DoorFrame
        {
            public Vector3 position;
            public Vector3 inward;
            public Vector3 right;
            public bool isMain;
        }

        public struct Volume
        {
            public Vector3 origin;
            public Vector3 inward;
            public Vector3 right;
            public float depth;
            public float halfWidth;
        }

        public static List<DoorFrame> CollectDoors(Transform kitRoot)
        {
            var doors = new List<DoorFrame>(4);
            if (kitRoot == null)
                return doors;

            LAInteriorCoreBridge.CollectDoorFrames(kitRoot, doors);
            if (doors.Count == 0)
            {
                doors.Add(new DoorFrame
                {
                    position = kitRoot.position,
                    inward = Flatten(kitRoot.forward),
                    right = Flatten(kitRoot.right),
                    isMain = true
                });
            }

            return doors;
        }

        public static List<Volume> BuildForbidden(Transform kitRoot, Bounds floorBounds)
        {
            var volumes = new List<Volume>(16);
            List<DoorFrame> doors = CollectDoors(kitRoot);
            Vector3 roomCenter = floorBounds.center;
            roomCenter.y = kitRoot != null ? kitRoot.position.y : roomCenter.y;

            for (int i = 0; i < doors.Count; i++)
            {
                DoorFrame door = doors[i];
                Vector3 inward = Flatten(door.inward);
                Vector3 right = Flatten(door.right);
                if (right.sqrMagnitude < 0.01f)
                    right = Vector3.Cross(Vector3.up, inward).normalized;

                volumes.Add(new Volume
                {
                    origin = door.position,
                    inward = inward,
                    right = right,
                    depth = ClearDepth,
                    halfWidth = ClearWidth * 0.5f
                });

                Vector3 pathEnd = roomCenter;
                Vector3 toCenter = pathEnd - door.position;
                toCenter.y = 0f;
                float pathLen = Mathf.Max(ClearDepth + 0.6f, Vector3.Dot(toCenter, inward));
                if (pathLen < 1.2f)
                    pathLen = Mathf.Max(2.4f, floorBounds.size.z * 0.55f);

                volumes.Add(new Volume
                {
                    origin = door.position,
                    inward = inward,
                    right = right,
                    depth = pathLen,
                    halfWidth = WalkWidth * 0.5f
                });
            }

            for (int i = 0; i < doors.Count; i++)
            {
                for (int j = i + 1; j < doors.Count; j++)
                    AddDoorToDoorPath(volumes, doors[i], doors[j]);
            }

            return volumes;
        }

        public static bool IsForbidden(Vector3 world, List<Volume> volumes, float extraRadius = BodyRadius)
        {
            if (volumes == null)
                return false;

            for (int i = 0; i < volumes.Count; i++)
            {
                if (Contains(volumes[i], world, extraRadius))
                    return true;
            }

            return false;
        }

        public static bool Contains(Volume volume, Vector3 world, float extraRadius)
        {
            Vector3 delta = world - volume.origin;
            delta.y = 0f;
            float along = Vector3.Dot(delta, volume.inward);
            float side = Vector3.Dot(delta, volume.right);
            float pad = extraRadius;
            return along >= -0.05f - pad &&
                   along <= volume.depth + pad &&
                   Mathf.Abs(side) <= volume.halfWidth + pad;
        }

        public static bool InsideFloor(Vector3 world, Bounds floorBounds, float inset)
        {
            return world.x >= floorBounds.min.x + inset &&
                   world.x <= floorBounds.max.x - inset &&
                   world.z >= floorBounds.min.z + inset &&
                   world.z <= floorBounds.max.z - inset;
        }

        public static Vector3 NudgeToClear(Vector3 candidate, List<Volume> volumes, Bounds floorBounds, Transform kitRoot)
        {
            Vector3 point = candidate;
            point.y = kitRoot != null ? kitRoot.position.y : candidate.y;

            for (int attempt = 0; attempt < 18; attempt++)
            {
                if (!IsForbidden(point, volumes) && InsideFloor(point, floorBounds, 0.55f))
                    return point;

                Vector3 away = Vector3.zero;
                for (int i = 0; i < volumes.Count; i++)
                {
                    if (!Contains(volumes[i], point, BodyRadius + 0.05f))
                        continue;
                    Vector3 delta = point - volumes[i].origin;
                    delta.y = 0f;
                    float side = Vector3.Dot(delta, volumes[i].right);
                    float sign = side >= 0f ? 1f : -1f;
                    if (Mathf.Abs(side) < 0.05f)
                        sign = (attempt % 2 == 0) ? 1f : -1f;
                    away += volumes[i].right * sign * 0.35f;
                    away += volumes[i].inward * 0.12f;
                }

                if (away.sqrMagnitude < 0.0001f)
                {
                    Vector3 center = floorBounds.center;
                    away = point - center;
                    away.y = 0f;
                    if (away.sqrMagnitude < 0.0001f)
                        away = kitRoot != null ? kitRoot.right : Vector3.right;
                }

                point += away.normalized * 0.28f;
                point.x = Mathf.Clamp(point.x, floorBounds.min.x + 0.55f, floorBounds.max.x - 0.55f);
                point.z = Mathf.Clamp(point.z, floorBounds.min.z + 0.55f, floorBounds.max.z - 0.55f);
            }

            return point;
        }

        public static Bounds EstimateFloorBounds(Transform kitRoot)
        {
            Vector3 footprint = LAInteriorCoreBridge.ResolveFootprint(kitRoot);
            if (kitRoot == null)
                return new Bounds(Vector3.zero, footprint);

            var renderers = kitRoot.GetComponentsInChildren<Renderer>(true);
            if (renderers != null && renderers.Length > 0)
            {
                Bounds b = renderers[0].bounds;
                for (int i = 1; i < renderers.Length; i++)
                {
                    if (renderers[i] != null)
                        b.Encapsulate(renderers[i].bounds);
                }

                if (b.size.x > 2f && b.size.z > 2f)
                {
                    Vector3 size = b.size;
                    size.y = Mathf.Max(0.2f, size.y);
                    b.size = size;
                    return b;
                }
            }

            Vector3 center = kitRoot.position + Flatten(kitRoot.forward) * (footprint.z * 0.5f);
            return new Bounds(center, new Vector3(footprint.x, 0.2f, footprint.z));
        }

        public static Vector3 Flatten(Vector3 v)
        {
            v.y = 0f;
            if (v.sqrMagnitude < 0.0001f)
                return Vector3.forward;
            return v.normalized;
        }

        private static void AddDoorToDoorPath(List<Volume> volumes, DoorFrame a, DoorFrame b)
        {
            Vector3 delta = b.position - a.position;
            delta.y = 0f;
            float len = delta.magnitude;
            if (len < 0.4f)
                return;

            Vector3 inward = delta / len;
            Vector3 right = Vector3.Cross(Vector3.up, inward).normalized;
            volumes.Add(new Volume
            {
                origin = a.position,
                inward = inward,
                right = right,
                depth = len,
                halfWidth = WalkWidth * 0.5f
            });
        }
    }
}
