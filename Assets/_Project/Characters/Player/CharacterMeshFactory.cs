using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Runtime primitive and mesh helpers for player faces, hair, clothing, and the fallback body.
    /// </summary>
    public static class CharacterMeshFactory
    {
        private static Material _lit;
        private static readonly MaterialPropertyBlock Block = new MaterialPropertyBlock();

        public static Material LitMaterial()
        {
            if (_lit != null)
                return _lit;

            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            _lit = new Material(shader) { name = "M_PlayerDetail", enableInstancing = true };
            return _lit;
        }

        public static GameObject Primitive(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 localScale, Color color, Vector3? euler = null)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Collider collider = go.GetComponent<Collider>();
            if (collider != null)
                Object.Destroy(collider);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(euler ?? Vector3.zero);
            go.transform.localScale = localScale;
            Tint(go.GetComponent<Renderer>(), color);
            return go;
        }

        public static void Tint(Renderer renderer, Color color)
        {
            if (renderer == null)
                return;
            renderer.sharedMaterial = LitMaterial();
            renderer.GetPropertyBlock(Block);
            Block.SetColor("_BaseColor", color);
            Block.SetColor("_Color", color);
            renderer.SetPropertyBlock(Block);
        }

        public static Transform Bone(Transform parent, string name, Vector3 localPos)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            return go.transform;
        }

        public static GameObject MeshObject(Transform parent, string name, Mesh mesh, Color color)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            Tint(renderer, color);
            return go;
        }

        public static Mesh CapsuleMesh(float radius, float height, int segments = 10)
        {
            segments = Mathf.Max(6, segments);
            int rings = 6;
            float cylinder = Mathf.Max(0.01f, height - radius * 2f);
            int vertCount = (rings + 1) * segments + 2;
            var verts = new Vector3[vertCount];
            var norms = new Vector3[vertCount];
            int v = 0;
            verts[v] = new Vector3(0f, height * 0.5f, 0f);
            norms[v] = Vector3.up;
            v++;
            for (int r = 0; r <= rings; r++)
            {
                float t = r / (float)rings;
                float y;
                float ringRadius;
                if (t < 0.5f)
                {
                    float a = t * 2f * Mathf.PI * 0.5f;
                    y = cylinder * 0.5f + Mathf.Cos(a) * radius;
                    ringRadius = Mathf.Sin(a) * radius;
                }
                else
                {
                    float a = (t - 0.5f) * 2f * Mathf.PI * 0.5f;
                    y = -cylinder * 0.5f - Mathf.Sin(a) * radius;
                    ringRadius = Mathf.Cos(a) * radius;
                }

                for (int s = 0; s < segments; s++)
                {
                    float ang = (s / (float)segments) * Mathf.PI * 2f;
                    Vector3 p = new Vector3(Mathf.Cos(ang) * ringRadius, y, Mathf.Sin(ang) * ringRadius);
                    verts[v] = p;
                    norms[v] = p.normalized;
                    v++;
                }
            }

            verts[v] = new Vector3(0f, -height * 0.5f, 0f);
            norms[v] = Vector3.down;

            var tris = new int[segments * rings * 6 + segments * 6];
            int tIndex = 0;
            for (int s = 0; s < segments; s++)
            {
                int a = 1 + s;
                int b = 1 + (s + 1) % segments;
                tris[tIndex++] = 0;
                tris[tIndex++] = b;
                tris[tIndex++] = a;
            }

            for (int r = 0; r < rings; r++)
            {
                for (int s = 0; s < segments; s++)
                {
                    int current = 1 + r * segments + s;
                    int next = 1 + r * segments + (s + 1) % segments;
                    int below = current + segments;
                    int belowNext = next + segments;
                    tris[tIndex++] = current;
                    tris[tIndex++] = next;
                    tris[tIndex++] = below;
                    tris[tIndex++] = next;
                    tris[tIndex++] = belowNext;
                    tris[tIndex++] = below;
                }
            }

            int bottom = vertCount - 1;
            int lastRing = 1 + rings * segments;
            for (int s = 0; s < segments; s++)
            {
                int a = lastRing + s;
                int b = lastRing + (s + 1) % segments;
                tris[tIndex++] = bottom;
                tris[tIndex++] = a;
                tris[tIndex++] = b;
            }

            var mesh = new Mesh { name = "PlayerCapsule" };
            mesh.vertices = verts;
            mesh.normals = norms;
            mesh.triangles = tris;
            mesh.RecalculateBounds();
            return mesh;
        }

        public static void ClearChildrenNamed(Transform parent, string prefix)
        {
            if (parent == null)
                return;
            for (int i = parent.childCount - 1; i >= 0; i--)
            {
                Transform child = parent.GetChild(i);
                if (child != null && child.name.StartsWith(prefix))
                    Object.Destroy(child.gameObject);
            }
        }
    }
}
