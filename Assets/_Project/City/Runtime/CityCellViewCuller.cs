using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Disables renderers of loaded cells whose bounding sphere is outside the
    /// local camera frustum. Colliders stay enabled so physics and networking
    /// near players are unchanged. Host streaming still keeps remote-player cells loaded.
    /// </summary>
    [DefaultExecutionOrder(-140)]
    public class CityCellViewCuller : MonoBehaviour
    {
        public bool cullingEnabled = true;
        public float spherePaddingMeters = 16f;
        public float cellBoundsMinY = -20f;
        public float cellBoundsMaxY = 120f;

        private readonly List<string> _sceneNames = new List<string>(64);
        private readonly Dictionary<string, Renderer[]> _renderers = new Dictionary<string, Renderer[]>();
        private BoundingSphere[] _spheres = new BoundingSphere[64];
        private CullingGroup _group;
        private int _count;

        private void OnEnable()
        {
            _group = new CullingGroup();
            _group.onStateChanged = OnCullingStateChanged;
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            RebuildFromLoadedScenes();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
            if (_group != null)
            {
                _group.Dispose();
                _group = null;
            }
        }

        private void LateUpdate()
        {
            if (_group == null)
                return;

            Camera camera = Camera.main;
            if (camera == null)
            {
                Camera[] cameras = Camera.allCameras;
                if (cameras.Length > 0)
                    camera = cameras[0];
            }

            _group.targetCamera = camera;
            _group.enabled = cullingEnabled && camera != null;
        }

        public bool IsSceneVisible(string sceneName)
        {
            if (!cullingEnabled || string.IsNullOrEmpty(sceneName))
                return true;
            if (!_renderers.TryGetValue(sceneName, out Renderer[] renderers) || renderers == null || renderers.Length == 0)
                return true;
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null && renderers[i].enabled)
                    return true;
            }
            return false;
        }

        public void ApplyTier(CityQualityTier tier)
        {
            switch (tier)
            {
                case CityQualityTier.Potato:
                    spherePaddingMeters = 8f;
                    break;
                case CityQualityTier.Low:
                    spherePaddingMeters = 12f;
                    break;
                case CityQualityTier.Medium:
                    spherePaddingMeters = 16f;
                    break;
                default:
                    spherePaddingMeters = 24f;
                    break;
            }
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (scene.IsValid() && IsCellScene(scene.name))
                RegisterScene(scene);
        }

        private void OnSceneUnloaded(Scene scene)
        {
            UnregisterScene(scene.name);
        }

        private void RebuildFromLoadedScenes()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && IsCellScene(scene.name))
                    RegisterScene(scene);
            }
        }

        private void RegisterScene(Scene scene)
        {
            if (_renderers.ContainsKey(scene.name))
                return;
            if (CityCellStreamer.Instance == null || !CityCellStreamer.Instance.IsCellLoaded(scene.name))
            {
                // Scene may load before the streamer marks it. Still track cell scenes.
                if (!IsCellScene(scene.name))
                    return;
            }

            var found = new List<Renderer>(64);
            GameObject[] roots = scene.GetRootGameObjects();
            Bounds bounds = new Bounds(Vector3.zero, Vector3.zero);
            bool hasBounds = false;
            for (int r = 0; r < roots.Length; r++)
            {
                Renderer[] renderers = roots[r].GetComponentsInChildren<Renderer>(true);
                for (int i = 0; i < renderers.Length; i++)
                {
                    if (renderers[i] == null)
                        continue;
                    found.Add(renderers[i]);
                    if (!hasBounds)
                    {
                        bounds = renderers[i].bounds;
                        hasBounds = true;
                    }
                    else
                    {
                        bounds.Encapsulate(renderers[i].bounds);
                    }
                }
            }

            _renderers[scene.name] = found.ToArray();
            _sceneNames.Add(scene.name);
            EnsureSphereCapacity(_sceneNames.Count);
            Vector3 center = hasBounds ? bounds.center : Vector3.zero;
            float radius = hasBounds ? bounds.extents.magnitude + spherePaddingMeters : 96f;
            _spheres[_sceneNames.Count - 1] = new BoundingSphere(center, radius);
            _count = _sceneNames.Count;
            PushSpheres();
        }

        private void UnregisterScene(string sceneName)
        {
            int index = _sceneNames.IndexOf(sceneName);
            if (index < 0)
                return;

            SetRenderersEnabled(sceneName, true);
            _renderers.Remove(sceneName);
            int last = _sceneNames.Count - 1;
            if (index != last)
            {
                _sceneNames[index] = _sceneNames[last];
                _spheres[index] = _spheres[last];
            }
            _sceneNames.RemoveAt(last);
            _count = _sceneNames.Count;
            PushSpheres();
        }

        private void OnCullingStateChanged(CullingGroupEvent evt)
        {
            if (!cullingEnabled || evt.index < 0 || evt.index >= _sceneNames.Count)
                return;

            string sceneName = _sceneNames[evt.index];
            if (evt.hasBecomeInvisible)
                SetRenderersEnabled(sceneName, false);
            else if (evt.hasBecomeVisible)
                SetRenderersEnabled(sceneName, true);
        }

        private void SetRenderersEnabled(string sceneName, bool enabled)
        {
            if (!_renderers.TryGetValue(sceneName, out Renderer[] renderers) || renderers == null)
                return;
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null)
                    renderers[i].enabled = enabled;
            }
        }

        private void PushSpheres()
        {
            if (_group == null)
                return;
            _group.SetBoundingSpheres(_spheres);
            _group.SetBoundingSphereCount(_count);
        }

        private void EnsureSphereCapacity(int needed)
        {
            if (_spheres.Length >= needed)
                return;
            var next = new BoundingSphere[Mathf.NextPowerOfTwo(needed)];
            for (int i = 0; i < _spheres.Length; i++)
                next[i] = _spheres[i];
            _spheres = next;
        }

        private static bool IsCellScene(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && sceneName.Contains("_Cell_");
        }
    }
}
