using Unity.AI.Navigation;
using UnityEngine;
using UnityEngine.AI;

namespace Gabagool.NPC
{
    /// <summary>
    /// Runtime NavMesh bake for Block 01. Walkable input is the partner's
    /// Navigation Static set (Street, sidewalks, Floors). Building solids carve
    /// the mesh so 2.4 x 2.8 m doorways stay open. Does not edit Environment assets.
    /// </summary>
    [DefaultExecutionOrder(-200)]
    public class Block01NavMeshBaker : MonoBehaviour
    {
        public const int WalkableArea = 0;
        public const int NotWalkableArea = 1;

        [Tooltip("Humanoid agent type from ProjectSettings/NavMeshAreas.asset.")]
        public int agentTypeId = 0;

        public bool IsReady { get; private set; }

        private NavMeshSurface _surface;

        private void Awake()
        {
            Bake();
        }

        public void Bake()
        {
            IsReady = false;
            ApplyBakeModifiers();
            EnsureSurface();
            _surface.BuildNavMesh();
            IsReady = _surface.navMeshData != null;
            Debug.Log("[Gabagool] NavMeshBake ready=" + IsReady +
                      " sources=NavigationStatic+obstacleColliders scene=" + gameObject.scene.name);
        }

        public static bool Sample(Vector3 source, out Vector3 hit, float maxDistance = 2.5f)
        {
            if (NavMesh.SamplePosition(source, out NavMeshHit navHit, maxDistance, NavMesh.AllAreas))
            {
                hit = navHit.position;
                return true;
            }

            hit = source;
            return false;
        }

        /// <summary>
        /// Navigation Static cannot be queried with a public runtime API in player
        /// builds. These names are the walkable set authored on Block01_Environment
        /// (Street, Sidewalk_*, building Floor). Editor setup also checks the flags.
        /// </summary>
        public static bool IsWalkableSurface(GameObject go)
        {
            if (go == null)
                return false;
            if (go.name == "Street" || go.name == "Floor")
                return true;
            if (go.name.StartsWith("Sidewalk_"))
                return true;
            return false;
        }

        private void EnsureSurface()
        {
            _surface = GetComponent<NavMeshSurface>();
            if (_surface == null)
                _surface = gameObject.AddComponent<NavMeshSurface>();

            _surface.agentTypeID = agentTypeId;
            _surface.collectObjects = CollectObjects.All;
            _surface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
            _surface.defaultArea = WalkableArea;
            _surface.layerMask = ~0;
            _surface.ignoreNavMeshAgent = true;
            _surface.ignoreNavMeshObstacle = true;
            _surface.minRegionArea = 1f;
        }

        private void ApplyBakeModifiers()
        {
            var colliders = FindObjectsByType<Collider>(FindObjectsInactive.Exclude);
            for (int i = 0; i < colliders.Length; i++)
            {
                Collider collider = colliders[i];
                if (collider == null || !collider.enabled)
                    continue;

                GameObject go = collider.gameObject;
                if (ShouldSkipBakeObject(go))
                    continue;

                NavMeshModifier modifier = go.GetComponent<NavMeshModifier>();
                if (modifier == null)
                    modifier = go.AddComponent<NavMeshModifier>();

                modifier.applyToChildren = false;

                if (IsWalkableSurface(go))
                {
                    modifier.ignoreFromBuild = false;
                    modifier.overrideArea = true;
                    modifier.area = WalkableArea;
                }
                else if (go.name == "Ground")
                {
                    modifier.ignoreFromBuild = true;
                    modifier.overrideArea = false;
                }
                else
                {
                    modifier.ignoreFromBuild = false;
                    modifier.overrideArea = true;
                    modifier.area = NotWalkableArea;
                }
            }
        }

        private static bool ShouldSkipBakeObject(GameObject go)
        {
            if (go.GetComponent<NavMeshAgent>() != null)
                return true;
            if (go.GetComponent<NavMeshObstacle>() != null)
                return true;
            if (go.GetComponent<CharacterController>() != null)
                return true;
            if (go.GetComponent<PedestrianWalker>() != null)
                return true;
            if (go.GetComponent<PedestrianProxy>() != null)
                return true;
            return false;
        }
    }
}
