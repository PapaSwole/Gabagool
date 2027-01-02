using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// When a Vegas ring cell loads, replace flat box building visuals with the
    /// Fabio-bot-11 facade modules. Runs after downtown, commercial-strip, and
    /// rooftop dressers so those merged passes stay in charge of their slices.
    /// Launch with -nofacadegeom to skip.
    /// </summary>
    [DefaultExecutionOrder(-80)]
    public class FacadeGeometryInstaller : MonoBehaviour
    {
        public static bool Enabled = true;
        public static int BuildingsTouched { get; private set; }

        static FacadeGeometryInstaller _instance;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void ReadFlags()
        {
            foreach (string arg in System.Environment.GetCommandLineArgs())
            {
                if (arg == "-nofacadegeom")
                    Enabled = false;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("FacadeGeometryInstaller");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            _instance = go.AddComponent<FacadeGeometryInstaller>();
        }

        void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            ApplyLoaded();
        }

        void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        void OnDestroy()
        {
            if (_instance == this)
                _instance = null;
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            ApplyToScene(scene);
        }

        void ApplyLoaded()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
                ApplyToScene(SceneManager.GetSceneAt(i));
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

            Gabagool.Art.RealisticFacadeApplier.ApplyToScene(scene);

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
