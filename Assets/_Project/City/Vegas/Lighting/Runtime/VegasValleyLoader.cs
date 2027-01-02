using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Loads every committed Vegas cell up front and turns distance streaming off.
    /// </summary>
    [DefaultExecutionOrder(-180)]
    public sealed class VegasValleyLoader : MonoBehaviour
    {
        public int maxLoadsPerFrame = 4;
        public bool loadDistrictShells = true;

        public int LoadedCellCount { get; private set; }
        public int TargetCellCount { get; private set; }
        public bool Finished { get; private set; }

        private readonly List<string> _pending = new List<string>();
        private readonly HashSet<string> _loaded = new HashSet<string>();

        private void Start()
        {
            DisableStreaming();
            CollectScenes();
            StartCoroutine(LoadAll());
        }

        private void DisableStreaming()
        {
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer == null)
                streamer = Object.FindAnyObjectByType<CityCellStreamer>();
            if (streamer != null)
            {
                streamer.SetStreamingEnabled(false);
                streamer.unloadCellsOutsideRadius = false;
                streamer.viewAwareStreaming = false;
            }
        }

        private void CollectScenes()
        {
            _pending.Clear();
            TextAsset catalog = Resources.Load<TextAsset>("GabagoolCity/streaming_catalog");
            if (catalog == null)
            {
                string streaming = System.IO.Path.Combine(Application.streamingAssetsPath, "GabagoolCity/streaming_catalog.json");
                if (System.IO.File.Exists(streaming))
                    catalog = new TextAsset(System.IO.File.ReadAllText(streaming));
            }

            HashSet<string> names = new HashSet<string>();
            if (catalog != null)
                CollectFromCatalog(catalog.text, names);

            if (names.Count == 0)
                CollectFromBuildSettings(names);

            foreach (string name in names)
            {
                if (IsLoaded(name))
                {
                    _loaded.Add(name);
                    continue;
                }

                _pending.Add(name);
            }

            TargetCellCount = _loaded.Count + _pending.Count;
            LoadedCellCount = _loaded.Count;
        }

        private IEnumerator LoadAll()
        {
            int startedThisFrame = 0;
            for (int i = 0; i < _pending.Count; i++)
            {
                string sceneName = _pending[i];
                if (!Application.CanStreamedLevelBeLoaded(sceneName))
                    continue;

                AsyncOperation op = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Additive);
                startedThisFrame++;
                if (op != null)
                    yield return op;

                _loaded.Add(sceneName);
                LoadedCellCount = _loaded.Count;
                if (startedThisFrame >= maxLoadsPerFrame)
                {
                    startedThisFrame = 0;
                    yield return null;
                }
            }

            Finished = true;
        }

        private static bool IsLoaded(string sceneName)
        {
            Scene scene = SceneManager.GetSceneByName(sceneName);
            return scene.IsValid() && scene.isLoaded;
        }

        private void CollectFromCatalog(string json, HashSet<string> names)
        {
            const string key = "\"sceneName\"";
            int idx = 0;
            while (idx < json.Length)
            {
                int found = json.IndexOf(key, idx, System.StringComparison.Ordinal);
                if (found < 0)
                    break;
                int colon = json.IndexOf(':', found + key.Length);
                int quote = json.IndexOf('"', colon + 1);
                int quote2 = quote >= 0 ? json.IndexOf('"', quote + 1) : -1;
                if (quote >= 0 && quote2 > quote)
                {
                    string scene = json.Substring(quote + 1, quote2 - quote - 1);
                    if (scene.StartsWith("Vegas_R"))
                        names.Add(scene);
                }

                idx = found + key.Length;
            }

            if (!loadDistrictShells)
                return;

            for (int ring = 0; ring <= 7; ring++)
            {
                string shell = "Vegas_R" + ring.ToString("00") + "_District";
                if (Application.CanStreamedLevelBeLoaded(shell))
                    names.Add(shell);
            }
        }

        private static void CollectFromBuildSettings(HashSet<string> names)
        {
            int count = SceneManager.sceneCountInBuildSettings;
            for (int i = 0; i < count; i++)
            {
                string path = SceneUtility.GetScenePathByBuildIndex(i);
                string name = System.IO.Path.GetFileNameWithoutExtension(path);
                if (name.StartsWith("Vegas_R"))
                    names.Add(name);
            }
        }
    }
}
