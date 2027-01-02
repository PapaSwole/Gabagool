using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Runs facade, PBR, weathering, and CC0 passes once per streamed cell.
    /// Results stay cached until that cell unloads. Dressers keep their own
    /// per-cell caches; this coordinator stops city-wide re-scans.
    /// </summary>
    [DefaultExecutionOrder(900)]
    public class CityCellDressingCoordinator : MonoBehaviour
    {
        public static CityCellDressingCoordinator Instance { get; private set; }

        readonly HashSet<string> _dressed = new HashSet<string>();
        readonly HashSet<string> _pending = new HashSet<string>();

        public int CachedCellCount => _dressed.Count;

        void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(this);
                return;
            }

            Instance = this;
        }

        void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            if (CityCellStreamer.Instance != null)
            {
                CityCellStreamer.Instance.CellLoaded += OnCellLoaded;
                CityCellStreamer.Instance.CellUnloaded += OnCellUnloaded;
            }
        }

        void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
            if (CityCellStreamer.Instance != null)
            {
                CityCellStreamer.Instance.CellLoaded -= OnCellLoaded;
                CityCellStreamer.Instance.CellUnloaded -= OnCellUnloaded;
            }
        }

        void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        public static bool IsCellDressed(string sceneName)
        {
            return Instance != null && !string.IsNullOrEmpty(sceneName) && Instance._dressed.Contains(sceneName);
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (IsCityCell(scene.name))
                QueueDress(scene.name);
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (!scene.IsValid())
                return;
            _dressed.Remove(scene.name);
            _pending.Remove(scene.name);
        }

        void OnCellLoaded(string sceneName)
        {
            QueueDress(sceneName);
        }

        void OnCellUnloaded(string sceneName)
        {
            _dressed.Remove(sceneName);
            _pending.Remove(sceneName);
        }

        void QueueDress(string sceneName)
        {
            if (string.IsNullOrEmpty(sceneName) || _dressed.Contains(sceneName) || !_pending.Add(sceneName))
                return;
            StartCoroutine(DressWhenReady(sceneName));
        }

        IEnumerator DressWhenReady(string sceneName)
        {
            // Let the existing per-cell dressers finish their first pass.
            yield return null;
            yield return null;
            yield return null;

            Scene scene = SceneManager.GetSceneByName(sceneName);
            if (scene.IsValid() && scene.isLoaded)
                DressScene(scene);

            _pending.Remove(sceneName);
        }

        void DressScene(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded || !IsCityCell(scene.name))
                return;
            if (!_dressed.Add(scene.name))
                return;

            Gabagool.Art.RealisticFacadeApplier.ApplyToScene(scene);
            Gabagool.Art.FabioPbrWeathered.FabioPbrWeatheredApplier.ApplyToScene(scene);
            Gabagool.Art.Weathering.WeatheringRuntime.ApplyScene(scene);
            EnableSharedInstancing(scene);
        }

        static void EnableSharedInstancing(Scene scene)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
            {
                Renderer[] renderers = roots[r].GetComponentsInChildren<Renderer>(true);
                for (int i = 0; i < renderers.Length; i++)
                {
                    Renderer renderer = renderers[i];
                    if (renderer == null)
                        continue;
                    Material[] mats = renderer.sharedMaterials;
                    if (mats == null)
                        continue;
                    for (int m = 0; m < mats.Length; m++)
                    {
                        if (mats[m] != null)
                            mats[m].enableInstancing = true;
                    }
                }
            }
        }

        public static bool IsCityCell(string sceneName)
        {
            if (string.IsNullOrEmpty(sceneName))
                return false;
            return sceneName.Contains("_Cell_") &&
                   (sceneName.StartsWith("Vegas_R") || sceneName.StartsWith("Fremont_"));
        }
    }
}
