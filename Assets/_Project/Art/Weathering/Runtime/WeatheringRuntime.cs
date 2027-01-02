using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace Gabagool.Art.Weathering
{
    /// <summary>
    /// Shared weathering parameters and the runtime hook that adds the layer to
    /// building walls. Lit PBR materials keep their maps; the shader is swapped
    /// on a shared copy. Custom facade shaders include GabagoolWeathering.hlsl
    /// and pick up the same globals. Disable with -noweathering.
    /// </summary>
    public static class WeatheringLayer
    {
        public const string LitShaderName = "Gabagool/Lit Weathering";
        public const string FacadeShaderName = "Gabagool/Realistic Facade";
        public const string WeatheredPbrShaderName = "Gabagool/Weathered PBR";
        public const string UrpLitShaderName = "Universal Render Pipeline/Lit";
        public const float DefaultGroundY = 0.15f;

        public static readonly int EnableId = Shader.PropertyToID("_GabagoolWeatheringEnable");
        public static readonly int GroundYId = Shader.PropertyToID("_GabagoolWeatheringGroundY");
        public static readonly int BaseId = Shader.PropertyToID("_GabagoolWeatheringBase");
        public static readonly int SillId = Shader.PropertyToID("_GabagoolWeatheringSill");
        public static readonly int RoofId = Shader.PropertyToID("_GabagoolWeatheringRoof");
        public static readonly int TintId = Shader.PropertyToID("_GabagoolWeatheringTint");
        public static readonly int UseBoundsId = Shader.PropertyToID("_WeatheringUseBounds");
        public static readonly int MeshRoofYId = Shader.PropertyToID("_WeatheringMeshRoofY");

        public static bool Enabled = true;

        public static void PushGlobals()
        {
            Shader.SetGlobalFloat(EnableId, Enabled ? 1f : 0f);
            Shader.SetGlobalFloat(GroundYId, DefaultGroundY);
            // Subtle: ~22% albedo multiply at the sidewalk, fading over 1.05 m.
            Shader.SetGlobalVector(BaseId, new Vector4(0.22f, 1.05f, 0.30f, 0f));
            // Floor spacing matches the facade window grid (3.4 m). First sill ~1.05 m.
            Shader.SetGlobalVector(SillId, new Vector4(0.16f, 3.4f, 0.90f, 1.05f));
            Shader.SetGlobalVector(RoofId, new Vector4(0.20f, 1.15f, 0f, 0f));
            Shader.SetGlobalVector(TintId, new Vector4(0.62f, 0.58f, 0.52f, 1f));
        }

        public static bool IsLitShader(Shader shader)
        {
            if (shader == null) return false;
            string n = shader.name;
            return n == UrpLitShaderName || n == LitShaderName;
        }

        public static bool IsWeatheringAware(Shader shader)
        {
            if (shader == null) return false;
            string n = shader.name;
            return n == LitShaderName || n == FacadeShaderName || n == WeatheredPbrShaderName;
        }

        public static bool IsBuildingWall(Renderer renderer)
        {
            if (renderer == null) return false;
            string n = renderer.name ?? "";
            if (n == "Roof" || n == "Floor" || n == "Doorway" || n == "Counter")
                return false;
            if (n.StartsWith("Wall_") || n == "UpperFacade" || n == "Body")
                return true;
            if (n.StartsWith("LOD") || n.StartsWith("Bld_"))
                return true;
            return false;
        }

        public static bool IsUnitCube(Mesh mesh)
        {
            if (mesh == null) return false;
            Bounds b = mesh.bounds;
            return Mathf.Abs(b.size.x - 1f) < 0.05f
                && Mathf.Abs(b.size.y - 1f) < 0.05f
                && Mathf.Abs(b.size.z - 1f) < 0.05f
                && b.center.sqrMagnitude < 0.01f;
        }

        public static Material MakeWeatheredCopy(Material source, Shader weatheringShader)
        {
            if (source == null || weatheringShader == null) return source;
            var copy = new Material(weatheringShader)
            {
                name = source.name + " (Weathering)",
                enableInstancing = true,
                doubleSidedGI = source.doubleSidedGI
            };
            copy.CopyPropertiesFromMaterial(source);
            CopyTex(source, copy, "_BaseMap");
            CopyTex(source, copy, "_BumpMap");
            CopyTex(source, copy, "_MetallicGlossMap");
            CopyTex(source, copy, "_OcclusionMap");
            CopyTex(source, copy, "_EmissionMap");
            if (source.HasProperty("_BaseColor") && copy.HasProperty("_BaseColor"))
                copy.SetColor("_BaseColor", source.GetColor("_BaseColor"));
            if (source.HasProperty("_Metallic") && copy.HasProperty("_Metallic"))
                copy.SetFloat("_Metallic", source.GetFloat("_Metallic"));
            if (source.HasProperty("_Smoothness") && copy.HasProperty("_Smoothness"))
                copy.SetFloat("_Smoothness", source.GetFloat("_Smoothness"));
            if (source.HasProperty("_BumpScale") && copy.HasProperty("_BumpScale"))
                copy.SetFloat("_BumpScale", source.GetFloat("_BumpScale"));
            if (source.HasProperty("_OcclusionStrength") && copy.HasProperty("_OcclusionStrength"))
                copy.SetFloat("_OcclusionStrength", source.GetFloat("_OcclusionStrength"));
            if (copy.GetTexture("_BumpMap") != null)
                copy.EnableKeyword("_NORMALMAP");
            if (copy.GetTexture("_MetallicGlossMap") != null)
                copy.EnableKeyword("_METALLICSPECGLOSSMAP");
            if (copy.GetTexture("_OcclusionMap") != null)
                copy.EnableKeyword("_OCCLUSIONMAP");
            Color emit = copy.HasProperty("_EmissionColor") ? copy.GetColor("_EmissionColor") : Color.black;
            if (copy.GetTexture("_EmissionMap") != null || emit.maxColorComponent > 0.01f)
                copy.EnableKeyword("_EMISSION");
            copy.SetFloat("_WeatheringUseBounds", 0f);
            return copy;
        }

        static void CopyTex(Material src, Material dst, string name)
        {
            if (!src.HasProperty(name) || !dst.HasProperty(name)) return;
            dst.SetTexture(name, src.GetTexture(name));
            dst.SetTextureScale(name, src.GetTextureScale(name));
            dst.SetTextureOffset(name, src.GetTextureOffset(name));
        }
    }

    /// <summary>
    /// Boots weathering globals, applies the lit layer after city scenes load,
    /// and keeps SSAO active when a volume profile omitted it.
    /// </summary>
    public sealed class WeatheringRuntime : MonoBehaviour
    {
        static WeatheringRuntime _instance;
        static readonly Dictionary<int, Material> WeatheredBySource = new Dictionary<int, Material>();
        static Shader _litWeathering;
        static MaterialPropertyBlock _block;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            foreach (var arg in System.Environment.GetCommandLineArgs())
            {
                if (arg == "-noweathering") WeatheringLayer.Enabled = false;
            }
            WeatheringLayer.PushGlobals();
            if (_instance != null) return;
            var go = new GameObject("GabagoolWeathering");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            _instance = go.AddComponent<WeatheringRuntime>();
        }

        readonly HashSet<string> _appliedScenes = new HashSet<string>();

        void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
        }

        void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
        }

        void Start()
        {
            ApplyAllLoaded();
            EnsureSsaoVolume();
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            WeatheringLayer.PushGlobals();
            ApplyScene(scene);
            EnsureSsaoVolume();
            // Dressers swap materials on the same cell; wrap that cell only.
            StartCoroutine(ReapplySceneSoon(scene.name));
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _appliedScenes.Remove(scene.name);
        }

        System.Collections.IEnumerator ReapplySceneSoon(string sceneName)
        {
            yield return null;
            yield return null;
            Scene scene = SceneManager.GetSceneByName(sceneName);
            if (scene.IsValid() && scene.isLoaded)
            {
                _appliedScenes.Remove(sceneName);
                ApplyScene(scene);
            }
        }

        void ApplyAllLoaded()
        {
            WeatheringLayer.PushGlobals();
            for (int i = 0; i < SceneManager.sceneCount; i++)
                ApplyScene(SceneManager.GetSceneAt(i));
        }

        public static int ApplyScene(Scene scene)
        {
            if (!WeatheringLayer.Enabled || !scene.IsValid() || !scene.isLoaded)
                return 0;
            if (_instance != null && !_instance._appliedScenes.Add(scene.name))
                return 0;
            EnsureShader();
            int touched = 0;
            var roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
                touched += ApplyTransform(roots[i].transform);
            return touched;
        }

        static int ApplyTransform(Transform t)
        {
            int touched = 0;
            var renderer = t.GetComponent<MeshRenderer>();
            if (renderer != null && WeatheringLayer.IsBuildingWall(renderer) && UnderBuilding(t))
                touched += ApplyRenderer(renderer) ? 1 : 0;
            for (int i = 0; i < t.childCount; i++)
                touched += ApplyTransform(t.GetChild(i));
            return touched;
        }

        static bool UnderBuilding(Transform t)
        {
            while (t != null)
            {
                string n = t.name ?? "";
                if (n == "Buildings" || n.StartsWith("Bld_") || n.StartsWith("Building") || n == "Visual")
                    return true;
                t = t.parent;
            }
            return false;
        }

        static bool ApplyRenderer(MeshRenderer renderer)
        {
            Material[] mats = renderer.sharedMaterials;
            if (mats == null || mats.Length == 0) return false;

            bool changed = false;
            for (int i = 0; i < mats.Length; i++)
            {
                Material src = mats[i];
                if (src == null || src.shader == null) continue;
                if (SkipWeatheringSwap(src)) continue;
                if (WeatheringLayer.IsLitShader(src.shader) && src.shader.name != WeatheringLayer.LitShaderName)
                {
                    Material weathered = GetOrCreateWeathered(src);
                    if (weathered != null && mats[i] != weathered)
                    {
                        mats[i] = weathered;
                        changed = true;
                    }
                }
            }

            if (changed)
                renderer.sharedMaterials = mats;

            ApplyBoundsIfNeeded(renderer);
            return true;
        }

        static bool SkipWeatheringSwap(Material mat)
        {
            if (mat == null) return true;
            if (mat.shader != null && mat.shader.name == WeatheringLayer.FacadeShaderName)
                return true;
            string n = mat.name ?? "";
            if (n.StartsWith("MAT_RF_") || n.IndexOf("MAT_RF_", System.StringComparison.Ordinal) >= 0)
                return true;
            return n.IndexOf("Neon", System.StringComparison.OrdinalIgnoreCase) >= 0
                || n.IndexOf("Glass", System.StringComparison.OrdinalIgnoreCase) >= 0;
        }

        static Material GetOrCreateWeathered(Material source)
        {
            EnsureShader();
            if (_litWeathering == null) return null;
            int id = source.GetHashCode();
            if (WeatheredBySource.TryGetValue(id, out Material cached) && cached != null)
                return cached;
            Material copy = WeatheringLayer.MakeWeatheredCopy(source, _litWeathering);
            WeatheredBySource[id] = copy;
            return copy;
        }

        static void ApplyBoundsIfNeeded(MeshRenderer renderer)
        {
            var filter = renderer.GetComponent<MeshFilter>();
            Mesh mesh = filter != null ? filter.sharedMesh : null;
            if (WeatheringLayer.IsUnitCube(mesh))
            {
                if (renderer.HasPropertyBlock())
                {
                    if (_block == null) _block = new MaterialPropertyBlock();
                    renderer.GetPropertyBlock(_block);
                    _block.SetFloat(WeatheringLayer.UseBoundsId, 0f);
                    renderer.SetPropertyBlock(_block);
                }
                return;
            }

            if (_block == null) _block = new MaterialPropertyBlock();
            renderer.GetPropertyBlock(_block);
            _block.SetFloat(WeatheringLayer.UseBoundsId, 1f);
            _block.SetFloat(WeatheringLayer.MeshRoofYId, renderer.bounds.max.y);
            renderer.SetPropertyBlock(_block);
        }

        static void EnsureShader()
        {
            if (_litWeathering != null) return;
            var keeper = Resources.Load<Material>("M_WeatheringLit");
            if (keeper != null) _litWeathering = keeper.shader;
            if (_litWeathering == null)
                _litWeathering = Shader.Find(WeatheringLayer.LitShaderName);
        }

        static void EnsureSsaoVolume()
        {
            if (FindSsaoOverride()) return;

            var go = GameObject.Find("GabagoolWeatheringSSAO");
            if (go == null)
            {
                go = new GameObject("GabagoolWeatheringSSAO");
                DontDestroyOnLoad(go);
                go.hideFlags = HideFlags.DontSave;
            }

            var volume = go.GetComponent<Volume>();
            if (volume == null) volume = go.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 5f;
            volume.weight = 1f;
            if (volume.profile == null)
                volume.profile = ScriptableObject.CreateInstance<VolumeProfile>();

            if (!volume.profile.TryGet(out ScreenSpaceAmbientOcclusionVolumeOverride ssao))
                ssao = volume.profile.Add<ScreenSpaceAmbientOcclusionVolumeOverride>(true);
            ApplySsao(ssao);
        }

        static bool FindSsaoOverride()
        {
            var volumes = FindObjectsByType<Volume>(FindObjectsSortMode.None);
            for (int i = 0; i < volumes.Length; i++)
            {
                Volume v = volumes[i];
                if (v == null || !v.isActiveAndEnabled) continue;
                VolumeProfile profile = v.profile != null ? v.profile : v.sharedProfile;
                if (profile == null) continue;
                if (profile.TryGet(out ScreenSpaceAmbientOcclusionVolumeOverride ssao) && ssao.active && ssao.IsActive())
                    return true;
            }
            return false;
        }

        public static void ApplySsao(ScreenSpaceAmbientOcclusionVolumeOverride ssao)
        {
            if (ssao == null) return;
            ssao.active = true;
            ssao.SetAllOverridesTo(true);
            ssao.intensity = 0.45f;
            ssao.radius = 0.35f;
            ssao.directLightingStrength = 0.25f;
            ssao.falloffDistance = 80f;
        }
    }
}
