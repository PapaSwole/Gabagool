using UnityEngine;

namespace Gabagool.NPC
{
    /// <summary>
    /// Client-side visual stand-in. No NavMeshAgent; interpolates host snapshots.
    /// </summary>
    public class PedestrianProxy : MonoBehaviour
    {
        public byte WalkerId { get; private set; }

        private Transform _visual;
        private Vector3 _visualBaseLocal;
        private Vector3 _targetPosition;
        private float _targetYaw;
        private float _bobTime;
        private bool _moving;
        private bool _hasTarget;

        public void Initialize(byte walkerId, Color bodyColor)
        {
            WalkerId = walkerId;
            _visual = transform.Find("Visual");
            if (_visual != null)
                _visualBaseLocal = _visual.localPosition;

            var renderer = _visual != null ? _visual.GetComponent<Renderer>() : null;
            if (renderer != null)
            {
                var mat = renderer.material;
                if (mat.HasProperty("_BaseColor"))
                    mat.SetColor("_BaseColor", bodyColor);
                else if (mat.HasProperty("_Color"))
                    mat.SetColor("_Color", bodyColor);
            }
        }

        public void ApplySnapshot(Vector3 position, float yaw, bool moving)
        {
            _targetPosition = position;
            _targetYaw = yaw;
            _moving = moving;
            if (!_hasTarget)
            {
                transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
                _hasTarget = true;
            }
        }

        private void Update()
        {
            if (!_hasTarget)
                return;

            float t = 1f - Mathf.Exp(-10f * Time.deltaTime);
            transform.position = Vector3.Lerp(transform.position, _targetPosition, t);
            float yaw = Mathf.LerpAngle(transform.eulerAngles.y, _targetYaw, t);
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);

            if (_visual == null)
                return;

            if (_moving)
                _bobTime += Time.deltaTime * 7.2f;
            float bob = _moving ? Mathf.Sin(_bobTime) * 0.045f : 0f;
            _visual.localPosition = _visualBaseLocal + Vector3.up * bob;
        }
    }
}
