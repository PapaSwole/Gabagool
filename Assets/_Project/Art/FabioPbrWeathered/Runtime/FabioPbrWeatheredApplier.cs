using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Art.FabioPbrWeathered
{
    /// <summary>
    /// Replaces solid-color and photo city materials on buildings and roads with
    /// the weathered PBR library. Runs after scene load so it can follow the
    /// existing facade applier. Shared materials only; no unique runtime textures.
    /// Disable with FabioPbrWeatheredApplier.Enabled = false or -nopbrweather.
    /// </summary>
    [DefaultExecutionOrder(800)]
    public class FabioPbrWeatheredApplier : MonoBehaviour
    {
        public static bool Enabled = true;

        const string LibraryResource = "FabioPbrWeatheredLibrary";
        static FabioPbrWeatheredLibrary _lib;
        static bool _hooked;
        static FabioPbrWeatheredApplier _runner;
        static readonly HashSet<string> _doneScenes = new HashSet<string>();

        public static int RenderersTouched { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Init()
        {
            foreach (var arg in System.Environment.GetCommandLineArgs())
            {
                if (arg == "-nopbrweather") Enabled = false;
            }
            if (_hooked) return;
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            _hooked = true;
        }

        static void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _doneScenes.Remove((scene.path ?? "") + "|" + (scene.name ?? ""));
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AfterFirst()
        {
            EnsureRunner();
            for (int i = 0; i < SceneManager.sceneCount; i++)
                ApplyToScene(SceneManager.GetSceneAt(i));
            if (_runner != null) _runner.StartCoroutine(_runner.ReapplySoon());
        }

        static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            ApplyToScene(scene);
            EnsureRunner();
            if (_runner != null) _runner.StartCoroutine(_runner.ReapplySceneSoon(scene.name));
        }

        static void EnsureRunner()
        {
            if (_runner != null) return;
            var go = new GameObject("FabioPbrWeatheredApplier");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            _runner = go.AddComponent<FabioPbrWeatheredApplier>();
        }

        IEnumerator ReapplySoon()
        {
            yield return null;
            for (int i = 0; i < SceneManager.sceneCount; i++)
                ApplyToScene(SceneManager.GetSceneAt(i));
        }

        IEnumerator ReapplySceneSoon(string sceneName)
        {
            yield return null;
            Scene scene = SceneManager.GetSceneByName(sceneName);
            if (scene.IsValid() && scene.isLoaded)
            {
                _doneScenes.Remove((scene.path ?? "") + "|" + (scene.name ?? ""));
                ApplyToScene(scene);
            }
        }

        static FabioPbrWeatheredLibrary LoadLibrary()
        {
            if (_lib == null) _lib = Resources.Load<FabioPbrWeatheredLibrary>(LibraryResource);
            return _lib;
        }

        public static bool IsCityScene(Scene scene)
        {
            if (!scene.IsValid()) return false;
            string n = scene.name ?? "";
            string p = (scene.path ?? "").Replace('\\', '/');
            return n.StartsWith("Vegas_R") || n.StartsWith("Fremont") || p.Contains("/City/Vegas/") || p.Contains("/City/Fremont/");
        }

        public static void ApplyToScene(Scene scene)
        {
            if (!Enabled || !scene.isLoaded || !IsCityScene(scene)) return;
            Gabagool.Art.RealisticFacadeApplier.ApplyToScene(scene);
            string key = (scene.path ?? "") + "|" + (scene.name ?? "");
            if (_doneScenes.Contains(key)) return;
            var lib = LoadLibrary();
            if (lib == null) return;
            _doneScenes.Add(key);

            foreach (var root in scene.GetRootGameObjects())
            {
                ApplyRoads(root.transform, lib);
                var buildings = root.name == "Buildings" ? root.transform : FindChild(root.transform, "Buildings");
                if (buildings == null) continue;
                for (int i = 0; i < buildings.childCount; i++)
                    ApplyToBuilding(buildings.GetChild(i), lib);
            }
        }

        static void ApplyRoads(Transform t, FabioPbrWeatheredLibrary lib)
        {
            if (lib.agedAsphalt == null) return;
            if (t.name.StartsWith("Street_") || t.name == "Roads")
            {
                if (t.name.StartsWith("Street_"))
                    AssignIfCitySurface(t.GetComponent<MeshRenderer>(), lib.agedAsphalt);
                for (int i = 0; i < t.childCount; i++)
                    ApplyRoads(t.GetChild(i), lib);
                return;
            }
            for (int i = 0; i < t.childCount; i++)
                ApplyRoads(t.GetChild(i), lib);
        }

        public static void ApplyToBuilding(Transform building, FabioPbrWeatheredLibrary lib)
        {
            if (building == null || lib == null) return;
            var renderers = building.GetComponentsInChildren<MeshRenderer>(true);
            if (renderers.Length == 0) return;

            Bounds b = renderers[0].bounds;
            foreach (var r in renderers) b.Encapsulate(r.bounds);
            float height = b.size.y;
            uint seed = StableHash(building.name) ^ StableHash(
                Mathf.RoundToInt(building.position.x * 2f) + "," + Mathf.RoundToInt(building.position.z * 2f));

            Material wall = PickWall(lib, height, seed);
            Material roof = height < 14f && lib.barrelTile != null ? lib.barrelTile : lib.weatheredRoof;

            foreach (var r in renderers)
            {
                if (r == null) continue;
                string n = r.name;
                if (IsSkipped(n) || IsSkipped(r.transform.parent != null ? r.transform.parent.name : ""))
                    continue;

                var mats = r.sharedMaterials;
                if (mats == null || mats.Length == 0) continue;
                bool changed = false;
                for (int i = 0; i < mats.Length; i++)
                {
                    Material next = MapMaterial(mats[i], n, wall, roof, lib);
                    if (next != null && next != mats[i])
                    {
                        mats[i] = next;
                        changed = true;
                    }
                }
                if (changed)
                {
                    r.sharedMaterials = mats;
                    RenderersTouched++;
                }
            }
        }

        static Material MapMaterial(Material current, string rendererName, Material wall, Material roof, FabioPbrWeatheredLibrary lib)
        {
            if (current == null) return wall;
            if (IsRealisticFacade(current)) return current;
            string n = current.name ?? "";
            bool wallRenderer = rendererName.StartsWith("Wall_") || rendererName == "UpperFacade" || rendererName.StartsWith("Bld_") || rendererName.StartsWith("LOD");
            if (IsProtectedMaterial(n) && !wallRenderer) return current;

            if (rendererName == "Roof" || n.Contains("Roof") || n == "M_City_Roof")
                return roof != null ? roof : current;
            if (n.Contains("Glass") || n.Contains("Tower_Glass") || n == "M_City_Glass")
                return lib.curtainGlass != null ? lib.curtainGlass : current;
            if (n.Contains("Metal") || n.Contains("Aluminum") || n == "M_City_Metal")
                return lib.brushedAluminum != null ? lib.brushedAluminum : current;
            if (n.Contains("Asphalt") || n == "M_City_Asphalt")
                return lib.agedAsphalt != null ? lib.agedAsphalt : current;
            if (n.Contains("Terracotta") || n == "M_City_Trim")
                return lib.terracotta != null ? lib.terracotta : current;
            if (IsWallMaterial(n) || rendererName.StartsWith("Wall_") || rendererName == "UpperFacade" || rendererName.StartsWith("Bld_") || rendererName.StartsWith("LOD"))
                return wall != null ? wall : current;
            return current;
        }

        static bool IsRealisticFacade(Material current)
        {
            if (current == null) return false;
            string n = current.name ?? "";
            if (n.StartsWith("MAT_RF_") || n.Contains("MAT_RF_")) return true;
            return current.shader != null && current.shader.name == "Gabagool/Realistic Facade";
        }

        static bool IsWallMaterial(string n)
        {
            return n.Contains("Stucco") || n.Contains("Plaster") || n.Contains("Concrete") || n.Contains("Brick")
                || n.StartsWith("M_City_Stucco") || n.StartsWith("M_City_Plaster")
                || n.StartsWith("M_City_Concrete") || n.StartsWith("M_Pbr_");
        }

        static bool IsProtectedMaterial(string n)
        {
            return n.Contains("Neon") || n.Contains("Sign") || n.Contains("Lamp") || n.Contains("Interior")
                || n.Contains("Counter") || n.Contains("Lane") || n.Contains("Foliage") || n.Contains("Ground");
        }

        static bool IsSkipped(string n)
        {
            if (string.IsNullOrEmpty(n)) return false;
            return n.StartsWith("Dress_") || n.Contains("Neon") || n.Contains("Sign") || n == "Counter"
                || n == "RegisterPoint" || n == "Doorway" || n == "Floor" || n.Contains("Interior");
        }

        static Material PickWall(FabioPbrWeatheredLibrary lib, float height, uint seed)
        {
            if (height >= 40f && lib.curtainGlass != null) return lib.curtainGlass;
            if (height >= 20f)
            {
                if ((seed & 1u) == 0u && lib.terracotta != null) return lib.terracotta;
                if (lib.boardConcrete != null) return lib.boardConcrete;
            }
            if (lib.stuccoTints != null && lib.stuccoTints.Length > 0)
                return lib.stuccoTints[(int)(seed % (uint)lib.stuccoTints.Length)];
            return lib.boardConcrete;
        }

        static void AssignIfCitySurface(MeshRenderer r, Material mat)
        {
            if (r == null || mat == null) return;
            if (r.sharedMaterial != mat)
            {
                r.sharedMaterial = mat;
                RenderersTouched++;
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
}
