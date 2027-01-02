using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Gabagool.City.FabioBot18
{
    /// <summary>
    /// When a Vegas cell streams in, upgrade sidewalks and curbs, instance existing palms
    /// with sharp shadows, and add utility poles, wires, alleys, and dumpsters.
    /// Does not add extra palms, lamps, benches, trash cans, or cars.
    /// </summary>
    [DefaultExecutionOrder(-90)]
    public class FabioBot18StreetLevelDresser : MonoBehaviour
    {
        public const string RootName = "FabioBot18StreetLevel";

        static FabioBot18StreetLevelDresser _instance;

        readonly HashSet<string> _dressed = new HashSet<string>();
        readonly Dictionary<string, Mesh> _sidewalkCache = new Dictionary<string, Mesh>();
        readonly Dictionary<string, Mesh> _curbCache = new Dictionary<string, Mesh>();
        readonly Dictionary<int, Mesh> _wireCache = new Dictionary<int, Mesh>();
        readonly List<Transform> _sidewalks = new List<Transform>(64);
        readonly List<Transform> _curbs = new List<Transform>(64);
        readonly List<Transform> _streets = new List<Transform>(64);
        readonly List<Transform> _buildings = new List<Transform>(64);
        readonly List<Transform> _palms = new List<Transform>(32);
        readonly List<Vector3> _blockers = new List<Vector3>(64);
        readonly List<Vector3> _occupied = new List<Vector3>(64);
        readonly List<FabioBot18Place.Obb> _streetBoxes = new List<FabioBot18Place.Obb>(64);
        readonly List<FabioBot18Place.Obb> _buildingBoxes = new List<FabioBot18Place.Obb>(64);
        readonly List<PoleSpot> _poles = new List<PoleSpot>(16);

        Mesh[] _palmLods;
        Mesh[] _poleLods;
        Mesh[] _dumpsterLods;
        Material _sidewalk;
        Material _joint;
        Material _curb;
        Material _alley;
        Material _trunk;
        Material _frond;
        Material _pole;
        Material _wire;
        Material _dumpster;
        Material _lid;
        bool _ready;

        struct PoleSpot
        {
            public Vector3 Position;
            public Quaternion Rotation;
            public Transform Walk;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("FabioBot18StreetLevelDresser");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            _instance = go.AddComponent<FabioBot18StreetLevelDresser>();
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
            if (scene.IsValid() && scene.isLoaded)
                StartCoroutine(DressWhenReady(scene));
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _dressed.Remove(scene.name);
        }

        void DressLoaded()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded)
                    StartCoroutine(DressWhenReady(scene));
            }
        }

        IEnumerator DressWhenReady(Scene scene)
        {
            // Let CityStreetProps and CityTrafficDresser place Ring 1 fill props and cars first.
            yield return null;
            DressScene(scene);
        }

        void DressScene(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded)
                return;
            if (!FabioBot18Place.IsVegasCell(scene.name))
                return;
            if (!_dressed.Add(scene.name))
                return;
            if (!EnsureReady())
                return;

            GameObject[] roots = scene.GetRootGameObjects();
            Transform cellRoot = roots.Length > 0 ? roots[0].transform : null;
            if (cellRoot == null)
                return;
            if (cellRoot.Find(RootName) != null)
                return;

            CollectScene(roots);
            if (_sidewalks.Count == 0 && _curbs.Count == 0 && _palms.Count == 0)
                return;

            var holder = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(holder, scene);
            holder.transform.SetParent(cellRoot, false);

            int walks = UpgradeSidewalks(holder.transform);
            int curbs = UpgradeCurbs(holder.transform);
            int palms = UpgradePalms();
            int poles = PlacePoles(holder.transform);
            int wires = PlaceWires(holder.transform);
            int alleys;
            int dumpsters;
            PlaceAlleys(holder.transform, out alleys, out dumpsters);

            if (walks + curbs + palms + poles + alleys > 0)
            {
                Debug.Log("[Gabagool] Fabio-bot-18 street level in " + scene.name +
                          ": sidewalks=" + walks + " curbs=" + curbs + " palms=" + palms +
                          " poles=" + poles + " wires=" + wires + " alleys=" + alleys +
                          " dumpsters=" + dumpsters);
            }
        }

        void CollectScene(GameObject[] roots)
        {
            _sidewalks.Clear();
            _curbs.Clear();
            _streets.Clear();
            _buildings.Clear();
            _palms.Clear();
            _blockers.Clear();
            _occupied.Clear();
            _streetBoxes.Clear();
            _buildingBoxes.Clear();
            _poles.Clear();
            for (int i = 0; i < roots.Length; i++)
                CollectRecursive(roots[i].transform);

            for (int i = 0; i < _streets.Count; i++)
                _streetBoxes.Add(FabioBot18Place.FromTransform(_streets[i], 0.15f));
            for (int i = 0; i < _buildings.Count; i++)
                _buildingBoxes.Add(MeasureBuilding(_buildings[i]));
        }

        void CollectRecursive(Transform t)
        {
            if (t == null)
                return;
            string n = t.name;
            if (n.StartsWith("Sidewalk_"))
                _sidewalks.Add(t);
            else if (n.StartsWith("Curb_"))
                _curbs.Add(t);
            else if (n.StartsWith("Street_"))
                _streets.Add(t);
            else if (n.StartsWith("Bld_"))
                _buildings.Add(t);
            else if (IsPalmName(n))
                _palms.Add(t);
            else if (IsBlockerName(n) || IsOccupiedName(n))
            {
                if (IsBlockerName(n))
                    _blockers.Add(t.position);
                if (IsOccupiedName(n))
                    _occupied.Add(t.position);
            }

            for (int i = 0; i < t.childCount; i++)
                CollectRecursive(t.GetChild(i));
        }

        static bool IsPalmName(string name)
        {
            if (string.IsNullOrEmpty(name))
                return false;
            return name.IndexOf("palm", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                   name == "Dress_Palm";
        }

        static bool IsBlockerName(string name)
        {
            return name == "Doorway" ||
                   name == "RegisterPoint" ||
                   name == "SpawnPoint" ||
                   name.StartsWith("SpawnSlot_") ||
                   name.StartsWith("BusinessSlot_") ||
                   name == "FastTravelPoint";
        }

        static bool IsOccupiedName(string name)
        {
            return name.StartsWith("ParkedCar_") ||
                   name.StartsWith("street_light") ||
                   name.StartsWith("Dress_StreetLight") ||
                   name.IndexOf("lamp", System.StringComparison.OrdinalIgnoreCase) >= 0;
        }

        int UpgradeSidewalks(Transform parent)
        {
            int count = 0;
            for (int i = 0; i < _sidewalks.Count; i++)
            {
                Transform walk = _sidewalks[i];
                if (walk == null)
                    continue;
                float width = Mathf.Abs(walk.lossyScale.x);
                float height = Mathf.Abs(walk.lossyScale.y);
                float length = Mathf.Abs(walk.lossyScale.z);
                if (width < 1.1f || length < 1.4f)
                    continue;

                HideRenderer(walk);
                string key = Mathf.RoundToInt(width * 4f) + "x" + Mathf.RoundToInt(length * 2f) + "x" + Mathf.RoundToInt(height * 20f);
                Mesh mesh;
                if (!_sidewalkCache.TryGetValue(key, out mesh))
                {
                    mesh = FabioBot18MeshBuild.BuildSidewalk(width, length, height, 0);
                    _sidewalkCache[key] = mesh;
                }

                var visual = NewVisual(parent, "FabioBot18_Sidewalk", walk.position, walk.rotation, mesh, new[] { _sidewalk, _joint }, false);
                visual.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
                count++;
            }

            return count;
        }

        int UpgradeCurbs(Transform parent)
        {
            int count = 0;
            for (int i = 0; i < _curbs.Count; i++)
            {
                Transform curb = _curbs[i];
                if (curb == null)
                    continue;
                float length = Mathf.Abs(curb.lossyScale.z);
                if (length < 1.4f)
                    continue;

                HideRenderer(curb);
                string key = Mathf.RoundToInt(length * 2f).ToString();
                Mesh mesh;
                if (!_curbCache.TryGetValue(key, out mesh))
                {
                    mesh = FabioBot18MeshBuild.BuildCurb(length, 0);
                    _curbCache[key] = mesh;
                }

                float streetSign = FabioBot18Place.StreetSideSign(curb, _streets);
                Quaternion rot = curb.rotation * Quaternion.Euler(0f, streetSign >= 0f ? 0f : 180f, 0f);
                Vector3 pos = new Vector3(curb.position.x, 0f, curb.position.z);
                NewVisual(parent, "FabioBot18_Curb", pos, rot, mesh, new[] { _curb, _alley }, true);
                count++;
            }

            return count;
        }

        int UpgradePalms()
        {
            int count = 0;
            for (int i = 0; i < _palms.Count; i++)
            {
                Transform palm = _palms[i];
                if (palm == null)
                    continue;
                if (palm.Find("FabioBot18_Palm") != null)
                    continue;

                HidePalmVisuals(palm);
                var root = new GameObject("FabioBot18_Palm");
                root.transform.SetParent(palm, false);
                root.transform.localPosition = Vector3.zero;
                root.transform.localRotation = Quaternion.Euler(0f, (FabioBot18Place.StableHash(palm.name) & 255) * 1.4f, 0f);

                var renderers = new Renderer[3];
                float[] cuts = { 0.22f, 0.08f, 0.02f };
                for (int lod = 0; lod < 3; lod++)
                {
                    var child = new GameObject("LOD" + lod);
                    child.transform.SetParent(root.transform, false);
                    var filter = child.AddComponent<MeshFilter>();
                    filter.sharedMesh = _palmLods[lod];
                    var mr = child.AddComponent<MeshRenderer>();
                    mr.sharedMaterials = new[] { _trunk, _frond };
                    mr.shadowCastingMode = ShadowCastingMode.On;
                    mr.receiveShadows = true;
                    mr.lightProbeUsage = LightProbeUsage.BlendProbes;
                    renderers[lod] = mr;
                }

                var group = root.AddComponent<LODGroup>();
                var lods = new LOD[3];
                for (int lod = 0; lod < 3; lod++)
                    lods[lod] = new LOD(cuts[lod], new[] { renderers[lod] });
                group.SetLODs(lods);
                group.RecalculateBounds();
                count++;
            }

            return count;
        }

        int PlacePoles(Transform parent)
        {
            int placed = 0;
            for (int i = 0; i < _sidewalks.Count && placed < FabioBot18Place.MaxPolesPerCell; i++)
            {
                Transform walk = _sidewalks[i];
                if (walk == null)
                    continue;
                float length = Mathf.Abs(walk.lossyScale.z);
                float width = Mathf.Abs(walk.lossyScale.x);
                if (length < 16f || width < 1.6f)
                    continue;

                Vector3 along = FabioBot18Place.Flatten(walk.forward);
                Vector3 right = FabioBot18Place.Flatten(walk.right);
                float streetSign = FabioBot18Place.StreetSideSign(walk, _streets);
                float buildingSide = -streetSign * Mathf.Max(0.28f, width * 0.5f - 0.38f);
                float topY = walk.position.y + Mathf.Abs(walk.lossyScale.y) * 0.5f;
                float usable = length - FabioBot18Place.EndInset * 2f;
                if (usable < 8f)
                    continue;

                int slots = Mathf.Max(1, Mathf.FloorToInt(usable / FabioBot18Place.PoleSpacing) + 1);
                Quaternion rot = Quaternion.LookRotation(along, Vector3.up);
                for (int s = 0; s < slots && placed < FabioBot18Place.MaxPolesPerCell; s++)
                {
                    float t = slots == 1 ? 0f : -usable * 0.5f + usable * s / (slots - 1);
                    Vector3 pos = walk.position + along * t + right * buildingSide;
                    pos.y = topY;
                    if (!SafePoleSpot(walk, pos))
                        continue;

                    SpawnLodProp(parent, "Dress_UtilityPole", pos, rot, _poleLods, new[] { _pole, _wire }, new[] { 0.18f, 0.07f, 0.02f }, true);
                    _poles.Add(new PoleSpot { Position = pos, Rotation = rot, Walk = walk });
                    _occupied.Add(pos);
                    placed++;
                }
            }

            return placed;
        }

        bool SafePoleSpot(Transform walk, Vector3 pos)
        {
            if (FabioBot18Place.NearSpawn(pos))
                return false;
            if (!OnSidewalk(walk, pos))
                return false;
            if (FabioBot18Place.HitsBoxes(_streetBoxes, pos, 0.35f))
                return false;
            if (FabioBot18Place.HitsBoxes(_buildingBoxes, pos, 0.45f))
                return false;
            if (FabioBot18Place.NearAny(_blockers, pos, FabioBot18Place.DoorClearance))
                return false;
            if (FabioBot18Place.NearAny(_occupied, pos, 3.2f))
                return false;
            return true;
        }

        int PlaceWires(Transform parent)
        {
            int wires = 0;
            for (int i = 0; i < _poles.Count; i++)
            {
                for (int j = i + 1; j < _poles.Count; j++)
                {
                    if (_poles[i].Walk != _poles[j].Walk)
                        continue;
                    Vector3 a = _poles[i].Position;
                    Vector3 b = _poles[j].Position;
                    Vector3 d = b - a;
                    d.y = 0f;
                    float span = d.magnitude;
                    if (span < 18f || span > 52f)
                        continue;
                    if (WireHitsBuilding(a, b))
                        continue;

                    int key = Mathf.RoundToInt(span);
                    Mesh mesh;
                    if (!_wireCache.TryGetValue(key, out mesh))
                    {
                        mesh = FabioBot18MeshBuild.BuildWire(span, Mathf.Clamp(span * 0.035f, 0.7f, 1.6f));
                        _wireCache[key] = mesh;
                    }

                    Vector3 mid = (a + b) * 0.5f;
                    Quaternion rot = Quaternion.LookRotation(d.normalized, Vector3.up) * Quaternion.Euler(0f, 90f, 0f);
                    float[] heights = { 8.48f, 8.48f, 7.78f };
                    float[] sides = { -0.72f, 0.72f, 0f };
                    Vector3 right = Vector3.Cross(Vector3.up, d.normalized);
                    for (int w = 0; w < 3; w++)
                    {
                        Vector3 pos = mid + right * sides[w];
                        pos.y = a.y + heights[w];
                        var go = NewVisual(parent, "FabioBot18_Wire", pos, rot, mesh, new[] { _wire, _wire }, false);
                        go.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
                        wires++;
                    }
                }
            }

            return wires;
        }

        bool WireHitsBuilding(Vector3 a, Vector3 b)
        {
            for (int s = 1; s <= 4; s++)
            {
                Vector3 p = Vector3.Lerp(a, b, s / 5f);
                if (FabioBot18Place.HitsBoxes(_buildingBoxes, p, 0.2f))
                    return true;
            }

            return false;
        }

        void PlaceAlleys(Transform parent, out int alleys, out int dumpsters)
        {
            alleys = 0;
            dumpsters = 0;
            for (int i = 0; i < _buildings.Count && alleys < FabioBot18Place.MaxAlleysPerCell; i++)
            {
                Transform building = _buildings[i];
                if (building == null)
                    continue;
                FabioBot18Place.Obb box = _buildingBoxes[i];
                if (box.HalfW < 3.2f || box.HalfD < 3.2f)
                    continue;

                Transform street = NearestStreet(box.Center);
                if (street == null)
                    continue;

                Vector3 toStreet = street.position - box.Center;
                toStreet.y = 0f;
                if (toStreet.sqrMagnitude < 1f)
                    continue;
                Vector3 back = -toStreet.normalized;
                float depth = DepthAlong(box, back);
                float alleyW = 3.6f;
                Vector3 center = box.Center + back * (depth + alleyW * 0.5f + 0.55f);
                center.y = 0.02f;
                if (FabioBot18Place.NearSpawn(center))
                    continue;
                if (FabioBot18Place.HitsBoxes(_streetBoxes, center, alleyW * 0.35f))
                    continue;
                if (HitsOtherBuilding(center, i, alleyW * 0.4f))
                    continue;
                if (FabioBot18Place.NearAny(_occupied, center, 2.4f))
                    continue;

                float length = Mathf.Clamp(WidthAlong(box, back) * 1.6f, 6f, 18f);
                Quaternion rot = Quaternion.LookRotation(FabioBot18Place.Flatten(Vector3.Cross(Vector3.up, back)), Vector3.up);
                Mesh alleyMesh = FabioBot18MeshBuild.BuildAlley(alleyW, length);
                NewVisual(parent, "FabioBot18_Alley", center, rot, alleyMesh, new[] { _alley, _alley }, false);
                alleys++;

                if (dumpsters < FabioBot18Place.MaxDumpstersPerCell)
                {
                    Vector3 dumpPos = box.Center + back * (depth + 0.85f);
                    dumpPos.y = 0f;
                    if (!FabioBot18Place.HitsBoxes(_streetBoxes, dumpPos, 0.7f) &&
                        !HitsOtherBuilding(dumpPos, i, 0.7f))
                    {
                        Quaternion dumpRot = Quaternion.LookRotation(-back, Vector3.up);
                        SpawnLodProp(parent, "Dress_Dumpster", dumpPos, dumpRot, _dumpsterLods, new[] { _dumpster, _lid }, new[] { 0.16f, 0.04f }, true);
                        dumpsters++;
                        _occupied.Add(dumpPos);
                    }
                }
            }
        }

        bool HitsOtherBuilding(Vector3 pos, int skip, float radius)
        {
            for (int i = 0; i < _buildingBoxes.Count; i++)
            {
                if (i == skip)
                    continue;
                if (FabioBot18Place.ContainsXZ(_buildingBoxes[i], pos, radius))
                    return true;
            }

            return false;
        }

        Transform NearestStreet(Vector3 pos)
        {
            Transform nearest = null;
            float best = float.MaxValue;
            for (int i = 0; i < _streets.Count; i++)
            {
                Transform street = _streets[i];
                if (street == null)
                    continue;
                float d = (street.position - pos).sqrMagnitude;
                if (d < best)
                {
                    best = d;
                    nearest = street;
                }
            }

            return nearest;
        }

        static float DepthAlong(FabioBot18Place.Obb box, Vector3 dir)
        {
            float r = Mathf.Abs(Vector3.Dot(dir, box.Right)) * box.HalfW;
            float f = Mathf.Abs(Vector3.Dot(dir, box.Forward)) * box.HalfD;
            return r + f;
        }

        static float WidthAlong(FabioBot18Place.Obb box, Vector3 back)
        {
            Vector3 side = FabioBot18Place.Flatten(Vector3.Cross(Vector3.up, back));
            float r = Mathf.Abs(Vector3.Dot(side, box.Right)) * box.HalfW;
            float f = Mathf.Abs(Vector3.Dot(side, box.Forward)) * box.HalfD;
            return (r + f) * 2f;
        }

        static FabioBot18Place.Obb MeasureBuilding(Transform building)
        {
            Transform floor = FindNamed(building, "Floor");
            if (floor != null)
            {
                return new FabioBot18Place.Obb
                {
                    Center = building.position,
                    Right = FabioBot18Place.Flatten(building.right),
                    Forward = FabioBot18Place.Flatten(building.forward),
                    HalfW = Mathf.Abs(floor.lossyScale.x) * 0.5f,
                    HalfD = Mathf.Abs(floor.lossyScale.z) * 0.5f,
                    YawDeg = building.eulerAngles.y
                };
            }

            Vector3 scale = building.lossyScale;
            if (building.GetComponent<MeshFilter>() != null && scale.x > 1.5f && scale.z > 1.5f)
                return FabioBot18Place.FromTransform(building);

            var rend = building.GetComponentInChildren<MeshRenderer>();
            if (rend != null)
            {
                Bounds b = rend.bounds;
                return new FabioBot18Place.Obb
                {
                    Center = new Vector3(b.center.x, building.position.y, b.center.z),
                    Right = Vector3.right,
                    Forward = Vector3.forward,
                    HalfW = Mathf.Max(1.5f, b.extents.x),
                    HalfD = Mathf.Max(1.5f, b.extents.z),
                    YawDeg = 0f
                };
            }

            return FabioBot18Place.FromTransform(building);
        }

        static bool OnSidewalk(Transform walk, Vector3 pos)
        {
            Vector3 local = walk.InverseTransformPoint(pos);
            return Mathf.Abs(local.x) <= 0.52f && Mathf.Abs(local.z) <= 0.52f;
        }

        static void HideRenderer(Transform t)
        {
            var renderer = t.GetComponent<MeshRenderer>();
            if (renderer != null)
                renderer.enabled = false;
        }

        static void HidePalmVisuals(Transform palm)
        {
            var renderers = palm.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                MeshRenderer r = renderers[i];
                if (r == null)
                    continue;
                if (r.transform.name.StartsWith("FabioBot18_"))
                    continue;
                r.enabled = false;
            }
        }

        GameObject NewVisual(Transform parent, string name, Vector3 pos, Quaternion rot, Mesh mesh, Material[] mats, bool castShadows)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, true);
            go.transform.SetPositionAndRotation(pos, rot);
            go.transform.localScale = Vector3.one;
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterials = mats;
            mr.shadowCastingMode = castShadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
            mr.receiveShadows = true;
            mr.lightProbeUsage = LightProbeUsage.BlendProbes;
            return go;
        }

        void SpawnLodProp(Transform parent, string name, Vector3 pos, Quaternion rot, Mesh[] lodMeshes, Material[] mats, float[] cuts, bool collider)
        {
            var root = new GameObject(name);
            root.transform.SetParent(parent, true);
            root.transform.SetPositionAndRotation(pos, rot);
            var renderers = new Renderer[lodMeshes.Length];
            for (int lod = 0; lod < lodMeshes.Length; lod++)
            {
                var child = new GameObject("LOD" + lod);
                child.transform.SetParent(root.transform, false);
                var filter = child.AddComponent<MeshFilter>();
                filter.sharedMesh = lodMeshes[lod];
                var mr = child.AddComponent<MeshRenderer>();
                mr.sharedMaterials = mats;
                mr.shadowCastingMode = ShadowCastingMode.On;
                mr.receiveShadows = true;
                renderers[lod] = mr;
            }

            var group = root.AddComponent<LODGroup>();
            var lods = new LOD[lodMeshes.Length];
            for (int i = 0; i < lodMeshes.Length; i++)
                lods[i] = new LOD(cuts[i], new[] { renderers[i] });
            group.SetLODs(lods);
            group.RecalculateBounds();

            if (collider)
            {
                var box = root.AddComponent<BoxCollider>();
                Bounds b = lodMeshes[0].bounds;
                box.center = b.center;
                box.size = b.size;
            }
        }

        bool EnsureReady()
        {
            if (_ready)
                return _sidewalk != null;
            _sidewalk = LoadMat("M_Street_Sidewalk", new Color(0.78f, 0.76f, 0.71f), 0.05f, 0.18f);
            _joint = LoadMat("M_Street_Joint", new Color(0.32f, 0.3f, 0.27f), 0.02f, 0.12f);
            _curb = LoadMat("M_Street_Curb", new Color(0.66f, 0.64f, 0.6f), 0.04f, 0.16f);
            _alley = LoadMat("M_Street_Alley", new Color(0.22f, 0.21f, 0.2f), 0.04f, 0.14f);
            _trunk = LoadMat("M_Street_PalmTrunk", new Color(0.42f, 0.3f, 0.18f), 0.02f, 0.22f);
            _frond = LoadMat("M_Street_PalmFrond", new Color(0.2f, 0.42f, 0.16f), 0.0f, 0.18f);
            _pole = LoadMat("M_Street_PoleWood", new Color(0.36f, 0.26f, 0.16f), 0.02f, 0.2f);
            _wire = LoadMat("M_Street_Wire", new Color(0.12f, 0.12f, 0.13f), 0.72f, 0.42f);
            _dumpster = LoadMat("M_Street_Dumpster", new Color(0.18f, 0.32f, 0.22f), 0.55f, 0.38f);
            _lid = LoadMat("M_Street_DumpsterLid", new Color(0.12f, 0.2f, 0.14f), 0.62f, 0.28f);
            _palmLods = FabioBot18MeshBuild.BuildPalmLods();
            _poleLods = FabioBot18MeshBuild.BuildPoleLods();
            _dumpsterLods = FabioBot18MeshBuild.BuildDumpsterLods();
            _ready = true;
            return _sidewalk != null;
        }

        static Material LoadMat(string name, Color fallback, float metallic, float smoothness)
        {
            Material mat = Resources.Load<Material>("FabioBot18Street/" + name);
            if (mat != null)
            {
                mat.enableInstancing = true;
                return mat;
            }

            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
                shader = Shader.Find("Standard");
            mat = new Material(shader) { name = name, enableInstancing = true };
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", fallback);
            if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", fallback);
            if (mat.HasProperty("_Metallic"))
                mat.SetFloat("_Metallic", metallic);
            if (mat.HasProperty("_Smoothness"))
                mat.SetFloat("_Smoothness", smoothness);
            return mat;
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
    }
}
