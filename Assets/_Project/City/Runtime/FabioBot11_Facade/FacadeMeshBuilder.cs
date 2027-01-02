using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City
{
    /// <summary>
    /// Builds combined LOD meshes: recessed windows, floor ledges, cornices,
    /// and recessed storefront bays. Shared material slots, no unique textures.
    /// </summary>
    public static class FacadeMeshBuilder
    {
        public const float DoorWidth = 2.4f;
        public const float DoorHeight = 2.8f;
        const float WallSkin = 0.02f;

        public const int SlotWall = 0;
        public const int SlotTrim = 1;
        public const int SlotGlass = 2;
        public const int SlotMetal = 3;
        public const int SlotRoof = 4;
        public const int SlotInterior = 5;
        public const int SlotCount = 6;

        static readonly string[] Faces = { "front", "back", "left", "right" };

        public static Mesh Build(FacadeBuildingSpec spec, FacadeArchetypeParams p, int lod)
        {
            var buf = new MeshBuf();
            float wallH = WallHeight(spec);
            for (int i = 0; i < Faces.Length; i++)
                EmitFace(buf, spec, Faces[i], lod, p, wallH);
            buf.AddBox(SlotRoof, new Vector3(0f, wallH + 0.04f, 0f), new Vector3(Mathf.Max(0.4f, spec.width - 0.08f), 0.08f, Mathf.Max(0.4f, spec.depth - 0.08f)));
            if (lod == 0)
                EmitInterior(buf, spec, wallH);
            return buf.ToMesh("FacadeLOD" + lod);
        }

        public static float WallHeight(FacadeBuildingSpec spec)
        {
            float height = Mathf.Max(3.2f, spec.height);
            if (spec.enterable && (spec.archetype == "tower" || spec.archetype == "resort"))
                return Mathf.Max(height, 4.2f);
            return height;
        }

        static int Stories(FacadeBuildingSpec spec, FacadeArchetypeParams p, float wallH)
        {
            if (spec.stories > 0)
                return Mathf.Max(1, spec.stories);
            return Mathf.Max(1, Mathf.RoundToInt(wallH / Mathf.Max(2.6f, p.floorHeight)));
        }

        static void EmitFace(MeshBuf buf, FacadeBuildingSpec spec, string face, int lod, FacadeArchetypeParams p, float wallH)
        {
            FaceAxes(face, spec.width, spec.depth, out Vector3 origin, out Vector3 uAxis, out Vector3 vAxis, out Vector3 normal, out float span);
            int stories = Stories(spec, p, wallH);
            float floorH = wallH / stories;
            var holes = new List<Vector4>(64);
            var windows = new List<Vector4>(64);
            var bays = new List<Vector3>(8);
            CollectOpenings(face, span, wallH, stories, floorH, p, lod, spec, holes, windows, bays);
            EmitWallWithHoles(buf, SlotWall, origin, uAxis, vAxis, normal, span, wallH, holes);

            if (lod <= 1)
            {
                float recess = lod == 0 ? p.recessDepth : p.recessDepth * 0.7f;
                for (int i = 0; i < windows.Count; i++)
                {
                    Vector4 w = windows[i];
                    EmitRecessedWindow(buf, origin, uAxis, vAxis, normal, w.x, w.y, w.z, w.w, recess, p, lod);
                }
                float bayRecess = lod == 0 ? p.storefrontRecess : p.storefrontRecess * 0.65f;
                for (int i = 0; i < bays.Count; i++)
                {
                    Vector3 bay = bays[i];
                    EmitStorefrontBay(buf, origin, uAxis, vAxis, normal, bay.x, bay.y, p.storefrontBulkhead, bay.z, bayRecess, lod);
                }
            }
            else
            {
                for (int i = 0; i < windows.Count; i++)
                {
                    Vector4 w = windows[i];
                    OrientedQuad(buf, SlotGlass, origin, uAxis, vAxis, normal, w.x - w.z * 0.4f, w.x + w.z * 0.4f, w.y - w.w * 0.4f, w.y + w.w * 0.4f, WallSkin + 0.01f);
                }
                for (int i = 0; i < bays.Count; i++)
                {
                    Vector3 bay = bays[i];
                    OrientedQuad(buf, SlotGlass, origin, uAxis, vAxis, normal, bay.x, bay.y, p.storefrontBulkhead, p.storefrontBulkhead + bay.z, WallSkin + 0.01f);
                }
            }

            if (lod <= 1)
            {
                for (int s = 1; s < stories; s++)
                    OrientedBox(buf, SlotTrim, origin, uAxis, normal, span * 0.5f, s * floorH, p.ledgeDepth * 0.45f, span + 0.04f, p.ledgeHeight, p.ledgeDepth);
            }

            OrientedBox(buf, SlotTrim, origin, uAxis, normal, span * 0.5f, wallH + p.corniceHeight * 0.35f, p.corniceOverhang * 0.4f, span + p.corniceOverhang, p.corniceHeight, p.corniceOverhang);
            if (lod <= 1 && p.parapetHeight >= 0.08f)
            {
                float parapetBase = wallH + p.corniceHeight * 0.2f;
                OrientedQuad(buf, SlotWall, origin, uAxis, vAxis, normal, 0f, span, wallH, parapetBase + p.parapetHeight, WallSkin);
                OrientedBox(buf, SlotWall, origin, uAxis, normal, span * 0.5f, parapetBase + p.parapetHeight + 0.03f, 0.05f, span + 0.04f, 0.06f, 0.12f);
            }

            if (face == "front" && spec.enterable && lod <= 1)
            {
                float doorW = spec.doorWidth > 0.1f ? spec.doorWidth : DoorWidth;
                float doorH = spec.doorHeight > 0.1f ? spec.doorHeight : DoorHeight;
                OrientedBox(buf, SlotTrim, origin, uAxis, normal, span * 0.5f - doorW * 0.5f - 0.08f, doorH * 0.5f, 0.05f, 0.12f, doorH, 0.12f);
                OrientedBox(buf, SlotTrim, origin, uAxis, normal, span * 0.5f + doorW * 0.5f + 0.08f, doorH * 0.5f, 0.05f, 0.12f, doorH, 0.12f);
                OrientedBox(buf, SlotTrim, origin, uAxis, normal, span * 0.5f, doorH + 0.1f, 0.05f, doorW + 0.28f, 0.14f, 0.12f);
            }
        }

        static void CollectOpenings(
            string face, float span, float wallH, int stories, float floorH, FacadeArchetypeParams p, int lod,
            FacadeBuildingSpec spec, List<Vector4> holes, List<Vector4> windows, List<Vector3> bays)
        {
            float doorW = spec.doorWidth > 0.1f ? spec.doorWidth : DoorWidth;
            float doorH = spec.doorHeight > 0.1f ? spec.doorHeight : DoorHeight;
            float ww = lod == 2 ? p.windowWidth * 0.85f : p.windowWidth;
            float wh = lod == 2 ? p.windowHeight * 0.8f : p.windowHeight;
            int maxCols = lod == 0 ? p.maxColsLod0 : (lod == 1 ? p.maxColsLod1 : p.maxColsLod2);
            float gap = lod == 0 ? p.windowGap : p.windowGap + 0.25f;
            List<float> cols = WindowColumns(span, ww, gap, lod, maxCols);
            bool groundStorefront = p.hasStorefront && face == "front" && spec.enterable;
            if (spec.enterable && face == "front")
                holes.Add(new Vector4(span * 0.5f - doorW * 0.5f, span * 0.5f + doorW * 0.5f, 0f, doorH));

            for (int s = 0; s < stories; s++)
            {
                float y0 = s * floorH;
                if (s == 0 && groundStorefront)
                {
                    float glassH = Mathf.Min(p.storefrontHeight, Mathf.Max(1.6f, floorH - p.storefrontBulkhead - 0.45f));
                    TryBay(span * 0.5f, doorW, span, true, glassH, holes, bays, p.storefrontBulkhead);
                    TryBay(span * 0.5f, doorW, span, false, glassH, holes, bays, p.storefrontBulkhead);
                    continue;
                }

                float yMid = y0 + Mathf.Min(floorH - 0.35f, p.windowSill + wh * 0.5f);
                if (yMid + wh * 0.5f > wallH - 0.2f)
                    yMid = wallH - 0.25f - wh * 0.5f;
                if (yMid - wh * 0.5f < y0 + 0.25f)
                    continue;

                for (int c = 0; c < cols.Count; c++)
                {
                    float u = cols[c];
                    if (spec.enterable && face == "front" && s == 0 && Mathf.Abs(u - span * 0.5f) < doorW * 0.5f + ww * 0.5f + 0.1f)
                        continue;
                    float u0 = u - ww * 0.5f;
                    float u1 = u + ww * 0.5f;
                    if (u0 < 0.2f || u1 > span - 0.2f)
                        continue;
                    holes.Add(new Vector4(u0, u1, yMid - wh * 0.5f, yMid + wh * 0.5f));
                    windows.Add(new Vector4(u, yMid, ww, wh));
                }

                if (s + 1 >= p.maxRowsLod0 && lod == 0)
                    break;
            }
        }

        static void TryBay(float mid, float doorW, float span, bool left, float glassH, List<Vector4> holes, List<Vector3> bays, float bulkhead)
        {
            float u0 = left ? 0.45f : mid + doorW * 0.5f + 0.14f;
            float u1 = left ? mid - doorW * 0.5f - 0.14f : span - 0.45f;
            if (u1 - u0 > 0.55f)
            {
                holes.Add(new Vector4(u0, u1, bulkhead, bulkhead + glassH));
                bays.Add(new Vector3(u0, u1, glassH));
            }
        }

        static List<float> WindowColumns(float span, float winW, float gap, int lod, int maxCols)
        {
            const float margin = 0.7f;
            float usable = Mathf.Max(1.2f, span - margin * 2f);
            int cols = Mathf.Max(1, (int)(usable / (winW + gap)));
            cols = Mathf.Min(cols, maxCols);
            if (lod == 2)
                cols = Mathf.Max(1, Mathf.Min(cols, 4));
            float spacing = usable / cols;
            float start = margin + spacing * 0.5f;
            var list = new List<float>(cols);
            for (int c = 0; c < cols; c++)
                list.Add(start + c * spacing);
            return list;
        }

        static void EmitRecessedWindow(
            MeshBuf buf, Vector3 origin, Vector3 uAxis, Vector3 vAxis, Vector3 normal,
            float u, float y, float ww, float wh, float recess, FacadeArchetypeParams p, int lod)
        {
            float u0 = u - ww * 0.5f;
            float u1 = u + ww * 0.5f;
            float v0 = y - wh * 0.5f;
            float v1 = y + wh * 0.5f;
            EmitRecessJambs(buf, SlotWall, origin, uAxis, vAxis, normal, u0, u1, v0, v1, recess);
            float glassInset = WallSkin - recess + 0.015f;
            OrientedQuad(buf, SlotGlass, origin, uAxis, vAxis, normal, u0 + 0.03f, u1 - 0.03f, v0 + 0.03f, v1 - 0.03f, glassInset);
            if (lod == 0)
            {
                float t = p.frameThickness;
                OrientedQuad(buf, SlotTrim, origin, uAxis, vAxis, normal, u0 - t, u1 + t, v1, v1 + t, WallSkin + 0.01f);
                OrientedQuad(buf, SlotTrim, origin, uAxis, vAxis, normal, u0 - t, u1 + t, v0 - t, v0, WallSkin + 0.01f);
                OrientedQuad(buf, SlotTrim, origin, uAxis, vAxis, normal, u0 - t, u0, v0, v1, WallSkin + 0.01f);
                OrientedQuad(buf, SlotTrim, origin, uAxis, vAxis, normal, u1, u1 + t, v0, v1, WallSkin + 0.01f);
                OrientedBox(buf, SlotTrim, origin, uAxis, normal, u, v0 - p.sillHeight * 0.5f, p.sillDepth * 0.45f, ww + 0.16f, p.sillHeight, p.sillDepth);
                OrientedQuad(buf, SlotTrim, origin, uAxis, vAxis, normal, u - 0.02f, u + 0.02f, v0 + 0.06f, v1 - 0.06f, glassInset + 0.01f);
            }
            else if (lod == 1)
            {
                OrientedBox(buf, SlotTrim, origin, uAxis, normal, u, v0 - 0.03f, p.sillDepth * 0.3f, ww + 0.1f, 0.05f, p.sillDepth * 0.7f);
            }
        }

        static void EmitStorefrontBay(
            MeshBuf buf, Vector3 origin, Vector3 uAxis, Vector3 vAxis, Vector3 normal,
            float u0, float u1, float bulkhead, float height, float recess, int lod)
        {
            if (u1 - u0 < 0.55f)
                return;
            float v0 = bulkhead;
            float v1 = bulkhead + height;
            EmitRecessJambs(buf, SlotWall, origin, uAxis, vAxis, normal, u0, u1, v0, v1, recess);
            float glassInset = WallSkin - recess + 0.02f;
            OrientedQuad(buf, SlotGlass, origin, uAxis, vAxis, normal, u0 + 0.05f, u1 - 0.05f, v0 + 0.04f, v1 - 0.08f, glassInset);
            OrientedBox(buf, SlotTrim, origin, uAxis, normal, (u0 + u1) * 0.5f, bulkhead * 0.5f, 0.04f, u1 - u0, bulkhead, 0.1f);
            if (lod <= 1)
                OrientedBox(buf, SlotMetal, origin, uAxis, normal, (u0 + u1) * 0.5f, v1 + 0.04f, 0.06f, u1 - u0 + 0.06f, 0.08f, 0.1f);
            if (lod == 0)
            {
                float mid = (u0 + u1) * 0.5f;
                OrientedQuad(buf, SlotMetal, origin, uAxis, vAxis, normal, mid - 0.025f, mid + 0.025f, v0, v1, glassInset + 0.01f);
            }
        }

        static void EmitRecessJambs(
            MeshBuf buf, int slot, Vector3 origin, Vector3 uAxis, Vector3 vAxis, Vector3 normal,
            float u0, float u1, float v0, float v1, float depth)
        {
            float outer = WallSkin;
            float inner = outer - depth;
            buf.AddQuad(slot,
                Point(origin, uAxis, vAxis, normal, u0, v0, outer),
                Point(origin, uAxis, vAxis, normal, u0, v1, outer),
                Point(origin, uAxis, vAxis, normal, u0, v1, inner),
                Point(origin, uAxis, vAxis, normal, u0, v0, inner),
                uAxis);
            buf.AddQuad(slot,
                Point(origin, uAxis, vAxis, normal, u1, v0, inner),
                Point(origin, uAxis, vAxis, normal, u1, v1, inner),
                Point(origin, uAxis, vAxis, normal, u1, v1, outer),
                Point(origin, uAxis, vAxis, normal, u1, v0, outer),
                -uAxis);
            buf.AddQuad(slot,
                Point(origin, uAxis, vAxis, normal, u0, v1, outer),
                Point(origin, uAxis, vAxis, normal, u1, v1, outer),
                Point(origin, uAxis, vAxis, normal, u1, v1, inner),
                Point(origin, uAxis, vAxis, normal, u0, v1, inner),
                Vector3.down);
            buf.AddQuad(slot,
                Point(origin, uAxis, vAxis, normal, u0, v0, inner),
                Point(origin, uAxis, vAxis, normal, u1, v0, inner),
                Point(origin, uAxis, vAxis, normal, u1, v0, outer),
                Point(origin, uAxis, vAxis, normal, u0, v0, outer),
                Vector3.up);
        }

        static void EmitWallWithHoles(
            MeshBuf buf, int slot, Vector3 origin, Vector3 uAxis, Vector3 vAxis, Vector3 normal,
            float span, float height, List<Vector4> holes)
        {
            var us = new List<float> { 0f, span };
            var vs = new List<float> { 0f, height };
            for (int i = 0; i < holes.Count; i++)
            {
                Vector4 h = holes[i];
                float u0 = Mathf.Clamp(h.x, 0f, span);
                float u1 = Mathf.Clamp(h.y, 0f, span);
                float v0 = Mathf.Clamp(h.z, 0f, height);
                float v1 = Mathf.Clamp(h.w, 0f, height);
                if (u1 - u0 < 0.04f || v1 - v0 < 0.04f)
                    continue;
                holes[i] = new Vector4(u0, u1, v0, v1);
                AddUnique(us, u0);
                AddUnique(us, u1);
                AddUnique(vs, v0);
                AddUnique(vs, v1);
            }
            us.Sort();
            vs.Sort();
            for (int i = 0; i < us.Count - 1; i++)
            {
                for (int j = 0; j < vs.Count - 1; j++)
                {
                    float u0 = us[i];
                    float u1 = us[i + 1];
                    float v0 = vs[j];
                    float v1 = vs[j + 1];
                    if (u1 - u0 < 1e-4f || v1 - v0 < 1e-4f)
                        continue;
                    float cu = (u0 + u1) * 0.5f;
                    float cv = (v0 + v1) * 0.5f;
                    bool inside = false;
                    for (int h = 0; h < holes.Count; h++)
                    {
                        Vector4 hole = holes[h];
                        if (hole.x < cu && cu < hole.y && hole.z < cv && cv < hole.w)
                        {
                            inside = true;
                            break;
                        }
                    }
                    if (!inside)
                        OrientedQuad(buf, slot, origin, uAxis, vAxis, normal, u0, u1, v0, v1, WallSkin);
                }
            }
        }

        static void EmitInterior(MeshBuf buf, FacadeBuildingSpec spec, float wallH)
        {
            if (!spec.enterable)
                return;
            float doorW = spec.doorWidth > 0.1f ? spec.doorWidth : DoorWidth;
            float doorH = spec.doorHeight > 0.1f ? spec.doorHeight : DoorHeight;
            float hw = spec.width * 0.5f;
            float hd = spec.depth * 0.5f;
            const float t = 0.04f;
            float innerH = Mathf.Max(doorH + 0.2f, Mathf.Min(wallH - 0.15f, spec.archetype == "tower" || spec.archetype == "resort" ? 4.2f : wallH - 0.15f));
            buf.AddBox(SlotInterior, new Vector3(0f, innerH * 0.5f, hd - t), new Vector3(spec.width - 0.08f, innerH, t));
            buf.AddBox(SlotInterior, new Vector3(-hw + t, innerH * 0.5f, 0f), new Vector3(t, innerH, spec.depth - 0.08f));
            buf.AddBox(SlotInterior, new Vector3(hw - t, innerH * 0.5f, 0f), new Vector3(t, innerH, spec.depth - 0.08f));
            float side = Mathf.Max(0.2f, hw - doorW * 0.5f);
            buf.AddBox(SlotInterior, new Vector3(-hw + side * 0.5f, innerH * 0.5f, -hd + t), new Vector3(side, innerH, t));
            buf.AddBox(SlotInterior, new Vector3(hw - side * 0.5f, innerH * 0.5f, -hd + t), new Vector3(side, innerH, t));
            float headerH = Mathf.Max(0.15f, innerH - doorH);
            buf.AddBox(SlotInterior, new Vector3(0f, doorH + headerH * 0.5f, -hd + t), new Vector3(doorW, headerH, t));
            buf.AddBox(SlotInterior, new Vector3(0f, innerH, 0f), new Vector3(spec.width - 0.1f, 0.06f, spec.depth - 0.1f));
        }

        static void FaceAxes(string face, float width, float depth, out Vector3 origin, out Vector3 uAxis, out Vector3 vAxis, out Vector3 normal, out float span)
        {
            float hw = width * 0.5f;
            float hd = depth * 0.5f;
            vAxis = Vector3.up;
            if (face == "front")
            {
                origin = new Vector3(-hw, 0f, -hd);
                uAxis = Vector3.right;
                normal = Vector3.back;
                span = width;
            }
            else if (face == "back")
            {
                origin = new Vector3(hw, 0f, hd);
                uAxis = Vector3.left;
                normal = Vector3.forward;
                span = width;
            }
            else if (face == "left")
            {
                origin = new Vector3(-hw, 0f, hd);
                uAxis = Vector3.back;
                normal = Vector3.left;
                span = depth;
            }
            else
            {
                origin = new Vector3(hw, 0f, -hd);
                uAxis = Vector3.forward;
                normal = Vector3.right;
                span = depth;
            }
        }

        static Vector3 Point(Vector3 origin, Vector3 uAxis, Vector3 vAxis, Vector3 normal, float u, float v, float nOff)
        {
            return origin + uAxis * u + vAxis * v + normal * nOff;
        }

        static void OrientedQuad(
            MeshBuf buf, int slot, Vector3 origin, Vector3 uAxis, Vector3 vAxis, Vector3 normal,
            float u0, float u1, float v0, float v1, float inset)
        {
            Vector3 o = origin + normal * inset;
            Vector3 p0 = o + uAxis * u0 + vAxis * v0;
            Vector3 p1 = o + uAxis * u1 + vAxis * v0;
            Vector3 p2 = o + uAxis * u1 + vAxis * v1;
            Vector3 p3 = o + uAxis * u0 + vAxis * v1;
            buf.AddQuad(slot, p0, p1, p2, p3, normal);
        }

        static void OrientedBox(MeshBuf buf, int slot, Vector3 origin, Vector3 uAxis, Vector3 normal, float u, float y, float nOff, float su, float sy, float sn)
        {
            Vector3 center = origin + uAxis * u + normal * nOff;
            center.y = y;
            float sx = Mathf.Abs(uAxis.x) * su + Mathf.Abs(normal.x) * sn;
            float sz = Mathf.Abs(uAxis.z) * su + Mathf.Abs(normal.z) * sn;
            if (sx < 1e-4f)
                sx = Mathf.Abs(normal.x) > 0.5f ? sn : su;
            if (sz < 1e-4f)
                sz = Mathf.Abs(normal.z) > 0.5f ? sn : su;
            buf.AddBox(slot, center, new Vector3(Mathf.Max(sx, 0.02f), sy, Mathf.Max(sz, 0.02f)));
        }

        static void AddUnique(List<float> list, float value)
        {
            for (int i = 0; i < list.Count; i++)
            {
                if (Mathf.Abs(list[i] - value) < 1e-4f)
                    return;
            }
            list.Add(value);
        }

        sealed class MeshBuf
        {
            readonly List<Vector3> _v = new List<Vector3>(2048);
            readonly List<Vector3> _n = new List<Vector3>(2048);
            readonly List<Vector2> _uv = new List<Vector2>(2048);
            readonly List<int>[] _tris;

            public MeshBuf()
            {
                _tris = new List<int>[SlotCount];
                for (int i = 0; i < SlotCount; i++)
                    _tris[i] = new List<int>(1024);
            }

            public void AddQuad(int slot, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 normal)
            {
                Vector3 geo = Vector3.Cross(p1 - p0, p2 - p0);
                if (Vector3.Dot(geo, normal) < 0f)
                {
                    Vector3 tmp = p1;
                    p1 = p3;
                    p3 = tmp;
                }
                int i0 = AddVert(p0, normal, p0);
                int i1 = AddVert(p1, normal, p0);
                int i2 = AddVert(p2, normal, p0);
                int i3 = AddVert(p3, normal, p0);
                // Unity front faces are clockwise.
                _tris[slot].Add(i0);
                _tris[slot].Add(i2);
                _tris[slot].Add(i1);
                _tris[slot].Add(i0);
                _tris[slot].Add(i3);
                _tris[slot].Add(i2);
            }

            public void AddBox(int slot, Vector3 center, Vector3 size)
            {
                Vector3 h = size * 0.5f;
                Vector3 a = center + new Vector3(-h.x, -h.y, -h.z);
                Vector3 b = center + new Vector3(h.x, -h.y, -h.z);
                Vector3 c = center + new Vector3(h.x, h.y, -h.z);
                Vector3 d = center + new Vector3(-h.x, h.y, -h.z);
                Vector3 e = center + new Vector3(-h.x, -h.y, h.z);
                Vector3 f = center + new Vector3(h.x, -h.y, h.z);
                Vector3 g = center + new Vector3(h.x, h.y, h.z);
                Vector3 i = center + new Vector3(-h.x, h.y, h.z);
                AddQuad(slot, b, a, d, c, Vector3.back);
                AddQuad(slot, e, f, g, i, Vector3.forward);
                AddQuad(slot, f, b, c, g, Vector3.right);
                AddQuad(slot, a, e, i, d, Vector3.left);
                AddQuad(slot, d, i, g, c, Vector3.up);
                AddQuad(slot, a, b, f, e, Vector3.down);
            }

            int AddVert(Vector3 p, Vector3 n, Vector3 uvOrigin)
            {
                int idx = _v.Count;
                _v.Add(p);
                _n.Add(n);
                _uv.Add(new Vector2(p.x - uvOrigin.x + p.z - uvOrigin.z, p.y));
                return idx;
            }

            public Mesh ToMesh(string name)
            {
                var mesh = new Mesh { name = name, indexFormat = _v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                mesh.SetVertices(_v);
                mesh.SetNormals(_n);
                mesh.SetUVs(0, _uv);
                mesh.subMeshCount = SlotCount;
                for (int s = 0; s < SlotCount; s++)
                    mesh.SetTriangles(_tris[s], s, true);
                mesh.RecalculateBounds();
                mesh.RecalculateTangents();
                mesh.UploadMeshData(false);
                return mesh;
            }
        }
    }
}
