using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Runtime LOD / HLOD for streamed buildings. Nearby facades stay intact.
    /// Distant buildings keep walls and roofs, drop small dressing, and skip
    /// shadow casters. Does not replace realistic facade materials.
    /// </summary>
    [DefaultExecutionOrder(-145)]
    public class CityBuildingLodBudget : MonoBehaviour
    {
        public float detailDistanceMeters = 140f;
        public float hlodDistanceMeters = 260f;
        public float shadowDistanceMeters = 70f;
        public float tickSeconds = 0.25f;

        readonly Dictionary<string, BuildingLod[]> _cells = new Dictionary<string, BuildingLod[]>();
        float _nextTick;

        struct BuildingLod
        {
            public Transform Root;
            public Renderer[] Renderers;
            public LODGroup Group;
            public bool[] Detail;
            public bool[] OriginalEnabled;
            public UnityEngine.Rendering.ShadowCastingMode[] OriginalShadows;
        }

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
                    detailDistanceMeters = 70f;
                    hlodDistanceMeters = 140f;
                    shadowDistanceMeters = 0f;
                    break;
                case CityQualityTier.Low:
                    detailDistanceMeters = 100f;
                    hlodDistanceMeters = 190f;
                    shadowDistanceMeters = 35f;
                    break;
                case CityQualityTier.Medium:
                    detailDistanceMeters = 120f;
                    hlodDistanceMeters = 230f;
                    shadowDistanceMeters = 55f;
                    break;
                default:
                    detailDistanceMeters = 140f;
                    hlodDistanceMeters = 260f;
                    shadowDistanceMeters = 70f;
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
            float detailSq = detailDistanceMeters * detailDistanceMeters;
            float hlodSq = hlodDistanceMeters * hlodDistanceMeters;
            float shadowSq = shadowDistanceMeters * shadowDistanceMeters;

            CityCellViewCuller culler = FindAnyObjectByType<CityCellViewCuller>();
            foreach (var pair in _cells)
            {
                if (culler != null && !culler.IsSceneVisible(pair.Key))
                    continue;
                BuildingLod[] buildings = pair.Value;
                if (buildings == null)
                    continue;
                for (int i = 0; i < buildings.Length; i++)
                    ApplyBuilding(ref buildings[i], origin, detailSq, hlodSq, shadowSq);
            }
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (scene.IsValid() && CityCellDressingCoordinator.IsCityCell(scene.name))
                RegisterScene(scene);
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _cells.Remove(scene.name);
        }

        void RebuildLoaded()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && CityCellDressingCoordinator.IsCityCell(scene.name))
                    RegisterScene(scene);
            }
        }

        void RegisterScene(Scene scene)
        {
            if (_cells.ContainsKey(scene.name))
                return;

            var list = new List<BuildingLod>(32);
            GameObject[] roots = scene.GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
                CollectBuildings(roots[r].transform, list);
            _cells[scene.name] = list.ToArray();
        }

        static void CollectBuildings(Transform t, List<BuildingLod> list)
        {
            if (t == null)
                return;
            if (t.name.StartsWith("Bld_") || t.name.StartsWith("Building"))
            {
                Renderer[] renderers = t.GetComponentsInChildren<Renderer>(true);
                var detail = new bool[renderers.Length];
                var originalEnabled = new bool[renderers.Length];
                var shadows = new UnityEngine.Rendering.ShadowCastingMode[renderers.Length];
                for (int i = 0; i < renderers.Length; i++)
                {
                    detail[i] = IsDetailRenderer(renderers[i]);
                    originalEnabled[i] = renderers[i] != null && renderers[i].enabled;
                    shadows[i] = renderers[i] != null
                        ? renderers[i].shadowCastingMode
                        : UnityEngine.Rendering.ShadowCastingMode.On;
                }

                list.Add(new BuildingLod
                {
                    Root = t,
                    Renderers = renderers,
                    Group = t.GetComponentInChildren<LODGroup>(),
                    Detail = detail,
                    OriginalEnabled = originalEnabled,
                    OriginalShadows = shadows
                });
                return;
            }

            for (int i = 0; i < t.childCount; i++)
                CollectBuildings(t.GetChild(i), list);
        }

        static bool IsDetailRenderer(Renderer renderer)
        {
            if (renderer == null)
                return false;
            string n = renderer.name ?? "";
            if (n.StartsWith("Wall_") || n == "UpperFacade" || n == "Roof" || n.StartsWith("LOD"))
                return false;
            return n.IndexOf("Trim", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                   n.IndexOf("Sign", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                   n.IndexOf("Neon", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                   n.IndexOf("Awning", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                   n.StartsWith("Dress_") ||
                   n.IndexOf("Prop", System.StringComparison.OrdinalIgnoreCase) >= 0;
        }

        static void ApplyBuilding(ref BuildingLod building, Vector3 origin, float detailSq, float hlodSq, float shadowSq)
        {
            if (building.Root == null || building.Renderers == null)
                return;

            float distSq = (building.Root.position - origin).sqrMagnitude;
            bool farDetail = distSq > detailSq;
            bool hlod = distSq > hlodSq;
            bool shadows = distSq <= shadowSq;

            if (building.Group != null)
                building.Group.ForceLOD(hlod ? Mathf.Max(0, building.Group.lodCount - 1) : -1);

            for (int i = 0; i < building.Renderers.Length; i++)
            {
                Renderer renderer = building.Renderers[i];
                if (renderer == null)
                    continue;

                if (building.Detail[i])
                    renderer.enabled = building.OriginalEnabled[i] && !farDetail && !hlod;

                if (!shadows)
                    renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                else
                    renderer.shadowCastingMode = building.OriginalShadows[i];
            }
        }
    }
}
