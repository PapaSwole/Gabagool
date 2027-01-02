using UnityEngine;

namespace Gabagool.Homes.LA
{
    /// <summary>
    /// Keeps furnished interiors off until a player is near or inside the lot.
    /// Hundreds of fully loaded homes stay cheap because interior renderers,
    /// lights, and furniture colliders sleep at distance.
    /// </summary>
    [DisallowMultipleComponent]
    public class LaHomeInteriorCuller : MonoBehaviour
    {
        public GameObject interiorRoot;
        public float enableRadiusMeters = 22f;
        public float disableRadiusMeters = 28f;
        public bool startDisabled = true;

        Collider[] _interiorColliders;
        bool _interiorOn;
        bool _cached;

        public bool InteriorEnabled => _interiorOn;

        void Awake()
        {
            Cache();
            if (startDisabled)
                SetInteriorEnabled(false);
        }

        void OnEnable()
        {
            LaHomeInteriorCullDirector.Register(this);
        }

        void OnDisable()
        {
            LaHomeInteriorCullDirector.Unregister(this);
        }

        public void Cache()
        {
            if (interiorRoot == null)
            {
                Transform found = transform.Find("Interior");
                if (found != null)
                    interiorRoot = found.gameObject;
            }

            if (interiorRoot != null)
                _interiorColliders = interiorRoot.GetComponentsInChildren<Collider>(true);
            else
                _interiorColliders = new Collider[0];
            _cached = true;
        }

        public void Evaluate(Vector3[] probes, int probeCount)
        {
            if (!_cached)
                Cache();
            if (interiorRoot == null)
                return;

            float best = float.MaxValue;
            Vector3 origin = transform.position;
            Bounds lot = new Bounds(origin, new Vector3(64f, 24f, 64f));
            LaHomeInstance instance = GetComponent<LaHomeInstance>();
            if (instance != null)
                lot = instance.LotWorldBounds;

            bool inside = false;
            for (int i = 0; i < probeCount; i++)
            {
                Vector3 p = probes[i];
                float d = Vector3.Distance(p, origin);
                if (d < best)
                    best = d;
                if (lot.Contains(p))
                    inside = true;
            }

            if (!_interiorOn && (inside || best <= enableRadiusMeters))
                SetInteriorEnabled(true);
            else if (_interiorOn && !inside && best >= disableRadiusMeters)
                SetInteriorEnabled(false);
        }

        public void SetInteriorEnabled(bool enabled)
        {
            _interiorOn = enabled;
            if (interiorRoot != null && interiorRoot.activeSelf != enabled)
                interiorRoot.SetActive(enabled);

            if (_interiorColliders == null)
                return;
            for (int i = 0; i < _interiorColliders.Length; i++)
            {
                if (_interiorColliders[i] != null)
                    _interiorColliders[i].enabled = enabled;
            }
        }
    }
}
