using System.Collections.Generic;
using Gabagool.World;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Distance-culls realtime lights and neon drivers on streamed cells.
    /// Nearby casino neon, lamps, and the Fremont canopy stay visible.
    /// </summary>
    [DefaultExecutionOrder(-125)]
    public class CityLightNeonBudget : MonoBehaviour
    {
        public float lightDistanceMeters = 90f;
        public float neonDistanceMeters = 160f;
        public float tickSeconds = 0.3f;

        readonly Dictionary<string, Light[]> _lights = new Dictionary<string, Light[]>();
        readonly Dictionary<string, NeonSign[]> _neon = new Dictionary<string, NeonSign[]>();
        float _nextTick;

        void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            RebuildLoaded();
        }

        void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
        }

        public void ApplyTier(CityQualityTier tier)
        {
            switch (tier)
            {
                case CityQualityTier.Potato:
                    lightDistanceMeters = 35f;
                    neonDistanceMeters = 80f;
                    break;
                case CityQualityTier.Low:
                    lightDistanceMeters = 55f;
                    neonDistanceMeters = 110f;
                    break;
                case CityQualityTier.Medium:
                    lightDistanceMeters = 75f;
                    neonDistanceMeters = 140f;
                    break;
                default:
                    lightDistanceMeters = 90f;
                    neonDistanceMeters = 160f;
                    break;
            }
        }

        void LateUpdate()
        {
            if (Time.unscaledTime < _nextTick)
                return;
            _nextTick = Time.unscaledTime + tickSeconds;

            Camera camera = Camera.main;
            if (camera == null)
                return;
            Vector3 origin = camera.transform.position;
            float lightSq = lightDistanceMeters * lightDistanceMeters;
            float neonSq = neonDistanceMeters * neonDistanceMeters;

            foreach (var pair in _lights)
            {
                Light[] lights = pair.Value;
                if (lights == null)
                    continue;
                for (int i = 0; i < lights.Length; i++)
                {
                    Light light = lights[i];
                    if (light == null || light.type == LightType.Directional)
                        continue;
                    light.enabled = (light.transform.position - origin).sqrMagnitude <= lightSq;
                }
            }

            foreach (var pair in _neon)
            {
                NeonSign[] signs = pair.Value;
                if (signs == null)
                    continue;
                for (int i = 0; i < signs.Length; i++)
                {
                    NeonSign sign = signs[i];
                    if (sign == null)
                        continue;
                    sign.enabled = (sign.transform.position - origin).sqrMagnitude <= neonSq;
                }
            }

        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (scene.IsValid() && IsBudgetScene(scene.name))
                RegisterScene(scene);
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (!scene.IsValid())
                return;
            _lights.Remove(scene.name);
            _neon.Remove(scene.name);
        }

        void RebuildLoaded()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && IsBudgetScene(scene.name))
                    RegisterScene(scene);
            }
        }

        void RegisterScene(Scene scene)
        {
            if (_lights.ContainsKey(scene.name))
                return;

            var lights = new List<Light>(8);
            var neon = new List<NeonSign>(8);
            GameObject[] roots = scene.GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
            {
                lights.AddRange(roots[r].GetComponentsInChildren<Light>(true));
                neon.AddRange(roots[r].GetComponentsInChildren<NeonSign>(true));
            }

            _lights[scene.name] = lights.ToArray();
            _neon[scene.name] = neon.ToArray();
        }

        static bool IsBudgetScene(string sceneName)
        {
            return CityCellDressingCoordinator.IsCityCell(sceneName) ||
                   sceneName == "Vegas_R00_District" ||
                   sceneName == "Block01_Play";
        }
    }
}
