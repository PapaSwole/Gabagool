using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Low-poly primitive accumulator. Submeshes map onto tint channels.
    /// Coordinates are Unity Y-up, +Z forward, meters, matching the modular rig.
    /// </summary>
    public sealed class WardrobeMeshBuilder
    {
        private readonly List<Vector3> _vertices = new List<Vector3>(256);
        private readonly List<Vector3> _normals = new List<Vector3>(256);
        private readonly List<Vector2> _uvs = new List<Vector2>(256);
        private readonly List<int>[] _submeshes;
        private int _submesh;

        public WardrobeMeshBuilder(int submeshCount)
        {
            int count = Mathf.Max(1, submeshCount);
            _submeshes = new List<int>[count];
            for (int i = 0; i < count; i++)
                _submeshes[i] = new List<int>(128);
        }

        public void SetSubmesh(int index)
        {
            _submesh = Mathf.Clamp(index, 0, _submeshes.Length - 1);
        }

        public Mesh ToMesh(string name)
        {
            var mesh = new Mesh { name = name };
            mesh.SetVertices(_vertices);
            mesh.SetNormals(_normals);
            mesh.SetUVs(0, _uvs);
            mesh.subMeshCount = _submeshes.Length;
            for (int i = 0; i < _submeshes.Length; i++)
                mesh.SetTriangles(_submeshes[i], i, true);
            mesh.RecalculateBounds();
            mesh.RecalculateNormals();
            mesh.RecalculateTangents();
            return mesh;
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

            AddQuad(c[4], c[5], c[6], c[7]);
            AddQuad(c[1], c[0], c[3], c[2]);
            AddQuad(c[0], c[4], c[7], c[3]);
            AddQuad(c[5], c[1], c[2], c[6]);
            AddQuad(c[3], c[7], c[6], c[2]);
            AddQuad(c[0], c[1], c[5], c[4]);
        }

        public void AddCylinder(Vector3 center, float radius, float height, int segments, bool capTop, bool capBottom)
        {
            AddCylinder(center, radius, radius, height, segments, capTop, capBottom);
        }

        public void AddCylinder(Vector3 center, float radiusBottom, float radiusTop, float height, int segments, bool capTop, bool capBottom)
        {
            segments = Mathf.Max(3, segments);
            float y0 = center.y - height * 0.5f;
            float y1 = center.y + height * 0.5f;
            int start = _vertices.Count;

            for (int i = 0; i <= segments; i++)
            {
                float t = i / (float)segments;
                float a = t * Mathf.PI * 2f;
                float cx = Mathf.Cos(a);
                float cz = Mathf.Sin(a);
                AddVertex(new Vector3(center.x + cx * radiusBottom, y0, center.z + cz * radiusBottom), new Vector2(t, 0f));
                AddVertex(new Vector3(center.x + cx * radiusTop, y1, center.z + cz * radiusTop), new Vector2(t, 1f));
            }

            for (int i = 0; i < segments; i++)
            {
                int i0 = start + i * 2;
                AddTriangle(i0, i0 + 1, i0 + 3);
                AddTriangle(i0, i0 + 3, i0 + 2);
            }

            if (capBottom)
                AddDisk(new Vector3(center.x, y0, center.z), radiusBottom, segments, false);
            if (capTop)
                AddDisk(new Vector3(center.x, y1, center.z), radiusTop, segments, true);
        }

        public void AddCone(Vector3 baseCenter, float radius, float height, int segments)
        {
            AddCylinder(baseCenter + Vector3.up * (height * 0.5f), radius, 0.001f, height, segments, false, true);
        }

        public void AddSphere(Vector3 center, float radius, int lon, int lat)
        {
            lon = Mathf.Max(4, lon);
            lat = Mathf.Max(3, lat);
            int start = _vertices.Count;
            for (int y = 0; y <= lat; y++)
            {
                float v = y / (float)lat;
                float phi = v * Mathf.PI;
                float sy = Mathf.Cos(phi);
                float sr = Mathf.Sin(phi);
                for (int x = 0; x <= lon; x++)
                {
                    float u = x / (float)lon;
                    float th = u * Mathf.PI * 2f;
                    Vector3 n = new Vector3(Mathf.Cos(th) * sr, sy, Mathf.Sin(th) * sr);
                    AddVertex(center + n * radius, new Vector2(u, v), n);
                }
            }

            int stride = lon + 1;
            for (int y = 0; y < lat; y++)
            {
                for (int x = 0; x < lon; x++)
                {
                    int i0 = start + y * stride + x;
                    AddTriangle(i0, i0 + stride, i0 + 1);
                    AddTriangle(i0 + 1, i0 + stride, i0 + stride + 1);
                }
            }
        }

        public void AddHemisphere(Vector3 center, float radius, int lon, int lat, bool upper)
        {
            lon = Mathf.Max(4, lon);
            lat = Mathf.Max(2, lat);
            int start = _vertices.Count;
            for (int y = 0; y <= lat; y++)
            {
                float v = y / (float)lat;
                float phi = v * (Mathf.PI * 0.5f);
                float sy = upper ? Mathf.Cos(phi) : -Mathf.Cos(phi);
                float sr = Mathf.Sin(phi);
                for (int x = 0; x <= lon; x++)
                {
                    float u = x / (float)lon;
                    float th = u * Mathf.PI * 2f;
                    Vector3 n = new Vector3(Mathf.Cos(th) * sr, sy, Mathf.Sin(th) * sr);
                    AddVertex(center + n * radius, new Vector2(u, v), n);
                }
            }

            int stride = lon + 1;
            for (int y = 0; y < lat; y++)
            {
                for (int x = 0; x < lon; x++)
                {
                    int i0 = start + y * stride + x;
                    if (upper)
                    {
                        AddTriangle(i0, i0 + 1, i0 + stride);
                        AddTriangle(i0 + 1, i0 + stride + 1, i0 + stride);
                    }
                    else
                    {
                        AddTriangle(i0, i0 + stride, i0 + 1);
                        AddTriangle(i0 + 1, i0 + stride, i0 + stride + 1);
                    }
                }
            }
        }

        public void AddDisk(Vector3 center, float radius, int segments, bool faceUp)
        {
            segments = Mathf.Max(3, segments);
            int centerIndex = _vertices.Count;
            Vector3 n = faceUp ? Vector3.up : Vector3.down;
            AddVertex(center, new Vector2(0.5f, 0.5f), n);
            int ring = _vertices.Count;
            for (int i = 0; i <= segments; i++)
            {
                float t = i / (float)segments;
                float a = t * Mathf.PI * 2f;
                Vector3 p = center + new Vector3(Mathf.Cos(a) * radius, 0f, Mathf.Sin(a) * radius);
                AddVertex(p, new Vector2(Mathf.Cos(a) * 0.5f + 0.5f, Mathf.Sin(a) * 0.5f + 0.5f), n);
            }

            for (int i = 0; i < segments; i++)
            {
                if (faceUp)
                    AddTriangle(centerIndex, ring + i + 1, ring + i);
                else
                    AddTriangle(centerIndex, ring + i, ring + i + 1);
            }
        }

        public void AddTorus(Vector3 center, float radius, float tube, int radial, int tubular, Vector3 axis)
        {
            radial = Mathf.Max(6, radial);
            tubular = Mathf.Max(4, tubular);
            Quaternion rot = Quaternion.FromToRotation(Vector3.up, axis.normalized);
            int start = _vertices.Count;
            for (int i = 0; i <= radial; i++)
            {
                float u = i / (float)radial;
                float a = u * Mathf.PI * 2f;
                Vector3 radialDir = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                Vector3 ringCenter = radialDir * radius;
                for (int j = 0; j <= tubular; j++)
                {
                    float v = j / (float)tubular;
                    float b = v * Mathf.PI * 2f;
                    Vector3 n = radialDir * Mathf.Cos(b) + Vector3.up * Mathf.Sin(b);
                    Vector3 p = ringCenter + n * tube;
                    AddVertex(center + rot * p, new Vector2(u, v), rot * n);
                }
            }

            int stride = tubular + 1;
            for (int i = 0; i < radial; i++)
            {
                for (int j = 0; j < tubular; j++)
                {
                    int i0 = start + i * stride + j;
                    AddTriangle(i0, i0 + stride, i0 + 1);
                    AddTriangle(i0 + 1, i0 + stride, i0 + stride + 1);
                }
            }
        }

        public void AddQuad(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
        {
            AddTriangle(a, b, c);
            AddTriangle(a, c, d);
        }

        public void AddTriangle(Vector3 a, Vector3 b, Vector3 c)
        {
            int i = _vertices.Count;
            Vector3 n = Vector3.Cross(b - a, c - a).normalized;
            if (n.sqrMagnitude < 0.0001f)
                n = Vector3.up;
            AddVertex(a, new Vector2(0f, 0f), n);
            AddVertex(b, new Vector2(1f, 0f), n);
            AddVertex(c, new Vector2(0.5f, 1f), n);
            AddTriangle(i, i + 1, i + 2);
        }

        private void AddVertex(Vector3 position, Vector2 uv)
        {
            AddVertex(position, uv, Vector3.up);
        }

        private void AddVertex(Vector3 position, Vector2 uv, Vector3 normal)
        {
            _vertices.Add(position);
            _uvs.Add(uv);
            _normals.Add(normal.sqrMagnitude > 0.0001f ? normal.normalized : Vector3.up);
        }

        private void AddTriangle(int a, int b, int c)
        {
            List<int> tris = _submeshes[_submesh];
            tris.Add(a);
            tris.Add(b);
            tris.Add(c);
        }
    }
}
