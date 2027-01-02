using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Applies camera far-clip, per-layer cull distances, and cheap layer tags
    /// when city cells stream in. Small dressing and street lights drop out
    /// before buildings so a 1:1 block stays readable without drawing every hydrant.
    /// </summary>
    [DefaultExecutionOrder(-150)]
    public class CityRenderBudget : MonoBehaviour
    {
        public const int LayerBuilding = 8;
        public const int LayerDressing = 9;
        public const int LayerStreetLight = 10;
        public const int LayerCharacter = 11;

        [Header("Camera")]
        public float farClipMeters = 900f;
        public float nearClipMeters = 0.15f;

        [Header("Layer cull distances (meters, 0 = no cull)")]
        public float buildingCullMeters = 850f;
        public float dressingCullMeters = 140f;
        public float streetLightCullMeters = 220f;
        public float characterCullMeters = 180f;

        [Header("Lights")]
        [Tooltip("Disable realtime lights on streamed street dressing. City lamps stay emissive meshes.")]
        public bool disableDressingRealtimeLights = true;
        [Min(0)] public int maxEnabledAdditionalLights = 8;

        private readonly float[] _layerCull = new float[32];
        private CityQualityTier _tier = CityQualityTier.High;
        private float _nextCameraApply;

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            ApplyToAllCameras();
            TagLoadedCityScenes();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void LateUpdate()
        {
            if (Time.unscaledTime < _nextCameraApply)
                return;
            _nextCameraApply = Time.unscaledTime + 0.5f;
            ApplyToAllCameras();
        }

        public void ApplyTier(CityQualityTier tier)
        {
            _tier = tier;
            switch (tier)
            {
                case CityQualityTier.Potato:
                    farClipMeters = 320f;
                    buildingCullMeters = 300f;
                    dressingCullMeters = 45f;
                    streetLightCullMeters = 70f;
                    characterCullMeters = 70f;
                    maxEnabledAdditionalLights = 0;
                    break;
                case CityQualityTier.Low:
                    farClipMeters = 550f;
                    buildingCullMeters = 520f;
                    dressingCullMeters = 80f;
                    streetLightCullMeters = 130f;
                    characterCullMeters = 110f;
                    maxEnabledAdditionalLights = 2;
                    break;
                case CityQualityTier.Medium:
                    farClipMeters = 750f;
                    buildingCullMeters = 700f;
                    dressingCullMeters = 110f;
                    streetLightCullMeters = 180f;
                    characterCullMeters = 150f;
                    maxEnabledAdditionalLights = 4;
                    break;
                default:
                    farClipMeters = 900f;
                    buildingCullMeters = 850f;
                    dressingCullMeters = 140f;
                    streetLightCullMeters = 220f;
                    characterCullMeters = 180f;
                    maxEnabledAdditionalLights = 8;
                    break;
            }

            ApplyToAllCameras();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (!scene.IsValid() || !scene.isLoaded)
                return;
            if (!IsCityScene(scene.name))
                return;

            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
                TagHierarchy(roots[i].transform);

            LimitAdditionalLights();
        }

        private void TagLoadedCityScenes()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && IsCityScene(scene.name))
                {
                    GameObject[] roots = scene.GetRootGameObjects();
                    for (int r = 0; r < roots.Length; r++)
                        TagHierarchy(roots[r].transform);
                }
            }

            LimitAdditionalLights();
        }

        private static bool IsCityScene(string sceneName)
        {
            if (string.IsNullOrEmpty(sceneName))
                return false;
            return sceneName.StartsWith("Vegas_R") ||
                   sceneName.StartsWith("Fremont_") ||
                   sceneName == "City_Bootstrap";
        }

        private void TagHierarchy(Transform root)
        {
            if (root == null)
                return;

            int layer = LayerForName(root.name);
            if (layer >= 0)
                SetLayerRecursive(root, layer);

            if (disableDressingRealtimeLights && (layer == LayerStreetLight || layer == LayerDressing))
            {
                var lights = root.GetComponentsInChildren<Light>(true);
                for (int i = 0; i < lights.Length; i++)
                {
                    if (lights[i] != null && lights[i].type != LightType.Directional)
                        lights[i].enabled = false;
                }
            }

            for (int i = 0; i < root.childCount; i++)
                TagHierarchy(root.GetChild(i));
        }

        private static int LayerForName(string name)
        {
            if (string.IsNullOrEmpty(name))
                return -1;
            if (name.IndexOf("StreetLight", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                name.IndexOf("Street_Light", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                name.IndexOf("Lamp", System.StringComparison.OrdinalIgnoreCase) >= 0)
                return LayerStreetLight;
            if (name.StartsWith("Dress_") ||
                name.IndexOf("Hydrant", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                name.IndexOf("Bench", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                name.IndexOf("Meter", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                name.IndexOf("Sign", System.StringComparison.OrdinalIgnoreCase) >= 0)
                return LayerDressing;
            if (name.StartsWith("Bld_") || name.StartsWith("Building"))
                return LayerBuilding;
            if (name == "CharacterVisual" || name.StartsWith("Pedestrian"))
                return LayerCharacter;
            return -1;
        }

        private static void SetLayerRecursive(Transform root, int layer)
        {
            root.gameObject.layer = layer;
            for (int i = 0; i < root.childCount; i++)
                SetLayerRecursive(root.GetChild(i), layer);
        }

        private void ApplyToAllCameras()
        {
            for (int i = 0; i < _layerCull.Length; i++)
                _layerCull[i] = 0f;

            _layerCull[LayerBuilding] = buildingCullMeters;
            _layerCull[LayerDressing] = dressingCullMeters;
            _layerCull[LayerStreetLight] = streetLightCullMeters;
            _layerCull[LayerCharacter] = characterCullMeters;

            Camera[] cameras = Camera.allCameras;
            for (int i = 0; i < cameras.Length; i++)
            {
                Camera camera = cameras[i];
                if (camera == null || camera.targetTexture != null)
                    continue;
                camera.farClipPlane = farClipMeters;
                if (camera.nearClipPlane > nearClipMeters)
                    camera.nearClipPlane = nearClipMeters;
                camera.layerCullDistances = _layerCull;
                camera.layerCullSpherical = true;
            }
        }

        private void LimitAdditionalLights()
        {
            if (maxEnabledAdditionalLights < 0)
                return;

            Light[] lights = FindObjectsByType<Light>(FindObjectsSortMode.None);
            int enabled = 0;
            Camera focus = Camera.main;
            Vector3 origin = focus != null ? focus.transform.position : Vector3.zero;

            // Keep the closest non-directional lights and disable the rest.
            System.Array.Sort(lights, (a, b) =>
            {
                float da = a == null ? float.MaxValue : (a.transform.position - origin).sqrMagnitude;
                float db = b == null ? float.MaxValue : (b.transform.position - origin).sqrMagnitude;
                return da.CompareTo(db);
            });

            for (int i = 0; i < lights.Length; i++)
            {
                Light light = lights[i];
                if (light == null || light.type == LightType.Directional)
                    continue;
                if (!light.enabled && disableDressingRealtimeLights)
                    continue;

                if (enabled < maxEnabledAdditionalLights)
                {
                    light.enabled = true;
                    enabled++;
                }
                else
                {
                    light.enabled = false;
                }
            }
        }
    }
}
