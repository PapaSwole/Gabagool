using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;
using Gabagool.Player;

namespace Gabagool.NPC
{
    /// <summary>
    /// Keeps N ambient walkers near players. Host/server simulates; clients only
    /// display proxies driven by <see cref="PedestrianCrowdSync"/>.
    /// </summary>
    public class PedestrianSpawner : MonoBehaviour
    {
        public static readonly Color[] MutedPalette =
        {
            new Color(0.55f, 0.50f, 0.46f),
            new Color(0.48f, 0.52f, 0.50f),
            new Color(0.50f, 0.47f, 0.54f),
            new Color(0.56f, 0.52f, 0.42f),
            new Color(0.46f, 0.50f, 0.56f),
            new Color(0.54f, 0.46f, 0.44f),
            new Color(0.44f, 0.48f, 0.45f),
            new Color(0.52f, 0.49f, 0.40f)
        };

        [Header("Population")]
        [Min(0)] public int targetCount = 20;
        [Min(1)] public int maxCount = 48;
        [Range(0f, 1f)] public float visitChance = 0.18f;

        [Header("Streaming")]
        public float keepNearRadius = 72f;
        public float despawnDistance = 88f;
        public float spawnMinPlayerDistance = 10f;
        public float viewConeDegrees = 72f;
        public float viewDistance = 42f;

        [Header("Agent")]
        public float walkSpeedMin = 1.15f;
        public float walkSpeedMax = 1.55f;
        public float agentRadius = 0.38f;
        public float agentHeight = 1.8f;

        public bool SimulationEnabled { get; set; } = true;
        public IReadOnlyList<PedestrianWalker> Walkers => _walkers;

        private readonly List<PedestrianWalker> _walkers = new List<PedestrianWalker>();
        private readonly Dictionary<byte, PedestrianProxy> _proxies = new Dictionary<byte, PedestrianProxy>();
        private readonly List<SidewalkStrip> _sidewalks = new List<SidewalkStrip>();
        private readonly List<BuildingVisit> _buildings = new List<BuildingVisit>();
        private readonly List<Transform> _doorways = new List<Transform>();
        private readonly List<PlayerController> _players = new List<PlayerController>();
        private PedestrianCrowdSync _sync;
        private Block01NavMeshBaker _baker;
        private Transform _root;
        private byte _nextId = 1;
        private float _refreshTimer;
        private bool _worldCached;
        private Material _sharedBodyMaterial;

        private struct SidewalkStrip
        {
            public Bounds Bounds;
        }

        private struct BuildingVisit
        {
            public string BuildingId;
            public Transform Register;
            public Transform Doorway;
        }

        private void Awake()
        {
            _sync = GetComponent<PedestrianCrowdSync>();
            _baker = GetComponent<Block01NavMeshBaker>();
            var rootGo = new GameObject("Pedestrians");
            rootGo.transform.SetParent(transform, false);
            _root = rootGo.transform;
        }

        private void Update()
        {
            if (_baker != null && !_baker.IsReady)
                return;

            CacheWorldIfNeeded();
            RefreshPlayers();

            if (!SimulationEnabled || IsPureClient())
                return;

            RecycleFarWalkers();
            while (_walkers.Count < Mathf.Clamp(targetCount, 0, maxCount))
            {
                if (!TrySpawnWalker())
                    break;
            }
        }

        public void SetTargetCount(int count)
        {
            targetCount = Mathf.Clamp(count, 0, maxCount);
        }

        public void NotifyVisit(string buildingId)
        {
            if (_sync != null)
                _sync.SendVisit(buildingId);
        }

        public bool TryGetSidewalkPoint(out Vector3 point, Vector3 from, bool preferHidden)
        {
            point = from;
            if (_sidewalks.Count == 0)
                return false;

            Vector3 best = from;
            float bestScore = float.NegativeInfinity;
            bool found = false;

            for (int attempt = 0; attempt < 18; attempt++)
            {
                if (!TrySampleSidewalk(out Vector3 candidate))
                    continue;
                if (IsNearDoorway(candidate, 1.7f))
                    continue;
                if (!IsNearAnyPlayer(candidate, keepNearRadius) && _players.Count > 0)
                    continue;

                bool hidden = !IsVisibleToAnyPlayer(candidate);
                if (preferHidden && !hidden)
                    continue;

                float dist = Vector3.Distance(from, candidate);
                float score = dist + (hidden ? 8f : 0f) + Random.Range(0f, 3f);
                if (score > bestScore)
                {
                    bestScore = score;
                    best = candidate;
                    found = true;
                }
            }

            if (!found && preferHidden)
                return TryGetSidewalkPoint(out point, from, preferHidden: false);

            if (!found)
                return false;

            point = best;
            return true;
        }

        public bool TryGetVisitTarget(out Vector3 standPoint, out string buildingId, Vector3 from)
        {
            standPoint = from;
            buildingId = null;
            if (_buildings.Count == 0)
                return false;

            int start = Random.Range(0, _buildings.Count);
            for (int i = 0; i < _buildings.Count; i++)
            {
                BuildingVisit building = _buildings[(start + i) % _buildings.Count];
                if (building.Register == null)
                    continue;

                Vector3 customerSide = building.Register.position + building.Register.forward * 0.9f;
                customerSide.y = building.Register.position.y - 1.05f;
                if (!Block01NavMeshBaker.Sample(customerSide, out Vector3 sampled, 2.2f))
                    continue;
                if (IsNearDoorway(sampled, 1.15f))
                {
                    // Stand inside at the counter, never in the doorway.
                    Vector3 deeper = building.Register.position + building.Register.forward * 0.55f;
                    deeper.y = customerSide.y;
                    if (!Block01NavMeshBaker.Sample(deeper, out sampled, 2.2f))
                        continue;
                }

                standPoint = sampled;
                buildingId = building.BuildingId;
                return true;
            }

            return false;
        }

        public bool TryGetVisitTargetForBuilding(string buildingId, out Vector3 standPoint)
        {
            standPoint = Vector3.zero;
            if (string.IsNullOrEmpty(buildingId))
                return false;

            for (int i = 0; i < _buildings.Count; i++)
            {
                BuildingVisit building = _buildings[i];
                if (building.Register == null || building.BuildingId != buildingId)
                    continue;

                Vector3 customerSide = building.Register.position + building.Register.forward * 0.9f;
                customerSide.y = building.Register.position.y - 1.05f;
                if (!Block01NavMeshBaker.Sample(customerSide, out Vector3 sampled, 2.2f))
                    continue;
                standPoint = sampled;
                return true;
            }

            return false;
        }

        public bool TryGetRegisterLookTarget(string buildingId, out Vector3 lookAt)
        {
            lookAt = Vector3.zero;
            for (int i = 0; i < _buildings.Count; i++)
            {
                if (_buildings[i].BuildingId != buildingId || _buildings[i].Register == null)
                    continue;
                lookAt = _buildings[i].Register.position;
                return true;
            }
            return false;
        }

        public void ApplyRemoteSnapshot(byte id, byte colorIndex, Vector3 position, float yaw, bool moving)
        {
            if (!_proxies.TryGetValue(id, out PedestrianProxy proxy) || proxy == null)
            {
                proxy = CreateProxy(id, colorIndex);
                _proxies[id] = proxy;
            }

            proxy.ApplySnapshot(position, yaw, moving);
        }

        public void PruneRemoteProxies(HashSet<byte> liveIds)
        {
            var stale = new List<byte>();
            foreach (var pair in _proxies)
            {
                if (!liveIds.Contains(pair.Key))
                    stale.Add(pair.Key);
            }

            for (int i = 0; i < stale.Count; i++)
            {
                byte id = stale[i];
                if (_proxies.TryGetValue(id, out PedestrianProxy proxy) && proxy != null)
                    Destroy(proxy.gameObject);
                _proxies.Remove(id);
            }
        }

        public void ClearSimulation()
        {
            for (int i = 0; i < _walkers.Count; i++)
            {
                if (_walkers[i] != null)
                    Destroy(_walkers[i].gameObject);
            }
            _walkers.Clear();
        }

        public void ClearProxies()
        {
            foreach (var pair in _proxies)
            {
                if (pair.Value != null)
                    Destroy(pair.Value.gameObject);
            }
            _proxies.Clear();
        }

        private bool TrySpawnWalker()
        {
            Vector3 origin = _players.Count > 0 ? _players[Random.Range(0, _players.Count)].transform.position : Vector3.zero;
            if (!TryGetSidewalkPoint(out Vector3 spawn, origin, preferHidden: true))
                return false;
            if (_players.Count > 0 && !IsFarEnoughFromPlayers(spawn, spawnMinPlayerDistance) && IsVisibleToAnyPlayer(spawn))
                return false;

            byte id = NextWalkerId();
            byte colorIndex = (byte)Random.Range(0, MutedPalette.Length);
            Color color = MutedPalette[colorIndex];

            GameObject go = CreateCapsuleBody("Pedestrian_" + id, color, withAgent: true);
            go.transform.SetParent(_root, true);
            var walker = go.AddComponent<PedestrianWalker>();
            var agent = go.GetComponent<NavMeshAgent>();
            ConfigureAgent(agent, Random.Range(walkSpeedMin, walkSpeedMax));

            if (!agent.Warp(spawn))
            {
                Destroy(go);
                return false;
            }

            walker.Initialize(id, colorIndex, color, this);
            _walkers.Add(walker);
            return true;
        }

        private PedestrianProxy CreateProxy(byte id, byte colorIndex)
        {
            Color color = MutedPalette[colorIndex % MutedPalette.Length];
            GameObject go = CreateCapsuleBody("PedestrianProxy_" + id, color, withAgent: false);
            go.transform.SetParent(_root, true);
            var proxy = go.AddComponent<PedestrianProxy>();
            proxy.Initialize(id, color);
            return proxy;
        }

        private GameObject CreateCapsuleBody(string name, Color color, bool withAgent)
        {
            var root = new GameObject(name);
            var visual = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            visual.name = "Visual";
            visual.transform.SetParent(root.transform, false);
            visual.transform.localPosition = new Vector3(0f, 1f, 0f);
            visual.transform.localScale = new Vector3(0.72f, 0.9f, 0.72f);

            Collider visualCollider = visual.GetComponent<Collider>();
            if (visualCollider != null)
                Destroy(visualCollider);

            var renderer = visual.GetComponent<Renderer>();
            renderer.sharedMaterial = GetBodyMaterial();
            var mat = renderer.material;
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", color);
            else if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", color);

            if (withAgent)
            {
                var agent = root.AddComponent<NavMeshAgent>();
                ConfigureAgent(agent, walkSpeedMin);
            }

            return root;
        }

        private void ConfigureAgent(NavMeshAgent agent, float speed)
        {
            agent.speed = speed;
            agent.angularSpeed = 240f;
            agent.acceleration = 6f;
            agent.stoppingDistance = 0.28f;
            agent.autoBraking = true;
            agent.radius = agentRadius;
            agent.height = agentHeight;
            agent.obstacleAvoidanceType = ObstacleAvoidanceType.HighQualityObstacleAvoidance;
            agent.avoidancePriority = Random.Range(20, 80);
            agent.autoRepath = true;
        }

        private Material GetBodyMaterial()
        {
            if (_sharedBodyMaterial != null)
                return _sharedBodyMaterial;

            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
                shader = Shader.Find("Standard");
            _sharedBodyMaterial = new Material(shader);
            return _sharedBodyMaterial;
        }

        private void RecycleFarWalkers()
        {
            for (int i = _walkers.Count - 1; i >= 0; i--)
            {
                PedestrianWalker walker = _walkers[i];
                if (walker == null)
                {
                    _walkers.RemoveAt(i);
                    continue;
                }

                Vector3 pos = walker.transform.position;
                bool far = _players.Count > 0 && !IsNearAnyPlayer(pos, despawnDistance);
                bool hidden = !IsVisibleToAnyPlayer(pos);
                if (far && hidden)
                {
                    Destroy(walker.gameObject);
                    _walkers.RemoveAt(i);
                }
            }
        }

        private static bool IsPureClient()
        {
            var nm = Unity.Netcode.NetworkManager.Singleton;
            return nm != null && nm.IsListening && nm.IsClient && !nm.IsServer;
        }

        private void CacheWorldIfNeeded()
        {
            if (_worldCached)
                return;

            _sidewalks.Clear();
            _buildings.Clear();
            _doorways.Clear();

            CacheSidewalk("Sidewalk_North");
            CacheSidewalk("Sidewalk_South");

            var transforms = FindObjectsByType<Transform>(FindObjectsInactive.Exclude);
            for (int i = 0; i < transforms.Length; i++)
            {
                Transform t = transforms[i];
                if (t.name == "Doorway")
                    _doorways.Add(t);
                if (t.name != "RegisterPoint")
                    continue;

                Transform building = t.parent;
                _buildings.Add(new BuildingVisit
                {
                    BuildingId = building != null ? building.name : t.name,
                    Register = t,
                    Doorway = building != null ? building.Find("Doorway") : null
                });
            }

            _worldCached = _sidewalks.Count > 0;
            Debug.Log("[Gabagool] PedestrianWorld sidewalks=" + _sidewalks.Count +
                      " buildings=" + _buildings.Count + " doorways=" + _doorways.Count);
        }

        private void CacheSidewalk(string name)
        {
            GameObject go = GameObject.Find(name);
            if (go == null)
                return;
            var collider = go.GetComponent<Collider>();
            Bounds bounds = collider != null ? collider.bounds : new Bounds(go.transform.position, go.transform.lossyScale);
            _sidewalks.Add(new SidewalkStrip { Bounds = bounds });
        }

        private bool TrySampleSidewalk(out Vector3 point)
        {
            point = Vector3.zero;
            if (_sidewalks.Count == 0)
                return false;

            SidewalkStrip strip = _sidewalks[Random.Range(0, _sidewalks.Count)];
            Vector3 raw = new Vector3(
                Random.Range(strip.Bounds.min.x + 0.6f, strip.Bounds.max.x - 0.6f),
                strip.Bounds.max.y + 0.05f,
                Random.Range(strip.Bounds.min.z + 0.35f, strip.Bounds.max.z - 0.35f));
            return Block01NavMeshBaker.Sample(raw, out point, 2.0f);
        }

        private void RefreshPlayers()
        {
            _refreshTimer -= Time.deltaTime;
            if (_refreshTimer > 0f)
                return;
            _refreshTimer = 0.4f;
            _players.Clear();
            var found = FindObjectsByType<PlayerController>();
            for (int i = 0; i < found.Length; i++)
            {
                if (found[i] != null)
                    _players.Add(found[i]);
            }
        }

        private bool IsNearAnyPlayer(Vector3 point, float radius)
        {
            if (_players.Count == 0)
                return true;
            float r2 = radius * radius;
            for (int i = 0; i < _players.Count; i++)
            {
                if ((_players[i].transform.position - point).sqrMagnitude <= r2)
                    return true;
            }
            return false;
        }

        private bool IsFarEnoughFromPlayers(Vector3 point, float radius)
        {
            float r2 = radius * radius;
            for (int i = 0; i < _players.Count; i++)
            {
                Vector3 delta = _players[i].transform.position - point;
                delta.y = 0f;
                if (delta.sqrMagnitude < r2)
                    return false;
            }
            return true;
        }

        private bool IsVisibleToAnyPlayer(Vector3 point)
        {
            for (int i = 0; i < _players.Count; i++)
            {
                if (IsVisibleToPlayer(_players[i], point))
                    return true;
            }

            Camera cam = Camera.main;
            if (cam != null && _players.Count == 0)
            {
                Vector3 vp = cam.WorldToViewportPoint(point + Vector3.up);
                if (vp.z > 0f && vp.x > -0.05f && vp.x < 1.05f && vp.y > -0.05f && vp.y < 1.05f)
                    return true;
            }

            return false;
        }

        private bool IsVisibleToPlayer(PlayerController player, Vector3 point)
        {
            Vector3 eye = player.transform.position + Vector3.up * 1.55f;
            Vector3 to = (point + Vector3.up) - eye;
            float dist = to.magnitude;
            if (dist < 3.5f)
                return true;
            if (dist > viewDistance)
                return false;

            Vector3 forward = player.transform.forward;
            if (player.cameraPivot != null)
                forward = player.cameraPivot.forward;
            forward.y = 0f;
            to.y = 0f;
            if (forward.sqrMagnitude < 0.001f || to.sqrMagnitude < 0.001f)
                return dist < 8f;

            float angle = Vector3.Angle(forward.normalized, to.normalized);
            return angle <= viewConeDegrees * 0.5f;
        }

        private bool IsNearDoorway(Vector3 point, float radius)
        {
            float r2 = radius * radius;
            for (int i = 0; i < _doorways.Count; i++)
            {
                if (_doorways[i] == null)
                    continue;
                Vector3 delta = _doorways[i].position - point;
                delta.y = 0f;
                if (delta.sqrMagnitude <= r2)
                    return true;
            }
            return false;
        }

        private byte NextWalkerId()
        {
            for (int i = 0; i < 250; i++)
            {
                byte id = _nextId++;
                if (_nextId == 0)
                    _nextId = 1;
                if (!IdInUse(id))
                    return id;
            }
            return 1;
        }

        private bool IdInUse(byte id)
        {
            for (int i = 0; i < _walkers.Count; i++)
            {
                if (_walkers[i] != null && _walkers[i].WalkerId == id)
                    return true;
            }
            return false;
        }

        private void OnDestroy()
        {
            if (_sharedBodyMaterial != null)
                Destroy(_sharedBodyMaterial);
        }
    }
}
