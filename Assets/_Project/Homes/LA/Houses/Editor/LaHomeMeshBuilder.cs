#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Homes.LA.Editor
{
    public enum LaHomeMatSlot
    {
        Wall = 0,
        Trim = 1,
        Roof = 2,
        Glass = 3,
        Floor = 4,
        InteriorWall = 5,
        Accent = 6,
        Water = 7,
        Yard = 8,
        Furniture = 9
    }

    /// <summary>
    /// Low-poly mesh accumulator. One mesh, many submeshes, shared materials.
    /// </summary>
    public sealed class LaHomeMeshBuf
    {
        public const int SlotCount = 10;

        readonly List<Vector3> _v = new List<Vector3>(2048);
        readonly List<Vector3> _n = new List<Vector3>(2048);
        readonly List<Vector2> _uv = new List<Vector2>(2048);
        readonly List<int>[] _t = new List<int>[SlotCount];

        public LaHomeMeshBuf()
        {
            for (int i = 0; i < SlotCount; i++)
                _t[i] = new List<int>(1024);
        }

        public int TriangleCount
        {
            get
            {
                int n = 0;
                for (int i = 0; i < SlotCount; i++)
                    n += _t[i].Count / 3;
                return n;
            }
        }

        public void AddBox(Vector3 center, Vector3 size, LaHomeMatSlot slot)
        {
            AddBox(center, size, slot, Quaternion.identity);
        }

        public void AddBox(Vector3 center, Vector3 size, LaHomeMatSlot slot, Quaternion rot)
        {
            Vector3 h = size * 0.5f;
            Vector3[] c =
            {
                new Vector3(-h.x, -h.y, -h.z), new Vector3(h.x, -h.y, -h.z),
                new Vector3(h.x, -h.y, h.z), new Vector3(-h.x, -h.y, h.z),
                new Vector3(-h.x, h.y, -h.z), new Vector3(h.x, h.y, -h.z),
                new Vector3(h.x, h.y, h.z), new Vector3(-h.x, h.y, h.z)
            };
            for (int i = 0; i < 8; i++)
                c[i] = center + rot * c[i];

            Quad(c[4], c[5], c[6], c[7], slot); // +Y
            Quad(c[0], c[3], c[2], c[1], slot); // -Y
            Quad(c[3], c[7], c[6], c[2], slot); // +Z
            Quad(c[1], c[5], c[4], c[0], slot); // -Z
            Quad(c[0], c[4], c[7], c[3], slot); // -X
            Quad(c[2], c[6], c[5], c[1], slot); // +X
        }

        public void AddQuad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, LaHomeMatSlot slot)
        {
            Quad(a, b, c, d, slot);
        }

        public void AddCylinder(Vector3 center, float radius, float height, int sides, LaHomeMatSlot slot)
        {
            sides = Mathf.Max(6, sides);
            float y0 = center.y - height * 0.5f;
            float y1 = center.y + height * 0.5f;
            int baseIndex = _v.Count;
            for (int i = 0; i < sides; i++)
            {
                float a = (i / (float)sides) * Mathf.PI * 2f;
                Vector3 n = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                Vector3 p0 = new Vector3(center.x + n.x * radius, y0, center.z + n.z * radius);
                Vector3 p1 = new Vector3(center.x + n.x * radius, y1, center.z + n.z * radius);
                Push(p0, n, new Vector2(i / (float)sides, 0f));
                Push(p1, n, new Vector2(i / (float)sides, 1f));
            }

            List<int> tris = _t[(int)slot];
            for (int i = 0; i < sides; i++)
            {
                int i0 = baseIndex + i * 2;
                int i1 = baseIndex + ((i + 1) % sides) * 2;
                tris.Add(i0);
                tris.Add(i0 + 1);
                tris.Add(i1 + 1);
                tris.Add(i0);
                tris.Add(i1 + 1);
                tris.Add(i1);
            }
        }

        public void AddGableRoof(Vector3 origin, float width, float depth, float rise, float overhang, LaHomeMatSlot slot)
        {
            float hw = width * 0.5f + overhang;
            float hd = depth * 0.5f + overhang;
            float y = origin.y;
            Vector3 l0 = origin + new Vector3(-hw, y, -hd);
            Vector3 r0 = origin + new Vector3(hw, y, -hd);
            Vector3 l1 = origin + new Vector3(-hw, y, hd);
            Vector3 r1 = origin + new Vector3(hw, y, hd);
            Vector3 ridge0 = origin + new Vector3(0f, y + rise, -hd);
            Vector3 ridge1 = origin + new Vector3(0f, y + rise, hd);
            Quad(l0, ridge0, ridge1, l1, slot);
            Quad(r0, r1, ridge1, ridge0, slot);
            // gable ends
            Tri(l0, r0, ridge0, slot);
            Tri(r1, l1, ridge1, slot);
        }

        public void AddHipRoof(Vector3 origin, float width, float depth, float rise, float overhang, LaHomeMatSlot slot)
        {
            float hw = width * 0.5f + overhang;
            float hd = depth * 0.5f + overhang;
            float y = origin.y;
            Vector3 a = origin + new Vector3(-hw, y, -hd);
            Vector3 b = origin + new Vector3(hw, y, -hd);
            Vector3 c = origin + new Vector3(hw, y, hd);
            Vector3 d = origin + new Vector3(-hw, y, hd);
            float ridgeHalf = Mathf.Max(0.4f, hd - hw * 0.55f);
            Vector3 r0 = origin + new Vector3(0f, y + rise, -ridgeHalf);
            Vector3 r1 = origin + new Vector3(0f, y + rise, ridgeHalf);
            Quad(a, b, r0, r0, slot);
            Quad(b, c, r1, r0, slot);
            Quad(c, d, r1, r1, slot);
            Quad(d, a, r0, r1, slot);
        }

        public void AddBarrelRoof(Vector3 origin, float width, float depth, float rise, int ribs, LaHomeMatSlot slot)
        {
            ribs = Mathf.Max(4, ribs);
            float hw = width * 0.5f;
            float hd = depth * 0.5f;
            for (int i = 0; i < ribs; i++)
            {
                float z0 = origin.z - hd + (i / (float)ribs) * depth;
                float z1 = origin.z - hd + ((i + 1) / (float)ribs) * depth;
                Vector3 a = new Vector3(origin.x - hw, origin.y, z0);
                Vector3 b = new Vector3(origin.x + hw, origin.y, z0);
                Vector3 c = new Vector3(origin.x + hw, origin.y, z1);
                Vector3 d = new Vector3(origin.x - hw, origin.y, z1);
                Vector3 ra = new Vector3(origin.x, origin.y + rise, z0);
                Vector3 rb = new Vector3(origin.x, origin.y + rise, z1);
                Quad(a, ra, rb, d, slot);
                Quad(b, c, rb, ra, slot);
            }
        }

        public void AddArch(Vector3 center, float width, float height, float depth, LaHomeMatSlot slot)
        {
            float hw = width * 0.5f;
            AddBox(center + new Vector3(-hw - 0.08f, height * 0.45f, 0f), new Vector3(0.16f, height * 0.9f, depth), slot);
            AddBox(center + new Vector3(hw + 0.08f, height * 0.45f, 0f), new Vector3(0.16f, height * 0.9f, depth), slot);
            int segs = 8;
            float r = hw;
            Vector3 prev = center + new Vector3(-r, height * 0.9f, -depth * 0.5f);
            for (int i = 1; i <= segs; i++)
            {
                float t = i / (float)segs;
                float ang = Mathf.PI - t * Mathf.PI;
                Vector3 next = center + new Vector3(Mathf.Cos(ang) * r, height * 0.9f + Mathf.Sin(ang) * r * 0.55f, -depth * 0.5f);
                Vector3 next2 = next + new Vector3(0f, 0f, depth);
                Vector3 prev2 = prev + new Vector3(0f, 0f, depth);
                Quad(prev, next, next2, prev2, slot);
                prev = next;
            }
        }

        public Mesh ToMesh(string name)
        {
            var mesh = new Mesh { name = name };
            mesh.SetVertices(_v);
            mesh.SetNormals(_n);
            mesh.SetUVs(0, _uv);
            int sub = 0;
            for (int i = 0; i < SlotCount; i++)
            {
                if (_t[i].Count > 0)
                    sub++;
            }

            mesh.subMeshCount = Mathf.Max(1, sub);
            int s = 0;
            for (int i = 0; i < SlotCount; i++)
            {
                if (_t[i].Count == 0)
                    continue;
                mesh.SetTriangles(_t[i], s++);
            }

            mesh.RecalculateBounds();
            mesh.RecalculateTangents();
            return mesh;
        }

        public int[] UsedSlots()
        {
            var list = new List<int>();
            for (int i = 0; i < SlotCount; i++)
            {
                if (_t[i].Count > 0)
                    list.Add(i);
            }

            if (list.Count == 0)
                list.Add(0);
            return list.ToArray();
        }

        void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, LaHomeMatSlot slot)
        {
            Vector3 n = Vector3.Cross(b - a, d - a);
            if (n.sqrMagnitude < 1e-10f)
                n = Vector3.Cross(c - a, d - a);
            n.Normalize();
            int i = _v.Count;
            Push(a, n, new Vector2(0f, 0f));
            Push(b, n, new Vector2(1f, 0f));
            Push(c, n, new Vector2(1f, 1f));
            Push(d, n, new Vector2(0f, 1f));
            List<int> tris = _t[(int)slot];
            tris.Add(i);
            tris.Add(i + 1);
            tris.Add(i + 2);
            tris.Add(i);
            tris.Add(i + 2);
            tris.Add(i + 3);
        }

        void Tri(Vector3 a, Vector3 b, Vector3 c, LaHomeMatSlot slot)
        {
            Vector3 n = Vector3.Cross(b - a, c - a).normalized;
            int i = _v.Count;
            Push(a, n, new Vector2(0f, 0f));
            Push(b, n, new Vector2(1f, 0f));
            Push(c, n, new Vector2(0.5f, 1f));
            List<int> tris = _t[(int)slot];
            tris.Add(i);
            tris.Add(i + 1);
            tris.Add(i + 2);
        }

        void Push(Vector3 p, Vector3 n, Vector2 uv)
        {
            _v.Add(p);
            _n.Add(n);
            _uv.Add(uv);
        }
    }

    public static class LaHomeMeshBuilder
    {
        public const float WallT = 0.18f;
        public const float Ceil = 2.7f;
        public const float DoorW = 1.0f;
        public const float DoorH = 2.1f;
        public const float IntDoorW = 0.9f;

        public struct BuiltMeshes
        {
            public Mesh lod0;
            public Mesh lod1;
            public Mesh lod2;
            public Mesh interior;
            public int[] lod0Slots;
            public int[] lod1Slots;
            public int[] lod2Slots;
            public int[] interiorSlots;
            public int lod0Tris;
            public int lod1Tris;
            public int lod2Tris;
            public int interiorTris;
            public Vector3 houseSize;
            public Vector2 lotSize;
            public Vector3 entryLocal;
        }

        public static BuiltMeshes Build(LaHomeStyle style, int variant)
        {
            switch (style)
            {
                case LaHomeStyle.SpanishColonialRevival:
                    return variant == 0 ? SpanishA() : SpanishB();
                case LaHomeStyle.CraftsmanBungalow:
                    return variant == 0 ? CraftsmanA() : CraftsmanB();
                case LaHomeStyle.MidCenturyModern:
                    return variant == 0 ? MidCenturyA() : MidCenturyB();
                default:
                    return variant == 0 ? MidCenturyA() : MidCenturyB();
            }
        }

        static BuiltMeshes Pack(LaHomeMeshBuf l0, LaHomeMeshBuf l1, LaHomeMeshBuf l2, LaHomeMeshBuf interior,
            string id, Vector3 house, Vector2 lot, Vector3 entry)
        {
            return new BuiltMeshes
            {
                lod0 = l0.ToMesh(id + "_LOD0"),
                lod1 = l1.ToMesh(id + "_LOD1"),
                lod2 = l2.ToMesh(id + "_LOD2"),
                interior = interior.ToMesh(id + "_Interior"),
                lod0Slots = l0.UsedSlots(),
                lod1Slots = l1.UsedSlots(),
                lod2Slots = l2.UsedSlots(),
                interiorSlots = interior.UsedSlots(),
                lod0Tris = l0.TriangleCount,
                lod1Tris = l1.TriangleCount,
                lod2Tris = l2.TriangleCount,
                interiorTris = interior.TriangleCount,
                houseSize = house,
                lotSize = lot,
                entryLocal = entry
            };
        }

        static void Yard(LaHomeMeshBuf m, Vector2 lot)
        {
            m.AddBox(new Vector3(0f, -0.04f, 0f), new Vector3(lot.x, 0.08f, lot.y), LaHomeMatSlot.Yard);
        }

        static void SolidShell(LaHomeMeshBuf m, Vector3 size, LaHomeMatSlot wall, LaHomeMatSlot roof, float roofH)
        {
            m.AddBox(new Vector3(0f, size.y * 0.5f, 0f), size, wall);
            m.AddBox(new Vector3(0f, size.y + roofH * 0.5f, 0f), new Vector3(size.x + 0.3f, roofH, size.z + 0.3f), roof);
        }

        static void WallsWithFrontDoor(LaHomeMeshBuf m, float w, float d, float h, bool holes, LaHomeMatSlot wall)
        {
            float hw = w * 0.5f;
            float hd = d * 0.5f;
            m.AddBox(new Vector3(0f, h * 0.5f, hd - WallT * 0.5f), new Vector3(w, h, WallT), wall);
            m.AddBox(new Vector3(-hw + WallT * 0.5f, h * 0.5f, 0f), new Vector3(WallT, h, d - WallT * 2f), wall);
            m.AddBox(new Vector3(hw - WallT * 0.5f, h * 0.5f, 0f), new Vector3(WallT, h, d - WallT * 2f), wall);

            float zf = -hd + WallT * 0.5f;
            if (!holes)
            {
                m.AddBox(new Vector3(0f, h * 0.5f, zf), new Vector3(w, h, WallT), wall);
                return;
            }

            float side = (w - DoorW) * 0.5f;
            m.AddBox(new Vector3(-hw + side * 0.5f, h * 0.5f, zf), new Vector3(side, h, WallT), wall);
            m.AddBox(new Vector3(hw - side * 0.5f, h * 0.5f, zf), new Vector3(side, h, WallT), wall);
            float lintelH = h - DoorH;
            m.AddBox(new Vector3(0f, DoorH + lintelH * 0.5f, zf), new Vector3(DoorW, lintelH, WallT), wall);
        }

        static void Window(LaHomeMeshBuf m, Vector3 pos, Vector3 size)
        {
            m.AddBox(pos, size, LaHomeMatSlot.Glass);
        }

        static void InteriorRooms(LaHomeMeshBuf m, float w, float d, int beds, bool twoStory)
        {
            float hw = w * 0.5f - WallT;
            float hd = d * 0.5f - WallT;
            m.AddBox(new Vector3(0f, 0.03f, 0f), new Vector3(w - WallT * 2f, 0.06f, d - WallT * 2f), LaHomeMatSlot.Floor);
            m.AddBox(new Vector3(0f, Ceil + 0.04f, 0f), new Vector3(w - WallT * 2f, 0.08f, d - WallT * 2f), LaHomeMatSlot.InteriorWall);

            // Hall spine
            float hallZ = 0.1f;
            PartitionX(m, -0.55f, -hd + 0.2f, hallZ, Ceil);
            PartitionX(m, 0.55f, -hd + 0.2f, hallZ, Ceil);

            // Living / kitchen split
            PartitionZ(m, 0.15f, -hw, -0.7f, Ceil, true);
            PartitionZ(m, 0.15f, 0.7f, hw, Ceil, true);

            FurnishLiving(m, new Vector3(-hw * 0.45f, 0f, -hd * 0.45f));
            FurnishKitchen(m, new Vector3(hw * 0.45f, 0f, -hd * 0.4f));
            FurnishBath(m, new Vector3(hw * 0.55f, 0f, hd * 0.15f));
            FurnishBed(m, new Vector3(-hw * 0.45f, 0f, hd * 0.45f));
            if (beds >= 2)
                FurnishBed(m, new Vector3(0.0f, 0f, hd * 0.5f));
            if (beds >= 3)
                FurnishBed(m, new Vector3(hw * 0.15f, 0f, hd * 0.55f));

            if (twoStory)
            {
                float y = Ceil + 0.2f;
                m.AddBox(new Vector3(0f, y, 0f), new Vector3(w - WallT * 2f, 0.12f, d - WallT * 2f), LaHomeMatSlot.Floor);
                m.AddBox(new Vector3(0f, y + Ceil, 0f), new Vector3(w - WallT * 2f, 0.08f, d - WallT * 2f), LaHomeMatSlot.InteriorWall);
                Stairs(m, new Vector3(hw - 1.3f, 0f, -0.2f), Ceil + 0.2f);
                FurnishBed(m, new Vector3(-hw * 0.4f, y, hd * 0.2f));
                if (beds >= 4)
                    FurnishBed(m, new Vector3(hw * 0.35f, y, hd * 0.25f));
                FurnishBath(m, new Vector3(hw * 0.4f, y, -hd * 0.35f));
            }
        }

        static void PartitionX(LaHomeMeshBuf m, float x, float z0, float z1, float h)
        {
            float zc = (z0 + z1) * 0.5f;
            float len = Mathf.Abs(z1 - z0);
            float gap = IntDoorW;
            if (len < gap + 0.4f)
            {
                m.AddBox(new Vector3(x, h * 0.5f, zc), new Vector3(0.1f, h, len), LaHomeMatSlot.InteriorWall);
                return;
            }

            float side = (len - gap) * 0.5f;
            m.AddBox(new Vector3(x, h * 0.5f, z0 + side * 0.5f), new Vector3(0.1f, h, side), LaHomeMatSlot.InteriorWall);
            m.AddBox(new Vector3(x, h * 0.5f, z1 - side * 0.5f), new Vector3(0.1f, h, side), LaHomeMatSlot.InteriorWall);
            m.AddBox(new Vector3(x, DoorH + (h - DoorH) * 0.5f, zc), new Vector3(0.1f, h - DoorH, gap), LaHomeMatSlot.InteriorWall);
        }

        static void PartitionZ(LaHomeMeshBuf m, float z, float x0, float x1, float h, bool door)
        {
            float xc = (x0 + x1) * 0.5f;
            float len = Mathf.Abs(x1 - x0);
            if (!door || len < IntDoorW + 0.4f)
            {
                m.AddBox(new Vector3(xc, h * 0.5f, z), new Vector3(len, h, 0.1f), LaHomeMatSlot.InteriorWall);
                return;
            }

            float side = (len - IntDoorW) * 0.5f;
            m.AddBox(new Vector3(x0 + side * 0.5f, h * 0.5f, z), new Vector3(side, h, 0.1f), LaHomeMatSlot.InteriorWall);
            m.AddBox(new Vector3(x1 - side * 0.5f, h * 0.5f, z), new Vector3(side, h, 0.1f), LaHomeMatSlot.InteriorWall);
            m.AddBox(new Vector3(xc, DoorH + (h - DoorH) * 0.5f, z), new Vector3(IntDoorW, h - DoorH, 0.1f), LaHomeMatSlot.InteriorWall);
        }

        static void Stairs(LaHomeMeshBuf m, Vector3 origin, float rise)
        {
            int steps = 14;
            float run = 0.26f;
            float h = rise / steps;
            for (int i = 0; i < steps; i++)
            {
                m.AddBox(origin + new Vector3(0f, h * (i + 0.5f), i * run), new Vector3(1.0f, h, run), LaHomeMatSlot.Accent);
            }
        }

        static void FurnishLiving(LaHomeMeshBuf m, Vector3 o)
        {
            m.AddBox(o + new Vector3(0f, 0.28f, 0f), new Vector3(2.1f, 0.45f, 0.85f), LaHomeMatSlot.Furniture);
            m.AddBox(o + new Vector3(0f, 0.55f, -0.32f), new Vector3(2.1f, 0.4f, 0.18f), LaHomeMatSlot.Furniture);
            m.AddBox(o + new Vector3(0f, 0.22f, 1.1f), new Vector3(1.1f, 0.35f, 0.6f), LaHomeMatSlot.Accent);
        }

        static void FurnishKitchen(LaHomeMeshBuf m, Vector3 o)
        {
            m.AddBox(o + new Vector3(0f, 0.45f, 0f), new Vector3(2.2f, 0.9f, 0.62f), LaHomeMatSlot.Accent);
            m.AddBox(o + new Vector3(0.9f, 0.95f, 0f), new Vector3(0.7f, 1.8f, 0.65f), LaHomeMatSlot.Furniture);
            m.AddBox(o + new Vector3(-0.4f, 0.4f, 1.1f), new Vector3(1.2f, 0.75f, 0.8f), LaHomeMatSlot.Accent);
        }

        static void FurnishBed(LaHomeMeshBuf m, Vector3 o)
        {
            m.AddBox(o + new Vector3(0f, 0.28f, 0f), new Vector3(1.6f, 0.4f, 2.05f), LaHomeMatSlot.Furniture);
            m.AddBox(o + new Vector3(0f, 0.55f, -0.9f), new Vector3(1.6f, 0.18f, 0.28f), LaHomeMatSlot.Furniture);
            m.AddBox(o + new Vector3(1.15f, 0.7f, -0.7f), new Vector3(0.5f, 1.4f, 0.45f), LaHomeMatSlot.Accent);
        }

        static void FurnishBath(LaHomeMeshBuf m, Vector3 o)
        {
            m.AddBox(o + new Vector3(-0.4f, 0.22f, 0.3f), new Vector3(0.4f, 0.42f, 0.55f), LaHomeMatSlot.Furniture);
            m.AddBox(o + new Vector3(0.45f, 0.4f, 0.2f), new Vector3(0.55f, 0.8f, 0.45f), LaHomeMatSlot.Furniture);
            m.AddBox(o + new Vector3(0.1f, 0.28f, -0.7f), new Vector3(1.5f, 0.5f, 0.7f), LaHomeMatSlot.Accent);
        }

        static BuiltMeshes SpanishA()
        {
            const float w = 10.2f, d = 12.0f, h = 2.95f;
            Vector2 lot = new Vector2(16f, 22f);
            var l0 = new LaHomeMeshBuf();
            Yard(l0, lot);
            WallsWithFrontDoor(l0, w, d, h, true, LaHomeMatSlot.Wall);
            l0.AddBarrelRoof(new Vector3(0f, h, 0f), w + 0.5f, d + 0.5f, 1.15f, 10, LaHomeMatSlot.Roof);
            l0.AddArch(new Vector3(0f, 0f, -d * 0.5f - 0.05f), DoorW + 0.15f, DoorH, 0.28f, LaHomeMatSlot.Trim);
            Window(l0, new Vector3(-2.6f, 1.5f, -d * 0.5f - 0.02f), new Vector3(1.2f, 1.3f, 0.06f));
            Window(l0, new Vector3(2.6f, 1.5f, -d * 0.5f - 0.02f), new Vector3(1.2f, 1.3f, 0.06f));
            Window(l0, new Vector3(-w * 0.5f - 0.02f, 1.5f, 1.5f), new Vector3(0.06f, 1.2f, 1.3f));
            l0.AddBox(new Vector3(0f, 0.06f, -d * 0.5f - 1.6f), new Vector3(4.2f, 0.12f, 2.4f), LaHomeMatSlot.Yard);
            l0.AddCylinder(new Vector3(-3.4f, 0.7f, -d * 0.5f - 1.5f), 0.18f, 1.4f, 8, LaHomeMatSlot.Accent);

            var l1 = new LaHomeMeshBuf();
            Yard(l1, lot);
            WallsWithFrontDoor(l1, w, d, h, true, LaHomeMatSlot.Wall);
            l1.AddGableRoof(new Vector3(0f, h, 0f), w, d, 1.05f, 0.25f, LaHomeMatSlot.Roof);

            var l2 = new LaHomeMeshBuf();
            SolidShell(l2, new Vector3(w, h, d), LaHomeMatSlot.Wall, LaHomeMatSlot.Roof, 0.9f);

            var interior = new LaHomeMeshBuf();
            InteriorRooms(interior, w, d, 2, false);
            return Pack(l0, l1, l2, interior, "Home_Spanish_A", new Vector3(w, h, d), lot, new Vector3(0f, 0f, -d * 0.5f - 0.4f));
        }

        static BuiltMeshes SpanishB()
        {
            const float w = 12.0f, d = 13.2f, h = 5.85f;
            Vector2 lot = new Vector2(18f, 26f);
            var l0 = new LaHomeMeshBuf();
            Yard(l0, lot);
            WallsWithFrontDoor(l0, w, d, h, true, LaHomeMatSlot.Wall);
            l0.AddBarrelRoof(new Vector3(0f, h, 0f), w + 0.6f, d + 0.6f, 1.25f, 12, LaHomeMatSlot.Roof);
            l0.AddArch(new Vector3(0f, 0f, -d * 0.5f - 0.05f), DoorW + 0.2f, DoorH, 0.3f, LaHomeMatSlot.Trim);
            l0.AddBox(new Vector3(0f, 3.35f, -d * 0.5f - 0.55f), new Vector3(4.4f, 0.12f, 1.1f), LaHomeMatSlot.Trim);
            Window(l0, new Vector3(-3.2f, 1.55f, -d * 0.5f - 0.02f), new Vector3(1.3f, 1.35f, 0.06f));
            Window(l0, new Vector3(3.2f, 1.55f, -d * 0.5f - 0.02f), new Vector3(1.3f, 1.35f, 0.06f));
            Window(l0, new Vector3(-3.2f, 4.3f, -d * 0.5f - 0.02f), new Vector3(1.2f, 1.2f, 0.06f));
            Window(l0, new Vector3(3.2f, 4.3f, -d * 0.5f - 0.02f), new Vector3(1.2f, 1.2f, 0.06f));
            l0.AddBox(new Vector3(0f, 0.05f, d * 0.5f + 2.2f), new Vector3(6f, 0.1f, 3.6f), LaHomeMatSlot.Yard);

            var l1 = new LaHomeMeshBuf();
            Yard(l1, lot);
            WallsWithFrontDoor(l1, w, d, h, true, LaHomeMatSlot.Wall);
            l1.AddGableRoof(new Vector3(0f, h, 0f), w, d, 1.1f, 0.3f, LaHomeMatSlot.Roof);

            var l2 = new LaHomeMeshBuf();
            SolidShell(l2, new Vector3(w, h, d), LaHomeMatSlot.Wall, LaHomeMatSlot.Roof, 1.0f);

            var interior = new LaHomeMeshBuf();
            InteriorRooms(interior, w, d, 3, true);
            return Pack(l0, l1, l2, interior, "Home_Spanish_B", new Vector3(w, h, d), lot, new Vector3(0f, 0f, -d * 0.5f - 0.4f));
        }

        static BuiltMeshes CraftsmanA()
        {
            const float w = 9.2f, d = 11.0f, h = 2.9f;
            Vector2 lot = new Vector2(14f, 20f);
            var l0 = new LaHomeMeshBuf();
            Yard(l0, lot);
            WallsWithFrontDoor(l0, w, d, h, true, LaHomeMatSlot.Wall);
            l0.AddGableRoof(new Vector3(0f, h, 0f), w, d, 1.55f, 0.55f, LaHomeMatSlot.Roof);
            // porch
            l0.AddBox(new Vector3(0f, 0.12f, -d * 0.5f - 1.15f), new Vector3(w * 0.92f, 0.18f, 2.2f), LaHomeMatSlot.Accent);
            l0.AddBox(new Vector3(0f, 2.55f, -d * 0.5f - 1.15f), new Vector3(w * 0.96f, 0.16f, 2.3f), LaHomeMatSlot.Roof);
            l0.AddBox(new Vector3(-3.6f, 1.25f, -d * 0.5f - 2.05f), new Vector3(0.28f, 2.3f, 0.28f), LaHomeMatSlot.Trim);
            l0.AddBox(new Vector3(3.6f, 1.25f, -d * 0.5f - 2.05f), new Vector3(0.28f, 2.3f, 0.28f), LaHomeMatSlot.Trim);
            Window(l0, new Vector3(-2.5f, 1.5f, -d * 0.5f - 0.02f), new Vector3(1.4f, 1.25f, 0.06f));
            Window(l0, new Vector3(2.5f, 1.5f, -d * 0.5f - 0.02f), new Vector3(1.4f, 1.25f, 0.06f));
            l0.AddBox(new Vector3(0f, 1.05f, -d * 0.5f - 0.04f), new Vector3(DoorW + 0.16f, DoorH + 0.1f, 0.08f), LaHomeMatSlot.Trim);

            var l1 = new LaHomeMeshBuf();
            Yard(l1, lot);
            WallsWithFrontDoor(l1, w, d, h, true, LaHomeMatSlot.Wall);
            l1.AddGableRoof(new Vector3(0f, h, 0f), w, d, 1.4f, 0.4f, LaHomeMatSlot.Roof);
            l1.AddBox(new Vector3(0f, 0.1f, -d * 0.5f - 1.0f), new Vector3(w * 0.9f, 0.16f, 2.0f), LaHomeMatSlot.Accent);

            var l2 = new LaHomeMeshBuf();
            SolidShell(l2, new Vector3(w, h, d), LaHomeMatSlot.Wall, LaHomeMatSlot.Roof, 1.2f);

            var interior = new LaHomeMeshBuf();
            InteriorRooms(interior, w, d, 2, false);
            return Pack(l0, l1, l2, interior, "Home_Craftsman_A", new Vector3(w, h, d), lot, new Vector3(0f, 0f, -d * 0.5f - 2.2f));
        }

        static BuiltMeshes CraftsmanB()
        {
            const float w = 11.0f, d = 12.2f, h = 3.05f;
            Vector2 lot = new Vector2(16f, 22f);
            var l0 = new LaHomeMeshBuf();
            Yard(l0, lot);
            WallsWithFrontDoor(l0, w, d, h, true, LaHomeMatSlot.Wall);
            l0.AddGableRoof(new Vector3(0f, h, 0f), w, d, 1.7f, 0.6f, LaHomeMatSlot.Roof);
            l0.AddBox(new Vector3(0f, h + 0.85f, -d * 0.5f + 0.4f), new Vector3(2.4f, 1.3f, 1.6f), LaHomeMatSlot.Wall);
            l0.AddGableRoof(new Vector3(0f, h + 1.4f, -d * 0.5f + 0.4f), 2.4f, 1.6f, 0.55f, 0.15f, LaHomeMatSlot.Roof);
            l0.AddBox(new Vector3(0f, 0.12f, -d * 0.5f - 1.25f), new Vector3(w, 0.18f, 2.4f), LaHomeMatSlot.Accent);
            l0.AddBox(new Vector3(0f, 2.6f, -d * 0.5f - 1.25f), new Vector3(w + 0.2f, 0.16f, 2.5f), LaHomeMatSlot.Roof);
            l0.AddBox(new Vector3(-4.4f, 1.3f, -d * 0.5f - 2.2f), new Vector3(0.32f, 2.4f, 0.32f), LaHomeMatSlot.Trim);
            l0.AddBox(new Vector3(4.4f, 1.3f, -d * 0.5f - 2.2f), new Vector3(0.32f, 2.4f, 0.32f), LaHomeMatSlot.Trim);
            Window(l0, new Vector3(-3.1f, 1.55f, -d * 0.5f - 0.02f), new Vector3(1.5f, 1.3f, 0.06f));
            Window(l0, new Vector3(3.1f, 1.55f, -d * 0.5f - 0.02f), new Vector3(1.5f, 1.3f, 0.06f));

            var l1 = new LaHomeMeshBuf();
            Yard(l1, lot);
            WallsWithFrontDoor(l1, w, d, h, true, LaHomeMatSlot.Wall);
            l1.AddGableRoof(new Vector3(0f, h, 0f), w, d, 1.5f, 0.4f, LaHomeMatSlot.Roof);

            var l2 = new LaHomeMeshBuf();
            SolidShell(l2, new Vector3(w, h, d), LaHomeMatSlot.Wall, LaHomeMatSlot.Roof, 1.3f);

            var interior = new LaHomeMeshBuf();
            InteriorRooms(interior, w, d, 3, false);
            return Pack(l0, l1, l2, interior, "Home_Craftsman_B", new Vector3(w, h, d), lot, new Vector3(0f, 0f, -d * 0.5f - 2.4f));
        }

        static BuiltMeshes MidCenturyA()
        {
            const float w = 12.4f, d = 10.2f, h = 2.85f;
            Vector2 lot = new Vector2(18f, 24f);
            var l0 = new LaHomeMeshBuf();
            Yard(l0, lot);
            WallsWithFrontDoor(l0, w, d, h, true, LaHomeMatSlot.Wall);
            l0.AddBox(new Vector3(0f, h + 0.1f, 0f), new Vector3(w + 1.4f, 0.18f, d + 1.6f), LaHomeMatSlot.Roof);
            // glass rear wall
            l0.AddBox(new Vector3(0f, 1.4f, d * 0.5f + 0.02f), new Vector3(w * 0.72f, 2.4f, 0.06f), LaHomeMatSlot.Glass);
            Window(l0, new Vector3(-3.4f, 1.5f, -d * 0.5f - 0.02f), new Vector3(2.2f, 1.5f, 0.06f));
            l0.AddBox(new Vector3(w * 0.5f + 1.6f, 1.2f, -1.2f), new Vector3(3.0f, 0.12f, 5.4f), LaHomeMatSlot.Roof);
            l0.AddBox(new Vector3(w * 0.5f + 2.9f, 0.6f, -1.2f), new Vector3(0.16f, 1.2f, 0.16f), LaHomeMatSlot.Accent);
            l0.AddBox(new Vector3(-1.5f, 0.08f, d * 0.5f + 2.0f), new Vector3(6f, 0.12f, 3.2f), LaHomeMatSlot.Yard);

            var l1 = new LaHomeMeshBuf();
            Yard(l1, lot);
            WallsWithFrontDoor(l1, w, d, h, true, LaHomeMatSlot.Wall);
            l1.AddBox(new Vector3(0f, h + 0.1f, 0f), new Vector3(w + 1.0f, 0.16f, d + 1.1f), LaHomeMatSlot.Roof);

            var l2 = new LaHomeMeshBuf();
            SolidShell(l2, new Vector3(w, h, d), LaHomeMatSlot.Wall, LaHomeMatSlot.Roof, 0.25f);

            var interior = new LaHomeMeshBuf();
            InteriorRooms(interior, w, d, 2, false);
            return Pack(l0, l1, l2, interior, "Home_MidCentury_A", new Vector3(w, h, d), lot, new Vector3(0f, 0f, -d * 0.5f - 0.4f));
        }

        static BuiltMeshes MidCenturyB()
        {
            const float w = 14.0f, d = 11.4f, h = 2.9f;
            Vector2 lot = new Vector2(20f, 26f);
            var l0 = new LaHomeMeshBuf();
            Yard(l0, lot);
            WallsWithFrontDoor(l0, w, d, h, true, LaHomeMatSlot.Wall);
            l0.AddBox(new Vector3(-1.2f, h + 0.12f, 0.2f), new Vector3(w + 0.8f, 0.18f, d + 1.2f), LaHomeMatSlot.Roof);
            l0.AddBox(new Vector3(4.6f, 1.45f, 1.8f), new Vector3(4.4f, 2.9f, 6.2f), LaHomeMatSlot.Wall);
            l0.AddBox(new Vector3(4.6f, 3.05f, 1.8f), new Vector3(4.8f, 0.16f, 6.6f), LaHomeMatSlot.Roof);
            l0.AddBox(new Vector3(0.2f, 1.45f, d * 0.5f + 0.02f), new Vector3(8.5f, 2.5f, 0.06f), LaHomeMatSlot.Glass);
            Window(l0, new Vector3(-4.0f, 1.55f, -d * 0.5f - 0.02f), new Vector3(2.4f, 1.55f, 0.06f));
            l0.AddBox(new Vector3(-w * 0.5f - 1.8f, 1.25f, -2f), new Vector3(3.2f, 0.12f, 5.6f), LaHomeMatSlot.Roof);

            var l1 = new LaHomeMeshBuf();
            Yard(l1, lot);
            WallsWithFrontDoor(l1, w, d, h, true, LaHomeMatSlot.Wall);
            l1.AddBox(new Vector3(0f, h + 0.1f, 0f), new Vector3(w + 0.8f, 0.16f, d + 0.8f), LaHomeMatSlot.Roof);
            l1.AddBox(new Vector3(4.6f, 1.45f, 1.8f), new Vector3(4.4f, 2.9f, 6.2f), LaHomeMatSlot.Wall);

            var l2 = new LaHomeMeshBuf();
            SolidShell(l2, new Vector3(w, h, d), LaHomeMatSlot.Wall, LaHomeMatSlot.Roof, 0.25f);
            l2.AddBox(new Vector3(4.6f, 1.45f, 1.8f), new Vector3(4.4f, 2.9f, 6.2f), LaHomeMatSlot.Wall);

            var interior = new LaHomeMeshBuf();
            InteriorRooms(interior, w, d, 3, false);
            return Pack(l0, l1, l2, interior, "Home_MidCentury_B", new Vector3(w, h + 0.2f, d), lot, new Vector3(0f, 0f, -d * 0.5f - 0.4f));
        }
    }
}
#endif
