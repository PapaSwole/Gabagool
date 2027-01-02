using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Gabagool.City.FabioBot17
{
    /// <summary>
    /// When residential cells stream in, replace eligible gray-box houses with
    /// Spanish Colonial Revival or mid-century modern LOD meshes. Collision
    /// stays on the original cube. Downtown dressed buildings are left alone.
    /// </summary>
    [DefaultExecutionOrder(-70)]
    public class FabioBot17ResidentialDresser : MonoBehaviour
    {
        public const string RootName = "FabioBot17Residential";

        static FabioBot17ResidentialDresser _instance;
        readonly HashSet<string> _dressed = new HashSet<string>();
        readonly Dictionary<string, Mesh[]> _meshCache = new Dictionary<string, Mesh[]>();

        Material _stucco;
        Material _stuccoWarm;
        Material _clay;
        Material _concrete;
        Material _glass;
        Material _aluminum;
        Material _trim;
        Material _wood;
        Material _court;
        Material _grime;
        bool _matsReady;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("FabioBot17ResidentialDresser");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            _instance = go.AddComponent<FabioBot17ResidentialDresser>();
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

        void OnDestroy()
        {
            if (_instance == this)
                _instance = null;
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            DressScene(scene);
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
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
            if (!FabioBot17ResidentialSelect.IsResidentialCell(scene.name))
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
                    DressBuilding(buildings, buildings.GetChild(i), scene);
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

        void DressBuilding(Transform buildingsRoot, Transform building, Scene scene)
        {
            if (building == null || !building.name.StartsWith("Bld_"))
                return;
            if (building.Find(RootName) != null)
                return;
            if (building.Find("FabioBot15Downtown") != null)
                return;
            if (FabioBot17ResidentialSelect.IsProtected(building.name))
                return;

            float width, depth, height, groundY;
            Quaternion rot;
            Vector3 center;
            bool enterable;
            if (!Measure(building, out width, out depth, out height, out groundY, out center, out rot, out enterable))
                return;
            if (enterable)
                return;

            int seed = StableHash(building.name);
            var style = FabioBot17ResidentialSelect.Pick(building.name, width, depth, height, seed);
            if (style == FabioBot17ResidentialSelect.Style.Skip)
                return;

            Material realisticWall = Gabagool.Art.RealisticFacadeApplier.CaptureWallMaterial(building);
            HideOriginalVisuals(building);
            HideFacadeGeometry(buildingsRoot, building);
            HideRooftopHolder(buildingsRoot, building.name);

            var spec = new FabioBot17MeshBuild.Spec
            {
                Width = width,
                Depth = depth,
                Height = height,
                Stories = FabioBot17ResidentialSelect.StoriesFromHeight(height),
                Seed = seed,
                Style = style
            };

            string cacheKey = style + ":" + Mathf.RoundToInt(width) + "x" + Mathf.RoundToInt(depth) + "x" + Mathf.RoundToInt(height) + ":" + (spec.Stories) + ":" + (seed & 3);
            Mesh[] lods;
            if (!_meshCache.TryGetValue(cacheKey, out lods))
            {
                lods = FabioBot17MeshBuild.BuildLods(spec);
                _meshCache[cacheKey] = lods;
            }

            var root = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(root, scene);
            root.transform.SetPositionAndRotation(new Vector3(center.x, groundY, center.z), rot);
            root.transform.SetParent(building, true);

            Material[] mats = MaterialsFor(style, seed, realisticWall);
            var renderers = new Renderer[3];
            float[] cuts = { 0.20f, 0.08f, 0.018f };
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

            Vector3 scale = building.lossyScale;
            if (building.GetComponent<MeshFilter>() != null && scale.x > 1.5f && scale.z > 1.5f)
            {
                width = Mathf.Abs(scale.x);
                depth = Mathf.Abs(scale.z);
                height = Mathf.Max(3.2f, Mathf.Abs(scale.y));
                groundY = building.position.y - height * 0.5f;
                center = building.position;
                rot = building.rotation;
                return true;
            }

            var rend = building.GetComponent<MeshRenderer>();
            if (rend == null)
                rend = building.GetComponentInChildren<MeshRenderer>();
            if (rend == null)
                return false;
            Bounds b = rend.bounds;
            width = Mathf.Max(b.size.x, 2f);
            depth = Mathf.Max(b.size.z, 2f);
            height = Mathf.Max(b.size.y, 3.2f);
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

        static void HideOriginalVisuals(Transform building)
        {
            var renderers = building.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer r = renderers[i];
                if (r == null)
                    continue;
                if (r.transform.name == RootName || (r.transform.parent != null && r.transform.parent.name == RootName))
                    continue;
                r.enabled = false;
            }
        }

        static void HideFacadeGeometry(Transform buildingsRoot, Transform building)
        {
            Transform child = building.Find("FacadeGeometry");
            if (child != null)
                child.gameObject.SetActive(false);
            if (buildingsRoot != null)
            {
                Transform sibling = buildingsRoot.Find(building.name + "_FacadeGeometry");
                if (sibling != null)
                    sibling.gameObject.SetActive(false);
            }
        }

        static void HideRooftopHolder(Transform buildingsRoot, string buildingName)
        {
            if (buildingsRoot == null)
                return;
            Transform holder = buildingsRoot.Find("RooftopHolder_" + buildingName);
            if (holder != null)
                holder.gameObject.SetActive(false);
        }

        bool EnsureMaterials()
        {
            if (_matsReady)
                return _stucco != null;
            _stucco = LoadMat("M_Home_Stucco");
            _stuccoWarm = LoadMat("M_Home_StuccoWarm");
            _clay = LoadMat("M_Home_ClayTile");
            _concrete = LoadMat("M_Home_Concrete");
            _glass = LoadMat("M_Home_Glass");
            _aluminum = LoadMat("M_Home_Aluminum");
            _trim = LoadMat("M_Home_Trim");
            _wood = LoadMat("M_Home_Wood");
            _court = LoadMat("M_Home_Courtyard");
            _grime = LoadMat("M_Home_Grime");
            _matsReady = true;
            return _stucco != null && _clay != null && _concrete != null && _glass != null;
        }

        static Material LoadMat(string name)
        {
            return Resources.Load<Material>("FabioBot17Residential/" + name);
        }

        Material[] MaterialsFor(FabioBot17ResidentialSelect.Style style, int seed, Material realisticWall)
        {
            var mats = new Material[FabioBot17MeshBuild.SlotCount];
            if (style == FabioBot17ResidentialSelect.Style.Midcentury)
            {
                mats[FabioBot17MeshBuild.SlotWall] = _concrete;
                mats[FabioBot17MeshBuild.SlotRoof] = _concrete;
                mats[FabioBot17MeshBuild.SlotTrim] = _aluminum;
                mats[FabioBot17MeshBuild.SlotGlass] = _glass;
                mats[FabioBot17MeshBuild.SlotMetal] = _aluminum;
                mats[FabioBot17MeshBuild.SlotWood] = _wood;
                mats[FabioBot17MeshBuild.SlotCourt] = _concrete;
                mats[FabioBot17MeshBuild.SlotGrime] = _grime;
            }
            else
            {
                bool warm = (seed & 1) == 0;
                mats[FabioBot17MeshBuild.SlotWall] = warm ? _stuccoWarm : _stucco;
                mats[FabioBot17MeshBuild.SlotRoof] = _clay;
                mats[FabioBot17MeshBuild.SlotTrim] = _trim;
                mats[FabioBot17MeshBuild.SlotGlass] = _glass;
                mats[FabioBot17MeshBuild.SlotMetal] = _aluminum;
                mats[FabioBot17MeshBuild.SlotWood] = _wood;
                mats[FabioBot17MeshBuild.SlotCourt] = _court;
                mats[FabioBot17MeshBuild.SlotGrime] = _grime;
            }
            if (realisticWall != null)
                mats[FabioBot17MeshBuild.SlotWall] = realisticWall;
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
