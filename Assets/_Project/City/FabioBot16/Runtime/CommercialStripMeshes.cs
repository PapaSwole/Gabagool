using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.City.FabioBot16
{
    /// <summary>
    /// Procedural multi-layer geometry for two-story sun-faded stucco strip malls:
    /// recessed glass storefronts, fabric/metal awnings, neon/LED boards,
    /// rooftop billboards, and parking fronts. Doorway stays 2.4 x 2.8 m.
    /// </summary>
    public static class CommercialStripMeshes
    {
        public const float DoorWidth = 2.4f;
        public const float DoorHeight = 2.8f;

        public struct LodMeshes
        {
            public Mesh Lod0;
            public Mesh Lod1;
            public Mesh Lod2;
        }

        public static LodMeshes Build(CommercialStripCatalog.Entry entry)
        {
            int seed = entry.seed;
            float w = Mathf.Max(6f, entry.w);
            float d = Mathf.Max(6f, entry.d);
            float h = Mathf.Clamp(entry.h, 3.2f, 8.0f);
            int stories = (entry.s >= 2 || h >= 5.4f) ? 2 : 1;
            bool metalAwning = (seed & 1) == 1;
            bool billboard = (Mathf.Abs(seed) % 3) != 0;
            bool parking = entry.street != 0;

            var lod0 = new Accum();
            BuildShell(lod0, w, d, h, stories, seed, metalAwning, billboard, parking, 0);
            var lod1 = new Accum();
            BuildShell(lod1, w, d, h, stories, seed, metalAwning, billboard, parking, 1);
            var lod2 = new Accum();
            BuildShell(lod2, w, d, h, stories, seed, metalAwning, billboard, false, 2);

            return new LodMeshes
            {
                Lod0 = lod0.ToMesh("Fabio16_Strip_LOD0"),
                Lod1 = lod1.ToMesh("Fabio16_Strip_LOD1"),
                Lod2 = lod2.ToMesh("Fabio16_Strip_LOD2"),
            };
        }

        static void BuildShell(Accum m, float w, float d, float h, int stories, int seed, bool metalAwning, bool billboard, bool parking, int lod)
        {
            float hw = w * 0.5f;
            float hd = d * 0.5f;
            float front = -hd;
            float floorH = h / stories;

            // Replacement front facade: original Wall_Front_* renderers are hidden.
            float pier = 0.42f;
            m.Box(CommercialStripMaterials.Stucco, -hw + pier * 0.5f, h * 0.5f, front + 0.08f, pier, h, 0.22f);
            m.Box(CommercialStripMaterials.Stucco, hw - pier * 0.5f, h * 0.5f, front + 0.08f, pier, h, 0.22f);
            m.Box(CommercialStripMaterials.Stucco, 0f, h - 0.28f, front + 0.08f, w - pier * 2f, 0.56f, 0.22f);

            // Recessed glass storefront bays, leaving the 2.4 x 2.8 doorway clear.
            float glassH = 2.45f;
            float glassY = 0.28f + glassH * 0.5f;
            float recess = 0.16f;
            AddStorefrontBay(m, -hw + pier, -DoorWidth * 0.5f - 0.08f, front, glassY, glassH, recess, lod);
            AddStorefrontBay(m, DoorWidth * 0.5f + 0.08f, hw - pier, front, glassY, glassH, recess, lod);

            // Door surround outside the opening.
            m.Box(CommercialStripMaterials.Aluminum, -DoorWidth * 0.5f - 0.07f, DoorHeight * 0.5f, front - 0.02f, 0.12f, DoorHeight, 0.14f);
            m.Box(CommercialStripMaterials.Aluminum, DoorWidth * 0.5f + 0.07f, DoorHeight * 0.5f, front - 0.02f, 0.12f, DoorHeight, 0.14f);
            m.Box(CommercialStripMaterials.Aluminum, 0f, DoorHeight + 0.08f, front - 0.02f, DoorWidth + 0.28f, 0.14f, 0.14f);

            if (stories >= 2)
            {
                float yMid = floorH + floorH * 0.48f;
                int cols = lod == 0 ? Mathf.Clamp(Mathf.RoundToInt(w / 3.1f), 2, 8) : Mathf.Clamp(Mathf.RoundToInt(w / 4.2f), 2, 5);
                float usable = w - 1.6f;
                float spacing = usable / cols;
                for (int c = 0; c < cols; c++)
                {
                    float u = -usable * 0.5f + spacing * (c + 0.5f);
                    AddUpperWindow(m, u, yMid, front, lod);
                }
                if (lod == 0)
                    m.Box(CommercialStripMaterials.Concrete, 0f, floorH, front - 0.04f, w - 0.2f, 0.12f, 0.18f);
            }

            // Cornice / parapet.
            m.Box(CommercialStripMaterials.Concrete, 0f, h + 0.08f, front - 0.06f, w + 0.12f, 0.16f, 0.28f);
            m.Box(CommercialStripMaterials.Stucco, 0f, h + 0.38f, front + 0.02f, w, 0.46f, 0.16f);
            m.Box(CommercialStripMaterials.Stucco, 0f, h + 0.38f, hd - 0.02f, w, 0.46f, 0.16f);
            m.Box(CommercialStripMaterials.Stucco, -hw + 0.02f, h + 0.38f, 0f, 0.16f, 0.46f, d);
            m.Box(CommercialStripMaterials.Stucco, hw - 0.02f, h + 0.38f, 0f, 0.16f, 0.46f, d);

            // Fabric or metal awning above the doorway.
            float awningY = Mathf.Max(DoorHeight + 0.32f, 3.18f);
            float awningD = 1.25f;
            int awningMat = metalAwning ? CommercialStripMaterials.Aluminum : CommercialStripMaterials.Awning;
            m.Box(awningMat, 0f, awningY, front - awningD * 0.45f, Mathf.Min(w - 0.6f, DoorWidth + 4.4f), metalAwning ? 0.07f : 0.05f, awningD);
            if (lod == 0)
            {
                m.Box(awningMat, 0f, awningY - 0.16f, front - awningD + 0.04f, Mathf.Min(w - 0.8f, DoorWidth + 4.1f), 0.28f, 0.05f);
                m.Box(CommercialStripMaterials.Aluminum, -Mathf.Min(w, DoorWidth + 4.4f) * 0.42f, awningY - 0.02f, front - 0.15f, 0.05f, 0.05f, 0.9f);
                m.Box(CommercialStripMaterials.Aluminum, Mathf.Min(w, DoorWidth + 4.4f) * 0.42f, awningY - 0.02f, front - 0.15f, 0.05f, 0.05f, 0.9f);
            }

            // Neon / LED signage board.
            float signW = Mathf.Min(w - 1.2f, 5.4f);
            m.Box(CommercialStripMaterials.Aluminum, 0f, awningY + 0.62f, front - 0.08f, signW, 0.78f, 0.12f);
            m.Box(CommercialStripMaterials.Neon, 0f, awningY + 0.62f, front - 0.16f, signW * 0.9f, 0.52f, 0.05f);
            if (lod == 0)
            {
                m.Box(CommercialStripMaterials.Neon, 0f, awningY - 0.08f, front - awningD + 0.02f, Mathf.Min(w - 0.8f, DoorWidth + 3.6f), 0.05f, 0.05f);
                // Blade sign on the parking / street corner.
                m.Box(CommercialStripMaterials.Aluminum, hw - 0.15f, 3.4f, front - 0.55f, 0.08f, 1.6f, 0.9f);
                m.Box(CommercialStripMaterials.Neon, hw - 0.08f, 3.4f, front - 0.55f, 0.04f, 1.35f, 0.72f);
            }

            if (billboard)
            {
                float bx = ((seed >> 3) & 1) == 0 ? -w * 0.18f : w * 0.18f;
                m.Box(CommercialStripMaterials.Aluminum, bx - 1.5f, h + 1.7f, 0.1f, 0.1f, 2.6f, 0.1f);
                m.Box(CommercialStripMaterials.Aluminum, bx + 1.5f, h + 1.7f, 0.1f, 0.1f, 2.6f, 0.1f);
                m.Box(CommercialStripMaterials.Billboard, bx, h + 2.55f, 0.1f, 4.4f, 2.1f, 0.08f);
                if (lod == 0)
                    m.Box(CommercialStripMaterials.Aluminum, bx, h + 2.55f, 0.16f, 4.55f, 2.22f, 0.05f);
            }

            if (lod <= 1)
            {
                // Side upper windows and AO / grime.
                if (stories >= 2 && lod == 0)
                {
                    AddSideWindow(m, -hw, floorH + floorH * 0.48f, 0f, lod);
                    AddSideWindow(m, hw, floorH + floorH * 0.48f, 0f, lod);
                }
                m.Box(CommercialStripMaterials.Grime, 0f, 0.08f, front - 0.01f, w, 0.16f, 0.06f);
                m.Box(CommercialStripMaterials.Grime, 0f, 0.08f, hd + 0.01f, w, 0.16f, 0.06f);
            }

            if (lod == 0)
            {
                // Grime streaks under sills and the roofline.
                m.Box(CommercialStripMaterials.Grime, 0f, h - 0.12f, front - 0.03f, w - 0.4f, 0.08f, 0.03f);
                if (stories >= 2)
                    m.Box(CommercialStripMaterials.Grime, 0f, floorH - 0.18f, front - 0.03f, w - 0.8f, 0.22f, 0.03f);
            }

            if (parking)
                AddParkingFront(m, w, front, lod);
        }

        static void AddStorefrontBay(Accum m, float u0, float u1, float front, float glassY, float glassH, float recess, int lod)
        {
            float span = u1 - u0;
            if (span < 0.55f)
                return;
            float cu = (u0 + u1) * 0.5f;
            m.Box(CommercialStripMaterials.Glass, cu, glassY, front + recess, span - 0.08f, glassH, 0.04f);
            if (lod > 1)
                return;
            m.Box(CommercialStripMaterials.Aluminum, cu, glassY + glassH * 0.5f, front + 0.02f, span, 0.08f, 0.1f);
            m.Box(CommercialStripMaterials.Aluminum, cu, glassY - glassH * 0.5f, front + 0.02f, span, 0.1f, 0.12f);
            m.Box(CommercialStripMaterials.Aluminum, u0, glassY, front + 0.02f, 0.08f, glassH, 0.1f);
            m.Box(CommercialStripMaterials.Aluminum, u1, glassY, front + 0.02f, 0.08f, glassH, 0.1f);
            if (lod == 0 && span > 2.2f)
            {
                int mullions = Mathf.Clamp(Mathf.RoundToInt(span / 1.4f), 1, 5);
                for (int i = 1; i <= mullions; i++)
                {
                    float u = u0 + span * (i / (float)(mullions + 1));
                    m.Box(CommercialStripMaterials.Aluminum, u, glassY, front + 0.04f, 0.05f, glassH, 0.06f);
                }
                m.Box(CommercialStripMaterials.Concrete, cu, 0.16f, front + 0.04f, span, 0.32f, 0.12f);
            }
        }

        static void AddUpperWindow(Accum m, float u, float y, float front, int lod)
        {
            m.Box(CommercialStripMaterials.Glass, u, y, front + 0.1f, 1.15f, 1.35f, 0.04f);
            if (lod > 0)
                return;
            m.Box(CommercialStripMaterials.Aluminum, u, y, front + 0.02f, 1.32f, 1.52f, 0.06f);
            m.Box(CommercialStripMaterials.Glass, u, y, front + 0.08f, 1.12f, 1.32f, 0.03f);
            m.Box(CommercialStripMaterials.Concrete, u, y - 0.78f, front - 0.04f, 1.42f, 0.08f, 0.16f);
        }

        static void AddSideWindow(Accum m, float x, float y, float z, int lod)
        {
            float outward = x < 0f ? -0.04f : 0.04f;
            m.Box(CommercialStripMaterials.Glass, x + outward, y, z, 0.04f, 1.3f, 1.15f);
            if (lod == 0)
                m.Box(CommercialStripMaterials.Concrete, x + outward * 1.4f, y - 0.74f, z, 0.14f, 0.08f, 1.3f);
        }

        static void AddParkingFront(Accum m, float w, float front, int lod)
        {
            float lotD = lod == 0 ? 6.4f : 5.2f;
            float lotW = Mathf.Min(w + 1.2f, 18f);
            m.Box(CommercialStripMaterials.Asphalt, 0f, 0.03f, front - lotD * 0.5f - 0.35f, lotW, 0.05f, lotD);
            m.Box(CommercialStripMaterials.Concrete, 0f, 0.05f, front - 0.55f, lotW, 0.08f, 1.1f);
            if (lod > 0)
                return;
            int stalls = Mathf.Clamp(Mathf.RoundToInt(lotW / 2.6f), 2, 6);
            float stallW = lotW / stalls;
            for (int i = 0; i <= stalls; i++)
            {
                float x = -lotW * 0.5f + stallW * i;
                m.Box(CommercialStripMaterials.Concrete, x, 0.06f, front - 3.3f, 0.08f, 0.02f, 4.6f);
            }
            for (int i = 0; i < stalls; i++)
            {
                float x = -lotW * 0.5f + stallW * (i + 0.5f);
                m.Box(CommercialStripMaterials.Concrete, x, 0.12f, front - 1.35f, 1.4f, 0.16f, 0.18f);
            }
        }

        sealed class Accum
        {
            readonly List<Vector3> _v = new List<Vector3>(1024);
            readonly List<Vector3> _n = new List<Vector3>(1024);
            readonly List<Vector2> _uv = new List<Vector2>(1024);
            readonly List<int>[] _tris;

            public Accum()
            {
                _tris = new List<int>[CommercialStripMaterials.Count];
                for (int i = 0; i < _tris.Length; i++)
                    _tris[i] = new List<int>(256);
            }

            public void Box(int mat, float cx, float cy, float cz, float sx, float sy, float sz)
            {
                sx = Mathf.Max(0.02f, sx);
                sy = Mathf.Max(0.02f, sy);
                sz = Mathf.Max(0.02f, sz);
                float hx = sx * 0.5f, hy = sy * 0.5f, hz = sz * 0.5f;
                Face(mat, new Vector3(cx - hx, cy - hy, cz - hz), new Vector3(cx + hx, cy - hy, cz - hz), new Vector3(cx + hx, cy + hy, cz - hz), new Vector3(cx - hx, cy + hy, cz - hz), Vector3.back, sx, sy);
                Face(mat, new Vector3(cx + hx, cy - hy, cz + hz), new Vector3(cx - hx, cy - hy, cz + hz), new Vector3(cx - hx, cy + hy, cz + hz), new Vector3(cx + hx, cy + hy, cz + hz), Vector3.forward, sx, sy);
                Face(mat, new Vector3(cx - hx, cy - hy, cz + hz), new Vector3(cx - hx, cy - hy, cz - hz), new Vector3(cx - hx, cy + hy, cz - hz), new Vector3(cx - hx, cy + hy, cz + hz), Vector3.left, sz, sy);
                Face(mat, new Vector3(cx + hx, cy - hy, cz - hz), new Vector3(cx + hx, cy - hy, cz + hz), new Vector3(cx + hx, cy + hy, cz + hz), new Vector3(cx + hx, cy + hy, cz - hz), Vector3.right, sz, sy);
                Face(mat, new Vector3(cx - hx, cy + hy, cz - hz), new Vector3(cx + hx, cy + hy, cz - hz), new Vector3(cx + hx, cy + hy, cz + hz), new Vector3(cx - hx, cy + hy, cz + hz), Vector3.up, sx, sz);
                Face(mat, new Vector3(cx - hx, cy - hy, cz + hz), new Vector3(cx + hx, cy - hy, cz + hz), new Vector3(cx + hx, cy - hy, cz - hz), new Vector3(cx - hx, cy - hy, cz - hz), Vector3.down, sx, sz);
            }

            void Face(int mat, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 n, float su, float sv)
            {
                int i = _v.Count;
                _v.Add(a); _v.Add(b); _v.Add(c); _v.Add(d);
                _n.Add(n); _n.Add(n); _n.Add(n); _n.Add(n);
                _uv.Add(new Vector2(0f, 0f));
                _uv.Add(new Vector2(su * 0.45f, 0f));
                _uv.Add(new Vector2(su * 0.45f, sv * 0.45f));
                _uv.Add(new Vector2(0f, sv * 0.45f));
                List<int> t = _tris[Mathf.Clamp(mat, 0, _tris.Length - 1)];
                t.Add(i); t.Add(i + 2); t.Add(i + 1);
                t.Add(i); t.Add(i + 3); t.Add(i + 2);
            }

            public Mesh ToMesh(string name)
            {
                var mesh = new Mesh { name = name };
                mesh.SetVertices(_v);
                mesh.SetNormals(_n);
                mesh.SetUVs(0, _uv);
                mesh.subMeshCount = CommercialStripMaterials.Count;
                for (int i = 0; i < _tris.Length; i++)
                    mesh.SetTriangles(_tris[i], i, true);
                mesh.RecalculateBounds();
                mesh.RecalculateTangents();
                return mesh;
            }
        }
    }
}
