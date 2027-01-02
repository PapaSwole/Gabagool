using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// When a Vegas ring cell loads, replace flat box building visuals with the
    /// Fabio-bot-11 facade modules. Does not edit cell scenes, prefabs, neon
    /// signs, the Fremont canopy, cars, street props, or business interiors.
    /// Launch with -nofacadegeom to skip.
    /// </summary>
    public static class FacadeGeometryInstaller
    {
        public static bool Enabled = true;
        public static int BuildingsTouched { get; private set; }

        static bool _hooked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Init()
        {
            foreach (string arg in System.Environment.GetCommandLineArgs())
            {
                if (arg == "-nofacadegeom")
                    Enabled = false;
            }
            if (_hooked)
                return;
            SceneManager.sceneLoaded += OnSceneLoaded;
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

        public static bool IsVegasScene(Scene scene)
        {
            if (!scene.IsValid())
                return false;
            string n = scene.name ?? "";
            string p = scene.path ?? "";
            return n.StartsWith("Vegas_R") || p.Replace('\\', '/').Contains("/City/Vegas/");
        }

        public static void ApplyToScene(Scene scene)
        {
            if (!Enabled || !scene.isLoaded || !IsVegasScene(scene))
                return;

            GameObject[] roots = scene.GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
            {
                Transform buildings = roots[r].name == "Buildings" ? roots[r].transform : FindChild(roots[r].transform, "Buildings");
                if (buildings == null)
                    continue;
                int count = buildings.childCount;
                for (int i = 0; i < count; i++)
                {
                    Transform child = buildings.GetChild(i);
                    if (child == null || !child.name.StartsWith("Bld_"))
                        continue;
                    if (FacadeModuleSystem.Apply(child) != null)
                        BuildingsTouched++;
                }
            }
        }

        static Transform FindChild(Transform t, string name)
        {
            for (int i = 0; i < t.childCount; i++)
            {
                Transform c = t.GetChild(i);
                if (c.name == name)
                    return c;
                Transform d = FindChild(c, name);
                if (d != null)
                    return d;
            }
            return null;
        }
    }
}
