using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City.FabioBot18
{
    /// <summary>
    /// Shared street-level meshes: jointed sidewalks, raised curbs, palms, poles, wires, alleys, dumpsters.
    /// </summary>
    public static class FabioBot18MeshBuild
    {
        public const int SlotA = 0;
        public const int SlotB = 1;
        public const int SlotCount = 2;

        public static Mesh BuildSidewalk(float width, float length, float height, int lod)
        {
            var buf = new Buf();
            float w = Mathf.Max(1.2f, width);
            float l = Mathf.Max(1.2f, length);
            float h = Mathf.Max(0.08f, height);
            buf.Box(SlotA, 0f, 0f, 0f, w, h, l);

            if (lod == 0)
            {
                float jointW = 0.018f;
                float jointH = 0.014f;
                float top = h * 0.5f - jointH * 0.35f;
                int joints = Mathf.Max(1, Mathf.FloorToInt(l / 1.5f));
                for (int i = 1; i < joints; i++)
                {
                    float z = -l * 0.5f + (l * i / joints);
                    buf.Box(SlotB, 0f, top, z, w * 0.98f, jointH, jointW);
                }

                if (w >= 2.2f)
                    buf.Box(SlotB, 0f, top, 0f, jointW, jointH, l * 0.98f);
            }

            return buf.ToMesh("FabioBot18_Sidewalk");
        }

        public static Mesh BuildCurb(float length, int lod)
        {
            var buf = new Buf();
            float l = Mathf.Max(1.2f, length);
            // Raised curb: 0.18 m wide, 0.16 m tall, sitting on the street plane.
            buf.Box(SlotA, 0f, 0.08f, 0f, 0.18f, 0.16f, l);
            if (lod == 0)
            {
                // Street-side gutter pan.
                buf.Box(SlotB, 0.22f, 0.015f, 0f, 0.28f, 0.03f, l);
                buf.Box(SlotA, 0f, 0.165f, 0f, 0.16f, 0.02f, l);
            }

            return buf.ToMesh("FabioBot18_Curb");
        }

        public static Mesh[] BuildPalmLods()
        {
            return new[] { BuildPalm(0), BuildPalm(1), BuildPalm(2) };
        }

        static Mesh BuildPalm(int lod)
        {
            var buf = new Buf();
            int segs = lod == 0 ? 10 : lod == 1 ? 7 : 5;
            buf.Cylinder(SlotA, 0f, 0f, 0f, 0.16f, 4.6f, segs);
            if (lod == 2)
            {
                buf.Box(SlotB, 0f, 4.7f, 0f, 1.8f, 0.28f, 1.8f);
                return buf.ToMesh("FabioBot18_Palm2");
            }

            int fronds = lod == 0 ? 10 : 6;
            for (int i = 0; i < fronds; i++)
            {
                float yaw = i * (360f / fronds);
                float droop = lod == 0 ? 18f + (i % 3) * 4f : 22f;
                buf.Frond(SlotB, yaw, droop, lod == 0 ? 2.15f : 1.85f);
            }

            buf.Box(SlotB, 0f, 4.62f, 0f, 0.42f, 0.22f, 0.42f);
            return buf.ToMesh("FabioBot18_Palm" + lod);
        }

        public static Mesh[] BuildPoleLods()
        {
            return new[] { BuildPole(0), BuildPole(1), BuildPole(2) };
        }

        static Mesh BuildPole(int lod)
        {
            var buf = new Buf();
            int segs = lod == 0 ? 8 : 6;
            buf.Cylinder(SlotA, 0f, 0f, 0f, lod == 2 ? 0.11f : 0.13f, 9.4f, segs);
            if (lod < 2)
            {
                buf.Box(SlotA, 0f, 8.55f, 0f, 1.85f, 0.1f, 0.12f);
                buf.Box(SlotA, 0f, 7.85f, 0f, 1.45f, 0.08f, 0.1f);
            }

            if (lod == 0)
            {
                buf.Box(SlotB, -0.78f, 8.42f, 0f, 0.08f, 0.16f, 0.08f);
                buf.Box(SlotB, 0.78f, 8.42f, 0f, 0.08f, 0.16f, 0.08f);
                buf.Box(SlotB, -0.58f, 7.74f, 0f, 0.07f, 0.14f, 0.07f);
                buf.Box(SlotB, 0.58f, 7.74f, 0f, 0.07f, 0.14f, 0.07f);
            }

            return buf.ToMesh("FabioBot18_Pole" + lod);
        }

        public static Mesh BuildWire(float span, float sag)
        {
            var buf = new Buf();
            float length = Mathf.Max(4f, span);
            int steps = Mathf.Clamp(Mathf.RoundToInt(length / 1.4f), 6, 18);
            float radius = 0.018f;
            Vector3 prev = Catenary(0f, length, sag);
            for (int i = 1; i <= steps; i++)
            {
                float t = i / (float)steps;
                Vector3 next = Catenary(t, length, sag);
                buf.Tube(SlotA, prev, next, radius, 4);
                prev = next;
            }

            return buf.ToMesh("FabioBot18_Wire");
        }

        static Vector3 Catenary(float t, float span, float sag)
        {
            float x = (t - 0.5f) * span;
            float y = -sag * 4f * t * (1f - t);
            return new Vector3(x, y, 0f);
        }

        public static Mesh BuildAlley(float width, float length)
        {
            var buf = new Buf();
            buf.Box(SlotA, 0f, 0.02f, 0f, Mathf.Max(2.4f, width), 0.04f, Mathf.Max(3f, length));
            return buf.ToMesh("FabioBot18_Alley");
        }

        public static Mesh[] BuildDumpsterLods()
        {
            return new[] { BuildDumpster(0), BuildDumpster(1) };
        }

        static Mesh BuildDumpster(int lod)
        {
            var buf = new Buf();
            buf.Box(SlotA, 0f, 0.62f, 0f, 1.85f, 1.15f, 1.05f);
            buf.Box(SlotB, 0f, 1.24f, 0f, 1.92f, 0.08f, 1.12f);
            if (lod == 0)
            {
                buf.Box(SlotA, 0f, 0.12f, 0.42f, 1.7f, 0.12f, 0.12f);
                buf.Box(SlotA, 0f, 0.12f, -0.42f, 1.7f, 0.12f, 0.12f);
                buf.Box(SlotB, 0.7f, 0.7f, 0.54f, 0.08f, 0.55f, 0.04f);
            }

            return buf.ToMesh("FabioBot18_Dumpster" + lod);
        }

        sealed class Buf
        {
            readonly List<Vector3> _v = new List<Vector3>(1024);
            readonly List<Vector3> _n = new List<Vector3>(1024);
            readonly List<Vector2> _uv = new List<Vector2>(1024);
            readonly List<int>[] _sub = { new List<int>(512), new List<int>(256) };

            public void Box(int slot, float cx, float cy, float cz, float sx, float sy, float sz)
            {
                sx = Mathf.Max(0.01f, sx);
                sy = Mathf.Max(0.01f, sy);
                sz = Mathf.Max(0.01f, sz);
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

            public void Frond(int slot, float yawDeg, float droopDeg, float length)
            {
                Quaternion rot = Quaternion.Euler(droopDeg, yawDeg, 0f);
                Vector3 origin = new Vector3(0f, 4.55f, 0f);
                Vector3 tip = origin + rot * new Vector3(0f, 0f, length);
                Vector3 side = rot * new Vector3(0.16f, 0f, 0f);
                Vector3 up = rot * new Vector3(0f, 0.035f, 0f);
                Vector3 a = origin - side;
                Vector3 b = origin + side;
                Vector3 c = tip + side * 0.25f;
                Vector3 d = tip - side * 0.25f;
                Quad(slot, a + up, b + up, c + up, d + up, rot * Vector3.up);
                Quad(slot, b - up, a - up, d - up, c - up, rot * Vector3.down);
            }

            public void Tube(int slot, Vector3 a, Vector3 b, float radius, int segments)
            {
                Vector3 dir = b - a;
                if (dir.sqrMagnitude < 0.0001f)
                    return;
                dir.Normalize();
                Vector3 n = Vector3.Cross(dir, Vector3.up);
                if (n.sqrMagnitude < 0.001f)
                    n = Vector3.Cross(dir, Vector3.right);
                n.Normalize();
                Vector3 t = Vector3.Cross(dir, n);
                for (int i = 0; i < segments; i++)
                {
                    float a0 = (i / (float)segments) * Mathf.PI * 2f;
                    float a1 = ((i + 1) / (float)segments) * Mathf.PI * 2f;
                    Vector3 o0 = n * Mathf.Cos(a0) * radius + t * Mathf.Sin(a0) * radius;
                    Vector3 o1 = n * Mathf.Cos(a1) * radius + t * Mathf.Sin(a1) * radius;
                    Vector3 nrm = (o0 + o1).normalized;
                    Quad(slot, a + o0, a + o1, b + o1, b + o0, nrm);
                }
            }

            void Quad(int slot, Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, Vector3 n)
            {
                int i = _v.Count;
                _v.Add(p0); _v.Add(p1); _v.Add(p2); _v.Add(p3);
                _n.Add(n); _n.Add(n); _n.Add(n); _n.Add(n);
                float u = Vector3.Distance(p0, p1) * 0.45f;
                float v = Vector3.Distance(p1, p2) * 0.45f;
                _uv.Add(new Vector2(0f, 0f));
                _uv.Add(new Vector2(u, 0f));
                _uv.Add(new Vector2(u, v));
                _uv.Add(new Vector2(0f, v));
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
