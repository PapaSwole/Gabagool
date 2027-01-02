using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.City.RooftopProps
{
    /// <summary>
    /// Shared LOD meshes and instanced URP materials for rooftop mechanical props.
    /// Built once at runtime so streamed cells do not allocate unique textures.
    /// </summary>
    public static class RooftopPropMeshes
    {
        public const int LodCount = 3;

        static bool _ready;
        static readonly Mesh[] Hvac = new Mesh[LodCount];
        static readonly Mesh[] Vent = new Mesh[LodCount];
        static readonly Mesh[] WaterTower = new Mesh[LodCount];
        static readonly Mesh[] Parapet = new Mesh[LodCount];

        public static Material Metal { get; private set; }
        public static Material Trim { get; private set; }
        public static Material Tank { get; private set; }
        public static Material ParapetWall { get; private set; }

        public static void Ensure()
        {
            if (_ready)
                return;
            _ready = true;

            Metal = MakeLit("M_Rooftop_HvacMetal", new Color(0.46f, 0.48f, 0.50f), 0.72f, 0.38f);
            Trim = MakeLit("M_Rooftop_TrimMetal", new Color(0.28f, 0.29f, 0.31f), 0.64f, 0.32f);
            Tank = MakeLit("M_Rooftop_WaterTank", new Color(0.72f, 0.68f, 0.58f), 0.08f, 0.28f);
            ParapetWall = MakeLit("M_Rooftop_Parapet", new Color(0.62f, 0.56f, 0.48f), 0.04f, 0.22f);

            for (int lod = 0; lod < LodCount; lod++)
            {
                Hvac[lod] = BuildHvac(lod);
                Vent[lod] = BuildVent(lod);
                WaterTower[lod] = BuildWaterTower(lod);
                Parapet[lod] = BuildParapet(lod);
            }
        }

        public static Mesh HvacMesh(int lod) => Hvac[ClampLod(lod)];
        public static Mesh VentMesh(int lod) => Vent[ClampLod(lod)];
        public static Mesh WaterTowerMesh(int lod) => WaterTower[ClampLod(lod)];
        public static Mesh ParapetMesh(int lod) => Parapet[ClampLod(lod)];

        public static Material MaterialFor(string kind)
        {
            Ensure();
            if (kind == "water_tower")
                return Tank;
            if (kind == "parapet")
                return ParapetWall;
            return Metal;
        }

        static int ClampLod(int lod)
        {
            if (lod < 0) return 0;
            if (lod >= LodCount) return LodCount - 1;
            return lod;
        }

        static Material MakeLit(string name, Color color, float metallic, float smoothness)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
                shader = Shader.Find("Standard");
            if (shader == null)
                shader = Shader.Find("Diffuse");
            var mat = new Material(shader) { name = name, enableInstancing = true };
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", color);
            if (mat.HasProperty("_Metallic"))
                mat.SetFloat("_Metallic", metallic);
            if (mat.HasProperty("_Smoothness"))
                mat.SetFloat("_Smoothness", smoothness);
            return mat;
        }

        static Mesh BuildHvac(int lod)
        {
            var b = new MeshAccum("Rooftop_Hvac_LOD" + lod);
            b.AddBox(new Vector3(0f, 0.06f, 0f), new Vector3(2.03f, 0.12f, 1.43f));
            b.AddBox(new Vector3(0f, 0.58f, 0f), new Vector3(1.85f, 0.92f, 1.25f));
            if (lod >= 2)
                return b.ToMesh();
            int segs = lod == 0 ? 10 : 6;
            b.AddCylinder(new Vector3(0f, 1.04f, 0f), 0.38f, 0.16f, segs);
            if (lod == 0)
            {
                b.AddCylinder(new Vector3(0f, 1.20f, 0f), 0.12f, 0.08f, 8);
                b.AddBox(new Vector3(0.945f, 0.58f, 0f), new Vector3(0.05f, 0.66f, 0.98f));
                b.AddBox(new Vector3(-0.52f, 0.28f, 0.525f), new Vector3(0.28f, 0.32f, 0.18f));
            }
            return b.ToMesh();
        }

        static Mesh BuildVent(int lod)
        {
            var b = new MeshAccum("Rooftop_Vent_LOD" + lod);
            int segs = lod == 0 ? 8 : 6;
            b.AddBox(new Vector3(0f, 0.03f, 0f), new Vector3(0.62f, 0.06f, 0.62f));
            float stack = lod < 2 ? 1.15f : 0.85f;
            b.AddCylinder(new Vector3(0f, 0.06f, 0f), 0.13f, stack, segs);
            if (lod < 2)
                b.AddCylinder(new Vector3(0f, 0.06f + stack, 0f), 0.22f, 0.08f, segs);
            if (lod == 0)
                b.AddCylinder(new Vector3(0f, 0.12f + stack, 0f), 0.16f, 0.10f, segs);
            return b.ToMesh();
        }

        static Mesh BuildWaterTower(int lod)
        {
            var b = new MeshAccum("Rooftop_WaterTower_LOD" + lod);
            const float legH = 2.35f;
            const float tankR = 1.15f;
            const float tankH = 1.85f;
            int segs = lod == 0 ? 12 : (lod == 1 ? 8 : 6);
            if (lod < 2)
            {
                b.AddBox(new Vector3(-0.72f, legH * 0.5f, -0.72f), new Vector3(0.12f, legH, 0.12f));
                b.AddBox(new Vector3(0.72f, legH * 0.5f, -0.72f), new Vector3(0.12f, legH, 0.12f));
                b.AddBox(new Vector3(-0.72f, legH * 0.5f, 0.72f), new Vector3(0.12f, legH, 0.12f));
                b.AddBox(new Vector3(0.72f, legH * 0.5f, 0.72f), new Vector3(0.12f, legH, 0.12f));
                if (lod == 0)
                {
                    b.AddBox(new Vector3(0f, legH * 0.55f, 0f), new Vector3(1.55f, 0.07f, 0.07f));
                    b.AddBox(new Vector3(0f, legH * 0.55f, 0f), new Vector3(0.07f, 0.07f, 1.55f));
                }
            }
            else
            {
                b.AddBox(new Vector3(0f, legH * 0.5f, 0f), new Vector3(0.28f, legH, 0.28f));
            }

            b.AddBox(new Vector3(0f, legH + 0.06f, 0f), new Vector3(2.15f, 0.12f, 2.15f));
            b.AddCylinder(new Vector3(0f, legH + 0.12f, 0f), tankR, tankH, segs);
            if (lod == 0)
            {
                b.AddCylinder(new Vector3(0f, legH + 0.55f, 0f), tankR + 0.03f, 0.08f, segs);
                b.AddCylinder(new Vector3(0f, legH + 1.25f, 0f), tankR + 0.03f, 0.08f, segs);
            }

            int steps = lod == 0 ? 4 : 2;
            const float roofH = 0.55f;
            for (int i = 0; i < steps; i++)
            {
                float t0 = i / (float)steps;
                float r = Mathf.Max(0.08f, tankR * (1f - t0 * 0.92f));
                b.AddCylinder(new Vector3(0f, legH + 0.12f + tankH + roofH * t0, 0f), r, roofH / steps + 0.01f, segs);
            }
            return b.ToMesh();
        }

        static Mesh BuildParapet(int lod)
        {
            var b = new MeshAccum("Rooftop_Parapet_LOD" + lod);
            b.AddBox(new Vector3(0f, 0.5f, 0f), new Vector3(1f, 1f, 0.18f));
            if (lod < 2)
                b.AddBox(new Vector3(0f, 1.04f, 0f), new Vector3(1.06f, 0.08f, 0.24f));
            return b.ToMesh();
        }

        sealed class MeshAccum
        {
            readonly string _name;
            readonly List<Vector3> _v = new List<Vector3>(256);
            readonly List<Vector3> _n = new List<Vector3>(256);
            readonly List<Vector2> _uv = new List<Vector2>(256);
            readonly List<int> _t = new List<int>(384);

            public MeshAccum(string name)
            {
                _name = name;
            }

            public void AddBox(Vector3 center, Vector3 size)
            {
                Vector3 h = size * 0.5f;
                Vector3[] c =
                {
                    center + new Vector3(-h.x, -h.y, -h.z),
                    center + new Vector3(h.x, -h.y, -h.z),
                    center + new Vector3(h.x, h.y, -h.z),
                    center + new Vector3(-h.x, h.y, -h.z),
                    center + new Vector3(-h.x, -h.y, h.z),
                    center + new Vector3(h.x, -h.y, h.z),
                    center + new Vector3(h.x, h.y, h.z),
                    center + new Vector3(-h.x, h.y, h.z)
                };
                int[][] faces =
                {
                    new[] { 0, 3, 2, 1 },
                    new[] { 5, 6, 7, 4 },
                    new[] { 4, 7, 3, 0 },
                    new[] { 1, 2, 6, 5 },
                    new[] { 3, 7, 6, 2 },
                    new[] { 4, 0, 1, 5 }
                };
                Vector3[] faceN =
                {
                    Vector3.back, Vector3.forward, Vector3.left, Vector3.right, Vector3.up, Vector3.down
                };
                for (int f = 0; f < faces.Length; f++)
                    AddQuad(c[faces[f][0]], c[faces[f][1]], c[faces[f][2]], c[faces[f][3]], faceN[f]);
            }

            public void AddCylinder(Vector3 baseCenter, float radius, float height, int segments)
            {
                int segs = Mathf.Max(3, segments);
                float y0 = baseCenter.y;
                float y1 = baseCenter.y + height;
                for (int i = 0; i < segs; i++)
                {
                    float a0 = (i / (float)segs) * Mathf.PI * 2f;
                    float a1 = ((i + 1) / (float)segs) * Mathf.PI * 2f;
                    Vector3 p0 = new Vector3(baseCenter.x + Mathf.Cos(a0) * radius, y0, baseCenter.z + Mathf.Sin(a0) * radius);
                    Vector3 p1 = new Vector3(baseCenter.x + Mathf.Cos(a1) * radius, y0, baseCenter.z + Mathf.Sin(a1) * radius);
                    Vector3 p2 = new Vector3(p1.x, y1, p1.z);
                    Vector3 p3 = new Vector3(p0.x, y1, p0.z);
                    Vector3 n = new Vector3(Mathf.Cos((a0 + a1) * 0.5f), 0f, Mathf.Sin((a0 + a1) * 0.5f));
                    AddQuad(p0, p1, p2, p3, n);
                    AddTri(new Vector3(baseCenter.x, y1, baseCenter.z), p3, p2, Vector3.up);
                    AddTri(new Vector3(baseCenter.x, y0, baseCenter.z), p1, p0, Vector3.down);
                }
            }

            void AddQuad(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n)
            {
                int start = _v.Count;
                _v.Add(p0); _v.Add(p1); _v.Add(p2); _v.Add(p3);
                _n.Add(n); _n.Add(n); _n.Add(n); _n.Add(n);
                _uv.Add(new Vector2(0f, 0f));
                _uv.Add(new Vector2(1f, 0f));
                _uv.Add(new Vector2(1f, 1f));
                _uv.Add(new Vector2(0f, 1f));
                _t.Add(start);
                _t.Add(start + 1);
                _t.Add(start + 2);
                _t.Add(start);
                _t.Add(start + 2);
                _t.Add(start + 3);
            }

            void AddTri(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 n)
            {
                int start = _v.Count;
                _v.Add(p0); _v.Add(p1); _v.Add(p2);
                _n.Add(n); _n.Add(n); _n.Add(n);
                _uv.Add(new Vector2(0.5f, 0.5f));
                _uv.Add(new Vector2(0f, 0f));
                _uv.Add(new Vector2(1f, 0f));
                _t.Add(start);
                _t.Add(start + 1);
                _t.Add(start + 2);
            }

            public Mesh ToMesh()
            {
                var mesh = new Mesh { name = _name };
                mesh.SetVertices(_v);
                mesh.SetNormals(_n);
                mesh.SetUVs(0, _uv);
                mesh.SetTriangles(_t, 0, true);
                mesh.RecalculateBounds();
                mesh.UploadMeshData(false);
                return mesh;
            }
        }
    }
}
