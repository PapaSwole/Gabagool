using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Art.CC0
{
    /// <summary>
    /// Swaps obvious primitive placeholders for CC0 models after the existing
    /// street and rooftop dressers run. Does not rewrite those dressers.
    /// </summary>
    [DefaultExecutionOrder(200)]
    public class Cc0PropSwapper : MonoBehaviour
    {
        static Cc0PropSwapper _instance;
        readonly HashSet<string> _done = new HashSet<string>();
        Cc0PropRegistry _registry;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("Cc0PropSwapper");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            _instance = go.AddComponent<Cc0PropSwapper>();
        }

        void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            StartCoroutine(SwapSoon());
        }

        void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
        }

        void OnDestroy()
        {
            if (_instance == this)
                _instance = null;
        }

        System.Collections.IEnumerator SwapSoon()
        {
            yield return null;
            yield return null;
            SwapLoaded();
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            StartCoroutine(SwapSceneSoon(scene.name));
        }

        System.Collections.IEnumerator SwapSceneSoon(string sceneName)
        {
            yield return null;
            yield return null;
            Scene scene = SceneManager.GetSceneByName(sceneName);
            if (scene.IsValid() && scene.isLoaded)
                SwapScene(scene);
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _done.Remove(scene.name);
        }

        void SwapLoaded()
        {
            if (_registry == null)
                _registry = Cc0PropRegistry.Load();
            if (_registry == null)
                return;
            for (int i = 0; i < SceneManager.sceneCount; i++)
                SwapScene(SceneManager.GetSceneAt(i));
        }

        void SwapScene(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded)
                return;
            if (_done.Contains(scene.name))
                return;
            if (_registry == null)
                _registry = Cc0PropRegistry.Load();
            if (_registry == null)
                return;

            foreach (var root in scene.GetRootGameObjects())
                SwapRecursive(root.transform);

            _done.Add(scene.name);
        }

        void SwapRecursive(Transform t)
        {
            if (t == null)
                return;

            string n = t.name ?? "";
            if (n.StartsWith("Cc0Visual_"))
                return;

            if (n.StartsWith("Dress_Palm") || n.StartsWith("palm_") || n == "palm")
                TrySwap(t, _registry.LoadPalm(), 5.2f, false);
            else if (n.StartsWith("Dress_Bench") || n.StartsWith("bench_") || n == "bench")
                TrySwap(t, _registry.LoadBench(), 0.9f, false);
            else if (n.StartsWith("Dress_StreetLight") || n.StartsWith("lamp_") || n.StartsWith("street_light_"))
                TrySwap(t, _registry.LoadStreetLamp(), 4.8f, true);
            else if (n.StartsWith("hvac_LOD0"))
                TrySwap(t, _registry.LoadHvac(), 1.15f, false);
            else if (n.StartsWith("vent_LOD0"))
                TrySwap(t, _registry.LoadVent(), 0.85f, false);
            else if (n.StartsWith("water_tower_LOD0"))
                TrySwap(t, _registry.LoadWaterTower(), 2.4f, false);

            for (int i = 0; i < t.childCount; i++)
                SwapRecursive(t.GetChild(i));
        }

        static void TrySwap(Transform host, GameObject prefab, float targetHeight, bool keepLampHead)
        {
            if (host == null || prefab == null)
                return;
            if (host.Find("Cc0Visual") != null)
                return;

            Transform visual = host.Find("Visual");
            Transform hideRoot = visual != null ? visual : host;
            HidePlaceholderMeshes(hideRoot, keepLampHead);

            GameObject instance = Instantiate(prefab, host, false);
            instance.name = "Cc0Visual";
            instance.transform.localPosition = Vector3.zero;
            instance.transform.localRotation = Quaternion.identity;
            FitHeight(instance.transform, targetHeight);

            Transform swap = host.Find("ArtSwapPoint");
            if (swap != null)
                instance.transform.SetParent(swap, false);
        }

        static void HidePlaceholderMeshes(Transform root, bool keepLampHead)
        {
            var renderers = root.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer r = renderers[i];
                if (r == null)
                    continue;
                if (r.transform.name.StartsWith("Cc0Visual"))
                    continue;
                if (keepLampHead && r.transform.name == "Head")
                    continue;
                r.enabled = false;
            }
        }

        static void FitHeight(Transform t, float targetHeight)
        {
            var renderers = t.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0)
                return;
            Bounds b = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
                b.Encapsulate(renderers[i].bounds);
            float height = Mathf.Max(0.05f, b.size.y);
            float scale = targetHeight / height;
            t.localScale = Vector3.one * scale;
            // Keep the model sitting on the host origin after scaling.
            renderers = t.GetComponentsInChildren<Renderer>(true);
            b = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
                b.Encapsulate(renderers[i].bounds);
            Vector3 localMin = t.parent != null ? t.parent.InverseTransformPoint(b.min) : b.min;
            t.localPosition += new Vector3(0f, -localMin.y, 0f);
        }
    }
}
