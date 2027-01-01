using UnityEngine;

namespace Gabagool.World
{
    public enum NeonPattern
    {
        Steady = 0,
        Flicker = 1,
        Chase = 2
    }

    /// <summary>
    /// Emissive Vegas neon driven by the shared game clock. Turns on at dusk using
    /// URP Lit <c>_EmissionColor</c>. Optional flicker and chase patterns animate
    /// intensity without needing extra lights.
    /// </summary>
    public class NeonSign : MonoBehaviour
    {
        [Header("Look")]
        public Color neonColor = new Color(1f, 0.18f, 0.55f);
        public float onIntensity = 6.5f;
        public float offIntensity = 0f;
        public Color housingColor = new Color(0.08f, 0.08f, 0.09f);

        [Header("Schedule")]
        [Tooltip("Hour (0-24) when the sign starts fading on.")]
        public float duskOnHour = 17.25f;
        [Tooltip("Hour (0-24) when the sign is fully off in the morning.")]
        public float dawnOffHour = 6.5f;
        public float fadeHours = 0.6f;

        [Header("Pattern")]
        public NeonPattern pattern = NeonPattern.Steady;
        public float flickerSpeed = 18f;
        public float chaseSpeed = 6f;
        public int chaseLength = 1;

        [SerializeField] private Renderer[] targets;

        private Material[] _materials;
        private float _seed;
        private bool _initialized;

        public void Configure(Color color, NeonPattern neonPattern, Renderer[] renderers)
        {
            neonColor = color;
            pattern = neonPattern;
            targets = renderers;
            _initialized = false;
            EnsureMaterials();
        }

        private void Awake()
        {
            _seed = Random.Range(0f, 100f);
            EnsureMaterials();
        }

        private void OnEnable()
        {
            EnsureMaterials();
            Apply(EvaluateOnAmount(CurrentHours()), 0f);
        }

        private void LateUpdate()
        {
            EnsureMaterials();
            float hours = CurrentHours();
            Apply(EvaluateOnAmount(hours), Time.time);
        }

        private void OnDestroy()
        {
            if (_materials == null) return;
            for (int i = 0; i < _materials.Length; i++)
            {
                if (_materials[i] != null)
                    Destroy(_materials[i]);
            }
        }

        private static float CurrentHours()
        {
            return TimeOfDayManager.Instance != null
                ? TimeOfDayManager.Instance.TimeOfDayHours
                : TimeOfDayManager.DefaultStartHour;
        }

        private void EnsureMaterials()
        {
            if (_initialized) return;

            if (targets == null || targets.Length == 0)
                targets = GetComponentsInChildren<Renderer>(true);

            if (targets == null || targets.Length == 0) return;

            _materials = new Material[targets.Length];
            for (int i = 0; i < targets.Length; i++)
            {
                if (targets[i] == null) continue;
                _materials[i] = UrpEmissionUtil.CreateLitMaterial(
                    name + "_Neon_" + i,
                    housingColor,
                    Color.black,
                    0.55f);
                targets[i].sharedMaterial = _materials[i];
            }

            _initialized = true;
        }

        private float EvaluateOnAmount(float hours)
        {
            hours = TimeOfDayManager.RepeatHours(hours);
            float fade = Mathf.Max(0.05f, fadeHours);

            // Night window wraps midnight: on from duskOnHour through dawnOffHour.
            if (hours >= duskOnHour)
                return Mathf.Clamp01((hours - duskOnHour) / fade);
            if (hours < dawnOffHour)
                return 1f;
            if (hours < dawnOffHour + fade)
                return 1f - Mathf.Clamp01((hours - dawnOffHour) / fade);
            return 0f;
        }

        private void Apply(float onAmount, float time)
        {
            if (_materials == null) return;

            for (int i = 0; i < _materials.Length; i++)
            {
                Material mat = _materials[i];
                if (mat == null) continue;

                float intensity = Mathf.Lerp(offIntensity, onIntensity, onAmount);
                intensity *= PatternMultiplier(i, time, onAmount);

                Color emission = neonColor * intensity;
                UrpEmissionUtil.SetBaseColor(mat, Color.Lerp(housingColor, neonColor * 0.35f, onAmount));
                UrpEmissionUtil.ApplyEmission(mat, emission);
            }
        }

        private float PatternMultiplier(int index, float time, float onAmount)
        {
            if (onAmount <= 0.01f) return 0f;

            switch (pattern)
            {
                case NeonPattern.Flicker:
                    float n = Mathf.PerlinNoise(_seed, time * flickerSpeed * 0.15f);
                    float buzz = n > 0.22f ? 1f : 0.15f + n;
                    if (Mathf.PerlinNoise(_seed + 9f, time * 2.7f) > 0.92f)
                        buzz *= 0.2f;
                    return buzz;

                case NeonPattern.Chase:
                    int count = Mathf.Max(1, _materials.Length);
                    int head = Mathf.FloorToInt(time * chaseSpeed) % count;
                    int dist = (index - head + count) % count;
                    return dist < Mathf.Max(1, chaseLength) ? 1f : 0.12f;

                default:
                    return 1f;
            }
        }
    }
}
