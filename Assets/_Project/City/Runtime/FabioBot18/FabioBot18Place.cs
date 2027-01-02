using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.City.FabioBot18
{
    /// <summary>
    /// Deterministic street-level placement helpers. Keeps poles, alleys, and dumpsters
    /// off roads, buildings, doorways, and parked cars.
    /// </summary>
    public static class FabioBot18Place
    {
        public const float PoleSpacing = 44f;
        public const float EndInset = 6f;
        public const float DoorClearance = 3.6f;
        public const float SpawnClearance = 28f;
        public const int MaxPolesPerCell = 10;
        public const int MaxAlleysPerCell = 8;
        public const int MaxDumpstersPerCell = 10;
        public static readonly Vector3 SpawnPlaza = new Vector3(-35.932f, 0f, -14.566f);

        public struct Obb
        {
            public Vector3 Center;
            public Vector3 Right;
            public Vector3 Forward;
            public float HalfW;
            public float HalfD;
            public float YawDeg;
        }

        public static bool IsVegasCell(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && sceneName.StartsWith("Vegas_R") && sceneName.Contains("_Cell_");
        }

        public static int StableHash(string text)
        {
            unchecked
            {
                int hash = 23;
                if (text == null)
                    return hash;
                for (int i = 0; i < text.Length; i++)
                    hash = hash * 31 + text[i];
                return hash;
            }
        }

        public static Obb FromTransform(Transform t, float pad = 0f)
        {
            Vector3 scale = t.lossyScale;
            return new Obb
            {
                Center = t.position,
                Right = Flatten(t.right),
                Forward = Flatten(t.forward),
                HalfW = Mathf.Abs(scale.x) * 0.5f + pad,
                HalfD = Mathf.Abs(scale.z) * 0.5f + pad,
                YawDeg = t.eulerAngles.y
            };
        }

        public static bool ContainsXZ(Obb box, Vector3 point, float radius)
        {
            Vector3 d = point - box.Center;
            d.y = 0f;
            float x = Mathf.Abs(Vector3.Dot(d, box.Right));
            float z = Mathf.Abs(Vector3.Dot(d, box.Forward));
            return x <= box.HalfW + radius && z <= box.HalfD + radius;
        }

        public static bool Overlaps(Obb a, Obb b)
        {
            return ContainsXZ(a, b.Center, Mathf.Max(b.HalfW, b.HalfD) * 0.35f) ||
                   ContainsXZ(b, a.Center, Mathf.Max(a.HalfW, a.HalfD) * 0.35f);
        }

        public static bool NearAny(List<Vector3> points, Vector3 pos, float radius)
        {
            float r2 = radius * radius;
            for (int i = 0; i < points.Count; i++)
            {
                Vector3 d = points[i] - pos;
                d.y = 0f;
                if (d.sqrMagnitude <= r2)
                    return true;
            }

            return false;
        }

        public static bool NearSpawn(Vector3 pos)
        {
            Vector3 d = pos - SpawnPlaza;
            d.y = 0f;
            return d.sqrMagnitude <= SpawnClearance * SpawnClearance;
        }

        public static Vector3 Flatten(Vector3 v)
        {
            v.y = 0f;
            if (v.sqrMagnitude < 0.0001f)
                return Vector3.forward;
            return v.normalized;
        }

        public static float StreetSideSign(Transform walk, List<Transform> streets)
        {
            Transform nearest = null;
            float best = float.MaxValue;
            Vector3 right = Flatten(walk.right);
            for (int i = 0; i < streets.Count; i++)
            {
                Transform street = streets[i];
                if (street == null)
                    continue;
                float d = (street.position - walk.position).sqrMagnitude;
                if (d < best)
                {
                    best = d;
                    nearest = street;
                }
            }

            if (nearest == null)
                return 1f;
            float side = Vector3.Dot(nearest.position - walk.position, right);
            return side >= 0f ? 1f : -1f;
        }

        public static bool HitsBoxes(List<Obb> boxes, Vector3 pos, float radius)
        {
            for (int i = 0; i < boxes.Count; i++)
            {
                if (ContainsXZ(boxes[i], pos, radius))
                    return true;
            }

            return false;
        }
    }
}
