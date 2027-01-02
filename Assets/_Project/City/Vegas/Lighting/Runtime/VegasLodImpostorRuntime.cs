using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Valley-wide LOD and impostor switching. LOD0 stays hero quality up close.
    /// Far cells keep combined-style LOD2 shells and crossed impostors.
    /// Also trims realtime additional lights to the published budget.
    /// </summary>
    [DefaultExecutionOrder(40)]
    public sealed class VegasLodImpostorRuntime : MonoBehaviour
    {
        public float lod0Meters = 90f;
        public float lod1Meters = 220f;
        public float lod2Meters = 520f;
        public float impostorMeters = 900f;
        public int maxAdditionalLights = 8;

        private readonly List<LodRecord> _records = new List<LodRecord>(4096);
        private float _nextScan;
        private Mesh _lod2Mesh;
        private Mesh _impostorMesh;
        private Material _lod2Material;
        private Material _impostorMaterial;

        private struct LodRecord
        {
            public Renderer renderer;
            public LODGroup group;
            public Transform impostor;
            public Vector3 center;
        }

        private void Start()
        {
            _lod2Mesh = BuildBoxMesh();
            _impostorMesh = BuildImpostorMesh();
            _lod2Material = FindCityMaterial("Stucco", "Plaster", "Concrete") ?? MakeLit(new Color(0.72f, 0.66f, 0.56f), 0.18f, 0.05f);
            _impostorMaterial = FindCityMaterial("Stucco", "Glass", "Concrete") ?? _lod2Material;
            SceneManager.sceneLoaded += OnSceneLoaded;
            Scan();
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            if (_lod2Mesh != null)
                Destroy(_lod2Mesh);
            if (_impostorMesh != null)
                Destroy(_impostorMesh);
            if (_lod2Material != null)
                Destroy(_lod2Material);
            if (_impostorMaterial != null)
                Destroy(_impostorMaterial);
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            _nextScan = 0f;
        }

        private void LateUpdate()
        {
            if (Time.unscaledTime >= _nextScan)
            {
                Scan();
                _nextScan = Time.unscaledTime + 1.5f;
            }

            Camera cam = Camera.main;
            if (cam == null)
                return;

            Vector3 eye = cam.transform.position;
            for (int i = 0; i < _records.Count; i++)
            {
                LodRecord rec = _records[i];
                if (rec.renderer == null)
                    continue;
                float dist = Vector3.Distance(eye, rec.center);
                bool hero = dist <= lod0Meters;
                bool mid = dist <= lod1Meters;
                bool far = dist <= lod2Meters;
                bool impostor = dist <= impostorMeters;

                if (rec.group != null)
                    rec.group.enabled = hero || mid || far;

                rec.renderer.enabled = hero || mid || far;
                if (rec.impostor != null)
                    rec.impostor.gameObject.SetActive(!far && impostor);
            }

            BudgetLights(eye);
        }

        private void Scan()
        {
            _records.Clear();
            Renderer[] renderers = FindObjectsByType<Renderer>(FindObjectsSortMode.None);
            for (int i = 0; i < renderers.Length; i++)
            {
                Renderer renderer = renderers[i];
                if (renderer == null)
                    continue;
                string n = renderer.gameObject.name;
                if (!(n.Contains("Bld_") || n.Contains("Building") || n.Contains("Resort") || n.Contains("Facade")))
                    continue;

                LODGroup group = renderer.GetComponentInParent<LODGroup>();
                if (group == null)
                    group = EnsureLodGroup(renderer);

                Transform impostor = EnsureImpostor(renderer);
                _records.Add(new LodRecord
                {
                    renderer = renderer,
                    group = group,
                    impostor = impostor,
                    center = renderer.bounds.center,
                });
            }
        }

        private LODGroup EnsureLodGroup(Renderer renderer)
        {
            LODGroup group = renderer.gameObject.GetComponent<LODGroup>();
            if (group != null)
                return group;

            group = renderer.gameObject.AddComponent<LODGroup>();
            var lods = new LOD[3];
            lods[0] = new LOD(0.28f, new[] { renderer });
            Renderer lod2 = CreateLod2Renderer(renderer);
            lods[1] = new LOD(0.10f, lod2 != null ? new[] { lod2 } : new[] { renderer });
            lods[2] = new LOD(0.02f, lod2 != null ? new[] { lod2 } : new[] { renderer });
            group.SetLODs(lods);
            group.fadeMode = LODFadeMode.CrossFade;
            group.RecalculateBounds();
            return group;
        }

        private Renderer CreateLod2Renderer(Renderer source)
        {
            Transform existing = source.transform.Find("VegasLod2");
            if (existing != null)
                return existing.GetComponent<Renderer>();

            var go = new GameObject("VegasLod2");
            go.transform.SetParent(source.transform, false);
            Bounds b = source.bounds;
            go.transform.position = new Vector3(b.center.x, b.min.y, b.center.z);
            go.transform.rotation = Quaternion.identity;
            go.transform.localScale = new Vector3(Mathf.Max(2f, b.size.x), Mathf.Max(3f, b.size.y), Mathf.Max(2f, b.size.z));
            MeshFilter filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = _lod2Mesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = source.sharedMaterial != null ? source.sharedMaterial : _lod2Material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            return renderer;
        }

        private Transform EnsureImpostor(Renderer source)
        {
            Transform existing = source.transform.Find("VegasImpostor");
            if (existing != null)
                return existing;

            var go = new GameObject("VegasImpostor");
            go.transform.SetParent(source.transform, false);
            Bounds b = source.bounds;
            go.transform.position = new Vector3(b.center.x, b.min.y, b.center.z);
            go.transform.localScale = new Vector3(Mathf.Max(2f, b.size.x), Mathf.Max(3f, b.size.y), Mathf.Max(2f, b.size.z));
            MeshFilter filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = _impostorMesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = _impostorMaterial;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            go.SetActive(false);
            return go.transform;
        }

        private void BudgetLights(Vector3 eye)
        {
            Light[] lights = FindObjectsByType<Light>(FindObjectsSortMode.None);
            var extras = new List<Light>();
            for (int i = 0; i < lights.Length; i++)
            {
                Light light = lights[i];
                if (light == null || light.type == LightType.Directional)
                    continue;
                extras.Add(light);
            }

            extras.Sort((a, b) =>
                Vector3.SqrMagnitude(a.transform.position - eye).CompareTo(Vector3.SqrMagnitude(b.transform.position - eye)));

            for (int i = 0; i < extras.Count; i++)
            {
                extras[i].enabled = i < maxAdditionalLights;
                extras[i].shadows = LightShadows.None;
            }
        }

        private static Mesh BuildBoxMesh()
        {
            var mesh = new Mesh { name = "VegasLod2Box" };
            mesh.vertices = new[]
            {
                new Vector3(-0.5f, 0f, -0.5f), new Vector3(0.5f, 0f, -0.5f), new Vector3(0.5f, 0f, 0.5f), new Vector3(-0.5f, 0f, 0.5f),
                new Vector3(-0.5f, 1f, -0.5f), new Vector3(0.5f, 1f, -0.5f), new Vector3(0.5f, 1f, 0.5f), new Vector3(-0.5f, 1f, 0.5f),
            };
            mesh.triangles = new[]
            {
                0, 2, 1, 0, 3, 2,
                4, 5, 6, 4, 6, 7,
                0, 1, 5, 0, 5, 4,
                1, 2, 6, 1, 6, 5,
                2, 3, 7, 2, 7, 6,
                3, 0, 4, 3, 4, 7,
            };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        private static Mesh BuildImpostorMesh()
        {
            var mesh = new Mesh { name = "VegasImpostorCross" };
            mesh.vertices = new[]
            {
                new Vector3(-0.5f, 0f, 0f), new Vector3(0.5f, 0f, 0f), new Vector3(0.5f, 1f, 0f), new Vector3(-0.5f, 1f, 0f),
                new Vector3(0f, 0f, -0.5f), new Vector3(0f, 0f, 0.5f), new Vector3(0f, 1f, 0.5f), new Vector3(0f, 1f, -0.5f),
            };
            mesh.uv = new[]
            {
                new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(0f, 1f),
                new Vector2(0f, 0f), new Vector2(1f, 0f), new Vector2(1f, 1f), new Vector2(0f, 1f),
            };
            mesh.triangles = new[] { 0, 2, 1, 0, 3, 2, 4, 6, 5, 4, 7, 6 };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        private static Material FindCityMaterial(params string[] tokens)
        {
            Material[] mats = Resources.FindObjectsOfTypeAll<Material>();
            for (int t = 0; t < tokens.Length; t++)
            {
                for (int i = 0; i < mats.Length; i++)
                {
                    Material mat = mats[i];
                    if (mat != null && mat.name.IndexOf(tokens[t], System.StringComparison.OrdinalIgnoreCase) >= 0)
                        return mat;
                }
            }

            return null;
        }

        private static Material MakeLit(Color color, float smoothness, float metallic)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
                shader = Shader.Find("Standard");
            var mat = new Material(shader) { name = "VegasLodShared" };
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", color);
            if (mat.HasProperty("_Smoothness"))
                mat.SetFloat("_Smoothness", smoothness);
            if (mat.HasProperty("_Metallic"))
                mat.SetFloat("_Metallic", metallic);
            mat.enableInstancing = true;
            return mat;
        }
    }
}
