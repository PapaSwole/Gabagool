using UnityEngine;
using UnityEngine.AI;

namespace Gabagool.NPC
{
    public enum PedestrianPhase : byte
    {
        Wander = 0,
        Visit = 1,
        Pause = 2
    }

    /// <summary>
    /// Server-side capsule walker. Wanders sidewalks, sometimes visits a RegisterPoint,
    /// pauses, then leaves. Clients render <see cref="PedestrianProxy"/> instead.
    /// </summary>
    public class PedestrianWalker : MonoBehaviour
    {
        public byte WalkerId { get; private set; }
        public byte ColorIndex { get; private set; }
        public Color BodyColor { get; private set; }
        public PedestrianPhase Phase { get; private set; }
        public string VisitBuildingId { get; private set; }
        public bool ConversationHold { get; private set; }
        public bool IsMoving => _agent != null && _agent.enabled && !_agent.isStopped &&
                                _agent.velocity.sqrMagnitude > 0.04f;

        private NavMeshAgent _agent;
        private Transform _visual;
        private PedestrianSpawner _spawner;
        private float _pauseUntil;
        private float _bobTime;
        private float _visitCooldownUntil;
        private Vector3 _visualBaseLocal;
        private bool _visitEventRaised;

        public void Initialize(byte walkerId, byte colorIndex, Color bodyColor, PedestrianSpawner spawner)
        {
            WalkerId = walkerId;
            ColorIndex = colorIndex;
            BodyColor = bodyColor;
            _spawner = spawner;
            Phase = PedestrianPhase.Wander;
            VisitBuildingId = null;
            _visitEventRaised = false;

            _agent = GetComponent<NavMeshAgent>();
            _visual = transform.Find("Visual");
            if (_visual != null)
                _visualBaseLocal = _visual.localPosition;

            ApplyColor();
            PickNextGoal(forceWander: true);
        }

        public void SetConversationHold(bool hold)
        {
            ConversationHold = hold;
            if (_agent == null || !_agent.enabled)
                return;
            _agent.isStopped = hold;
        }

        public void SetRoutineDestination(Vector3 point, string buildingId, bool visit)
        {
            if (ConversationHold || _agent == null || !_agent.enabled || !_agent.isOnNavMesh)
                return;

            _agent.isStopped = false;
            if (visit && !string.IsNullOrEmpty(buildingId))
            {
                Phase = PedestrianPhase.Visit;
                VisitBuildingId = buildingId;
                _visitEventRaised = false;
            }
            else
            {
                Phase = PedestrianPhase.Wander;
                VisitBuildingId = null;
                _visitEventRaised = false;
            }

            _agent.SetDestination(point);
        }

        public void WarpTo(Vector3 position)
        {
            if (_agent != null && _agent.enabled)
                _agent.Warp(position);
            else
                transform.position = position;
        }

        private void Update()
        {
            AnimateBob();

            if (_agent == null || !_agent.enabled || !_agent.isOnNavMesh)
                return;

            if (ConversationHold)
            {
                _agent.isStopped = true;
                return;
            }

            switch (Phase)
            {
                case PedestrianPhase.Pause:
                    if (Time.time >= _pauseUntil)
                        FinishPause();
                    break;
                case PedestrianPhase.Visit:
                    if (HasArrived())
                        BeginVisitPause();
                    else if (!_agent.pathPending && _agent.pathStatus == NavMeshPathStatus.PathInvalid)
                        PickNextGoal(forceWander: true);
                    break;
                default:
                    if (HasArrived())
                        BeginWanderPause();
                    else if (!_agent.pathPending && _agent.pathStatus == NavMeshPathStatus.PathInvalid)
                        PickNextGoal(forceWander: true);
                    break;
            }
        }

        private bool HasArrived()
        {
            if (_agent.pathPending)
                return false;
            if (_agent.remainingDistance > _agent.stoppingDistance + 0.12f)
                return false;
            return !_agent.hasPath || _agent.velocity.sqrMagnitude < 0.05f;
        }

        private void BeginWanderPause()
        {
            Phase = PedestrianPhase.Pause;
            VisitBuildingId = null;
            _agent.isStopped = true;
            _pauseUntil = Time.time + Random.Range(0.6f, 1.8f);
        }

        private void BeginVisitPause()
        {
            Phase = PedestrianPhase.Pause;
            _agent.isStopped = true;
            _pauseUntil = Time.time + Random.Range(2.4f, 4.8f);
            FaceRegister();

            if (!_visitEventRaised && !string.IsNullOrEmpty(VisitBuildingId))
            {
                _visitEventRaised = true;
                CustomerVisitEvents.Raise(VisitBuildingId, WalkerId);
                if (_spawner != null)
                    _spawner.NotifyVisit(VisitBuildingId);
            }
        }

        private void FinishPause()
        {
            _agent.isStopped = false;
            if (!string.IsNullOrEmpty(VisitBuildingId))
            {
                // Leave the shop through the doorway back to a sidewalk.
                VisitBuildingId = null;
                _visitEventRaised = false;
                _visitCooldownUntil = Time.time + Random.Range(8f, 16f);
                Phase = PedestrianPhase.Wander;
                if (_spawner != null && _spawner.TryGetSidewalkPoint(out Vector3 exit, transform.position, preferHidden: false))
                    _agent.SetDestination(exit);
                else
                    PickNextGoal(forceWander: true);
                return;
            }

            PickNextGoal(forceWander: false);
        }

        private void PickNextGoal(bool forceWander)
        {
            if (_agent == null || !_agent.isOnNavMesh || _spawner == null)
                return;

            _agent.isStopped = false;
            bool canVisit = !forceWander && Time.time >= _visitCooldownUntil && Random.value < _spawner.visitChance;
            if (canVisit && _spawner.TryGetVisitTarget(out Vector3 registerStand, out string buildingId, transform.position))
            {
                Phase = PedestrianPhase.Visit;
                VisitBuildingId = buildingId;
                _visitEventRaised = false;
                _agent.SetDestination(registerStand);
                return;
            }

            Phase = PedestrianPhase.Wander;
            VisitBuildingId = null;
            _visitEventRaised = false;
            if (_spawner.TryGetSidewalkPoint(out Vector3 sidewalk, transform.position, preferHidden: false))
                _agent.SetDestination(sidewalk);
        }

        private void FaceRegister()
        {
            if (_spawner == null || string.IsNullOrEmpty(VisitBuildingId))
                return;
            if (!_spawner.TryGetRegisterLookTarget(VisitBuildingId, out Vector3 lookAt))
                return;

            Vector3 flat = lookAt - transform.position;
            flat.y = 0f;
            if (flat.sqrMagnitude > 0.001f)
                transform.rotation = Quaternion.LookRotation(flat.normalized, Vector3.up);
        }

        private void AnimateBob()
        {
            if (_visual == null)
                return;

            float speed = _agent != null ? _agent.velocity.magnitude : 0f;
            if (speed > 0.15f)
                _bobTime += Time.deltaTime * (6.5f + speed);
            float bob = speed > 0.15f ? Mathf.Sin(_bobTime) * 0.045f : 0f;
            _visual.localPosition = _visualBaseLocal + Vector3.up * bob;
        }

        private void ApplyColor()
        {
            if (_visual == null)
                return;
            var renderer = _visual.GetComponent<Renderer>();
            if (renderer == null)
                return;

            var mat = renderer.material;
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", BodyColor);
            else if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", BodyColor);
        }
    }
}
