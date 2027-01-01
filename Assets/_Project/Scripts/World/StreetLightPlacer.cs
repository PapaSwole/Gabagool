using UnityEngine;

namespace Gabagool.World
{
    /// <summary>
    /// Runtime helper that finds objects named <c>Sidewalk_*</c> and places lamp posts
    /// plus point lights along the street-facing edge. Does not edit the partner scene
    /// file; everything is spawned after load.
    /// </summary>
    public class StreetLightPlacer : MonoBehaviour
    {
        public const string RootName = "TimeOfDayStreetLights";

        [SerializeField] private float spacing = 15f;
        [SerializeField] private float poleHeight = 4.2f;
        [SerializeField] private float lightRange = 14f;
        [SerializeField] private float nightIntensity = 6.5f;
        [SerializeField] private float insetFromStreetEdge = 0.45f;

        private Light[] _lights = System.Array.Empty<Light>();
        private Material _poleMaterial;
        private Material _lampMaterial;
        private bool _placed;

        private void Start()
        {
            PlaceIfNeeded();
        }

        private void LateUpdate()
        {
            if (!_placed) return;

            float night = TimeOfDayManager.Instance != null
                ? TimeOfDayManager.Instance.NightFactor
                : 1f;

            float intensity = nightIntensity * night;
            Color lampEmission = new Color(1f, 0.86f, 0.62f) * (0.15f + 5.5f * night);
            if (_lampMaterial != null)
                UrpEmissionUtil.ApplyEmission(_lampMaterial, lampEmission);

            for (int i = 0; i < _lights.Length; i++)
            {
                if (_lights[i] == null) continue;
                _lights[i].enabled = night > 0.02f;
                _lights[i].intensity = intensity;
            }
        }

        private void OnDestroy()
        {
            if (_poleMaterial != null) Destroy(_poleMaterial);
            if (_lampMaterial != null) Destroy(_lampMaterial);
        }

        public void PlaceIfNeeded()
        {
            if (_placed) return;
            if (GameObject.Find(RootName) != null)
            {
                CacheExistingLights();
                _placed = true;
                return;
            }

            Transform[] sidewalks = FindSidewalks();
            if (sidewalks.Length == 0)
            {
                Debug.LogWarning("[Gabagool] StreetLightPlacer found no Sidewalk_* objects.");
                return;
            }

            _poleMaterial = UrpEmissionUtil.CreateLitMaterial("M_LampPole", new Color(0.12f, 0.12f, 0.13f), Color.black, 0.4f);
            _lampMaterial = UrpEmissionUtil.CreateLitMaterial("M_LampHead", new Color(1f, 0.92f, 0.75f), new Color(1f, 0.86f, 0.62f) * 2f, 0.2f);

            var root = new GameObject(RootName);
            var lights = new System.Collections.Generic.List<Light>();

            for (int s = 0; s < sidewalks.Length; s++)
                PlaceAlongSidewalk(sidewalks[s], root.transform, lights);

            _lights = lights.ToArray();
            _placed = true;
            Debug.Log($"[Gabagool] StreetLightPlacer placed {_lights.Length} lamps along {sidewalks.Length} sidewalk(s).");
        }

        private void CacheExistingLights()
        {
            GameObject root = GameObject.Find(RootName);
            _lights = root != null ? root.GetComponentsInChildren<Light>(true) : System.Array.Empty<Light>();
        }

        private static Transform[] FindSidewalks()
        {
            var found = new System.Collections.Generic.List<Transform>();
            Transform[] all = FindObjectsByType<Transform>(FindObjectsSortMode.None);
            for (int i = 0; i < all.Length; i++)
            {
                if (all[i] != null && all[i].name.StartsWith("Sidewalk_"))
                    found.Add(all[i]);
            }
            return found.ToArray();
        }

        private void PlaceAlongSidewalk(Transform sidewalk, Transform parent, System.Collections.Generic.List<Light> lights)
        {
            Bounds bounds = GetBounds(sidewalk);
            bool lengthOnX = bounds.size.x >= bounds.size.z;
            float length = lengthOnX ? bounds.size.x : bounds.size.z;
            int count = Mathf.Max(2, Mathf.FloorToInt(length / Mathf.Max(4f, spacing)) + 1);

            float streetEdge = StreetFacingEdge(bounds, lengthOnX);
            float y = bounds.max.y;

            for (int i = 0; i < count; i++)
            {
                float t = count == 1 ? 0.5f : i / (float)(count - 1);
                Vector3 pos;
                if (lengthOnX)
                {
                    float x = Mathf.Lerp(bounds.min.x + 3f, bounds.max.x - 3f, t);
                    pos = new Vector3(x, y, streetEdge);
                }
                else
                {
                    float z = Mathf.Lerp(bounds.min.z + 3f, bounds.max.z - 3f, t);
                    pos = new Vector3(streetEdge, y, z);
                }

                lights.Add(CreateLamp(parent, pos, sidewalk.name + "_Lamp_" + i));
            }
        }

        private float StreetFacingEdge(Bounds bounds, bool lengthOnX)
        {
            // Block01 street sits on Z = 0; pick the sidewalk edge closer to the road.
            if (lengthOnX)
            {
                float towardStreet = bounds.center.z >= 0f ? bounds.min.z : bounds.max.z;
                float sign = bounds.center.z >= 0f ? 1f : -1f;
                return towardStreet + sign * insetFromStreetEdge;
            }

            float towardStreetX = bounds.center.x >= 0f ? bounds.min.x : bounds.max.x;
            float signX = bounds.center.x >= 0f ? 1f : -1f;
            return towardStreetX + signX * insetFromStreetEdge;
        }

        private Light CreateLamp(Transform parent, Vector3 groundPos, string lampName)
        {
            var lamp = new GameObject(lampName);
            lamp.transform.SetParent(parent, true);
            lamp.transform.position = groundPos;

            var pole = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            pole.name = "Pole";
            pole.transform.SetParent(lamp.transform, false);
            pole.transform.localPosition = new Vector3(0f, poleHeight * 0.5f, 0f);
            pole.transform.localScale = new Vector3(0.12f, poleHeight * 0.5f, 0.12f);
            DestroyCollider(pole);
            pole.GetComponent<Renderer>().sharedMaterial = _poleMaterial;

            var head = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            head.name = "LampHead";
            head.transform.SetParent(lamp.transform, false);
            head.transform.localPosition = new Vector3(0f, poleHeight + 0.08f, 0f);
            head.transform.localScale = new Vector3(0.38f, 0.22f, 0.38f);
            DestroyCollider(head);
            head.GetComponent<Renderer>().sharedMaterial = _lampMaterial;

            var lightGo = new GameObject("PointLight");
            lightGo.transform.SetParent(lamp.transform, false);
            lightGo.transform.localPosition = new Vector3(0f, poleHeight - 0.05f, 0f);
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Point;
            light.range = lightRange;
            light.intensity = nightIntensity;
            light.color = new Color(1f, 0.88f, 0.68f);
            light.shadows = LightShadows.None;
            TryAddUrpLightData(lightGo);
            return light;
        }

        private static Bounds GetBounds(Transform sidewalk)
        {
            var renderer = sidewalk.GetComponent<Renderer>();
            if (renderer != null) return renderer.bounds;
            var collider = sidewalk.GetComponent<Collider>();
            if (collider != null) return collider.bounds;
            return new Bounds(sidewalk.position, sidewalk.lossyScale);
        }

        private static void DestroyCollider(GameObject go)
        {
            var col = go.GetComponent<Collider>();
            if (col != null) Destroy(col);
        }

        private static void TryAddUrpLightData(GameObject lightGo)
        {
            var type = System.Type.GetType("UnityEngine.Rendering.Universal.UniversalAdditionalLightData, Unity.RenderPipelines.Universal.Runtime");
            if (type != null && lightGo.GetComponent(type) == null)
                lightGo.AddComponent(type);
        }
    }
}
