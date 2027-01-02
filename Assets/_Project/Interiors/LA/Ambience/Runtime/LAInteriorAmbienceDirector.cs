using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Per-interior cosmetic life. Spawns local bodies when a listener is near
    /// and despawns them when the room is empty. Host authority is unnecessary
    /// because nothing here is a NetworkObject.
    /// </summary>
    [DisallowMultipleComponent]
    [DefaultExecutionOrder(40)]
    public class LAInteriorAmbienceDirector : MonoBehaviour
    {
        public float spawnDistance = 32f;
        public float despawnDistance = 40f;

        private readonly List<GameObject> _bodies = new List<GameObject>(16);
        private LAInteriorAmbienceConfig _config;
        private bool _placed;
        private bool _spawned;
        private int _seed;
        private float _scan;

        private void Awake()
        {
            _seed = SeedFromTransform(transform);
        }

        private void OnEnable()
        {
            EnsurePlaced();
        }

        private void Update()
        {
            _scan -= Time.deltaTime;
            if (_scan > 0f)
                return;
            _scan = 0.35f;

            float distance = ListenerDistance();
            if (!_spawned && distance <= spawnDistance)
                SpawnBodies();
            else if (_spawned && distance >= despawnDistance)
                DespawnBodies();
        }

        private void OnDisable()
        {
            DespawnBodies();
        }

        public void EnsurePlaced()
        {
            if (_placed)
                return;

            string category = LAInteriorCoreBridge.ResolveCategoryName(gameObject);
            _config = LAInteriorAmbienceConfig.Load(category);
            if (_config == null)
                _config = LAInteriorAmbienceDefaults.CreateRuntime(category);

            LAInteriorStaffPoint[] points = GetComponentsInChildren<LAInteriorStaffPoint>(true);
            if (points == null || points.Length == 0)
                LAInteriorStaffPlacer.PlaceOnKit(gameObject, _config, false);
            else
                LAInteriorStaffPlacer.RelocateIllegalPoints(transform, points);

            _placed = true;
        }

        private void SpawnBodies()
        {
            EnsurePlaced();
            DespawnBodies();

            LAInteriorStaffPoint[] points = GetComponentsInChildren<LAInteriorStaffPoint>(true);
            string size = LAInteriorCoreBridge.ResolveSizeName(gameObject);
            int cap = _config != null ? _config.MaxBodies(size) : 8;
            int spawned = 0;
            for (int i = 0; i < points.Length && spawned < cap; i++)
            {
                if (points[i] == null || !points[i].spawnBody)
                    continue;
                GameObject body = LAInteriorLifeSpawner.Spawn(points[i], _seed);
                if (body != null)
                {
                    _bodies.Add(body);
                    spawned++;
                }
            }

            _spawned = true;
        }

        private void DespawnBodies()
        {
            for (int i = 0; i < _bodies.Count; i++)
            {
                if (_bodies[i] != null)
                    Destroy(_bodies[i]);
            }
            _bodies.Clear();
            _spawned = false;
        }

        private float ListenerDistance()
        {
            Vector3 ear = transform.position;
            Camera cam = Camera.main;
            if (cam != null)
                ear = cam.transform.position;
            else
            {
                AudioListener listener = FindFirstObjectByType<AudioListener>();
                if (listener != null)
                    ear = listener.transform.position;
            }

            return Vector3.Distance(ear, transform.position);
        }

        private static int SeedFromTransform(Transform t)
        {
            Vector3 p = t.position;
            unchecked
            {
                int hash = 17;
                hash = hash * 31 + Mathf.RoundToInt(p.x * 10f);
                hash = hash * 31 + Mathf.RoundToInt(p.z * 10f);
                hash = hash * 31 + (t.name != null ? t.name.GetHashCode() : 0);
                return hash;
            }
        }
    }
}
