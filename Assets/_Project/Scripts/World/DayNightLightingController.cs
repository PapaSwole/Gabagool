using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.World
{
    /// <summary>
    /// Drives the directional sun/moon, ambient trilight, fog, and skybox tint from
    /// <see cref="TimeOfDayManager"/>. Safe to run before the network clock spawns;
    /// it falls back to a local 6 PM start until the singleton is ready.
    /// </summary>
    public class DayNightLightingController : MonoBehaviour
    {
        [Header("Sun / Moon")]
        [SerializeField] private Light directionalLight;
        [SerializeField] private float sunYaw = -30f;
        [SerializeField] private float maxSunIntensity = 1.6f;
        [SerializeField] private float moonIntensity = 0.18f;

        [Header("Skybox")]
        [SerializeField] private bool driveSkybox = true;

        private Gradient _sunColor;
        private AnimationCurve _sunIntensity;
        private Gradient _ambientSky;
        private Gradient _ambientEquator;
        private Gradient _ambientGround;
        private Gradient _fogColor;
        private AnimationCurve _fogDensity;
        private Gradient _skyTint;
        private Gradient _skyGround;
        private AnimationCurve _skyExposure;
        private AnimationCurve _atmosphere;

        private Material _skyboxInstance;
        private Material _originalSkybox;
        private bool _capturedOriginals;
        private Color _origSunColor;
        private float _origSunIntensity;
        private Quaternion _origSunRotation;
        private bool _origFog;
        private Color _origFogColor;
        private float _origFogDensity;
        private FogMode _origFogMode;
        private AmbientMode _origAmbientMode;
        private Color _origAmbientSky;
        private Color _origAmbientEquator;
        private Color _origAmbientGround;
        private float _origAmbientIntensity;

        private void Awake()
        {
            BuildCurves();
            ResolveLight();
            CaptureOriginals();
            EnsureSkyboxInstance();
        }

        private void OnEnable()
        {
            ApplyLighting(CurrentHours());
        }

        private void LateUpdate()
        {
            ApplyLighting(CurrentHours());
        }

        private void OnDestroy()
        {
            RestoreOriginals();
            if (_skyboxInstance != null)
                Destroy(_skyboxInstance);
        }

        private float CurrentHours()
        {
            return TimeOfDayManager.Instance != null
                ? TimeOfDayManager.Instance.TimeOfDayHours
                : TimeOfDayManager.DefaultStartHour;
        }

        private void ResolveLight()
        {
            if (directionalLight != null) return;

            Light[] lights = FindObjectsByType<Light>(FindObjectsSortMode.None);
            for (int i = 0; i < lights.Length; i++)
            {
                if (lights[i] != null && lights[i].type == LightType.Directional)
                {
                    directionalLight = lights[i];
                    break;
                }
            }
        }

        private void CaptureOriginals()
        {
            if (_capturedOriginals) return;
            _capturedOriginals = true;

            if (directionalLight != null)
            {
                _origSunColor = directionalLight.color;
                _origSunIntensity = directionalLight.intensity;
                _origSunRotation = directionalLight.transform.rotation;
            }

            _origFog = RenderSettings.fog;
            _origFogColor = RenderSettings.fogColor;
            _origFogDensity = RenderSettings.fogDensity;
            _origFogMode = RenderSettings.fogMode;
            _origAmbientMode = RenderSettings.ambientMode;
            _origAmbientSky = RenderSettings.ambientSkyColor;
            _origAmbientEquator = RenderSettings.ambientEquatorColor;
            _origAmbientGround = RenderSettings.ambientGroundColor;
            _origAmbientIntensity = RenderSettings.ambientIntensity;
            _originalSkybox = RenderSettings.skybox;
        }

        private void RestoreOriginals()
        {
            if (!_capturedOriginals) return;

            if (directionalLight != null)
            {
                directionalLight.color = _origSunColor;
                directionalLight.intensity = _origSunIntensity;
                directionalLight.transform.rotation = _origSunRotation;
            }

            RenderSettings.fog = _origFog;
            RenderSettings.fogColor = _origFogColor;
            RenderSettings.fogDensity = _origFogDensity;
            RenderSettings.fogMode = _origFogMode;
            RenderSettings.ambientMode = _origAmbientMode;
            RenderSettings.ambientSkyColor = _origAmbientSky;
            RenderSettings.ambientEquatorColor = _origAmbientEquator;
            RenderSettings.ambientGroundColor = _origAmbientGround;
            RenderSettings.ambientIntensity = _origAmbientIntensity;
            if (_originalSkybox != null)
                RenderSettings.skybox = _originalSkybox;
        }

        private void EnsureSkyboxInstance()
        {
            if (!driveSkybox) return;
            Material source = RenderSettings.skybox;
            if (source == null) return;

            _skyboxInstance = new Material(source) { name = source.name + " (TimeOfDay)" };
            RenderSettings.skybox = _skyboxInstance;
        }

        private void ApplyLighting(float hours)
        {
            float t = TimeOfDayManager.RepeatHours(hours) / 24f;
            bool night = TimeOfDayManager.IsNightHour(hours);

            if (directionalLight != null)
            {
                float sunPitch = hours / 24f * 360f - 90f;
                if (night)
                {
                    // Moon rides opposite the sun so midnight still has a key light.
                    float moonPitch = sunPitch + 180f;
                    directionalLight.transform.rotation = Quaternion.Euler(moonPitch, sunYaw + 160f, 0f);
                    directionalLight.color = new Color(0.55f, 0.65f, 0.95f);
                    directionalLight.intensity = moonIntensity;
                    directionalLight.useColorTemperature = false;
                }
                else
                {
                    directionalLight.transform.rotation = Quaternion.Euler(sunPitch, sunYaw, 0f);
                    directionalLight.color = _sunColor.Evaluate(t);
                    directionalLight.intensity = _sunIntensity.Evaluate(t) * maxSunIntensity;
                    directionalLight.useColorTemperature = false;
                }

                directionalLight.shadows = LightShadows.Soft;
            }

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = _ambientSky.Evaluate(t);
            RenderSettings.ambientEquatorColor = _ambientEquator.Evaluate(t);
            RenderSettings.ambientGroundColor = _ambientGround.Evaluate(t);
            RenderSettings.ambientIntensity = night ? 0.72f : 1f;

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = _fogColor.Evaluate(t);
            RenderSettings.fogDensity = _fogDensity.Evaluate(t);

            ApplySkybox(t);
        }

        private void ApplySkybox(float t)
        {
            if (_skyboxInstance == null) return;

            if (_skyboxInstance.HasProperty("_SkyTint"))
                _skyboxInstance.SetColor("_SkyTint", _skyTint.Evaluate(t));
            if (_skyboxInstance.HasProperty("_GroundColor"))
                _skyboxInstance.SetColor("_GroundColor", _skyGround.Evaluate(t));
            if (_skyboxInstance.HasProperty("_Exposure"))
                _skyboxInstance.SetFloat("_Exposure", _skyExposure.Evaluate(t));
            if (_skyboxInstance.HasProperty("_AtmosphereThickness"))
                _skyboxInstance.SetFloat("_AtmosphereThickness", _atmosphere.Evaluate(t));
            if (_skyboxInstance.HasProperty("_Tint"))
                _skyboxInstance.SetColor("_Tint", _skyTint.Evaluate(t));
        }

        private void BuildCurves()
        {
            _sunColor = MakeGradient(
                Key(0.00f, new Color(0.45f, 0.55f, 0.85f)),
                Key(0.23f, new Color(1.00f, 0.62f, 0.38f)),
                Key(0.30f, new Color(1.00f, 0.86f, 0.70f)),
                Key(0.50f, new Color(1.00f, 0.97f, 0.92f)),
                Key(0.72f, new Color(1.00f, 0.78f, 0.52f)),
                Key(0.78f, new Color(1.00f, 0.48f, 0.28f)),
                Key(0.85f, new Color(0.45f, 0.50f, 0.80f)),
                Key(1.00f, new Color(0.45f, 0.55f, 0.85f)));

            _sunIntensity = MakeCurve(
                Key(0.00f, 0.08f),
                Key(0.22f, 0.15f),
                Key(0.28f, 0.85f),
                Key(0.50f, 1.00f),
                Key(0.72f, 0.80f),
                Key(0.78f, 0.35f),
                Key(0.84f, 0.08f),
                Key(1.00f, 0.08f));

            _ambientSky = MakeGradient(
                Key(0.00f, new Color(0.05f, 0.07f, 0.14f)),
                Key(0.25f, new Color(0.55f, 0.38f, 0.32f)),
                Key(0.50f, new Color(0.55f, 0.62f, 0.72f)),
                Key(0.75f, new Color(0.62f, 0.32f, 0.28f)),
                Key(0.85f, new Color(0.08f, 0.07f, 0.16f)),
                Key(1.00f, new Color(0.05f, 0.07f, 0.14f)));

            _ambientEquator = MakeGradient(
                Key(0.00f, new Color(0.08f, 0.07f, 0.12f)),
                Key(0.25f, new Color(0.50f, 0.36f, 0.28f)),
                Key(0.50f, new Color(0.46f, 0.45f, 0.42f)),
                Key(0.75f, new Color(0.55f, 0.28f, 0.22f)),
                Key(0.85f, new Color(0.12f, 0.08f, 0.14f)),
                Key(1.00f, new Color(0.08f, 0.07f, 0.12f)));

            _ambientGround = MakeGradient(
                Key(0.00f, new Color(0.03f, 0.03f, 0.05f)),
                Key(0.25f, new Color(0.22f, 0.16f, 0.12f)),
                Key(0.50f, new Color(0.22f, 0.21f, 0.19f)),
                Key(0.75f, new Color(0.20f, 0.12f, 0.10f)),
                Key(1.00f, new Color(0.03f, 0.03f, 0.05f)));

            _fogColor = MakeGradient(
                Key(0.00f, new Color(0.05f, 0.06f, 0.12f)),
                Key(0.25f, new Color(0.72f, 0.48f, 0.38f)),
                Key(0.50f, new Color(0.70f, 0.76f, 0.82f)),
                Key(0.75f, new Color(0.55f, 0.28f, 0.32f)),
                Key(0.85f, new Color(0.10f, 0.07f, 0.16f)),
                Key(1.00f, new Color(0.05f, 0.06f, 0.12f)));

            _fogDensity = MakeCurve(
                Key(0.00f, 0.012f),
                Key(0.25f, 0.008f),
                Key(0.50f, 0.0035f),
                Key(0.75f, 0.009f),
                Key(0.85f, 0.014f),
                Key(1.00f, 0.012f));

            _skyTint = MakeGradient(
                Key(0.00f, new Color(0.18f, 0.22f, 0.42f)),
                Key(0.25f, new Color(0.85f, 0.48f, 0.38f)),
                Key(0.50f, new Color(0.50f, 0.52f, 0.55f)),
                Key(0.75f, new Color(0.92f, 0.42f, 0.38f)),
                Key(0.85f, new Color(0.22f, 0.16f, 0.38f)),
                Key(1.00f, new Color(0.18f, 0.22f, 0.42f)));

            _skyGround = MakeGradient(
                Key(0.00f, new Color(0.08f, 0.07f, 0.10f)),
                Key(0.25f, new Color(0.40f, 0.28f, 0.22f)),
                Key(0.50f, new Color(0.37f, 0.35f, 0.32f)),
                Key(0.75f, new Color(0.32f, 0.18f, 0.16f)),
                Key(1.00f, new Color(0.08f, 0.07f, 0.10f)));

            _skyExposure = MakeCurve(
                Key(0.00f, 0.35f),
                Key(0.25f, 0.95f),
                Key(0.50f, 1.25f),
                Key(0.75f, 0.85f),
                Key(0.85f, 0.40f),
                Key(1.00f, 0.35f));

            _atmosphere = MakeCurve(
                Key(0.00f, 0.55f),
                Key(0.25f, 1.15f),
                Key(0.50f, 0.95f),
                Key(0.75f, 1.25f),
                Key(1.00f, 0.55f));
        }

        private static Gradient MakeGradient(params GradientColorKey[] keys)
        {
            var g = new Gradient();
            var alphas = new[]
            {
                new GradientAlphaKey(1f, 0f),
                new GradientAlphaKey(1f, 1f)
            };
            g.SetKeys(keys, alphas);
            return g;
        }

        private static AnimationCurve MakeCurve(params Keyframe[] keys)
        {
            return new AnimationCurve(keys);
        }

        private static GradientColorKey Key(float t, Color c) => new GradientColorKey(c, t);

        private static Keyframe Key(float t, float v) => new Keyframe(t, v);
    }
}
