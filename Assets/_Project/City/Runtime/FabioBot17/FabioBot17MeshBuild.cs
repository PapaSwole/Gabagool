using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City.FabioBot17
{
    /// <summary>
    /// Low-poly residential meshes: Spanish Colonial Revival homes and
    /// cantilevered mid-century glass-and-concrete houses. Three LODs.
    /// </summary>
    public static class FabioBot17MeshBuild
    {
        public const int SlotWall = 0;
        public const int SlotRoof = 1;
        public const int SlotTrim = 2;
        public const int SlotGlass = 3;
        public const int SlotMetal = 4;
        public const int SlotWood = 5;
        public const int SlotCourt = 6;
        public const int SlotGrime = 7;
        public const int SlotCount = 8;

        public struct Spec
        {
            public float Width;
            public float Depth;
            public float Height;
            public int Stories;
            public int Seed;
            public FabioBot17ResidentialSelect.Style Style;
        }

        public static Mesh[] BuildLods(Spec spec)
        {
            var lods = new Mesh[3];
            for (int lod = 0; lod < 3; lod++)
            {
                lods[lod] = spec.Style == FabioBot17ResidentialSelect.Style.Midcentury
                    ? BuildMidcentury(spec, lod)
                    : BuildSpanish(spec, lod);
            }
            return lods;
        }

        static Mesh BuildSpanish(Spec spec, int lod)
        {
            var buf = new Buf();
            float w = Mathf.Clamp(spec.Width, 5f, 42f);
            float d = Mathf.Clamp(spec.Depth, 5f, 42f);
            float h = Mathf.Clamp(spec.Height, 3.2f, 12.5f);
            int stories = Mathf.Max(1, spec.Stories);
            float eave = Mathf.Max(2.6f, h * 0.78f);
            float ridge = h + 0.42f;
            float hd = d * 0.5f;

            buf.Box(SlotWall, 0f, eave * 0.5f, 0f, w, eave, d);
            HipRoof(buf, SlotRoof, w + 0.55f, d + 0.55f, eave, ridge, w >= d);
            if (lod <= 1)
            {
                buf.Box(SlotTrim, 0f, ridge + 0.04f, 0f, w >= d ? w * 0.42f : 0.16f, 0.1f, w >= d ? 0.16f : d * 0.42f);
                buf.Box(SlotGrime, 0f, 0.16f, 0f, w + 0.04f, 0.32f, d + 0.04f);
            }

            if (lod == 0)
            {
                AddCourtyard(buf, w, d);
                AddArchPorch(buf, w, d, eave);
                buf.Box(SlotWood, 0f, 1.05f, -hd - 0.04f, 0.95f, 2.1f, 0.08f);
                buf.Box(SlotGrime, 0f, eave - 0.08f, 0f, w + 0.08f, 0.14f, d + 0.08f);
            }

            AddSpanishWindows(buf, w, d, eave, stories, lod, spec.Seed);
            string name = lod == 0 ? "FabioBot17_Spanish_LOD0" : lod == 1 ? "FabioBot17_Spanish_LOD1" : "FabioBot17_Spanish_LOD2";
            return buf.ToMesh(name);
        }

        static void AddCourtyard(Buf buf, float w, float d)
        {
            float hd = d * 0.5f;
            float front = -hd - 1.15f;
            float wallH = 1.05f;
            float thick = 0.16f;
            buf.Box(SlotCourt, 0f, 0.03f, front + 0.45f, w * 0.92f, 0.06f, 1.05f);
            buf.Box(SlotWall, -w * 0.42f, wallH * 0.5f, front, thick, wallH, 1.15f);
            buf.Box(SlotWall, w * 0.42f, wallH * 0.5f, front, thick, wallH, 1.15f);
            buf.Box(SlotWall, -w * 0.24f, wallH * 0.5f, front - 0.5f, w * 0.32f, wallH, thick);
            buf.Box(SlotWall, w * 0.24f, wallH * 0.5f, front - 0.5f, w * 0.32f, wallH, thick);
            buf.Box(SlotTrim, 0f, wallH + 0.05f, front - 0.5f, 1.15f, 0.1f, 0.18f);
        }

        static void AddArchPorch(Buf buf, float w, float d, float eave)
        {
            float hd = d * 0.5f;
            float z = -hd - 0.12f;
            float radius = Mathf.Min(1.15f, w * 0.16f);
            buf.Box(SlotTrim, -radius - 0.08f, 1.15f, z, 0.16f, 2.3f, 0.16f);
            buf.Box(SlotTrim, radius + 0.08f, 1.15f, z, 0.16f, 2.3f, 0.16f);
            int segs = 5;
            for (int i = 0; i < segs; i++)
            {
                float a = Mathf.PI * (i + 0.5f) / segs;
                float x = Mathf.Cos(a) * radius;
                float y = 2.15f + Mathf.Sin(a) * radius * 0.72f;
                buf.Box(SlotTrim, x, y, z, 0.28f, 0.16f, 0.18f);
            }
            buf.Box(SlotTrim, 0f, Mathf.Min(eave - 0.15f, 3.15f), z, radius * 2.3f, 0.1f, 0.2f);
        }

        static void AddSpanishWindows(Buf buf, float w, float d, float eave, int stories, int lod, int seed)
        {
            int maxCols = lod == 0 ? 4 : lod == 1 ? 3 : 2;
            AddHouseWindows(buf, "front", w, d, eave, stories, maxCols, lod, true, seed);
            AddHouseWindows(buf, "back", w, d, eave, stories, maxCols, lod, false, seed);
            AddHouseWindows(buf, "left", w, d, eave, stories, maxCols, lod, false, seed);
            AddHouseWindows(buf, "right", w, d, eave, stories, maxCols, lod, false, seed);
        }

        static Mesh BuildMidcentury(Spec spec, int lod)
        {
            var buf = new Buf();
            float w = Mathf.Clamp(spec.Width, 6f, 42f);
            float d = Mathf.Clamp(spec.Depth, 6f, 42f);
            float h = Mathf.Clamp(spec.Height, 3.2f, 11.5f);
            int stories = Mathf.Max(1, spec.Stories);
            float lowerH = Mathf.Max(2.2f, h * 0.50f);
            float upperH = Mathf.Max(1.1f, h - lowerH);
            float cant = Mathf.Min(1.2f, d * 0.14f);
            float hw = w * 0.5f;
            float hd = d * 0.5f;

            buf.Box(SlotWall, 0f, lowerH * 0.5f, 0.08f, w * 0.92f, lowerH, d * 0.86f);
            buf.Box(SlotWall, 0f, lowerH + upperH * 0.5f, -cant * 0.45f, w, upperH, d);
            buf.Box(SlotRoof, 0f, h + 0.08f, -cant * 0.2f, w + 1.15f, 0.16f, d + 1.05f);
            if (lod <= 1)
            {
                buf.Box(SlotGrime, 0f, 0.16f, 0f, w + 0.04f, 0.32f, d + 0.04f);
                float carportX = ((spec.Seed & 1) == 0) ? hw + 1.15f : -hw - 1.15f;
                buf.Box(SlotRoof, carportX, h * 0.72f, -0.2f, 2.3f, 0.12f, d * 0.72f);
            }
            if (lod == 0)
            {
                float carportX = ((spec.Seed & 1) == 0) ? hw + 1.15f : -hw - 1.15f;
                buf.Box(SlotMetal, carportX, h * 0.36f, -d * 0.22f, 0.1f, h * 0.72f, 0.1f);
                buf.Box(SlotMetal, carportX, h * 0.36f, d * 0.18f, 0.1f, h * 0.72f, 0.1f);
                buf.Box(SlotWood, 0f, 1.05f, -hd - cant * 0.45f - 0.04f, 1.05f, 2.1f, 0.08f);
                buf.Box(SlotGrime, 0f, h - 0.06f, 0f, w + 0.1f, 0.12f, d + 0.1f);
            }

            AddMidcenturyGlass(buf, w, d, h, lowerH, stories, cant, lod);
            string name = lod == 0 ? "FabioBot17_Mcm_LOD0" : lod == 1 ? "FabioBot17_Mcm_LOD1" : "FabioBot17_Mcm_LOD2";
            return buf.ToMesh(name);
        }

        static void AddMidcenturyGlass(Buf buf, float w, float d, float h, float lowerH, int stories, float cant, int lod)
        {
            int cols = lod == 0 ? Mathf.Clamp(Mathf.RoundToInt(w / 2.6f), 2, 5) : lod == 1 ? 3 : 2;
            float glassH = lod == 2 ? 0.85f : 1.35f;
            float yUpper = lowerH + (h - lowerH) * 0.52f;
            float nFront = d * 0.5f + cant * 0.45f + 0.03f;
            for (int c = 0; c < cols; c++)
            {
                float u = -w * 0.5f + 0.7f + (w - 1.4f) * (c + 0.5f) / cols;
                PlaceOnFace(buf, SlotGlass, "front", u, yUpper, nFront, 1.35f, glassH, 0.05f);
                PlaceOnFace(buf, SlotGlass, "back", u, yUpper, d * 0.5f + 0.03f, 1.2f, glassH * 0.9f, 0.05f);
                if (lod == 0)
                {
                    PlaceOnFace(buf, SlotMetal, "front", u, yUpper, nFront + 0.02f, 0.05f, glassH + 0.08f, 0.04f);
                    PlaceOnFace(buf, SlotMetal, "front", u, yUpper + glassH * 0.5f, nFront + 0.02f, 1.4f, 0.05f, 0.04f);
                    PlaceOnFace(buf, SlotGrime, "front", u, yUpper - glassH * 0.5f - 0.22f, nFront + 0.01f, 0.9f, 0.32f, 0.03f);
                }
                else if (lod == 1)
                {
                    PlaceOnFace(buf, SlotMetal, "front", u, yUpper - glassH * 0.5f - 0.04f, nFront + 0.02f, 1.4f, 0.05f, 0.08f);
                }
            }
            if (stories > 1 && lod <= 1)
            {
                PlaceOnFace(buf, SlotGlass, "front", -w * 0.22f, lowerH * 0.55f, d * 0.43f, 1.5f, 1.15f, 0.05f);
                PlaceOnFace(buf, SlotGlass, "front", w * 0.22f, lowerH * 0.55f, d * 0.43f, 1.5f, 1.15f, 0.05f);
            }
        }

        static void AddHouseWindows(Buf buf, string face, float w, float d, float eave, int stories, int maxCols, int lod, bool skipDoor, int seed)
        {
            bool alongX = face == "front" || face == "back";
            float span = alongX ? w : d;
            int cols = Mathf.Clamp(Mathf.RoundToInt(span / 3.1f), 1, maxCols);
            float margin = 0.85f;
            float usable = Mathf.Max(1.1f, span - margin * 2f);
            float spacing = usable / cols;
            float winW = lod == 2 ? 0.7f : 0.85f;
            float winH = lod == 2 ? 0.85f : 1.15f;
            float nOff = ((alongX ? d : w) * 0.5f) + 0.03f;
            int floorCount = lod == 2 ? 1 : stories;

            for (int s = 0; s < floorCount; s++)
            {
                float y = (s + 0.58f) * (eave / Mathf.Max(1, stories));
                for (int c = 0; c < cols; c++)
                {
                    float u = -span * 0.5f + margin + spacing * (c + 0.5f);
                    if (skipDoor && s == 0 && face == "front" && Mathf.Abs(u) < 0.85f)
                        continue;
                    if (lod == 2 && ((c + s + seed) & 1) == 1)
                        continue;
                    PlaceOnFace(buf, SlotGlass, face, u, y, nOff, winW, winH, 0.04f);
                    if (lod == 0)
                    {
                        PlaceOnFace(buf, SlotTrim, face, u, y + winH * 0.5f + 0.04f, nOff + 0.02f, winW + 0.12f, 0.07f, 0.07f);
                        PlaceOnFace(buf, SlotTrim, face, u, y - winH * 0.5f - 0.04f, nOff + 0.03f, winW + 0.16f, 0.07f, 0.12f);
                        PlaceOnFace(buf, SlotTrim, face, u - winW * 0.5f, y, nOff + 0.02f, 0.06f, winH, 0.06f);
                        PlaceOnFace(buf, SlotTrim, face, u + winW * 0.5f, y, nOff + 0.02f, 0.06f, winH, 0.06f);
                        PlaceOnFace(buf, SlotGrime, face, u, y - winH * 0.5f - 0.22f, nOff + 0.01f, winW * 0.7f, 0.32f, 0.03f);
                    }
                    else if (lod == 1)
                    {
                        PlaceOnFace(buf, SlotTrim, face, u, y - winH * 0.5f - 0.03f, nOff + 0.02f, winW + 0.1f, 0.05f, 0.08f);
                    }
                }
            }
        }

        static void HipRoof(Buf buf, int slot, float w, float d, float eave, float ridge, bool ridgeAlongX)
        {
            float hw = w * 0.5f;
            float hd = d * 0.5f;
            if (ridgeAlongX)
            {
                float rx = Mathf.Max(0.4f, hw * 0.38f);
                RoofQuad(buf, slot, new Vector3(-hw, eave, -hd), new Vector3(hw, eave, -hd), new Vector3(rx, ridge, 0f), new Vector3(-rx, ridge, 0f), new Vector3(0f, 0.55f, -0.83f));
                RoofQuad(buf, slot, new Vector3(hw, eave, hd), new Vector3(-hw, eave, hd), new Vector3(-rx, ridge, 0f), new Vector3(rx, ridge, 0f), new Vector3(0f, 0.55f, 0.83f));
                RoofTri(buf, slot, new Vector3(-hw, eave, hd), new Vector3(-hw, eave, -hd), new Vector3(-rx, ridge, 0f), new Vector3(-0.83f, 0.55f, 0f));
                RoofTri(buf, slot, new Vector3(hw, eave, -hd), new Vector3(hw, eave, hd), new Vector3(rx, ridge, 0f), new Vector3(0.83f, 0.55f, 0f));
            }
            else
            {
                float rz = Mathf.Max(0.4f, hd * 0.38f);
                RoofQuad(buf, slot, new Vector3(-hw, eave, hd), new Vector3(-hw, eave, -hd), new Vector3(0f, ridge, -rz), new Vector3(0f, ridge, rz), new Vector3(-0.83f, 0.55f, 0f));
                RoofQuad(buf, slot, new Vector3(hw, eave, -hd), new Vector3(hw, eave, hd), new Vector3(0f, ridge, rz), new Vector3(0f, ridge, -rz), new Vector3(0.83f, 0.55f, 0f));
                RoofTri(buf, slot, new Vector3(-hw, eave, -hd), new Vector3(hw, eave, -hd), new Vector3(0f, ridge, -rz), new Vector3(0f, 0.55f, -0.83f));
                RoofTri(buf, slot, new Vector3(hw, eave, hd), new Vector3(-hw, eave, hd), new Vector3(0f, ridge, rz), new Vector3(0f, 0.55f, 0.83f));
            }
        }

        static void RoofQuad(Buf buf, int slot, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n)
        {
            buf.Quad(slot, p0, p1, p2, p3, n);
            buf.Quad(slot, p0, p3, p2, p1, -n);
        }

        static void RoofTri(Buf buf, int slot, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 n)
        {
            buf.Tri(slot, p0, p1, p2, n);
            buf.Tri(slot, p0, p2, p1, -n);
        }

        static void PlaceOnFace(Buf buf, int slot, string face, float u, float y, float nOff, float su, float sy, float sn)
        {
            if (face == "front")
                buf.Box(slot, u, y, -nOff, su, sy, sn);
            else if (face == "back")
                buf.Box(slot, -u, y, nOff, su, sy, sn);
            else if (face == "left")
                buf.Box(slot, -nOff, y, -u, sn, sy, su);
            else
                buf.Box(slot, nOff, y, u, sn, sy, su);
        }

        sealed class Buf
        {
            readonly List<Vector3> _v = new List<Vector3>(1024);
            readonly List<Vector3> _n = new List<Vector3>(1024);
            readonly List<Vector2> _uv = new List<Vector2>(1024);
            readonly List<int>[] _sub = new List<int>[SlotCount];

            public Buf()
            {
                for (int i = 0; i < SlotCount; i++)
                    _sub[i] = new List<int>(512);
            }

            public void Box(int slot, float cx, float cy, float cz, float sx, float sy, float sz)
            {
                sx = Mathf.Max(0.02f, sx);
                sy = Mathf.Max(0.02f, sy);
                sz = Mathf.Max(0.02f, sz);
                float hx = sx * 0.5f, hy = sy * 0.5f, hz = sz * 0.5f;
                Quad(slot, new Vector3(cx - hx, cy - hy, cz + hz), new Vector3(cx + hx, cy - hy, cz + hz), new Vector3(cx + hx, cy + hy, cz + hz), new Vector3(cx - hx, cy + hy, cz + hz), Vector3.forward);
                Quad(slot, new Vector3(cx + hx, cy - hy, cz - hz), new Vector3(cx - hx, cy - hy, cz - hz), new Vector3(cx - hx, cy + hy, cz - hz), new Vector3(cx + hx, cy + hy, cz - hz), Vector3.back);
                Quad(slot, new Vector3(cx + hx, cy - hy, cz + hz), new Vector3(cx + hx, cy - hy, cz - hz), new Vector3(cx + hx, cy + hy, cz - hz), new Vector3(cx + hx, cy + hy, cz + hz), Vector3.right);
                Quad(slot, new Vector3(cx - hx, cy - hy, cz - hz), new Vector3(cx - hx, cy - hy, cz + hz), new Vector3(cx - hx, cy + hy, cz + hz), new Vector3(cx - hx, cy + hy, cz - hz), Vector3.left);
                Quad(slot, new Vector3(cx - hx, cy + hy, cz + hz), new Vector3(cx + hx, cy + hy, cz + hz), new Vector3(cx + hx, cy + hy, cz - hz), new Vector3(cx - hx, cy + hy, cz - hz), Vector3.up);
                Quad(slot, new Vector3(cx - hx, cy - hy, cz - hz), new Vector3(cx + hx, cy - hy, cz - hz), new Vector3(cx + hx, cy - hy, cz + hz), new Vector3(cx - hx, cy - hy, cz + hz), Vector3.down);
            }

            public void Quad(int slot, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n)
            {
                int i = _v.Count;
                _v.Add(p0); _v.Add(p1); _v.Add(p2); _v.Add(p3);
                _n.Add(n); _n.Add(n); _n.Add(n); _n.Add(n);
                _uv.Add(new Vector2(0f, 0f));
                _uv.Add(new Vector2(Vector3.Distance(p0, p1) * 0.35f, 0f));
                _uv.Add(new Vector2(Vector3.Distance(p0, p1) * 0.35f, Vector3.Distance(p1, p2) * 0.35f));
                _uv.Add(new Vector2(0f, Vector3.Distance(p1, p2) * 0.35f));
                _sub[slot].Add(i); _sub[slot].Add(i + 1); _sub[slot].Add(i + 2);
                _sub[slot].Add(i); _sub[slot].Add(i + 2); _sub[slot].Add(i + 3);
            }

            public void Tri(int slot, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 n)
            {
                int i = _v.Count;
                _v.Add(p0); _v.Add(p1); _v.Add(p2);
                _n.Add(n); _n.Add(n); _n.Add(n);
                _uv.Add(new Vector2(0f, 0f));
                _uv.Add(new Vector2(Vector3.Distance(p0, p1) * 0.35f, 0f));
                _uv.Add(new Vector2(Vector3.Distance(p0, p1) * 0.18f, Vector3.Distance(p1, p2) * 0.35f));
                _sub[slot].Add(i); _sub[slot].Add(i + 1); _sub[slot].Add(i + 2);
            }

            public Mesh ToMesh(string name)
            {
                var mesh = new Mesh { name = name };
                mesh.indexFormat = _v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                mesh.SetVertices(_v);
                mesh.SetNormals(_n);
                mesh.SetUVs(0, _uv);
                mesh.subMeshCount = SlotCount;
                for (int s = 0; s < SlotCount; s++)
                    mesh.SetTriangles(_sub[s], s, true);
                mesh.RecalculateBounds();
                mesh.RecalculateTangents();
                return mesh;
            }
        }
    }
}
