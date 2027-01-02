using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City.FabioBot15
{
    /// <summary>
    /// Procedural Downtown meshes: Art Deco mid-rises and blue-green curtain-wall towers.
    /// Shared materials, three LODs, no per-building textures.
    /// </summary>
    public static class FabioBot15MeshBuild
    {
        public const int SlotWall = 0;
        public const int SlotTrim = 1;
        public const int SlotGlass = 2;
        public const int SlotMetal = 3;
        public const int SlotRoof = 4;
        public const int SlotGrime = 5;
        public const int SlotCount = 6;

        public struct Spec
        {
            public float Width;
            public float Depth;
            public float Height;
            public int Stories;
            public bool Enterable;
            public int Seed;
            public FabioBot15DowntownSelect.Style Style;
        }

        public static Mesh[] BuildLods(Spec spec)
        {
            var lods = new Mesh[3];
            for (int lod = 0; lod < 3; lod++)
                lods[lod] = spec.Style == FabioBot15DowntownSelect.Style.GlassTower
                    ? BuildGlassTower(spec, lod)
                    : BuildDeco(spec, lod);
            return lods;
        }

        static Mesh BuildDeco(Spec spec, int lod)
        {
            var buf = new Buf();
            float w = Mathf.Max(4f, spec.Width);
            float d = Mathf.Max(4f, spec.Depth);
            float h = Mathf.Max(7f, spec.Height);
            int stories = Mathf.Max(2, spec.Stories);
            float floorH = h / stories;
            float setback = (h >= 16f && stories >= 5) ? Mathf.Min(1.6f, w * 0.08f) : 0f;
            int setbackStory = setback > 0.1f ? Mathf.Max(3, stories - 2) : stories;
            float bodyH = setbackStory * floorH;
            float upperH = h - bodyH;

            buf.Box(SlotWall, 0f, bodyH * 0.5f, 0f, w, bodyH, d);
            if (upperH > 0.4f)
                buf.Box(SlotWall, 0f, bodyH + upperH * 0.5f, 0f, w - setback * 2f, upperH, d - setback * 2f);

            // Ground-floor AO / grime skirt.
            buf.Box(SlotGrime, 0f, 0.18f, 0f, w + 0.04f, 0.36f, d + 0.04f);

            int pierEvery = lod == 0 ? 1 : 2;
            float pierW = lod == 2 ? 0.28f : 0.38f;
            AddPiers(buf, w, d, bodyH, pierW, pierEvery, spec.Enterable);
            if (upperH > 0.4f)
                AddPiers(buf, w - setback * 2f, d - setback * 2f, upperH, pierW * 0.9f, pierEvery, false, bodyH);

            if (lod <= 1)
            {
                for (int s = 1; s < stories; s++)
                {
                    float y = s * floorH;
                    float sw = s >= setbackStory ? w - setback * 2f : w;
                    float sd = s >= setbackStory ? d - setback * 2f : d;
                    buf.Box(SlotTrim, 0f, y, 0f, sw + 0.08f, 0.16f, sd + 0.08f);
                }
            }

            AddDecoWindows(buf, spec, w, d, h, stories, floorH, setback, setbackStory, lod);
            AddCrown(buf, w, d, h, setback, lod);
            AddRoofClutter(buf, w - setback * 2f, d - setback * 2f, h, spec.Seed, lod);
            return buf.ToMesh(lod == 0 ? "FabioBot15_Deco_LOD0" : lod == 1 ? "FabioBot15_Deco_LOD1" : "FabioBot15_Deco_LOD2");
        }

        static void AddPiers(Buf buf, float w, float d, float h, float pierW, int every, bool enterable, float y0 = 0f)
        {
            float hw = w * 0.5f;
            float hd = d * 0.5f;
            int colsX = Mathf.Max(2, Mathf.RoundToInt(w / 3.1f));
            int colsZ = Mathf.Max(2, Mathf.RoundToInt(d / 3.1f));
            for (int i = 0; i <= colsX; i += every)
            {
                float x = -hw + (w * i / colsX);
                buf.Box(SlotTrim, x, y0 + h * 0.5f, -hd - 0.08f, pierW, h, 0.18f);
                buf.Box(SlotTrim, x, y0 + h * 0.5f, hd + 0.08f, pierW, h, 0.18f);
            }
            for (int i = 0; i <= colsZ; i += every)
            {
                float z = -hd + (d * i / colsZ);
                buf.Box(SlotTrim, -hw - 0.08f, y0 + h * 0.5f, z, 0.18f, h, pierW);
                buf.Box(SlotTrim, hw + 0.08f, y0 + h * 0.5f, z, 0.18f, h, pierW);
            }
            if (enterable)
            {
                // Keep the 2.4 m doorway readable: no pier in the opening.
            }
        }

        static void AddDecoWindows(Buf buf, Spec spec, float w, float d, float h, int stories, float floorH, float setback, int setbackStory, int lod)
        {
            int maxCols = lod == 0 ? 8 : lod == 1 ? 5 : 3;
            AddFaceWindows(buf, spec, "front", w, d, stories, floorH, setback, setbackStory, maxCols, lod);
            AddFaceWindows(buf, spec, "back", w, d, stories, floorH, setback, setbackStory, maxCols, lod);
            AddFaceWindows(buf, spec, "left", w, d, stories, floorH, setback, setbackStory, maxCols, lod);
            AddFaceWindows(buf, spec, "right", w, d, stories, floorH, setback, setbackStory, maxCols, lod);
        }

        static void AddFaceWindows(Buf buf, Spec spec, string face, float w, float d, int stories, float floorH, float setback, int setbackStory, int maxCols, int lod)
        {
            bool alongX = face == "front" || face == "back";
            float span = alongX ? w : d;
            float sign = (face == "front" || face == "left") ? -1f : 1f;
            int cols = Mathf.Clamp(Mathf.RoundToInt(span / 2.6f), 1, maxCols);
            float margin = 0.85f;
            float usable = Mathf.Max(1.2f, span - margin * 2f);
            float spacing = usable / cols;
            float winW = lod == 2 ? 0.9f : 1.15f;
            float winH = lod == 2 ? 1.15f : 1.55f;

            for (int s = 0; s < stories; s++)
            {
                float inset = s >= setbackStory ? setback : 0f;
                float faceSpan = span - inset * 2f;
                float y = s * floorH + floorH * 0.55f;
                float nOff = ((alongX ? d : w) * 0.5f) - inset + 0.03f;

                if (s == 0 && spec.Enterable && face == "front")
                {
                    float glassH = 2.35f;
                    float glassY = 0.4f + glassH * 0.5f;
                    float door = 2.4f;
                    float left1 = -faceSpan * 0.5f + 0.4f;
                    float left2 = -door * 0.5f - 0.12f;
                    float right1 = door * 0.5f + 0.12f;
                    float right2 = faceSpan * 0.5f - 0.4f;
                    if (left2 - left1 > 0.6f)
                        PlaceOnFace(buf, SlotGlass, face, (left1 + left2) * 0.5f, glassY, nOff - 0.08f, left2 - left1, glassH, 0.06f);
                    if (right2 - right1 > 0.6f)
                        PlaceOnFace(buf, SlotGlass, face, (right1 + right2) * 0.5f, glassY, nOff - 0.08f, right2 - right1, glassH, 0.06f);
                    // Recessed storefront surround.
                    PlaceOnFace(buf, SlotTrim, face, 0f, 2.9f, nOff + 0.02f, Mathf.Min(faceSpan - 0.3f, 3.1f), 0.16f, 0.12f);
                    continue;
                }

                for (int c = 0; c < cols; c++)
                {
                    float u = -faceSpan * 0.5f + margin + spacing * (c + 0.5f);
                    if (s == 0 && spec.Enterable && face == "front" && Mathf.Abs(u) < 1.4f)
                        continue;
                    PlaceOnFace(buf, SlotGlass, face, u, y, nOff - 0.10f, winW, winH, 0.05f);
                    if (lod == 0)
                    {
                        PlaceOnFace(buf, SlotTrim, face, u, y + winH * 0.5f + 0.05f, nOff + 0.02f, winW + 0.16f, 0.08f, 0.08f);
                        PlaceOnFace(buf, SlotTrim, face, u, y - winH * 0.5f - 0.05f, nOff + 0.04f, winW + 0.2f, 0.08f, 0.14f);
                        PlaceOnFace(buf, SlotGrime, face, u, y - winH * 0.5f - 0.28f, nOff + 0.01f, winW * 0.7f, 0.42f, 0.03f);
                    }
                    else if (lod == 1)
                    {
                        PlaceOnFace(buf, SlotTrim, face, u, y - winH * 0.5f - 0.04f, nOff + 0.03f, winW + 0.12f, 0.06f, 0.1f);
                    }
                }
            }
        }

        static void AddCrown(Buf buf, float w, float d, float h, float setback, int lod)
        {
            float cw = w - setback * 2f;
            float cd = d - setback * 2f;
            buf.Box(SlotTrim, 0f, h + 0.12f, 0f, cw + 0.28f, 0.24f, cd + 0.28f);
            buf.Box(SlotWall, 0f, h + 0.48f, 0f, cw + 0.08f, 0.5f, cd + 0.08f);
            if (lod <= 1)
            {
                buf.Box(SlotTrim, 0f, h + 0.86f, 0f, cw * 0.42f, 0.28f, 0.22f);
                buf.Box(SlotTrim, 0f, h + 1.12f, 0f, cw * 0.22f, 0.28f, 0.18f);
                buf.Box(SlotTrim, 0f, h + 1.38f, 0f, 0.28f, 0.32f, 0.18f);
            }
            // Roof-line grime.
            buf.Box(SlotGrime, 0f, h - 0.12f, 0f, cw + 0.02f, 0.18f, cd + 0.02f);
        }

        static Mesh BuildGlassTower(Spec spec, int lod)
        {
            var buf = new Buf();
            float w = Mathf.Max(8f, spec.Width);
            float d = Mathf.Max(8f, spec.Depth);
            float h = Mathf.Max(28f, spec.Height);
            int stories = Mathf.Max(8, spec.Stories);
            float floorH = h / stories;
            float setback = h >= 48f ? Mathf.Min(2.2f, w * 0.07f) : 0f;
            int setbackStory = setback > 0.1f ? Mathf.Max(6, stories - 4) : stories;
            float bodyH = setbackStory * floorH;
            float upperH = h - bodyH;

            buf.Box(SlotGlass, 0f, bodyH * 0.5f, 0f, w, bodyH, d);
            if (upperH > 0.4f)
                buf.Box(SlotGlass, 0f, bodyH + upperH * 0.5f, 0f, w - setback * 2f, upperH, d - setback * 2f);

            buf.Box(SlotGrime, 0f, 0.2f, 0f, w + 0.05f, 0.4f, d + 0.05f);

            float mull = lod == 2 ? 0.12f : 0.08f;
            int step = lod == 0 ? 1 : lod == 1 ? 2 : 3;
            AddMullions(buf, w, d, bodyH, floorH, mull, step, 0f);
            if (upperH > 0.4f)
                AddMullions(buf, w - setback * 2f, d - setback * 2f, upperH, floorH, mull, step, bodyH);

            if (spec.Enterable)
            {
                float hd = d * 0.5f;
                buf.Box(SlotGlass, -((w * 0.5f) - 1.6f) * 0.5f - 0.7f, 1.5f, -hd - 0.06f, Mathf.Max(1.2f, w * 0.5f - 1.6f), 2.4f, 0.05f);
                buf.Box(SlotGlass, ((w * 0.5f) - 1.6f) * 0.5f + 0.7f, 1.5f, -hd - 0.06f, Mathf.Max(1.2f, w * 0.5f - 1.6f), 2.4f, 0.05f);
                buf.Box(SlotMetal, 0f, 2.95f, -hd - 0.1f, 3.0f, 0.12f, 0.16f);
            }

            // Mechanical crown / parapet.
            float cw = w - setback * 2f;
            float cd = d - setback * 2f;
            buf.Box(SlotMetal, 0f, h + 0.1f, 0f, cw + 0.16f, 0.2f, cd + 0.16f);
            buf.Box(SlotRoof, 0f, h + 0.22f, 0f, cw - 0.2f, 0.08f, cd - 0.2f);
            if (lod <= 1)
            {
                buf.Box(SlotMetal, cw * 0.18f, h + 1.3f, cd * 0.12f, 3.2f, 2.2f, 2.6f);
                buf.Box(SlotMetal, -cw * 0.2f, h + 0.7f, -cd * 0.16f, 1.8f, 1.0f, 1.4f);
            }
            buf.Box(SlotGrime, 0f, h - 0.1f, 0f, cw, 0.16f, cd);
            return buf.ToMesh(lod == 0 ? "FabioBot15_Glass_LOD0" : lod == 1 ? "FabioBot15_Glass_LOD1" : "FabioBot15_Glass_LOD2");
        }

        static void AddMullions(Buf buf, float w, float d, float h, float floorH, float mull, int step, float y0)
        {
            float hw = w * 0.5f;
            float hd = d * 0.5f;
            int colsX = Mathf.Max(3, Mathf.RoundToInt(w / 1.55f));
            int colsZ = Mathf.Max(3, Mathf.RoundToInt(d / 1.55f));
            int stories = Mathf.Max(1, Mathf.RoundToInt(h / Mathf.Max(2.6f, floorH)));
            for (int i = 0; i <= colsX; i += step)
            {
                float x = -hw + w * i / colsX;
                buf.Box(SlotMetal, x, y0 + h * 0.5f, -hd - 0.04f, mull, h, 0.08f);
                buf.Box(SlotMetal, x, y0 + h * 0.5f, hd + 0.04f, mull, h, 0.08f);
            }
            for (int i = 0; i <= colsZ; i += step)
            {
                float z = -hd + d * i / colsZ;
                buf.Box(SlotMetal, -hw - 0.04f, y0 + h * 0.5f, z, 0.08f, h, mull);
                buf.Box(SlotMetal, hw + 0.04f, y0 + h * 0.5f, z, 0.08f, h, mull);
            }
            for (int s = 0; s <= stories; s += step)
            {
                float y = y0 + Mathf.Min(h, s * floorH);
                buf.Box(SlotMetal, 0f, y, -hd - 0.04f, w, mull, 0.08f);
                buf.Box(SlotMetal, 0f, y, hd + 0.04f, w, mull, 0.08f);
                buf.Box(SlotMetal, -hw - 0.04f, y, 0f, 0.08f, mull, d);
                buf.Box(SlotMetal, hw + 0.04f, y, 0f, 0.08f, mull, d);
            }
        }

        static void AddRoofClutter(Buf buf, float w, float d, float h, int seed, int lod)
        {
            buf.Box(SlotRoof, 0f, h + 0.05f, 0f, Mathf.Max(1f, w - 0.3f), 0.08f, Mathf.Max(1f, d - 0.3f));
            if (lod == 2)
                return;
            float hx = ((seed >> 3) & 7) / 7f * 0.3f - 0.15f;
            float hz = ((seed >> 6) & 7) / 7f * 0.3f - 0.15f;
            buf.Box(SlotMetal, hx * w, h + 0.55f, hz * d, 1.6f, 0.9f, 1.2f);
            if (lod == 0)
            {
                buf.Box(SlotMetal, -w * 0.22f, h + 0.7f, d * 0.18f, 1.3f, 1.1f, 1.1f);
                buf.Cylinder(SlotMetal, w * 0.2f, h + 0.12f, -d * 0.18f, 0.7f, 1.6f, 8);
            }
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
            readonly List<Vector3> _v = new List<Vector3>(2048);
            readonly List<Vector3> _n = new List<Vector3>(2048);
            readonly List<Vector2> _uv = new List<Vector2>(2048);
            readonly List<int>[] _sub = new List<int>[SlotCount];

            public Buf()
            {
                for (int i = 0; i < SlotCount; i++)
                    _sub[i] = new List<int>(1024);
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

            public void Cylinder(int slot, float cx, float cy, float cz, float radius, float height, int segments)
            {
                for (int i = 0; i < segments; i++)
                {
                    float a0 = (i / (float)segments) * Mathf.PI * 2f;
                    float a1 = ((i + 1) / (float)segments) * Mathf.PI * 2f;
                    Vector3 p0 = new Vector3(cx + Mathf.Cos(a0) * radius, cy, cz + Mathf.Sin(a0) * radius);
                    Vector3 p1 = new Vector3(cx + Mathf.Cos(a1) * radius, cy, cz + Mathf.Sin(a1) * radius);
                    Vector3 p2 = new Vector3(p1.x, cy + height, p1.z);
                    Vector3 p3 = new Vector3(p0.x, cy + height, p0.z);
                    Vector3 n = new Vector3(Mathf.Cos((a0 + a1) * 0.5f), 0f, Mathf.Sin((a0 + a1) * 0.5f));
                    Quad(slot, p0, p1, p2, p3, n);
                }
            }

            void Quad(int slot, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n)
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
