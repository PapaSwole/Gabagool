using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Places static parked cars and traffic props on Ring 1 roads when cells stream in.
/// Instances are local, deterministic, and have no Rigidbody or NetworkObject,
/// so listen-server clients stay in sync without extra traffic networking.
/// </summary>
[DefaultExecutionOrder(-120)]
public class CityTrafficDresser : MonoBehaviour
{
    public const string RootName = "Ring1Traffic";

    const float SpawnKeepOut = 48f;
    const float IntersectionKeepOut = 9.5f;
    const float CarSpacing = 7.4f;
    const float MinRoadWidthBothSides = 10.0f;
    const float MinRoadWidthOneSide = 7.4f;
    const int MaxCarsPerCell = 20;
    const int MaxConesPerCell = 8;
    const int MaxBarriersPerCell = 2;
    const int MaxExtraControlsPerCell = 3;

    static readonly Vector3 SpawnPlaza = new Vector3(-35.932f, 0f, -14.566f);
    static bool _hooked;
    static CityTrafficDresser _instance;

    readonly HashSet<string> _dressed = new HashSet<string>();
    readonly List<StreetSeg> _streets = new List<StreetSeg>(64);
    readonly List<Bounds> _blockers = new List<Bounds>(64);
    readonly List<Vector3> _existingControls = new List<Vector3>(32);
    readonly List<Vector3> _meters = new List<Vector3>(16);
    readonly List<Vector3> _crosswalks = new List<Vector3>(16);
    readonly List<Intersection> _intersections = new List<Intersection>(16);
    readonly List<Vector3> _placedCars = new List<Vector3>(MaxCarsPerCell);

    struct StreetSeg
    {
        public Vector3 Center;
        public float YawDeg;
        public float Width;
        public float Length;
        public Vector3 Forward;
        public Vector3 Right;
    }

    struct Intersection
    {
        public Vector3 Position;
        public int Approaches;
        public float Width;
    }

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Boot()
    {
        if (!_hooked)
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            _hooked = true;
        }

        Ensure();
        _instance.DressLoadedRing1Cells();
    }

    static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
    {
        Ensure();
        if (_instance != null)
            _instance.TryDress(scene);
    }

    static void OnSceneUnloaded(Scene scene)
    {
        if (_instance != null)
            _instance._dressed.Remove(scene.name);
    }

    static void Ensure()
    {
        if (_instance != null)
            return;
        var go = new GameObject("CityTrafficDresser");
        DontDestroyOnLoad(go);
        _instance = go.AddComponent<CityTrafficDresser>();
    }

    void DressLoadedRing1Cells()
    {
        int count = SceneManager.sceneCount;
        for (int i = 0; i < count; i++)
            TryDress(SceneManager.GetSceneAt(i));
    }

    void TryDress(Scene scene)
    {
        if (!scene.IsValid() || !scene.isLoaded)
            return;
        if (!IsRing1Cell(scene.name) || _dressed.Contains(scene.name))
            return;

        CityTrafficMeshes.EnsureLoaded();
        if (CityTrafficMeshes.CarNormal1 == null)
            return;

        DressScene(scene);
        _dressed.Add(scene.name);
    }

    static bool IsRing1Cell(string sceneName)
    {
        return !string.IsNullOrEmpty(sceneName) && sceneName.StartsWith("Vegas_R01_Cell_");
    }

    void DressScene(Scene scene)
    {
        GameObject[] roots = scene.GetRootGameObjects();
        Transform cellRoot = roots.Length > 0 ? roots[0].transform : null;
        if (cellRoot == null)
            return;
        if (cellRoot.Find(RootName) != null)
            return;

        CollectScene(roots);
        if (_streets.Count == 0)
            return;

        FindIntersections();

        var trafficRoot = new GameObject(RootName);
        SceneManager.MoveGameObjectToScene(trafficRoot, scene);
        trafficRoot.transform.SetParent(cellRoot, false);

        int seed = StableHash(scene.name);
        int cars = PlaceCars(trafficRoot.transform, seed);
        int extras = PlaceMissingControls(trafficRoot.transform, seed);
        int cones = PlaceWorkZones(trafficRoot.transform, seed);
        Debug.Log("[CityTraffic] " + scene.name + " cars=" + cars + " controls=" + extras + " cones=" + cones);
    }

    void CollectScene(GameObject[] roots)
    {
        _streets.Clear();
        _blockers.Clear();
        _existingControls.Clear();
        _meters.Clear();
        _crosswalks.Clear();

        for (int r = 0; r < roots.Length; r++)
            CollectRecursive(roots[r].transform);
    }

    void CollectRecursive(Transform t)
    {
        string name = t.name;
        if (name.StartsWith("Street_"))
        {
            Vector3 scale = t.lossyScale;
            float width = Mathf.Abs(scale.x);
            float length = Mathf.Abs(scale.z);
            if (width >= 5.5f && length >= 8f)
            {
                Vector3 forward = t.forward;
                forward.y = 0f;
                if (forward.sqrMagnitude < 0.001f)
                    forward = Vector3.forward;
                forward.Normalize();
                Vector3 right = t.right;
                right.y = 0f;
                right.Normalize();
                _streets.Add(new StreetSeg
                {
                    Center = t.position,
                    YawDeg = t.eulerAngles.y,
                    Width = width,
                    Length = length,
                    Forward = forward,
                    Right = right
                });
            }
        }
        else if (name.StartsWith("Bld_") || name.StartsWith("Building"))
        {
            Bounds bounds;
            if (TryWorldBounds(t, out bounds))
            {
                bounds.Expand(1.2f);
                _blockers.Add(bounds);
            }
        }
        else if (name.StartsWith("traffic_signal_") || name.StartsWith("stop_sign_"))
        {
            _existingControls.Add(t.position);
        }
        else if (name.StartsWith("parking_meter_"))
        {
            _meters.Add(t.position);
        }
        else if (name.StartsWith("crosswalk_"))
        {
            _crosswalks.Add(t.position);
        }

        for (int i = 0; i < t.childCount; i++)
            CollectRecursive(t.GetChild(i));
    }

    static bool TryWorldBounds(Transform t, out Bounds bounds)
    {
        var renderer = t.GetComponent<Renderer>();
        if (renderer != null)
        {
            bounds = renderer.bounds;
            return true;
        }

        var collider = t.GetComponent<Collider>();
        if (collider != null)
        {
            bounds = collider.bounds;
            return true;
        }

        Renderer[] childRenderers = t.GetComponentsInChildren<Renderer>();
        if (childRenderers.Length > 0)
        {
            bounds = childRenderers[0].bounds;
            for (int i = 1; i < childRenderers.Length; i++)
                bounds.Encapsulate(childRenderers[i].bounds);
            return true;
        }

        Collider[] childColliders = t.GetComponentsInChildren<Collider>();
        if (childColliders.Length > 0)
        {
            bounds = childColliders[0].bounds;
            for (int i = 1; i < childColliders.Length; i++)
                bounds.Encapsulate(childColliders[i].bounds);
            return true;
        }

        bounds = new Bounds(t.position, new Vector3(8f, 6f, 8f));
        return true;
    }

    void FindIntersections()
    {
        _intersections.Clear();
        var ends = new List<Endpoint>(_streets.Count * 2);
        for (int i = 0; i < _streets.Count; i++)
        {
            StreetSeg s = _streets[i];
            Vector3 delta = s.Forward * (s.Length * 0.5f);
            ends.Add(new Endpoint { Position = s.Center + delta, Forward = s.Forward, Width = s.Width, Street = i });
            ends.Add(new Endpoint { Position = s.Center - delta, Forward = s.Forward, Width = s.Width, Street = i });
        }

        var used = new bool[ends.Count];
        for (int i = 0; i < ends.Count; i++)
        {
            if (used[i])
                continue;
            Vector3 sum = ends[i].Position;
            int count = 1;
            float width = ends[i].Width;
            var dirs = new List<Vector3> { ends[i].Forward };
            used[i] = true;
            for (int j = i + 1; j < ends.Count; j++)
            {
                if (used[j])
                    continue;
                if ((ends[j].Position - ends[i].Position).sqrMagnitude > 49f)
                    continue;
                used[j] = true;
                sum += ends[j].Position;
                count++;
                width = Mathf.Max(width, ends[j].Width);
                dirs.Add(ends[j].Forward);
            }

            if (count < 2 || !HasTurn(dirs))
                continue;

            _intersections.Add(new Intersection
            {
                Position = sum / count,
                Approaches = count,
                Width = width
            });
        }
    }

    struct Endpoint
    {
        public Vector3 Position;
        public Vector3 Forward;
        public float Width;
        public int Street;
    }

    static bool HasTurn(List<Vector3> dirs)
    {
        for (int i = 0; i < dirs.Count; i++)
        {
            for (int j = i + 1; j < dirs.Count; j++)
            {
                float dot = Mathf.Abs(Vector3.Dot(dirs[i], dirs[j]));
                if (dot < 0.82f)
                    return true;
            }
        }

        return false;
    }

    int PlaceCars(Transform parent, int seedBase)
    {
        int placed = 0;
        _placedCars.Clear();
        for (int i = 0; i < _streets.Count && placed < MaxCarsPerCell; i++)
        {
            StreetSeg street = _streets[i];
            if (street.Width < MinRoadWidthOneSide || street.Length < 18f)
                continue;

            bool both = street.Width >= MinRoadWidthBothSides;
            int sides = both ? 2 : 1;
            int preferred = Hash(seedBase, i) % 2 == 0 ? 1 : -1;
            float usable = street.Length - IntersectionKeepOut * 2f;
            if (usable < 6f)
                continue;

            int slots = Mathf.Max(1, Mathf.FloorToInt(usable / CarSpacing));
            for (int sideIndex = 0; sideIndex < sides && placed < MaxCarsPerCell; sideIndex++)
            {
                int sign = both ? (sideIndex == 0 ? 1 : -1) : preferred;
                for (int slot = 0; slot < slots && placed < MaxCarsPerCell; slot++)
                {
                    int seed = Hash(seedBase, i * 97 + sideIndex * 13 + slot);
                    float occupy = NearMeter(street) ? 0.78f : 0.52f;
                    if ((seed % 100) / 100f > occupy)
                        continue;

                    float t = -usable * 0.5f + (slot + 0.5f) * (usable / slots);
                    float curb = street.Width * 0.5f - 1.15f;
                    Vector3 pos = street.Center + street.Forward * t + street.Right * (curb * sign);
                    pos.y = 0.02f;
                    if (!CanPlaceCar(pos, street))
                        continue;

                    float yaw = street.YawDeg + (sign > 0 ? 0f : 180f);
                    if ((seed & 1) == 0)
                        yaw += 180f;
                    SpawnCar(parent, pos, yaw, seed);
                    _placedCars.Add(pos);
                    placed++;
                }
            }
        }

        placed += PlaceLotCars(parent, seedBase, MaxCarsPerCell - placed);
        return placed;
    }

    int PlaceLotCars(Transform parent, int seedBase, int budget)
    {
        if (budget <= 0 || _meters.Count < 3)
            return 0;

        int placed = 0;
        seedBase ^= 0x51ed;
        for (int m = 0; m < _meters.Count && placed < budget && placed < 6; m++)
        {
            Vector3 meter = _meters[m];
            StreetSeg street;
            if (!NearestStreet(meter, out street))
                continue;
            Vector3 toMeter = meter - street.Center;
            toMeter.y = 0f;
            float side = Mathf.Sign(Vector3.Dot(toMeter, street.Right));
            if (Mathf.Abs(side) < 0.1f)
                side = 1f;
            float along = Vector3.Dot(meter - street.Center, street.Forward);
            for (int k = -1; k <= 1 && placed < budget && placed < 6; k++)
            {
                int seed = Hash(seedBase, m * 17 + k + 3);
                if ((seed % 3) == 0)
                    continue;
                float curb = street.Width * 0.5f - 1.15f;
                Vector3 pos = street.Center + street.Forward * (along + k * 5.6f) + street.Right * (curb * side);
                pos.y = 0.02f;
                if (!CanPlaceCar(pos, street))
                    continue;
                SpawnCar(parent, pos, street.YawDeg + (side > 0f ? 0f : 180f), seed);
                _placedCars.Add(pos);
                placed++;
            }
        }

        return placed;
    }

    bool NearMeter(StreetSeg street)
    {
        for (int i = 0; i < _meters.Count; i++)
        {
            Vector3 d = _meters[i] - street.Center;
            d.y = 0f;
            if (d.sqrMagnitude < 28f * 28f)
                return true;
        }

        return false;
    }

    bool NearestStreet(Vector3 point, out StreetSeg street)
    {
        street = default;
        float best = 18f * 18f;
        bool found = false;
        for (int i = 0; i < _streets.Count; i++)
        {
            Vector3 d = _streets[i].Center - point;
            d.y = 0f;
            float sq = d.sqrMagnitude;
            if (sq < best)
            {
                best = sq;
                street = _streets[i];
                found = true;
            }
        }

        return found;
    }

    bool CanPlaceCar(Vector3 pos, StreetSeg street)
    {
        if (HorizontalDistance(pos, SpawnPlaza) < SpawnKeepOut)
            return false;
        if (Mathf.Abs(pos.x) < 8f && Mathf.Abs(pos.z) < 8f)
            return false;

        float halfLen = street.Length * 0.5f - IntersectionKeepOut;
        float along = Vector3.Dot(pos - street.Center, street.Forward);
        if (Mathf.Abs(along) > halfLen)
            return false;

        for (int i = 0; i < _intersections.Count; i++)
        {
            if (HorizontalDistance(pos, _intersections[i].Position) < IntersectionKeepOut)
                return false;
        }

        for (int i = 0; i < _crosswalks.Count; i++)
        {
            if (HorizontalDistance(pos, _crosswalks[i]) < 5.5f)
                return false;
        }

        var carBounds = new Bounds(pos + Vector3.up * 0.7f, new Vector3(2.3f, 1.6f, 4.6f));
        for (int i = 0; i < _blockers.Count; i++)
        {
            if (_blockers[i].Intersects(carBounds))
                return false;
        }

        for (int i = 0; i < _placedCars.Count; i++)
        {
            if (HorizontalDistance(pos, _placedCars[i]) < 5.2f)
                return false;
        }

        return true;
    }

    int PlaceMissingControls(Transform parent, int seedBase)
    {
        int placed = 0;
        seedBase ^= 0x2f11;
        for (int i = 0; i < _intersections.Count && placed < MaxExtraControlsPerCell; i++)
        {
            Intersection intersection = _intersections[i];
            if (HasNearbyControl(intersection.Position, 14f))
                continue;
            if (HorizontalDistance(intersection.Position, SpawnPlaza) < SpawnKeepOut)
                continue;

            Vector3 corner = CornerPoint(intersection);
            if (OverlapsBuilding(corner, 1.1f))
                continue;

            bool signal = intersection.Approaches >= 4 && intersection.Width >= 11f;
            float yaw = Hash(seedBase, i) % 360;
            if (signal)
                SpawnProp(parent, "TrafficLight_Extra", CityTrafficMeshes.TrafficLight, corner, yaw, new Vector3(0.7f, 3.5f, 0.7f));
            else
                SpawnProp(parent, "StopSign_Extra", CityTrafficMeshes.StopSign, corner, yaw, new Vector3(0.35f, 2.2f, 0.7f));
            _existingControls.Add(intersection.Position);
            placed++;
        }

        return placed;
    }

    int PlaceWorkZones(Transform parent, int seedBase)
    {
        int cones = 0;
        int barriers = 0;
        seedBase ^= 0x77aa;
        for (int i = 0; i < _intersections.Count; i++)
        {
            int seed = Hash(seedBase, i);
            if ((seed % 11) != 0)
                continue;
            Intersection intersection = _intersections[i];
            Vector3 corner = CornerPoint(intersection);
            StreetSeg street;
            if (!NearestStreet(intersection.Position, out street))
                continue;

            if (barriers < MaxBarriersPerCell && (seed % 2) == 0)
            {
                Vector3 barrierPos = corner + street.Right * 0.4f;
                barrierPos.y = 0.02f;
                if (!OverlapsBuilding(barrierPos, 1.4f) && HorizontalDistance(barrierPos, SpawnPlaza) >= SpawnKeepOut)
                {
                    SpawnProp(parent, "RoadBarrier", CityTrafficMeshes.Barrier, barrierPos, street.YawDeg + 90f, new Vector3(0.3f, 1.0f, 2.0f));
                    barriers++;
                }
            }

            for (int c = 0; c < 3 && cones < MaxConesPerCell; c++)
            {
                Vector3 conePos = corner + street.Forward * (1.2f + c * 1.15f) + street.Right * (street.Width * 0.5f - 0.55f);
                conePos.y = 0.02f;
                if (OverlapsBuilding(conePos, 0.6f))
                    continue;
                if (HorizontalDistance(conePos, SpawnPlaza) < SpawnKeepOut)
                    continue;
                SpawnProp(parent, "RoadCone", CityTrafficMeshes.TrafficCone, conePos, 0f, new Vector3(0.6f, 0.8f, 0.6f));
                cones++;
            }
        }

        return cones + barriers;
    }

    Vector3 CornerPoint(Intersection intersection)
    {
        StreetSeg street;
        if (!NearestStreet(intersection.Position, out street))
            return intersection.Position;
        Vector3 corner = intersection.Position + street.Right * (street.Width * 0.5f + 1.3f) + street.Forward * (street.Width * 0.5f + 1.1f);
        corner.y = 0.02f;
        return corner;
    }

    bool HasNearbyControl(Vector3 pos, float radius)
    {
        float sq = radius * radius;
        for (int i = 0; i < _existingControls.Count; i++)
        {
            if ((_existingControls[i] - pos).sqrMagnitude <= sq)
                return true;
        }

        return false;
    }

    bool OverlapsBuilding(Vector3 pos, float radius)
    {
        var bounds = new Bounds(pos + Vector3.up, new Vector3(radius * 2f, 2.4f, radius * 2f));
        for (int i = 0; i < _blockers.Count; i++)
        {
            if (_blockers[i].Intersects(bounds))
                return true;
        }

        return false;
    }

    void SpawnCar(Transform parent, Vector3 pos, float yaw, int seed)
    {
        string kind;
        Mesh mesh = CityTrafficMeshes.PickCar(seed, out kind);
        if (mesh == null)
            return;
        var go = new GameObject("ParkedCar_" + kind);
        go.transform.SetParent(parent, false);
        go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
        go.isStatic = true;
        var filter = go.AddComponent<MeshFilter>();
        filter.sharedMesh = mesh;
        var renderer = go.AddComponent<MeshRenderer>();
        renderer.sharedMaterials = CityTrafficMeshes.MaterialsFor(mesh);
        renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
        var box = go.AddComponent<BoxCollider>();
        Bounds b = mesh.bounds;
        box.center = b.center;
        box.size = b.size;
    }

    void SpawnProp(Transform parent, string name, Mesh mesh, Vector3 pos, float yaw, Vector3 colliderSize)
    {
        if (mesh == null)
            return;
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
        go.isStatic = true;
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var renderer = go.AddComponent<MeshRenderer>();
        renderer.sharedMaterials = CityTrafficMeshes.MaterialsFor(mesh);
        var box = go.AddComponent<BoxCollider>();
        box.center = new Vector3(0f, colliderSize.y * 0.5f, 0f);
        box.size = colliderSize;
    }

    static float HorizontalDistance(Vector3 a, Vector3 b)
    {
        float dx = a.x - b.x;
        float dz = a.z - b.z;
        return Mathf.Sqrt(dx * dx + dz * dz);
    }

    static int Hash(int a, int b)
    {
        unchecked
        {
            int h = a * 73856093 ^ b * 19349663;
            return h & 0x7fffffff;
        }
    }

    static int StableHash(string value)
    {
        unchecked
        {
            int hash = 23;
            for (int i = 0; i < value.Length; i++)
                hash = hash * 31 + value[i];
            return hash & 0x7fffffff;
        }
    }
}
