using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Art
{
    /// <summary>
    /// Optional runtime applier. When a Vegas ring cell scene loads, it swaps the
    /// plain wall and roof materials of the generated buildings for the realistic
    /// facade library. It only changes renderer material references in memory, so
    /// no partner scene, prefab or material asset is modified.
    ///
    /// Choice is seeded from each building's name and position, so the same
    /// building always gets the same look.
    ///
    /// Turn it off by setting RealisticFacadeApplier.Enabled = false before the
    /// city loads, or launch with -nofacades.
    /// </summary>
    public static class RealisticFacadeApplier
    {
        public static bool Enabled = true;

        const string LibraryResource = "RealisticFacadeLibrary";
        static RealisticFacadeLibrary _lib;
        static bool _hooked;
        static readonly HashSet<string> _doneScenes = new HashSet<string>();

        public static int BuildingsTouched { get; private set; }
        public static int RenderersTouched { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Init()
        {
            foreach (var arg in System.Environment.GetCommandLineArgs())
            {
                if (arg == "-nofacades") Enabled = false;
            }
            if (_hooked) return;
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            _hooked = true;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AfterFirst()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
                ApplyToScene(SceneManager.GetSceneAt(i));
        }

        static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            ApplyToScene(scene);
        }

        static void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _doneScenes.Remove(scene.name);
        }

        public static bool IsVegasScene(Scene scene)
        {
            if (!scene.IsValid()) return false;
            string n = scene.name ?? "";
            string p = scene.path ?? "";
            return n.StartsWith("Vegas_R") || p.Replace('\\', '/').Contains("/City/Vegas/");
        }

        static RealisticFacadeLibrary LoadLibrary()
        {
            if (_lib == null) _lib = Resources.Load<RealisticFacadeLibrary>(LibraryResource);
            return _lib;
        }

        /// <summary>Applies the library to every building in the scene. Safe to call more than once.</summary>
        public static void ApplyToScene(Scene scene)
        {
            if (!Enabled || !scene.isLoaded || !IsVegasScene(scene)) return;
            if (!_doneScenes.Add(scene.name)) return;
            var lib = LoadLibrary();
            if (lib == null)
            {
                _doneScenes.Remove(scene.name);
                return;
            }

            foreach (var root in scene.GetRootGameObjects())
            {
                var buildings = root.name == "Buildings" ? root.transform : FindChild(root.transform, "Buildings");
                if (buildings == null) continue;
                for (int i = 0; i < buildings.childCount; i++)
                    ApplyToBuilding(buildings.GetChild(i), lib);
            }
        }

        static Transform FindChild(Transform t, string name)
        {
            for (int i = 0; i < t.childCount; i++)
            {
                var c = t.GetChild(i);
                if (c.name == name) return c;
                var d = FindChild(c, name);
                if (d != null) return d;
            }
            return null;
        }

        public static bool IsRealisticFacadeMaterial(Material material)
        {
            if (material == null) return false;
            string n = material.name ?? "";
            if (n.StartsWith("MAT_RF_") || n.Contains("MAT_RF_")) return true;
            return material.shader != null && material.shader.name == "Gabagool/Realistic Facade";
        }

        /// <summary>
        /// Reads the realistic wall material already applied to a building.
        /// Gabagool/Realistic Facade projects in world space from wall normals and
        /// height, so dressed meshes keep correctly sized windows without UV work.
        /// </summary>
        public static Material CaptureWallMaterial(Transform building)
        {
            if (building == null) return null;
            var renderers = building.GetComponentsInChildren<MeshRenderer>(true);
            Material wall = null;
            Material upper = null;
            Material other = null;
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer r = renderers[i];
                if (r == null) continue;
                Material m = r.sharedMaterial;
                if (!IsRealisticFacadeMaterial(m)) continue;
                string n = r.name ?? "";
                if (n == "Wall_Back") return m;
                if (n.StartsWith("Wall_") && wall == null) wall = m;
                else if (n == "UpperFacade" && upper == null) upper = m;
                else if (other == null) other = m;
            }
            if (wall != null) return wall;
            if (upper != null) return upper;
            if (other != null) return other;
            var self = building.GetComponent<MeshRenderer>();
            if (self != null && IsRealisticFacadeMaterial(self.sharedMaterial))
                return self.sharedMaterial;
            return null;
        }

        public static void AssignWallSlot(Renderer renderer, Material wall, int slot)
        {
            if (renderer == null || wall == null) return;
            var mats = renderer.sharedMaterials;
            if (mats == null || mats.Length == 0)
            {
                renderer.sharedMaterial = wall;
                return;
            }
            if (slot < 0 || slot >= mats.Length) slot = 0;
            if (mats[slot] == wall) return;
            mats[slot] = wall;
            renderer.sharedMaterials = mats;
        }

        public static void ApplyToBuilding(Transform building, RealisticFacadeLibrary lib)
        {
            if (building == null || lib == null) return;
            var renderers = building.GetComponentsInChildren<MeshRenderer>(true);
            if (renderers.Length == 0) return;

            // Height of the whole building.
            Bounds b = renderers[0].bounds;
            bool enterable = false;
            foreach (var r in renderers)
            {
                b.Encapsulate(r.bounds);
                string n = r.name;
                if (n.StartsWith("Wall_") || n == "UpperFacade" || n == "Doorway") enterable = true;
            }
            float height = b.size.y;
            uint seed = StableHash(building.name) ^ StableHash(Mathf.RoundToInt(building.position.x * 2f) + "," + Mathf.RoundToInt(building.position.z * 2f));

            Material wall = PickWall(lib, height, enterable, seed);
            bool changed = false;
            foreach (var r in renderers)
            {
                string n = r.name;
                if (n.StartsWith("Wall_") || n == "UpperFacade")
                {
                    Material m = n == "UpperFacade" ? PickWall(lib, height, false, seed) : wall;
                    if (m != null && r.sharedMaterial != m) { r.sharedMaterial = m; RenderersTouched++; changed = true; }
                }
                else if (n == "Roof")
                {
                    if (lib.roof != null && r.sharedMaterial != lib.roof) { r.sharedMaterial = lib.roof; RenderersTouched++; changed = true; }
                }
                else if (n.StartsWith("Bld_") || n.StartsWith("LOD"))
                {
                    // Single-box building: the shader paints roof faces with the roof texture.
                    if (wall != null && r.sharedMaterial != wall) { r.sharedMaterial = wall; RenderersTouched++; changed = true; }
                }
            }
            if (changed) BuildingsTouched++;
        }

        static Material PickWall(RealisticFacadeLibrary lib, float height, bool storefront, uint seed)
        {
            Material[] set;
            if (height >= 40f) set = lib.glassTowers;
            else if (height >= 20f) set = lib.windowGrid;
            else
            {
                // Low buildings: mix brick downtown, Vegas stucco and smaller window grids.
                uint k = seed % 10u;
                if (k < 4u) set = lib.brickDowntown;
                else if (k < 8u) set = lib.stuccoVegas;
                else set = lib.windowGrid;
            }
            if (storefront && lib.storefronts != null && lib.storefronts.Length > 0 && height < 40f)
            {
                // Enterable businesses get a shop-front ground floor, keeping the upper style family.
                if (height < 20f) set = lib.storefronts;
            }
            if (set == null || set.Length == 0) set = lib.windowGrid;
            if (set == null || set.Length == 0) return null;
            return set[(int)((seed / 10u) % (uint)set.Length)];
        }

        static uint StableHash(string s)
        {
            unchecked
            {
                uint h = 2166136261u;
                if (s != null)
                    for (int i = 0; i < s.Length; i++) { h ^= s[i]; h *= 16777619u; }
                return h;
            }
        }
    }

    /// <summary>
    /// Feeds the day/night state to the facade shader so windows glow at night.
    /// Reads the game clock, falling back to the directional light when no clock exists.
    /// </summary>
    public class RealisticFacadeNightDriver : MonoBehaviour
    {
        static readonly int NightId = Shader.PropertyToID("_GabagoolNight");
        float _next;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (FindAnyObjectByType<RealisticFacadeNightDriver>() != null) return;
            var go = new GameObject("RealisticFacadeNightDriver");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            go.AddComponent<RealisticFacadeNightDriver>();
        }

        void Update()
        {
            if (Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 0.5f;
            // The directional light becomes the moon at night, so use the game clock.
            Gabagool.World.TimeOfDayManager clock = Gabagool.World.TimeOfDayManager.Instance;
            if (clock != null)
            {
                Shader.SetGlobalFloat(NightId, clock.NightFactor);
                return;
            }
            Light sun = RenderSettings.sun;
            if (sun == null)
            {
                foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (l.type == LightType.Directional) { sun = l; break; }
            }
            float night = 0f;
            if (sun != null)
            {
                float elevation = -sun.transform.forward.y; // 1 = overhead, <0 = below horizon
                night = Mathf.Clamp01(Mathf.InverseLerp(0.12f, -0.05f, elevation));
            }
            Shader.SetGlobalFloat(NightId, night);
        }
    }
}
