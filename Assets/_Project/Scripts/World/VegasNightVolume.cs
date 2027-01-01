using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Gabagool.World
{
    /// <summary>
    /// Runtime URP Volume that blooms neon after dusk. Block01_Play currently uses
    /// DefaultVolumeProfile, whose Bloom intensity is 0, so this override is required
    /// for the night look. Suggested authored values (also created by the editor menu
    /// Gabagool/Create Vegas Night Volume Profile):
    /// Bloom threshold 0.85, scatter 0.72, night intensity ~0.9, ACES tonemap,
    /// slight night saturation. Camera post-processing must stay enabled.
    /// </summary>
    public class VegasNightVolume : MonoBehaviour
    {
        public const string ProfileAssetPath = "Assets/_Project/Settings/VegasNightVolume.asset";

        [SerializeField] private VolumeProfile profile;
        [SerializeField] private float dayBloomIntensity = 0.12f;
        [SerializeField] private float nightBloomIntensity = 0.95f;
        [SerializeField] private float bloomThreshold = 0.85f;
        [SerializeField] private float bloomScatter = 0.72f;

        private Volume _volume;
        private VolumeProfile _runtimeProfile;
        private Bloom _bloom;
        private ColorAdjustments _color;

        private void Awake()
        {
            EnsureVolume();
        }

        private void LateUpdate()
        {
            if (_bloom == null) return;

            float night = TimeOfDayManager.Instance != null
                ? TimeOfDayManager.Instance.NightFactor
                : 1f;

            _bloom.intensity.Override(Mathf.Lerp(dayBloomIntensity, nightBloomIntensity, night));
            if (_color != null)
            {
                _color.saturation.Override(Mathf.Lerp(4f, 16f, night));
                _color.contrast.Override(Mathf.Lerp(4f, 10f, night));
                _color.postExposure.Override(Mathf.Lerp(0.05f, -0.15f, night));
            }
        }

        private void OnDestroy()
        {
            if (_runtimeProfile != null)
                Destroy(_runtimeProfile);
        }

        public void EnsureVolume()
        {
            if (_volume != null) return;

            _volume = GetComponent<Volume>();
            if (_volume == null) _volume = gameObject.AddComponent<Volume>();
            _volume.isGlobal = true;
            _volume.priority = 20f;
            _volume.weight = 1f;

            VolumeProfile source = profile;
            if (source == null)
                source = Resources.Load<VolumeProfile>("VegasNightVolume");

            if (source != null)
            {
                _runtimeProfile = Instantiate(source);
            }
            else
            {
                _runtimeProfile = CreateSuggestedProfile();
            }

            _volume.profile = _runtimeProfile;
            _runtimeProfile.TryGet(out _bloom);
            _runtimeProfile.TryGet(out _color);

            if (_bloom == null)
                _bloom = _runtimeProfile.Add<Bloom>(true);

            ApplyBloomDefaults(_bloom, bloomThreshold, bloomScatter);
            EnableMainCameraPostProcessing();
        }

        public static VolumeProfile CreateSuggestedProfile()
        {
            var created = ScriptableObject.CreateInstance<VolumeProfile>();
            created.name = "VegasNightVolume";

            var bloom = created.Add<Bloom>(true);
            ApplyBloomDefaults(bloom, 0.85f, 0.72f);
            bloom.intensity.Override(0.9f);

            var tone = created.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.ACES);

            var color = created.Add<ColorAdjustments>(true);
            color.saturation.Override(14f);
            color.contrast.Override(8f);
            color.postExposure.Override(-0.1f);
            color.colorFilter.Override(new Color(1f, 0.96f, 1.02f));

            var vignette = created.Add<Vignette>(true);
            vignette.intensity.Override(0.22f);
            vignette.smoothness.Override(0.4f);
            vignette.color.Override(new Color(0.05f, 0.02f, 0.08f));

            return created;
        }

        private static void ApplyBloomDefaults(Bloom bloom, float threshold, float scatter)
        {
            bloom.active = true;
            bloom.threshold.Override(threshold);
            bloom.scatter.Override(scatter);
            bloom.highQualityFiltering.Override(true);
            bloom.clamp.Override(65472f);
            bloom.tint.Override(Color.white);
        }

        private static void EnableMainCameraPostProcessing()
        {
            Camera cam = Camera.main;
            if (cam == null) return;

            var type = System.Type.GetType("UnityEngine.Rendering.Universal.UniversalAdditionalCameraData, Unity.RenderPipelines.Universal.Runtime");
            if (type == null) return;

            Component data = cam.GetComponent(type);
            if (data == null) data = cam.gameObject.AddComponent(type);

            var prop = type.GetProperty("renderPostProcessing");
            if (prop != null && prop.CanWrite)
                prop.SetValue(data, true, null);
        }
    }
}
