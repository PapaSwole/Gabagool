using System.Collections.Generic;
using Gabagool.World;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City.FabioBot16
{
    /// <summary>
    /// Dresses streamed commercial-strip buildings with layered stucco facades,
    /// recessed 2.4 x 2.8 m storefronts, awnings, neon/LED boards, rooftop
    /// billboards, and parking fronts. Does not edit cell scenes or prefabs.
    /// </summary>
    [DefaultExecutionOrder(-90)]
    public class CommercialStripDresser : MonoBehaviour
    {
        public const string RootName = "FabioBot16_CommercialStrip";
        public const float DoorWidth = 2.4f;
        public const float DoorHeight = 2.8f;

        static CommercialStripDresser _instance;

        readonly HashSet<string> _dressedScenes = new HashSet<string>();
        float _nextNightTick;
        float _nextMaterialTick;
        float _appliedNight = -1f;
        bool _hooked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("CommercialStripDresser");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<CommercialStripDresser>();
        }

        void OnEnable()
        {
            if (_hooked) return;
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            _hooked = true;
            DressLoadedCells();
        }

        void OnDisable()
        {
            if (!_hooked) return;
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
            _hooked = false;
        }

        void LateUpdate()
        {
            if (Time.unscaledTime < _nextNightTick)
                return;
            _nextNightTick = Time.unscaledTime + 0.25f;
            ApplyNightGlow();
            if (Time.unscaledTime >= _nextMaterialTick)
            {
                _nextMaterialTick = Time.unscaledTime + 1.0f;
                ReapplyDressedMaterials();
            }
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (scene.IsValid() && scene.isLoaded && CommercialStripSelector.IsVegasCell(scene.name))
                DressCell(scene);
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _dressedScenes.Remove(scene.name);
        }

        void DressLoadedCells()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && CommercialStripSelector.IsVegasCell(scene.name))
                    DressCell(scene);
            }
        }

        void DressCell(Scene scene)
        {
            if (!_dressedScenes.Add(scene.name))
                return;

            CommercialStripMaterials.Ensure();
            Gabagool.Art.RealisticFacadeApplier.ApplyToScene(scene);
            Transform buildings = FindBuildings(scene);
            if (buildings == null)
                return;

            var root = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(root, scene);

            for (int i = 0; i < buildings.childCount; i++)
                DressBuilding(buildings.GetChild(i));
        }

        void DressBuilding(Transform building)
        {
            if (building == null || !building.name.StartsWith("Bld_"))
                return;
            if (building.Find(RootName) != null)
                return;

            Bounds local = LocalBounds(building);
            if (!CommercialStripSelector.ShouldDress(building, local, out CommercialStripCatalog.Entry entry))
                return;

            Material realisticWall = Gabagool.Art.RealisticFacadeApplier.CaptureWallMaterial(building);
            HideFrontWallRenderers(building);
            ApplyStripMaterials(building, realisticWall);

            CommercialStripMeshes.LodMeshes lods = CommercialStripMeshes.Build(entry);
            var dress = new GameObject(RootName);
            dress.transform.SetParent(building, false);
            dress.transform.localPosition = Vector3.zero;
            dress.transform.localRotation = Quaternion.identity;
            dress.layer = building.gameObject.layer;

            var lod0 = CreateLodChild(dress.transform, "LOD0", lods.Lod0, entry.seed, realisticWall);
            var lod1 = CreateLodChild(dress.transform, "LOD1", lods.Lod1, entry.seed, realisticWall);
            var lod2 = CreateLodChild(dress.transform, "LOD2", lods.Lod2, entry.seed, realisticWall);

            var group = dress.AddComponent<LODGroup>();
            float size = Mathf.Max(entry.w, entry.d, entry.h);
            group.SetLODs(new[]
            {
                new LOD(0.28f, new[] { lod0 }),
                new LOD(0.10f, new[] { lod1 }),
                new LOD(0.02f, new[] { lod2 }),
            });
            group.RecalculateBounds();
            group.size = size;
        }

        static MeshRenderer CreateLodChild(Transform parent, string name, Mesh mesh, int seed, Material realisticWall)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            Material[] shared = CommercialStripMaterials.Shared;
            var mats = new Material[shared.Length];
            for (int i = 0; i < shared.Length; i++)
                mats[i] = shared[i];
            mats[CommercialStripMaterials.Neon] = CommercialStripMaterials.NeonFor(seed);
            // Stucco slot is the wall shell. Keep awnings, glass, neon, and signs.
            if (realisticWall != null)
                mats[CommercialStripMaterials.Stucco] = realisticWall;
            renderer.sharedMaterials = mats;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            renderer.receiveShadows = true;
            return renderer;
        }

        static void HideFrontWallRenderers(Transform building)
        {
            string[] names = { "Wall_Front_Left", "Wall_Front_Right", "Wall_Front_Header" };
            for (int i = 0; i < names.Length; i++)
            {
                Transform t = FindNamed(building, names[i]);
                if (t == null) continue;
                var r = t.GetComponent<MeshRenderer>();
                if (r != null)
                    r.enabled = false;
            }
        }

        static void ApplyStripMaterials(Transform building, Material realisticWall)
        {
            Material roof = CommercialStripMaterials.Shared[CommercialStripMaterials.Roof];
            if (realisticWall == null)
                realisticWall = Gabagool.Art.RealisticFacadeApplier.CaptureWallMaterial(building);
            var renderers = building.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer r = renderers[i];
                if (r == null) continue;
                string n = r.name;
                if (n.StartsWith("Wall_") || n == "UpperFacade")
                {
                    if (realisticWall != null)
                        r.sharedMaterial = realisticWall;
                }
                else if (n == "Roof")
                    r.sharedMaterial = roof;
                else if (n.StartsWith("LOD") && realisticWall != null)
                    Gabagool.Art.RealisticFacadeApplier.AssignWallSlot(r, realisticWall, CommercialStripMaterials.Stucco);
            }
        }

        static Bounds LocalBounds(Transform building)
        {
            var renderers = building.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0)
                return new Bounds(Vector3.zero, new Vector3(12f, 6f, 12f));
            Bounds b = new Bounds(building.InverseTransformPoint(renderers[0].bounds.center), Vector3.zero);
            for (int i = 0; i < renderers.Length; i++)
            {
                Bounds wb = renderers[i].bounds;
                Vector3 c = wb.center;
                Vector3 e = wb.extents;
                for (int x = -1; x <= 1; x += 2)
                for (int y = -1; y <= 1; y += 2)
                for (int z = -1; z <= 1; z += 2)
                {
                    Vector3 corner = c + new Vector3(e.x * x, e.y * y, e.z * z);
                    b.Encapsulate(building.InverseTransformPoint(corner));
                }
            }
            return b;
        }

        static Transform FindBuildings(Scene scene)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                Transform found = FindNamed(roots[i].transform, "Buildings");
                if (found != null)
                    return found;
            }
            return null;
        }

        static Transform FindNamed(Transform t, string name)
        {
            if (t.name == name)
                return t;
            for (int i = 0; i < t.childCount; i++)
            {
                Transform found = FindNamed(t.GetChild(i), name);
                if (found != null)
                    return found;
            }
            return null;
        }

        void ReapplyDressedMaterials()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (!scene.IsValid() || !scene.isLoaded || !_dressedScenes.Contains(scene.name))
                    continue;
                Transform buildings = FindBuildings(scene);
                if (buildings == null)
                    continue;
                for (int b = 0; b < buildings.childCount; b++)
                {
                    Transform building = buildings.GetChild(b);
                    if (building.Find(RootName) == null)
                        continue;
                    Material realisticWall = Gabagool.Art.RealisticFacadeApplier.CaptureWallMaterial(building);
                    HideFrontWallRenderers(building);
                    ApplyStripMaterials(building, realisticWall);
                }
            }
        }

        void ApplyNightGlow()
        {
            float night = 0f;
            TimeOfDayManager clock = TimeOfDayManager.Instance;
            if (clock != null)
                night = clock.NightFactor;
            else
            {
                Light sun = RenderSettings.sun;
                if (sun != null)
                {
                    float elevation = -sun.transform.forward.y;
                    night = Mathf.Clamp01(Mathf.InverseLerp(0.12f, -0.05f, elevation));
                }
            }
            if (Mathf.Abs(night - _appliedNight) < 0.02f)
                return;
            _appliedNight = night;
            CommercialStripMaterials.ApplyNight(night);
        }
    }
}
