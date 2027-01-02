using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City.RooftopProps
{
    /// <summary>Roof rectangle the facade generator or runtime dresser can fill.</summary>
    public struct RoofFootprint
    {
        public float Width;
        public float Depth;
        public float Height;
        public string Archetype;
        public uint Seed;
        public bool Enterable;
        public bool ReserveFacadeClutter;
    }

    /// <summary>
    /// Seeded rooftop placement API. Call <see cref="PlaceOnRoof"/> once per
    /// roof footprint. The holder must sit on the roof-deck center with
    /// identity scale; local +X/+Z follow the footprint.
    /// </summary>
    public static class RooftopPropPlacer
    {
        public const string RootName = "RooftopProps";

        struct Rng
        {
            public uint S;
            public uint Next()
            {
                S = 1664525u * S + 1013904223u;
                return S;
            }
            public float Rand() => Next() / 4294967296f;
            public float Randf(float a, float b) => a + (b - a) * Rand();
            public int Randi(int a, int b)
            {
                if (b <= a) return a;
                return a + (int)(Next() % (uint)(b - a + 1));
            }
            public float ChoiceYaw()
            {
                int i = (int)(Next() % 4u);
                return i * 90f;
            }
        }

        struct Placement
        {
            public string Kind;
            public float X;
            public float Z;
            public float Yaw;
            public float Scale;
            public float Length;
            public float Height;
            public float Thickness;
        }

        /// <summary>Derive a footprint from a generated Vegas / Fremont building.</summary>
        public static RoofFootprint FootprintFromBuilding(Transform building)
        {
            var fp = new RoofFootprint
            {
                Width = 8f,
                Depth = 8f,
                Height = 8f,
                Archetype = "commercial",
                Seed = 1u,
                Enterable = false,
                ReserveFacadeClutter = false
            };
            if (building == null)
                return fp;

            fp.Seed = StableHash(building.name) ^ StableHash(
                Mathf.RoundToInt(building.position.x * 2f) + "," + Mathf.RoundToInt(building.position.z * 2f));

            Transform roof = FindNamed(building, "Roof");
            bool enterable = FindNamed(building, "Doorway") != null || FindNamed(building, "Wall_Front_Left") != null
                || FindNamed(building, "Wall_Front_Right") != null;
            fp.Enterable = enterable;

            if (roof != null)
            {
                fp.Width = Mathf.Max(1.2f, Mathf.Abs(roof.lossyScale.x));
                fp.Depth = Mathf.Max(1.2f, Mathf.Abs(roof.lossyScale.z));
                fp.Height = Mathf.Max(3.2f, roof.position.y + Mathf.Abs(roof.lossyScale.y) * 0.5f - building.position.y);
            }
            else
            {
                Vector3 scale = building.lossyScale;
                fp.Width = Mathf.Max(1.2f, Mathf.Abs(scale.x));
                fp.Depth = Mathf.Max(1.2f, Mathf.Abs(scale.z));
                fp.Height = Mathf.Max(3.2f, Mathf.Abs(scale.y));
            }

            if (fp.Height >= 40f)
                fp.Archetype = "tower";
            else if (fp.Height >= 20f)
                fp.Archetype = enterable ? "resort" : "commercial";
            else if (enterable)
                fp.Archetype = "commercial";
            else
                fp.Archetype = "residential";
            return fp;
        }

        /// <summary>World-space roof deck center and yaw for a generated building.</summary>
        public static void RoofPose(Transform building, out Vector3 center, out Quaternion rotation)
        {
            center = building.position;
            rotation = building.rotation;
            Transform roof = FindNamed(building, "Roof");
            if (roof != null)
            {
                center = roof.position + roof.up * (Mathf.Abs(roof.lossyScale.y) * 0.5f);
                rotation = building.rotation;
                return;
            }

            center = building.position + building.up * (Mathf.Abs(building.lossyScale.y) * 0.5f);
        }

        /// <summary>
        /// Place instanced, LODed HVAC units, vents, water towers, and parapets
        /// on <paramref name="holder"/>. Safe to call more than once.
        /// </summary>
        public static GameObject PlaceOnRoof(Transform holder, RoofFootprint footprint)
        {
            if (holder == null)
                return null;

            Transform existing = holder.Find(RootName);
            if (existing != null)
                return existing.gameObject;

            RooftopPropMeshes.Ensure();
            List<Placement> plan = Plan(footprint, 0);
            if (plan.Count == 0)
                return null;

            var root = new GameObject(RootName);
            root.transform.SetParent(holder, false);
            root.transform.localPosition = Vector3.zero;
            root.transform.localRotation = Quaternion.identity;
            root.transform.localScale = Vector3.one;

            var lodRenderers = new List<Renderer>[RooftopPropMeshes.LodCount];
            for (int i = 0; i < lodRenderers.Length; i++)
                lodRenderers[i] = new List<Renderer>(plan.Count);

            for (int i = 0; i < plan.Count; i++)
            {
                Placement p = plan[i];
                for (int lod = 0; lod < RooftopPropMeshes.LodCount; lod++)
                {
                    GameObject go = Spawn(root.transform, p, lod, i);
                    var renderer = go.GetComponent<MeshRenderer>();
                    if (renderer != null)
                        lodRenderers[lod].Add(renderer);
                }
            }

            var group = root.AddComponent<LODGroup>();
            var lods = new LOD[RooftopPropMeshes.LodCount];
            lods[0] = new LOD(0.28f, lodRenderers[0].ToArray());
            lods[1] = new LOD(0.10f, lodRenderers[1].ToArray());
            lods[2] = new LOD(0.025f, lodRenderers[2].ToArray());
            group.SetLODs(lods);
            group.fadeMode = LODFadeMode.None;
            group.RecalculateBounds();
            return root;
        }

        static GameObject Spawn(Transform parent, Placement p, int lod, int index)
        {
            var go = new GameObject(p.Kind + "_LOD" + lod + "_" + index);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(p.X, 0f, p.Z);
            go.transform.localRotation = Quaternion.Euler(0f, p.Yaw, 0f);

            Mesh mesh;
            Vector3 scale;
            if (p.Kind == "parapet")
            {
                mesh = RooftopPropMeshes.ParapetMesh(lod);
                scale = new Vector3(Mathf.Max(0.3f, p.Length), Mathf.Max(0.2f, p.Height), Mathf.Max(0.6f, p.Thickness / 0.18f));
            }
            else if (p.Kind == "vent")
            {
                mesh = RooftopPropMeshes.VentMesh(lod);
                scale = Vector3.one * Mathf.Max(0.6f, p.Scale);
            }
            else if (p.Kind == "water_tower")
            {
                mesh = RooftopPropMeshes.WaterTowerMesh(lod);
                scale = Vector3.one * Mathf.Max(0.6f, p.Scale);
            }
            else
            {
                mesh = RooftopPropMeshes.HvacMesh(lod);
                scale = Vector3.one * Mathf.Max(0.6f, p.Scale);
            }

            go.transform.localScale = scale;
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = RooftopPropMeshes.MaterialFor(p.Kind);
            renderer.shadowCastingMode = lod >= 2 ? ShadowCastingMode.Off : ShadowCastingMode.On;
            renderer.receiveShadows = lod < 2;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            return go;
        }

        static List<Placement> Plan(RoofFootprint footprint, int lod)
        {
            float width = Mathf.Max(1.2f, footprint.Width);
            float depth = Mathf.Max(1.2f, footprint.Depth);
            float height = Mathf.Max(3.2f, footprint.Height);
            string kind = KindFromSize(footprint, height);
            var rng = new Rng { S = footprint.Seed ^ 0xB012F00Du };
            float area = width * depth;
            float minSpan = Mathf.Min(width, depth);
            float parapetH = ParapetHeight(kind, height);
            float parapetT = (kind == "tower" || kind == "resort") ? 0.20f : 0.16f;
            float inset = parapetT + 0.42f;
            float halfW = Mathf.Max(0.35f, width * 0.5f - inset);
            float halfD = Mathf.Max(0.35f, depth * 0.5f - inset);

            var placements = new List<Placement>(16);
            var occupied = new List<Vector3>(16);

            if (footprint.ReserveFacadeClutter)
            {
                occupied.Add(new Vector3(width * 0.28f, depth * 0.22f, 1.7f));
                occupied.Add(new Vector3(-width * 0.30f, -depth * 0.28f, 0.7f));
            }

            if (minSpan >= 3.0f)
            {
                placements.Add(Parapet("north", 0f, depth * 0.5f - parapetT * 0.5f, 0f, width, parapetH, parapetT));
                placements.Add(Parapet("south", 0f, -depth * 0.5f + parapetT * 0.5f, 0f, width, parapetH, parapetT));
                float sideLen = Mathf.Max(0.4f, depth - parapetT * 2f);
                placements.Add(Parapet("east", width * 0.5f - parapetT * 0.5f, 0f, 90f, sideLen, parapetH, parapetT));
                placements.Add(Parapet("west", -width * 0.5f + parapetT * 0.5f, 0f, 90f, sideLen, parapetH, parapetT));
            }

            int nHvac;
            if (area < 36f) nHvac = rng.Rand() > 0.28f ? 1 : 0;
            else if (area < 110f) nHvac = 1 + rng.Randi(0, 1);
            else if (area < 320f) nHvac = 2 + rng.Randi(0, 2);
            else nHvac = 3 + rng.Randi(0, 4);
            if (kind == "tower" || kind == "resort")
                nHvac = Mathf.Max(nHvac, area > 80f ? 2 : 1);
            if (kind == "residential")
                nHvac = Mathf.Min(nHvac, area < 90f ? 1 : 2);
            if (minSpan < 3.4f)
                nHvac = Mathf.Min(nHvac, 1);

            int nVent = 1;
            if (area > 70f) nVent += rng.Randi(0, 2);
            if ((kind == "tower" || kind == "resort" || kind == "commercial") && area > 160f)
                nVent += 1;
            if (kind == "residential")
                nVent = 1 + (rng.Rand() > 0.45f ? 1 : 0);
            if (lod >= 2)
            {
                nVent = Mathf.Min(nVent, 2);
                nHvac = Mathf.Min(nHvac, 3);
            }

            bool wantTower = false;
            if ((kind == "tower" || kind == "resort") && area >= 120f) wantTower = true;
            else if (area >= 240f) wantTower = true;
            else if (height >= 26f && area >= 110f) wantTower = rng.Rand() > 0.35f;
            else if (kind == "commercial" && area >= 180f) wantTower = rng.Rand() > 0.4f;
            if (kind == "residential" && height < 14f)
                wantTower = area >= 300f && rng.Rand() > 0.5f;

            if (wantTower)
            {
                float radius = area > 280f ? 1.55f : 1.25f;
                if (TryPlace(ref rng, occupied, halfW, halfD, radius, out float tx, out float tz))
                {
                    float scale = area > 400f ? 1.12f : (area > 200f ? 1f : 0.86f);
                    placements.Add(Prop("water_tower", tx, tz, rng.ChoiceYaw(), scale));
                }
            }

            for (int i = 0; i < nHvac; i++)
            {
                float radius = (i == 0 && area > 200f) ? 1.35f : 1.05f;
                if (!TryPlace(ref rng, occupied, halfW, halfD, radius, out float hx, out float hz))
                    continue;
                float scale = rng.Randf(0.86f, 1.18f);
                if (kind == "tower" || kind == "resort") scale *= 1.12f;
                if (kind == "residential") scale *= 0.82f;
                placements.Add(Prop("hvac", hx, hz, rng.ChoiceYaw(), scale));
            }

            for (int i = 0; i < nVent; i++)
            {
                if (!TryPlace(ref rng, occupied, halfW, halfD, 0.42f, out float vx, out float vz))
                    continue;
                placements.Add(Prop("vent", vx, vz, rng.Randf(0f, 360f), rng.Randf(0.85f, 1.2f)));
            }

            return placements;
        }

        static Placement Parapet(string edge, float x, float z, float yaw, float length, float height, float thickness)
        {
            return new Placement
            {
                Kind = "parapet",
                X = x,
                Z = z,
                Yaw = yaw,
                Scale = 1f,
                Length = length,
                Height = height,
                Thickness = thickness
            };
        }

        static Placement Prop(string kind, float x, float z, float yaw, float scale)
        {
            return new Placement { Kind = kind, X = x, Z = z, Yaw = yaw, Scale = scale };
        }

        static string KindFromSize(RoofFootprint fp, float height)
        {
            string arch = string.IsNullOrEmpty(fp.Archetype) ? "commercial" : fp.Archetype;
            if (arch == "tower" || arch == "resort" || arch == "residential" || arch == "commercial" || arch == "solid")
            {
                if (height >= 40f && arch != "tower" && arch != "resort")
                    return "tower";
                return arch;
            }
            if (height >= 40f) return "tower";
            if (height >= 20f) return "commercial";
            return "residential";
        }

        static float ParapetHeight(string kind, float height)
        {
            if (kind == "tower" || kind == "resort" || height >= 28f) return 1.05f;
            if (kind == "commercial" || height >= 12f) return 0.78f;
            if (kind == "solid") return 0.62f;
            return 0.46f;
        }

        static bool TryPlace(ref Rng rng, List<Vector3> occupied, float halfW, float halfD, float radius, out float x, out float z)
        {
            x = 0f;
            z = 0f;
            float spanX = Mathf.Max(0.2f, halfW - radius);
            float spanZ = Mathf.Max(0.2f, halfD - radius);
            if (spanX < 0.25f || spanZ < 0.25f)
                return false;
            for (int i = 0; i < 18; i++)
            {
                float px = rng.Randf(-spanX, spanX);
                float pz = rng.Randf(-spanZ, spanZ);
                if (!Fits(occupied, px, pz, radius))
                    continue;
                occupied.Add(new Vector3(px, pz, radius));
                x = px;
                z = pz;
                return true;
            }
            return false;
        }

        static bool Fits(List<Vector3> occupied, float x, float z, float radius)
        {
            for (int i = 0; i < occupied.Count; i++)
            {
                float dx = x - occupied[i].x;
                float dz = z - occupied[i].y;
                float r = radius + occupied[i].z;
                if (dx * dx + dz * dz < r * r)
                    return false;
            }
            return true;
        }

        static Transform FindNamed(Transform t, string name)
        {
            if (t.name == name)
                return t;
            for (int i = 0; i < t.childCount; i++)
            {
                Transform found = FindNamed(t.GetChild(i), name);
                if (found != null)
                    return found;
            }
            return null;
        }

        static uint StableHash(string s)
        {
            unchecked
            {
                uint h = 2166136261u;
                if (s != null)
                {
                    for (int i = 0; i < s.Length; i++)
                    {
                        h ^= s[i];
                        h *= 16777619u;
                    }
                }
                return h;
            }
        }
    }
}
