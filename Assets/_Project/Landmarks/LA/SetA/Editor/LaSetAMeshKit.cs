#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Landmarks.LA.SetA.Editor
{
    /// <summary>
    /// Low-poly mesh helpers for LA Set A landmarks. 1 unit = 1 meter.
    /// Unity front faces use clockwise winding.
    /// </summary>
    public sealed class LaSetAMeshBuf
    {
        public readonly List<Vector3> Vertices = new List<Vector3>(1024);
        public readonly List<Vector3> Normals = new List<Vector3>(1024);
        public readonly List<Vector2> UVs = new List<Vector2>(1024);
        public readonly List<int>[] Submeshes;

        public LaSetAMeshBuf(int submeshCount)
        {
            Submeshes = new List<int>[Mathf.Max(1, submeshCount)];
            for (int i = 0; i < Submeshes.Length; i++)
                Submeshes[i] = new List<int>(1024);
        }

        public int TriCount
        {
            get
            {
                int n = 0;
                for (int i = 0; i < Submeshes.Length; i++)
                    n += Submeshes[i].Count / 3;
                return n;
            }
        }

        public void AddTriangle(int submesh, Vector3 a, Vector3 b, Vector3 c, Vector2 uva, Vector2 uvb, Vector2 uvc)
        {
            Vector3 n = Vector3.Cross(b - a, c - a);
            if (n.sqrMagnitude < 1e-12f)
                return;
            n.Normalize();
            int i = Vertices.Count;
            Vertices.Add(a);
            Vertices.Add(b);
            Vertices.Add(c);
            Normals.Add(n);
            Normals.Add(n);
            Normals.Add(n);
            UVs.Add(uva);
            UVs.Add(uvb);
            UVs.Add(uvc);
            List<int> tris = Submeshes[Mathf.Clamp(submesh, 0, Submeshes.Length - 1)];
            tris.Add(i);
            tris.Add(i + 1);
            tris.Add(i + 2);
        }

        public void AddQuad(int submesh, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
        {
            AddTriangle(submesh, a, b, c, new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1));
            AddTriangle(submesh, a, c, d, new Vector2(0, 0), new Vector2(1, 1), new Vector2(1, 0));
        }

        public void AddBox(int submesh, Vector3 center, Vector3 size)
        {
            Vector3 h = size * 0.5f;
            Vector3 p000 = center + new Vector3(-h.x, -h.y, -h.z);
            Vector3 p001 = center + new Vector3(-h.x, -h.y, h.z);
            Vector3 p010 = center + new Vector3(-h.x, h.y, -h.z);
            Vector3 p011 = center + new Vector3(-h.x, h.y, h.z);
            Vector3 p100 = center + new Vector3(h.x, -h.y, -h.z);
            Vector3 p101 = center + new Vector3(h.x, -h.y, h.z);
            Vector3 p110 = center + new Vector3(h.x, h.y, -h.z);
            Vector3 p111 = center + new Vector3(h.x, h.y, h.z);

            AddQuad(submesh, p001, p011, p111, p101); // +Z
            AddQuad(submesh, p100, p110, p010, p000); // -Z
            AddQuad(submesh, p101, p111, p110, p100); // +X
            AddQuad(submesh, p000, p010, p011, p001); // -X
            AddQuad(submesh, p010, p110, p111, p011); // +Y
            AddQuad(submesh, p001, p101, p100, p000); // -Y
        }

        public void AddBoxYaw(int submesh, Vector3 center, Vector3 size, float yawDeg)
        {
            Quaternion q = Quaternion.Euler(0f, yawDeg, 0f);
            Vector3 h = size * 0.5f;
            Vector3 p000 = center + q * new Vector3(-h.x, -h.y, -h.z);
            Vector3 p001 = center + q * new Vector3(-h.x, -h.y, h.z);
            Vector3 p010 = center + q * new Vector3(-h.x, h.y, -h.z);
            Vector3 p011 = center + q * new Vector3(-h.x, h.y, h.z);
            Vector3 p100 = center + q * new Vector3(h.x, -h.y, -h.z);
            Vector3 p101 = center + q * new Vector3(h.x, -h.y, h.z);
            Vector3 p110 = center + q * new Vector3(h.x, h.y, -h.z);
            Vector3 p111 = center + q * new Vector3(h.x, h.y, h.z);
            AddQuad(submesh, p001, p011, p111, p101);
            AddQuad(submesh, p100, p110, p010, p000);
            AddQuad(submesh, p101, p111, p110, p100);
            AddQuad(submesh, p000, p010, p011, p001);
            AddQuad(submesh, p010, p110, p111, p011);
            AddQuad(submesh, p001, p101, p100, p000);
        }

        public void AddCylinder(int submesh, Vector3 baseCenter, float radius, float height, int sides, bool capTop = true, bool capBottom = true)
        {
            sides = Mathf.Max(6, sides);
            float y0 = baseCenter.y;
            float y1 = baseCenter.y + height;
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 b0 = baseCenter + new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 b1 = baseCenter + new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                Vector3 t0 = new Vector3(b0.x, y1, b0.z);
                Vector3 t1 = new Vector3(b1.x, y1, b1.z);
                AddQuad(submesh, b0, t0, t1, b1);
                if (capTop)
                    AddTriangle(submesh, new Vector3(baseCenter.x, y1, baseCenter.z), t1, t0, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.one);
                if (capBottom)
                    AddTriangle(submesh, new Vector3(baseCenter.x, y0, baseCenter.z), b0, b1, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.one);
            }
        }

        public void AddCone(int submesh, Vector3 baseCenter, float radius, float height, int sides)
        {
            sides = Mathf.Max(6, sides);
            Vector3 tip = baseCenter + Vector3.up * height;
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 b0 = baseCenter + new Vector3(Mathf.Cos(a0) * radius, 0f, Mathf.Sin(a0) * radius);
                Vector3 b1 = baseCenter + new Vector3(Mathf.Cos(a1) * radius, 0f, Mathf.Sin(a1) * radius);
                AddTriangle(submesh, b0, tip, b1, Vector2.zero, new Vector2(0.5f, 1f), Vector2.one);
            }
        }

        public void AddDome(int submesh, Vector3 baseCenter, float radius, float height, int sides, int rings)
        {
            sides = Mathf.Max(8, sides);
            rings = Mathf.Max(3, rings);
            for (int r = 0; r < rings; r++)
            {
                float v0 = r / (float)rings;
                float v1 = (r + 1) / (float)rings;
                float y0 = baseCenter.y + Mathf.Sin(v0 * Mathf.PI * 0.5f) * height;
                float y1 = baseCenter.y + Mathf.Sin(v1 * Mathf.PI * 0.5f) * height;
                float r0 = Mathf.Cos(v0 * Mathf.PI * 0.5f) * radius;
                float r1 = Mathf.Cos(v1 * Mathf.PI * 0.5f) * radius;
                for (int i = 0; i < sides; i++)
                {
                    float a0 = (i / (float)sides) * Mathf.PI * 2f;
                    float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                    Vector3 p00 = new Vector3(baseCenter.x + Mathf.Cos(a0) * r0, y0, baseCenter.z + Mathf.Sin(a0) * r0);
                    Vector3 p01 = new Vector3(baseCenter.x + Mathf.Cos(a1) * r0, y0, baseCenter.z + Mathf.Sin(a1) * r0);
                    Vector3 p10 = new Vector3(baseCenter.x + Mathf.Cos(a0) * r1, y1, baseCenter.z + Mathf.Sin(a0) * r1);
                    Vector3 p11 = new Vector3(baseCenter.x + Mathf.Cos(a1) * r1, y1, baseCenter.z + Mathf.Sin(a1) * r1);
                    if (r1 < 0.001f)
                        AddTriangle(submesh, p00, p10, p01, Vector2.zero, Vector2.up, Vector2.right);
                    else
                        AddQuad(submesh, p00, p10, p11, p01);
                }
            }
        }

        public void AddTorusSlice(int submesh, Vector3 center, float radius, float tube, int sides, float y0, float y1)
        {
            sides = Mathf.Max(8, sides);
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f;
                float a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f;
                Vector3 o0 = new Vector3(Mathf.Cos(a0), 0f, Mathf.Sin(a0));
                Vector3 o1 = new Vector3(Mathf.Cos(a1), 0f, Mathf.Sin(a1));
                Vector3 b0 = center + o0 * (radius + tube) + Vector3.up * y0;
                Vector3 b1 = center + o1 * (radius + tube) + Vector3.up * y0;
                Vector3 t0 = center + o0 * (radius + tube) + Vector3.up * y1;
                Vector3 t1 = center + o1 * (radius + tube) + Vector3.up * y1;
                Vector3 ib0 = center + o0 * (radius - tube) + Vector3.up * y0;
                Vector3 ib1 = center + o1 * (radius - tube) + Vector3.up * y0;
                Vector3 it0 = center + o0 * (radius - tube) + Vector3.up * y1;
                Vector3 it1 = center + o1 * (radius - tube) + Vector3.up * y1;
                AddQuad(submesh, b0, t0, t1, b1);
                AddQuad(submesh, ib1, it1, it0, ib0);
                AddQuad(submesh, t0, it0, it1, t1);
                AddQuad(submesh, ib0, b0, b1, ib1);
            }
        }

        public void AddExtrudedPolygon(int submesh, Vector2[] xz, float y0, float y1, bool capTop = true, bool capBottom = true)
        {
            if (xz == null || xz.Length < 3)
                return;
            int n = xz.Length;
            for (int i = 0; i < n; i++)
            {
                Vector2 a = xz[i];
                Vector2 b = xz[(i + 1) % n];
                Vector3 b0 = new Vector3(a.x, y0, a.y);
                Vector3 b1 = new Vector3(b.x, y0, b.y);
                Vector3 t0 = new Vector3(a.x, y1, a.y);
                Vector3 t1 = new Vector3(b.x, y1, b.y);
                AddQuad(submesh, b0, t0, t1, b1);
            }

            if (capTop || capBottom)
            {
                // Fan from centroid. Fine for convex-ish landmark masses.
                Vector2 c = Vector2.zero;
                for (int i = 0; i < n; i++)
                    c += xz[i];
                c /= n;
                for (int i = 0; i < n; i++)
                {
                    Vector2 a = xz[i];
                    Vector2 b = xz[(i + 1) % n];
                    if (capTop)
                    {
                        AddTriangle(submesh,
                            new Vector3(c.x, y1, c.y),
                            new Vector3(b.x, y1, b.y),
                            new Vector3(a.x, y1, a.y),
                            new Vector2(0.5f, 0.5f), Vector2.one, Vector2.zero);
                    }
                    if (capBottom)
                    {
                        AddTriangle(submesh,
                            new Vector3(c.x, y0, c.y),
                            new Vector3(a.x, y0, a.y),
                            new Vector3(b.x, y0, b.y),
                            new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.one);
                    }
                }
            }
        }

        public void AddSail(int submesh, Vector3 origin, Vector3 right, Vector3 up, Vector3 bulge, int cols, int rows)
        {
            cols = Mathf.Max(2, cols);
            rows = Mathf.Max(2, rows);
            for (int y = 0; y < rows; y++)
            {
                float v0 = y / (float)rows;
                float v1 = (y + 1) / (float)rows;
                for (int x = 0; x < cols; x++)
                {
                    float u0 = x / (float)cols;
                    float u1 = (x + 1) / (float)cols;
                    Vector3 p00 = SailPoint(origin, right, up, bulge, u0, v0);
                    Vector3 p10 = SailPoint(origin, right, up, bulge, u1, v0);
                    Vector3 p01 = SailPoint(origin, right, up, bulge, u0, v1);
                    Vector3 p11 = SailPoint(origin, right, up, bulge, u1, v1);
                    AddQuad(submesh, p00, p01, p11, p10);
                }
            }
        }

        static Vector3 SailPoint(Vector3 origin, Vector3 right, Vector3 up, Vector3 bulge, float u, float v)
        {
            float bend = Mathf.Sin(u * Mathf.PI) * Mathf.Sin(v * Mathf.PI);
            float lift = Mathf.Sin(v * Mathf.PI) * 0.15f;
            return origin + right * u + up * (v + lift) + bulge * bend;
        }

        public Mesh ToMesh(string name)
        {
            var mesh = new Mesh { name = name };
            mesh.indexFormat = Vertices.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            mesh.SetVertices(Vertices);
            mesh.SetNormals(Normals);
            mesh.SetUVs(0, UVs);
            mesh.subMeshCount = Submeshes.Length;
            for (int i = 0; i < Submeshes.Length; i++)
                mesh.SetTriangles(Submeshes[i], i, true);
            mesh.RecalculateBounds();
            mesh.RecalculateTangents();
            return mesh;
        }
    }

    public static class LaSetALetters
    {
        // 5x7 block glyphs, row 0 is the top.
        static readonly Dictionary<char, string[]> Glyphs = new Dictionary<char, string[]>
        {
            { 'H', new[] { "#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#" } },
            { 'O', new[] { ".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###." } },
            { 'L', new[] { "#....", "#....", "#....", "#....", "#....", "#....", "#####" } },
            { 'Y', new[] { "#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.." } },
            { 'W', new[] { "#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#" } },
            { 'D', new[] { "####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####." } },
        };

        public static float GlyphWidth(char c, float cell)
        {
            return (c == 'L' ? 4.2f : 5f) * cell;
        }

        public static void AddLetter(LaSetAMeshBuf buf, int submesh, char c, Vector3 origin, float width, float height, float depth)
        {
            if (!Glyphs.TryGetValue(c, out string[] rows))
                return;
            int cols = rows[0].Length;
            int rowCount = rows.Length;
            float cw = width / cols;
            float ch = height / rowCount;
            for (int r = 0; r < rowCount; r++)
            {
                string row = rows[r];
                int col = 0;
                while (col < cols)
                {
                    if (row[col] != '#')
                    {
                        col++;
                        continue;
                    }
                    int start = col;
                    while (col < cols && row[col] == '#')
                        col++;
                    float x0 = origin.x + start * cw;
                    float x1 = origin.x + col * cw;
                    float y1 = origin.y + height - r * ch;
                    float y0 = y1 - ch;
                    Vector3 center = new Vector3((x0 + x1) * 0.5f, (y0 + y1) * 0.5f, origin.z);
                    buf.AddBox(submesh, center, new Vector3(x1 - x0, y1 - y0, depth));
                }
            }
        }
    }
}
#endif
