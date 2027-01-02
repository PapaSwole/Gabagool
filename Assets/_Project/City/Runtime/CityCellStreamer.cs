using System;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Distance-based additive cell streaming for the 1:1 Vegas city.
    /// Host / standalone keeps cells around every focus point. Clients keep cells
    /// around local focuses only. Matches Assets/_Project/City/LOADING.md.
    /// </summary>
    [DefaultExecutionOrder(-200)]
    public class CityCellStreamer : MonoBehaviour
    {
        public static CityCellStreamer Instance { get; private set; }

        [Header("Catalog")]
        public TextAsset catalogOverride;
        public bool includeVegas = true;
        public bool includeFremont;

        [Header("Radius")]
        [Min(32f)] public float loadRadiusMeters = 384f;
        [Min(0f)] public float hysteresisMeters = 64f;
        [Min(0.05f)] public float refreshIntervalSeconds = 0.2f;

        [Header("View")]
        public bool viewAwareStreaming = true;
        [Min(32f)] public float alwaysOnRadiusMeters = 160f;
        [Min(0f)] public float frustumMarginMeters = 24f;
        [Min(0f)] public float unloadDelaySeconds = 1.5f;
        [Range(0f, 1f)] public float forwardBias = 0.45f;
        [Min(0f)] public float forwardBiasMeters = 160f;
        public float cellBoundsMinY = -20f;
        public float cellBoundsMaxY = 120f;

        [Header("Spawn")]
        public bool pinSpawnCells = true;
        [Min(64f)] public float spawnPinRadiusMeters = 192f;
        public Vector3 downtownPlaza = new Vector3(-61.299f, 0f, -15.005f);

        [Header("Budget")]
        [Min(1)] public int maxLoadStartsPerFrame = 1;
        [Min(1)] public int maxConcurrentLoads = 2;
        [Min(1)] public int maxUnloadStartsPerFrame = 1;
        [Min(1)] public int maxConcurrentUnloads = 2;

        [Header("Discovery")]
        public bool autoFindCameras = true;
        public bool autoFindPlayers = true;
        public bool unloadCellsOutsideRadius = true;
        public bool loadDistrictShells = true;

        public int LoadedCellCount => _loadedCells.Count;
        public int PendingLoadCount => _loadQueue.Count + _inFlightLoads.Count;
        public int PendingUnloadCount => _unloadQueue.Count + _inFlightUnloads.Count;
        public int CatalogCellCount => _cells.Count;
        public float UnloadRadiusMeters => loadRadiusMeters + Mathf.Max(0f, hysteresisMeters);
        public bool StreamingEnabled { get; private set; } = true;
        public bool LoadEntireCatalog { get; private set; }
        public bool SpawnHold { get; private set; } = true;

        public event Action<string> CellLoaded;
        public event Action<string> CellUnloaded;

        private readonly List<CityStreamingCell> _cells = new List<CityStreamingCell>();
        private readonly Dictionary<string, CityStreamingCell> _cellsByScene = new Dictionary<string, CityStreamingCell>();
        private readonly Dictionary<string, CityStreamingDistrict> _districts = new Dictionary<string, CityStreamingDistrict>();
        private readonly HashSet<string> _loadedCells = new HashSet<string>();
        private readonly HashSet<string> _loadedShells = new HashSet<string>();
        private readonly HashSet<string> _wantedCells = new HashSet<string>();
        private readonly HashSet<string> _wantedShells = new HashSet<string>();
        private readonly List<string> _loadQueue = new List<string>();
        private readonly List<string> _unloadQueue = new List<string>();
        private readonly Dictionary<string, AsyncOperation> _inFlightLoads = new Dictionary<string, AsyncOperation>();
        private readonly Dictionary<string, AsyncOperation> _inFlightUnloads = new Dictionary<string, AsyncOperation>();
        private readonly List<Transform> _registeredAnchors = new List<Transform>();
        private readonly List<Vector3> _focusPoints = new List<Vector3>();
        private readonly List<Candidate> _candidates = new List<Candidate>(256);
        private readonly Dictionary<string, float> _unwantedSince = new Dictionary<string, float>();
        private readonly Plane[] _frustumPlanes = new Plane[6];

        private CityStreamingCatalogData _catalog;
        private float _refreshTimer;
        private bool _catalogReady;

        private struct Candidate
        {
            public string SceneName;
            public float DistanceSq;
        }

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(this);
                return;
            }

            Instance = this;
            CityStreamingFlags.EnsureRead();
            LoadCatalog();
            SyncLoadedScenesFromWorld();
            if (CityStreamingFlags.NoStreaming)
                SetStreamingEnabled(false);
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            if (!_catalogReady)
                return;

            if (!StreamingEnabled)
            {
                if (LoadEntireCatalog)
                    PumpLoads();
                return;
            }

            PumpLoads();
            PumpUnloads();

            _refreshTimer -= Time.unscaledDeltaTime;
            if (_refreshTimer > 0f)
                return;

            _refreshTimer = refreshIntervalSeconds;
            RefreshWantedSet();
        }

        public void SetStreamingEnabled(bool enabled)
        {
            StreamingEnabled = enabled;
            LoadEntireCatalog = !enabled;
            if (LoadEntireCatalog)
                QueueEntireCatalog();
            else
                ForceRefresh();
        }

        public void SetSpawnHold(bool hold)
        {
            if (SpawnHold == hold)
                return;
            SpawnHold = hold;
            ForceRefresh();
        }

        public bool HasCatalogCell(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && _cellsByScene.ContainsKey(sceneName);
        }

        public void SetLoadRadius(float meters)
        {
            loadRadiusMeters = Mathf.Max(32f, meters);
            ForceRefresh();
        }

        public void RegisterAnchor(Transform anchor)
        {
            if (anchor == null || _registeredAnchors.Contains(anchor))
                return;
            _registeredAnchors.Add(anchor);
            ForceRefresh();
        }

        public void UnregisterAnchor(Transform anchor)
        {
            if (anchor == null)
                return;
            _registeredAnchors.Remove(anchor);
            ForceRefresh();
        }

        public void ForceRefresh()
        {
            _refreshTimer = 0f;
        }

        public bool IsCellLoaded(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && _loadedCells.Contains(sceneName);
        }

        public bool IsSceneWanted(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && _wantedCells.Contains(sceneName);
        }

        public void GetFocusPoints(List<Vector3> results)
        {
            if (results == null)
                return;
            CollectFocusPoints();
            results.Clear();
            results.AddRange(_focusPoints);
        }

        private void LoadCatalog()
        {
            _catalog = CityStreamingCatalog.Load(catalogOverride);
            _cells.Clear();
            _cellsByScene.Clear();
            _districts.Clear();
            _catalogReady = false;

            if (_catalog == null || _catalog.districts == null)
                return;

            for (int d = 0; d < _catalog.districts.Length; d++)
            {
                CityStreamingDistrict district = _catalog.districts[d];
                if (district == null || string.IsNullOrEmpty(district.id))
                    continue;
                if (!ShouldIncludeDistrict(district))
                    continue;

                _districts[district.id] = district;
                if (district.cells == null)
                    continue;

                Vector3 offset = district.worldOffset != null ? district.worldOffset.ToVector3() : Vector3.zero;
                for (int c = 0; c < district.cells.Length; c++)
                {
                    CityStreamingCell cell = district.cells[c];
                    if (cell == null || string.IsNullOrEmpty(cell.sceneName))
                        continue;

                    if (offset.sqrMagnitude > 0.0001f)
                    {
                        cell.minX += offset.x;
                        cell.maxX += offset.x;
                        cell.minZ += offset.z;
                        cell.maxZ += offset.z;
                    }

                    _cells.Add(cell);
                    _cellsByScene[cell.sceneName] = cell;
                }
            }

            _catalogReady = _cells.Count > 0;
            if (!_catalogReady)
                Debug.LogWarning("[Gabagool.City] Streaming catalog contained no enabled cells.");
            else
                Debug.Log("[Gabagool.City] Streaming catalog ready: " + _cells.Count + " cells.");
        }

        private bool ShouldIncludeDistrict(CityStreamingDistrict district)
        {
            if (district.kind == "fremont")
                return includeFremont;
            if (district.kind == "vegas")
                return includeVegas;
            return district.includeByDefault;
        }

        private void SyncLoadedScenesFromWorld()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (!scene.IsValid() || !scene.isLoaded)
                    continue;
                if (_cellsByScene.ContainsKey(scene.name))
                    _loadedCells.Add(scene.name);
                else if (IsDistrictShell(scene.name))
                    _loadedShells.Add(scene.name);
            }
        }

        private bool IsDistrictShell(string sceneName)
        {
            foreach (var pair in _districts)
            {
                if (pair.Value.districtSceneName == sceneName)
                    return true;
            }
            return false;
        }

        private void RefreshWantedSet()
        {
            CollectFocusPoints();
            _wantedCells.Clear();
            _wantedShells.Clear();
            _candidates.Clear();

            float loadSq = loadRadiusMeters * loadRadiusMeters;
            float unloadSq = UnloadRadiusMeters * UnloadRadiusMeters;
            float alwaysOn = Mathf.Max(32f, alwaysOnRadiusMeters);
            float alwaysOnSq = alwaysOn * alwaysOn;
            float alwaysOnUnloadSq = (alwaysOn + Mathf.Max(0f, hysteresisMeters)) * (alwaysOn + Mathf.Max(0f, hysteresisMeters));
            Camera viewCamera = viewAwareStreaming ? FindViewCamera() : null;
            bool haveFrustum = false;
            Vector3 viewForward = Vector3.forward;
            Vector3 viewOrigin = Vector3.zero;
            if (viewCamera != null)
            {
                GeometryUtility.CalculateFrustumPlanes(viewCamera, _frustumPlanes);
                haveFrustum = true;
                viewForward = viewCamera.transform.forward;
                viewForward.y = 0f;
                if (viewForward.sqrMagnitude < 0.0001f)
                    viewForward = Vector3.forward;
                viewForward.Normalize();
                viewOrigin = viewCamera.transform.position;
            }

            for (int i = 0; i < _cells.Count; i++)
            {
                CityStreamingCell cell = _cells[i];
                float bestSq = float.PositiveInfinity;
                for (int f = 0; f < _focusPoints.Count; f++)
                {
                    float distSq = cell.DistanceSqXZ(_focusPoints[f]);
                    if (distSq < bestSq)
                        bestSq = distSq;
                }

                bool loaded = _loadedCells.Contains(cell.sceneName);
                bool nearPlayer = _focusPoints.Count > 0 && (loaded ? bestSq <= alwaysOnUnloadSq : bestSq <= alwaysOnSq);
                bool inView = false;
                float biasedLoadSq = loadSq;
                float biasedUnloadSq = unloadSq;
                if (haveFrustum)
                {
                    float bias = ForwardBiasMeters(cell, viewOrigin, viewForward);
                    float load = loadRadiusMeters + bias;
                    float unload = UnloadRadiusMeters + bias;
                    biasedLoadSq = load * load;
                    biasedUnloadSq = unload * unload;
                }

                if (haveFrustum && _focusPoints.Count > 0 && (loaded ? bestSq <= biasedUnloadSq : bestSq <= biasedLoadSq))
                    inView = CellIntersectsFrustum(cell, frustumMarginMeters);

                bool spawnPinned = pinSpawnCells && SpawnHold &&
                    cell.DistanceSqXZ(downtownPlaza) <= spawnPinRadiusMeters * spawnPinRadiusMeters;

                bool wanted;
                if (!viewAwareStreaming || !haveFrustum)
                    wanted = _focusPoints.Count > 0 && (loaded ? bestSq <= unloadSq : bestSq <= loadSq);
                else
                    wanted = nearPlayer || inView;
                if (spawnPinned)
                    wanted = true;

                if (!wanted)
                    continue;

                _wantedCells.Add(cell.sceneName);
                _wantedShells.Add(cell.districtId);
                _unwantedSince.Remove(cell.sceneName);
                if (!loaded && !_inFlightLoads.ContainsKey(cell.sceneName))
                {
                    float priority = bestSq;
                    if (spawnPinned)
                        priority -= 10000000f;
                    else if (inView)
                        priority -= 1000000f;
                    _candidates.Add(new Candidate { SceneName = cell.sceneName, DistanceSq = priority });
                }
            }

            _candidates.Sort((a, b) => a.DistanceSq.CompareTo(b.DistanceSq));
            _loadQueue.Clear();
            if (loadDistrictShells)
            {
                foreach (string districtId in _wantedShells)
                {
                    if (!_districts.TryGetValue(districtId, out CityStreamingDistrict district))
                        continue;
                    if (string.IsNullOrEmpty(district.districtSceneName))
                        continue;
                    if (_loadedShells.Contains(district.districtSceneName))
                        continue;
                    if (_inFlightLoads.ContainsKey(district.districtSceneName))
                        continue;
                    if (!Application.CanStreamedLevelBeLoaded(district.districtSceneName))
                        continue;
                    _loadQueue.Add(district.districtSceneName);
                }
            }

            for (int i = 0; i < _candidates.Count; i++)
                _loadQueue.Add(_candidates[i].SceneName);

            _unloadQueue.Clear();
            if (!unloadCellsOutsideRadius)
                return;

            float now = Time.unscaledTime;
            foreach (string loaded in _loadedCells)
            {
                if (_wantedCells.Contains(loaded))
                {
                    _unwantedSince.Remove(loaded);
                    continue;
                }
                if (_inFlightUnloads.ContainsKey(loaded) || _inFlightLoads.ContainsKey(loaded))
                    continue;
                if (!_unwantedSince.ContainsKey(loaded))
                    _unwantedSince[loaded] = now;
                if (now - _unwantedSince[loaded] < unloadDelaySeconds)
                    continue;
                _unloadQueue.Add(loaded);
            }

            if (loadDistrictShells)
            {
                foreach (string shell in _loadedShells)
                {
                    string districtId = DistrictIdForShell(shell);
                    if (districtId != null && _wantedShells.Contains(districtId))
                        continue;
                    if (_inFlightUnloads.ContainsKey(shell) || _inFlightLoads.ContainsKey(shell))
                        continue;
                    if (AnyCellStillLoaded(districtId))
                        continue;
                    _unloadQueue.Add(shell);
                }
            }
        }

        public void ApplyViewSettings(float alwaysOnRadius, float frustumMargin, float unloadDelay)
        {
            alwaysOnRadiusMeters = Mathf.Max(32f, alwaysOnRadius);
            frustumMarginMeters = Mathf.Max(0f, frustumMargin);
            unloadDelaySeconds = Mathf.Max(0f, unloadDelay);
            ForceRefresh();
        }

        private Camera FindViewCamera()
        {
            if (Camera.main != null && Camera.main.enabled)
                return Camera.main;

            Camera[] cameras = Camera.allCameras;
            for (int i = 0; i < cameras.Length; i++)
            {
                Camera camera = cameras[i];
                if (camera != null && camera.enabled && camera.targetTexture == null)
                    return camera;
            }
            return null;
        }

        private bool CellIntersectsFrustum(CityStreamingCell cell, float margin)
        {
            var bounds = new Bounds();
            bounds.SetMinMax(
                new Vector3(cell.minX - margin, cellBoundsMinY, cell.minZ - margin),
                new Vector3(cell.maxX + margin, cellBoundsMaxY, cell.maxZ + margin));
            return GeometryUtility.TestPlanesAABB(_frustumPlanes, bounds);
        }

        private string DistrictIdForShell(string sceneName)
        {
            foreach (var pair in _districts)
            {
                if (pair.Value.districtSceneName == sceneName)
                    return pair.Key;
            }
            return null;
        }

        private bool AnyCellStillLoaded(string districtId)
        {
            if (string.IsNullOrEmpty(districtId))
                return false;
            foreach (string sceneName in _loadedCells)
            {
                if (_cellsByScene.TryGetValue(sceneName, out CityStreamingCell cell) && cell.districtId == districtId)
                    return true;
            }
            return false;
        }

        private void CollectFocusPoints()
        {
            _focusPoints.Clear();
            bool serverOrStandalone = IsServerOrStandalone();
            if (pinSpawnCells && SpawnHold)
                AddFocus(downtownPlaza);

            for (int i = _registeredAnchors.Count - 1; i >= 0; i--)
            {
                Transform anchor = _registeredAnchors[i];
                if (anchor == null)
                {
                    _registeredAnchors.RemoveAt(i);
                    continue;
                }
                AddFocus(anchor.position);
            }

            var markers = FindObjectsByType<CityStreamingAnchor>(FindObjectsSortMode.None);
            for (int i = 0; i < markers.Length; i++)
            {
                CityStreamingAnchor marker = markers[i];
                if (marker == null || !marker.isActiveAndEnabled)
                    continue;
                if (serverOrStandalone && !marker.contributeOnHost)
                    continue;
                if (!serverOrStandalone && !marker.contributeOnClient)
                    continue;
                AddFocus(marker.transform.position);
            }

            if (autoFindPlayers && _registeredAnchors.Count == 0)
                CollectPlayerFocus(serverOrStandalone);
            else if (autoFindPlayers && _focusPoints.Count == 0)
                CollectPlayerFocus(serverOrStandalone);

            if (autoFindCameras)
                CollectCameraFocus(serverOrStandalone);
        }

        private void CollectPlayerFocus(bool serverOrStandalone)
        {
            NetworkManager network = NetworkManager.Singleton;
            bool networked = network != null && network.IsListening;

            var objects = FindObjectsByType<NetworkObject>(FindObjectsSortMode.None);
            for (int i = 0; i < objects.Length; i++)
            {
                NetworkObject net = objects[i];
                if (net == null || !net.IsSpawned)
                    continue;
                if (!IsPlayerLike(net.gameObject))
                    continue;
                if (networked && !serverOrStandalone && !net.IsOwner)
                    continue;
                AddFocus(net.transform.position);
            }

            if (networked)
                return;

            var controllers = FindObjectsByType<CharacterController>(FindObjectsSortMode.None);
            for (int i = 0; i < controllers.Length; i++)
            {
                CharacterController controller = controllers[i];
                if (controller == null || !controller.enabled)
                    continue;
                if (!IsPlayerLike(controller.gameObject))
                    continue;
                AddFocus(controller.transform.position);
            }
        }

        private void CollectCameraFocus(bool serverOrStandalone)
        {
            Camera[] cameras = Camera.allCameras;
            for (int i = 0; i < cameras.Length; i++)
            {
                Camera camera = cameras[i];
                if (camera == null || !camera.enabled || !camera.gameObject.activeInHierarchy)
                    continue;
                if (camera.targetTexture != null)
                    continue;

                if (!serverOrStandalone)
                {
                    NetworkObject owner = camera.GetComponentInParent<NetworkObject>();
                    if (owner != null && owner.IsSpawned && !owner.IsOwner)
                        continue;
                }

                AddFocus(camera.transform.position);
            }
        }

        private static bool IsPlayerLike(GameObject go)
        {
            if (go == null)
                return false;
            if (go.CompareTag("Player"))
                return true;
            string name = go.name;
            return name == "Player" || name.StartsWith("Player(", StringComparison.Ordinal) ||
                   name.IndexOf("Player", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private void AddFocus(Vector3 position)
        {
            for (int i = 0; i < _focusPoints.Count; i++)
            {
                if ((_focusPoints[i] - position).sqrMagnitude < 0.25f)
                    return;
            }
            _focusPoints.Add(position);
        }

        private static bool IsServerOrStandalone()
        {
            NetworkManager network = NetworkManager.Singleton;
            if (network == null || !network.IsListening)
                return true;
            return network.IsServer;
        }

        private float ForwardBiasMeters(CityStreamingCell cell, Vector3 origin, Vector3 forward)
        {
            Vector3 center = new Vector3((cell.minX + cell.maxX) * 0.5f, 0f, (cell.minZ + cell.maxZ) * 0.5f);
            Vector3 toCell = center - origin;
            toCell.y = 0f;
            if (toCell.sqrMagnitude < 0.01f)
                return forwardBiasMeters * forwardBias;
            float facing = Vector3.Dot(toCell.normalized, forward);
            if (facing <= 0f)
                return 0f;
            return facing * forwardBias * forwardBiasMeters;
        }

        private void QueueEntireCatalog()
        {
            _loadQueue.Clear();
            _unloadQueue.Clear();
            if (loadDistrictShells)
            {
                foreach (var pair in _districts)
                {
                    CityStreamingDistrict district = pair.Value;
                    if (district == null || string.IsNullOrEmpty(district.districtSceneName))
                        continue;
                    if (_loadedShells.Contains(district.districtSceneName))
                        continue;
                    if (!Application.CanStreamedLevelBeLoaded(district.districtSceneName))
                        continue;
                    _loadQueue.Add(district.districtSceneName);
                }
            }

            for (int i = 0; i < _cells.Count; i++)
            {
                string sceneName = _cells[i].sceneName;
                if (_loadedCells.Contains(sceneName) || _inFlightLoads.ContainsKey(sceneName))
                    continue;
                if (!Application.CanStreamedLevelBeLoaded(sceneName))
                    continue;
                _loadQueue.Add(sceneName);
            }

            maxLoadStartsPerFrame = Mathf.Max(maxLoadStartsPerFrame, 4);
            maxConcurrentLoads = Mathf.Max(maxConcurrentLoads, 8);
            Debug.Log("[Gabagool.City] -nostreaming: queued " + _loadQueue.Count + " city scenes.");
        }

        private void PumpLoads()
        {
            FinishCompletedLoads();

            int started = 0;
            while (started < maxLoadStartsPerFrame &&
                   _inFlightLoads.Count < maxConcurrentLoads &&
                   _loadQueue.Count > 0)
            {
                string sceneName = _loadQueue[0];
                _loadQueue.RemoveAt(0);
                if (_loadedCells.Contains(sceneName) || _loadedShells.Contains(sceneName))
                    continue;
                if (_inFlightLoads.ContainsKey(sceneName) || _inFlightUnloads.ContainsKey(sceneName))
                    continue;
                if (!Application.CanStreamedLevelBeLoaded(sceneName))
                {
                    Debug.LogWarning("[Gabagool.City] Scene is not in Build Settings: " + sceneName);
                    continue;
                }

                AsyncOperation op = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Additive);
                if (op == null)
                    continue;
                op.allowSceneActivation = true;
                _inFlightLoads[sceneName] = op;
                started++;
            }
        }

        private void PumpUnloads()
        {
            FinishCompletedUnloads();

            int started = 0;
            while (started < maxUnloadStartsPerFrame &&
                   _inFlightUnloads.Count < maxConcurrentUnloads &&
                   _unloadQueue.Count > 0)
            {
                string sceneName = _unloadQueue[0];
                _unloadQueue.RemoveAt(0);
                if (_inFlightLoads.ContainsKey(sceneName) || _inFlightUnloads.ContainsKey(sceneName))
                    continue;

                Scene scene = SceneManager.GetSceneByName(sceneName);
                if (!scene.IsValid() || !scene.isLoaded)
                {
                    _loadedCells.Remove(sceneName);
                    _loadedShells.Remove(sceneName);
                    continue;
                }

                AsyncOperation op = SceneManager.UnloadSceneAsync(scene);
                if (op == null)
                    continue;
                _inFlightUnloads[sceneName] = op;
                started++;
            }
        }

        private void FinishCompletedLoads()
        {
            if (_inFlightLoads.Count == 0)
                return;

            var done = ListPool.Get();
            foreach (var pair in _inFlightLoads)
            {
                if (pair.Value != null && pair.Value.isDone)
                    done.Add(pair.Key);
            }

            for (int i = 0; i < done.Count; i++)
            {
                string sceneName = done[i];
                _inFlightLoads.Remove(sceneName);
                if (_cellsByScene.ContainsKey(sceneName))
                    _loadedCells.Add(sceneName);
                else
                    _loadedShells.Add(sceneName);
                CellLoaded?.Invoke(sceneName);
            }

            ListPool.Release(done);
        }

        private void FinishCompletedUnloads()
        {
            if (_inFlightUnloads.Count == 0)
                return;

            var done = ListPool.Get();
            foreach (var pair in _inFlightUnloads)
            {
                if (pair.Value != null && pair.Value.isDone)
                    done.Add(pair.Key);
            }

            for (int i = 0; i < done.Count; i++)
            {
                string sceneName = done[i];
                _inFlightUnloads.Remove(sceneName);
                _loadedCells.Remove(sceneName);
                _loadedShells.Remove(sceneName);
                CellUnloaded?.Invoke(sceneName);
            }

            ListPool.Release(done);
        }

        private static class ListPool
        {
            private static readonly Stack<List<string>> Pool = new Stack<List<string>>();

            public static List<string> Get()
            {
                return Pool.Count > 0 ? Pool.Pop() : new List<string>(8);
            }

            public static void Release(List<string> list)
            {
                list.Clear();
                Pool.Push(list);
            }
        }
    }
}
