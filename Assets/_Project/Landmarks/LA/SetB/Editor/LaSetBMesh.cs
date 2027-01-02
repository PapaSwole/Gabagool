using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Landmarks.LA.SetB.Editor
{
    /// <summary>
    /// Multi-submesh mesh accumulator. Submesh index matches the Set B atlas slot.
    /// </summary>
    public sealed class LaSetBMesh
    {
        public const int SlotCount = 16;

        readonly List<Vector3> _v = new List<Vector3>(4096);
        readonly List<Vector3> _n = new List<Vector3>(4096);
        readonly List<Vector2> _uv = new List<Vector2>(4096);
        readonly List<int>[] _tris;

        public LaSetBMesh()
        {
            _tris = new List<int>[SlotCount];
            for (int i = 0; i < SlotCount; i++)
            {
                _tris[i] = new List<int>(1024);
            }
        }

        public int VertexCount => _v.Count;

        public int TriangleCount
        {
            get
            {
                int n = 0;
                for (int i = 0; i < SlotCount; i++)
                {
                    n += _tris[i].Count / 3;
                }

                return n;
            }
        }

        public void AddTriangle(int slot, Vector3 a, Vector3 b, Vector3 c)
        {
            Vector3 n = Vector3.Cross(b - a, c - a);
            if (n.sqrMagnitude < 1e-10f)
            {
                return;
            }

            n.Normalize();
            int i = _v.Count;
            _v.Add(a);
            _v.Add(b);
            _v.Add(c);
            _n.Add(n);
            _n.Add(n);
            _n.Add(n);
            Vector2 uv = SlotUv(slot);
            _uv.Add(uv);
            _uv.Add(uv);
            _uv.Add(uv);
            _tris[slot].Add(i);
            _tris[slot].Add(i + 1);
            _tris[slot].Add(i + 2);
        }

        public void AddQuad(int slot, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
        {
            AddTriangle(slot, a, b, c);
            AddTriangle(slot, a, c, d);
        }

        public void AddBox(int slot, Vector3 center, Vector3 size, Quaternion rotation)
        {
            Vector3 h = size * 0.5f;
            Vector3[] p =
            {
                rotation * new Vector3(-h.x, -h.y, -h.z) + center,
                rotation * new Vector3(h.x, -h.y, -h.z) + center,
                rotation * new Vector3(h.x, -h.y, h.z) + center,
                rotation * new Vector3(-h.x, -h.y, h.z) + center,
                rotation * new Vector3(-h.x, h.y, -h.z) + center,
                rotation * new Vector3(h.x, h.y, -h.z) + center,
                rotation * new Vector3(h.x, h.y, h.z) + center,
                rotation * new Vector3(-h.x, h.y, h.z) + center
            };

            AddQuad(slot, p[0], p[1], p[2], p[3]);
            AddQuad(slot, p[4], p[7], p[6], p[5]);
            AddQuad(slot, p[0], p[4], p[5], p[1]);
            AddQuad(slot, p[1], p[5], p[6], p[2]);
            AddQuad(slot, p[2], p[6], p[7], p[3]);
            AddQuad(slot, p[3], p[7], p[4], p[0]);
        }

        public void AddBox(int slot, Vector3 center, Vector3 size)
        {
            AddBox(slot, center, size, Quaternion.identity);
        }

        public void AddCylinder(int slot, Vector3 bottom, float radius, float height, int sides, bool caps = true)
        {
            sides = Mathf.Max(6, sides);
            Vector3 top = bottom + Vector3.up * height;
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 b0 = bottom + new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 b1 = bottom + new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                Vector3 t0 = top + new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 t1 = top + new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                AddQuad(slot, b0, b1, t1, t0);
                if (caps)
                {
                    AddTriangle(slot, bottom, b1, b0);
                    AddTriangle(slot, top, t0, t1);
                }
            }
        }

        public void AddCone(int slot, Vector3 bottom, float radius, float height, int sides)
        {
            sides = Mathf.Max(6, sides);
            Vector3 tip = bottom + Vector3.up * height;
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 b0 = bottom + new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 b1 = bottom + new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                AddTriangle(slot, b0, b1, tip);
                AddTriangle(slot, bottom, b1, b0);
            }
        }

        public void AddDisk(int slot, Vector3 center, float radius, int sides, bool up = true)
        {
            sides = Mathf.Max(8, sides);
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 p0 = center + new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 p1 = center + new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                if (up)
                {
                    AddTriangle(slot, center, p0, p1);
                }
                else
                {
                    AddTriangle(slot, center, p1, p0);
                }
            }
        }

        public void AddTorus(int slot, Vector3 center, Vector3 axis, float radius, float tube, int radial, int tubular)
        {
            radial = Mathf.Max(8, radial);
            tubular = Mathf.Max(4, tubular);
            axis.Normalize();
            Vector3 n = Vector3.Cross(axis, Mathf.Abs(axis.y) < 0.9f ? Vector3.up : Vector3.right).normalized;
            Vector3 b = Vector3.Cross(axis, n);
            for (int i = 0; i < radial; i++)
            {
                float u0 = (i / (float)radial) * Mathf.PI * 2f;
                float u1 = ((i + 1) / (float)radial) * Mathf.PI * 2f;
                Vector3 c0 = center + (n * Mathf.Cos(u0) + b * Mathf.Sin(u0)) * radius;
                Vector3 c1 = center + (n * Mathf.Cos(u1) + b * Mathf.Sin(u1)) * radius;
                Vector3 r0 = (c0 - center).normalized;
                Vector3 r1 = (c1 - center).normalized;
                for (int j = 0; j < tubular; j++)
                {
                    float v0 = (j / (float)tubular) * Mathf.PI * 2f;
                    float v1 = ((j + 1) / (float)tubular) * Mathf.PI * 2f;
                    Vector3 p00 = c0 + (r0 * Mathf.Cos(v0) + axis * Mathf.Sin(v0)) * tube;
                    Vector3 p01 = c0 + (r0 * Mathf.Cos(v1) + axis * Mathf.Sin(v1)) * tube;
                    Vector3 p10 = c1 + (r1 * Mathf.Cos(v0) + axis * Mathf.Sin(v0)) * tube;
                    Vector3 p11 = c1 + (r1 * Mathf.Cos(v1) + axis * Mathf.Sin(v1)) * tube;
                    AddQuad(slot, p00, p10, p11, p01);
                }
            }
        }

        public void AddSphere(int slot, Vector3 center, float radius, int lon, int lat)
        {
            lon = Mathf.Max(6, lon);
            lat = Mathf.Max(4, lat);
            for (int y = 0; y < lat; y++)
            {
                float v0 = y / (float)lat;
                float v1 = (y + 1) / (float)lat;
                float phi0 = (v0 - 0.5f) * Mathf.PI;
                float phi1 = (v1 - 0.5f) * Mathf.PI;
                for (int x = 0; x < lon; x++)
                {
                    float u0 = x / (float)lon * Mathf.PI * 2f;
                    float u1 = (x + 1) / (float)lon * Mathf.PI * 2f;
                    Vector3 p00 = center + Sph(u0, phi0) * radius;
                    Vector3 p10 = center + Sph(u1, phi0) * radius;
                    Vector3 p01 = center + Sph(u0, phi1) * radius;
                    Vector3 p11 = center + Sph(u1, phi1) * radius;
                    AddQuad(slot, p00, p10, p11, p01);
                }
            }
        }

        public void AddParabolaArch(int slot, Vector3 a, Vector3 b, float apexY, float width, float depth, int segments)
        {
            segments = Mathf.Max(8, segments);
            Vector3 prevL = default;
            Vector3 prevR = default;
            Vector3 dir = (b - a);
            dir.y = 0f;
            Vector3 side = Vector3.Cross(Vector3.up, dir.normalized) * (width * 0.5f);
            for (int i = 0; i <= segments; i++)
            {
                float t = i / (float)segments;
                Vector3 p = Vector3.Lerp(a, b, t);
                float arch = 4f * t * (1f - t);
                p.y = Mathf.Lerp(a.y, b.y, t) + (apexY - Mathf.Lerp(a.y, b.y, t)) * arch;
                Vector3 l = p - side;
                Vector3 r = p + side;
                if (i > 0)
                {
                    AddQuad(slot, prevL, l, r, prevR);
                    Vector3 up = Vector3.up * depth;
                    AddQuad(slot, prevL + up, prevR + up, r + up, l + up);
                    AddQuad(slot, prevL, prevL + up, l + up, l);
                    AddQuad(slot, prevR, r, r + up, prevR + up);
                }

                prevL = l;
                prevR = r;
            }
        }

        public void AddPalm(Vector3 basePos, float height, int lod)
        {
            int sides = lod == 0 ? 8 : 5;
            AddCylinder(LaSetBSlots.PalmTrunk, basePos, 0.28f, height, sides);
            int fronds = lod == 0 ? 8 : lod == 1 ? 5 : 3;
            Vector3 crown = basePos + Vector3.up * height;
            for (int i = 0; i < fronds; i++)
            {
                float a = i / (float)fronds * Mathf.PI * 2f;
                Vector3 dir = new Vector3(Mathf.Cos(a), 0.15f, Mathf.Sin(a)).normalized;
                Vector3 tip = crown + dir * (lod == 2 ? 2.4f : 3.4f) + Vector3.down * 0.8f;
                Vector3 side = Vector3.Cross(Vector3.up, dir).normalized * (lod == 0 ? 0.45f : 0.35f);
                AddTriangle(LaSetBSlots.PalmLeaf, crown, tip + side, tip - side);
                if (lod == 0)
                {
                    AddTriangle(LaSetBSlots.PalmLeaf, crown, tip - side, tip + side);
                }
            }
        }

        public void AddSeat(Vector3 pos, Quaternion rot, int slot)
        {
            AddBox(slot, pos + rot * new Vector3(0f, 0.22f, 0f), new Vector3(0.48f, 0.08f, 0.42f), rot);
            AddBox(slot, pos + rot * new Vector3(0f, 0.48f, -0.18f), new Vector3(0.48f, 0.46f, 0.08f), rot);
        }

        public Mesh ToMesh(string name)
        {
            var mesh = new Mesh { name = name };
            mesh.indexFormat = _v.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            mesh.SetVertices(_v);
            mesh.SetNormals(_n);
            mesh.SetUVs(0, _uv);
            int sub = 0;
            var used = new List<int>();
            for (int i = 0; i < SlotCount; i++)
            {
                if (_tris[i].Count > 0)
                {
                    used.Add(i);
                }
            }

            mesh.subMeshCount = Mathf.Max(1, used.Count);
            for (int i = 0; i < used.Count; i++)
            {
                mesh.SetTriangles(_tris[used[i]], i, true);
            }

            if (used.Count == 0)
            {
                mesh.subMeshCount = 1;
                mesh.SetTriangles(System.Array.Empty<int>(), 0);
            }

            mesh.RecalculateBounds();
            mesh.RecalculateTangents();
            return mesh;
        }

        public int[] UsedSlots()
        {
            var used = new List<int>();
            for (int i = 0; i < SlotCount; i++)
            {
                if (_tris[i].Count > 0)
                {
                    used.Add(i);
                }
            }

            return used.ToArray();
        }

        static Vector3 Sph(float u, float phi)
        {
            float cp = Mathf.Cos(phi);
            return new Vector3(cp * Mathf.Cos(u), Mathf.Sin(phi), cp * Mathf.Sin(u));
        }

        public static Vector2 SlotUv(int slot)
        {
            int x = slot % 4;
            int y = slot / 4;
            return new Vector2((x + 0.5f) / 4f, (y + 0.5f) / 4f);
        }
    }

    public static class LaSetBSlots
    {
        public const int Concrete = 0;
        public const int White = 1;
        public const int Wood = 2;
        public const int Asphalt = 3;
        public const int Grass = 4;
        public const int Dirt = 5;
        public const int SeatBlue = 6;
        public const int SeatRed = 7;
        public const int Metal = 8;
        public const int Glass = 9;
        public const int Gold = 10;
        public const int Neon = 11;
        public const int PalmTrunk = 12;
        public const int PalmLeaf = 13;
        public const int Sand = 14;
        public const int Dark = 15;
    }
}
