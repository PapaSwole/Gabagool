using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Gabagool.City.FabioBot15
{
    /// <summary>
    /// When Downtown Ring 0 cells stream in, replace eligible gray-box buildings
    /// with Art Deco mid-rises or blue-green glass towers. Collision, doorways,
    /// Block01 hall, and Fremont casinos stay unchanged.
    /// </summary>
    [DefaultExecutionOrder(-110)]
    public class FabioBot15DowntownDresser : MonoBehaviour
    {
        public const string RootName = "FabioBot15Downtown";

        static FabioBot15DowntownDresser _instance;
        readonly HashSet<string> _dressed = new HashSet<string>();
        readonly Dictionary<string, Mesh[]> _meshCache = new Dictionary<string, Mesh[]>();

        Material _terracotta;
        Material _concrete;
        Material _glass;
        Material _aluminum;
        Material _trim;
        Material _roof;
        Material _window;
        Material _grime;
        bool _matsReady;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("FabioBot15DowntownDresser");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<FabioBot15DowntownDresser>();
        }

        void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            DressLoaded();
        }

        void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            DressScene(scene);
        }

        void OnSceneUnloaded(Scene scene)
        {
            _dressed.Remove(scene.name);
        }

        void DressLoaded()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
                DressScene(SceneManager.GetSceneAt(i));
        }

        void DressScene(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded)
                return;
            if (!FabioBot15DowntownSelect.IsDowntownCell(scene.name))
                return;
            if (!_dressed.Add(scene.name))
                return;
            if (!EnsureMaterials())
                return;

            Gabagool.Art.RealisticFacadeApplier.ApplyToScene(scene);

            GameObject[] roots = scene.GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
            {
                Transform buildings = FindBuildings(roots[r].transform);
                if (buildings == null)
                    continue;
                for (int i = 0; i < buildings.childCount; i++)
                    DressBuilding(buildings.GetChild(i), scene);
            }
        }

        static Transform FindBuildings(Transform t)
        {
            if (t.name == "Buildings")
                return t;
            for (int i = 0; i < t.childCount; i++)
            {
                Transform found = FindBuildings(t.GetChild(i));
                if (found != null)
                    return found;
            }
            return null;
        }

        void DressBuilding(Transform building, Scene scene)
        {
            if (building == null || !building.name.StartsWith("Bld_"))
                return;
            if (building.Find(RootName) != null)
                return;
            if (FabioBot15DowntownSelect.IsProtected(building.name))
                return;

            float width, depth, height, groundY;
            Quaternion rot;
            Vector3 center;
            bool enterable;
            if (!Measure(building, out width, out depth, out height, out groundY, out center, out rot, out enterable))
                return;

            int stories = FabioBot15DowntownSelect.StoriesFromHeight(height);
            var style = FabioBot15DowntownSelect.Pick(building.name, height, stories);
            if (style == FabioBot15DowntownSelect.Style.Skip)
                return;

            Material realisticWall = Gabagool.Art.RealisticFacadeApplier.CaptureWallMaterial(building);
            HideOriginalVisuals(building, enterable);

            var spec = new FabioBot15MeshBuild.Spec
            {
                Width = width,
                Depth = depth,
                Height = height,
                Stories = stories,
                Enterable = enterable,
                Seed = StableHash(building.name),
                Style = style
            };

            string cacheKey = style + ":" + Mathf.RoundToInt(width * 2f) + "x" + Mathf.RoundToInt(depth * 2f) + "x" + Mathf.RoundToInt(height * 2f) + ":" + (enterable ? 1 : 0) + ":" + (spec.Seed & 1);
            Mesh[] lods;
            if (!_meshCache.TryGetValue(cacheKey, out lods))
            {
                lods = FabioBot15MeshBuild.BuildLods(spec);
                _meshCache[cacheKey] = lods;
            }

            var root = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(root, scene);
            root.transform.SetPositionAndRotation(new Vector3(center.x, groundY, center.z), rot);
            root.transform.SetParent(building, true);

            Material[] mats = MaterialsFor(style, spec.Seed, realisticWall);
            var renderers = new Renderer[3];
            float[] cuts = { 0.28f, 0.10f, 0.02f };
            for (int lod = 0; lod < 3; lod++)
            {
                var child = new GameObject("LOD" + lod);
                child.transform.SetParent(root.transform, false);
                var filter = child.AddComponent<MeshFilter>();
                filter.sharedMesh = lods[lod];
                var mr = child.AddComponent<MeshRenderer>();
                mr.sharedMaterials = mats;
                mr.shadowCastingMode = ShadowCastingMode.On;
                mr.receiveShadows = true;
                mr.lightProbeUsage = LightProbeUsage.BlendProbes;
                renderers[lod] = mr;
            }

            var group = root.AddComponent<LODGroup>();
            var lodArray = new LOD[3];
            for (int i = 0; i < 3; i++)
                lodArray[i] = new LOD(cuts[i], new[] { renderers[i] });
            group.SetLODs(lodArray);
            group.RecalculateBounds();
        }

        static bool Measure(Transform building, out float width, out float depth, out float height, out float groundY, out Vector3 center, out Quaternion rot, out bool enterable)
        {
            width = depth = height = groundY = 0f;
            center = building.position;
            rot = building.rotation;
            enterable = building.Find("Doorway") != null || FindNamed(building, "Doorway") != null;

            Transform floor = FindNamed(building, "Floor");
            if (floor != null)
            {
                width = Mathf.Abs(floor.lossyScale.x);
                depth = Mathf.Abs(floor.lossyScale.z);
                Transform roof = FindNamed(building, "Roof");
                Transform upper = FindNamed(building, "UpperFacade");
                float top = building.position.y + 4.2f;
                if (upper != null)
                    top = upper.position.y + Mathf.Abs(upper.lossyScale.y) * 0.5f;
                else if (roof != null)
                    top = roof.position.y + Mathf.Abs(roof.lossyScale.y) * 0.5f;
                groundY = floor.position.y + Mathf.Abs(floor.lossyScale.y) * 0.5f;
                height = Mathf.Max(3.2f, top - groundY);
                center = building.position;
                rot = building.rotation;
                return width > 2f && depth > 2f;
            }

            var rend = building.GetComponent<MeshRenderer>();
            if (rend == null)
                rend = building.GetComponentInChildren<MeshRenderer>();
            if (rend == null)
                return false;
            Bounds b = rend.bounds;
            width = Mathf.Max(b.size.x, 2f);
            depth = Mathf.Max(b.size.z, 2f);
            // Oriented boxes: prefer local scale when the object is a scaled cube.
            Vector3 scale = building.lossyScale;
            if (building.GetComponent<MeshFilter>() != null && scale.x > 1.5f && scale.z > 1.5f)
            {
                width = Mathf.Abs(scale.x);
                depth = Mathf.Abs(scale.z);
                height = Mathf.Abs(scale.y);
            }
            else
            {
                height = Mathf.Max(b.size.y, 3.2f);
            }
            groundY = b.min.y;
            center = new Vector3(b.center.x, groundY, b.center.z);
            rot = building.rotation;
            return true;
        }

        static Transform FindNamed(Transform t, string name)
        {
            if (t.name == name)
                return t;
            for (int i = 0; i < t.childCount; i++)
            {
                Transform f = FindNamed(t.GetChild(i), name);
                if (f != null)
                    return f;
            }
            return null;
        }

        static void HideOriginalVisuals(Transform building, bool enterable)
        {
            var renderers = building.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer r = renderers[i];
                if (r == null)
                    continue;
                if (r.transform.name == RootName || (r.transform.parent != null && r.transform.parent.name == RootName))
                    continue;
                string n = r.name;
                if (!enterable)
                {
                    r.enabled = false;
                    continue;
                }
                if (n.StartsWith("Wall_") || n == "Roof" || n == "UpperFacade" || n.StartsWith("LOD"))
                    r.enabled = false;
            }
        }

        bool EnsureMaterials()
        {
            if (_matsReady)
                return _terracotta != null;
            _terracotta = LoadMat("M_Downtown_Terracotta");
            _concrete = LoadMat("M_Downtown_Concrete");
            _glass = LoadMat("M_Downtown_Glass");
            _aluminum = LoadMat("M_Downtown_Aluminum");
            _trim = LoadMat("M_Downtown_Trim");
            _roof = LoadMat("M_Downtown_Roof");
            _window = LoadMat("M_Downtown_Window");
            _grime = LoadMat("M_Downtown_Grime");
            _matsReady = true;
            return _terracotta != null && _glass != null && _aluminum != null;
        }

        static Material LoadMat(string name)
        {
            return Resources.Load<Material>("FabioBot15Downtown/" + name);
        }

        Material[] MaterialsFor(FabioBot15DowntownSelect.Style style, int seed, Material realisticWall)
        {
            var mats = new Material[FabioBot15MeshBuild.SlotCount];
            if (style == FabioBot15DowntownSelect.Style.GlassTower)
            {
                mats[FabioBot15MeshBuild.SlotWall] = _glass;
                mats[FabioBot15MeshBuild.SlotTrim] = _aluminum;
                mats[FabioBot15MeshBuild.SlotGlass] = _glass;
                mats[FabioBot15MeshBuild.SlotMetal] = _aluminum;
                mats[FabioBot15MeshBuild.SlotRoof] = _roof;
                mats[FabioBot15MeshBuild.SlotGrime] = _grime;
            }
            else
            {
                bool terracotta = (seed & 1) == 0;
                mats[FabioBot15MeshBuild.SlotWall] = terracotta ? _terracotta : _concrete;
                mats[FabioBot15MeshBuild.SlotTrim] = _trim;
                mats[FabioBot15MeshBuild.SlotGlass] = _window;
                mats[FabioBot15MeshBuild.SlotMetal] = _aluminum;
                mats[FabioBot15MeshBuild.SlotRoof] = _roof;
                mats[FabioBot15MeshBuild.SlotGrime] = _grime;
            }
            // Keep curtain-glass, trim, metal, roof, and grime slots. Walls carry
            // the original realistic facade so windows and night emission return.
            if (realisticWall != null)
                mats[FabioBot15MeshBuild.SlotWall] = realisticWall;
            return mats;
        }

        static int StableHash(string s)
        {
            unchecked
            {
                int h = (int)2166136261;
                if (s != null)
                {
                    for (int i = 0; i < s.Length; i++)
                    {
                        h ^= s[i];
                        h *= 16777619;
                    }
                }
                return h;
            }
        }
    }
}
