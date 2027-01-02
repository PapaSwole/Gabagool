using UnityEngine;

namespace Gabagool.Interiors.LA
{
    public enum LAInteriorPropKind
    {
        CeilingFan = 0,
        NeonFlicker = 1,
        Register = 2
    }

    /// <summary>
    /// Cheap looping motion for ceiling fans, neon, and the register drawer.
    /// Animated pieces stay unbatched; the housing can be static.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorPropAnimator : MonoBehaviour
    {
        public LAInteriorPropKind kind = LAInteriorPropKind.CeilingFan;
        public Transform spinTarget;
        public Renderer[] neonTargets;
        public Transform drawer;
        public float fanRpm = 78f;
        public Color neonColor = new Color(1f, 0.22f, 0.55f);
        public float neonIntensity = 4.8f;
        public float registerInterval = 8.5f;

        private MaterialPropertyBlock _block;
        private float _phase;
        private float _registerTimer;
        private Vector3 _drawerClosed;
        private float _drawerKick;
        private LAInteriorAmbientEmitter _emitter;
        private static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");
        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        private void Awake()
        {
            _block = new MaterialPropertyBlock();
            _phase = (Mathf.Abs(GetHashCode()) % 100) * 0.13f;
            _registerTimer = 2f + (Mathf.Abs(GetHashCode()) % 5);
            if (drawer != null)
                _drawerClosed = drawer.localPosition;
            _emitter = GetComponentInParent<LAInteriorAmbientEmitter>() ??
                       FindFirstObjectByType<LAInteriorAmbientEmitter>();
        }

        private void Update()
        {
            Camera cam = Camera.main;
            if (cam != null && Vector3.Distance(cam.transform.position, transform.position) > 34f)
                return;

            _phase += Time.deltaTime;
            switch (kind)
            {
                case LAInteriorPropKind.CeilingFan:
                    TickFan();
                    break;
                case LAInteriorPropKind.NeonFlicker:
                    TickNeon();
                    break;
                default:
                    TickRegister();
                    break;
            }
        }

        private void TickFan()
        {
            Transform target = spinTarget != null ? spinTarget : transform;
            target.Rotate(0f, fanRpm * 6f * Time.deltaTime, 0f, Space.Self);
        }

        private void TickNeon()
        {
            if (neonTargets == null)
                return;

            float flicker = 0.72f + 0.28f * Mathf.PerlinNoise(_phase * 7.5f, 0.37f);
            if (Mathf.PerlinNoise(_phase * 19f, 1.7f) > 0.82f)
                flicker *= 0.25f;
            Color emit = neonColor * (neonIntensity * flicker);
            Color baseColor = Color.Lerp(neonColor * 0.15f, neonColor, flicker);

            for (int i = 0; i < neonTargets.Length; i++)
            {
                Renderer renderer = neonTargets[i];
                if (renderer == null)
                    continue;
                renderer.GetPropertyBlock(_block);
                _block.SetColor(EmissionId, emit);
                _block.SetColor(BaseColorId, baseColor);
                renderer.SetPropertyBlock(_block);
            }
        }

        private void TickRegister()
        {
            _registerTimer -= Time.deltaTime;
            if (_registerTimer <= 0f)
            {
                _registerTimer = registerInterval + (Mathf.Abs(GetHashCode()) % 4);
                _drawerKick = 1f;
                if (_emitter != null)
                    _emitter.PlayRegister();
            }

            if (drawer == null)
                return;

            _drawerKick = Mathf.MoveTowards(_drawerKick, 0f, Time.deltaTime * 1.8f);
            float open = Mathf.Sin(Mathf.Clamp01(_drawerKick) * Mathf.PI) * 0.12f;
            drawer.localPosition = _drawerClosed + new Vector3(0f, 0f, -open);
        }
    }
}
