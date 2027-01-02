using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Gabagool.World;

namespace Gabagool.City
{
    /// <summary>
    /// Golden-hour look for the Las Vegas city: low warm sun, cool sky fill,
    /// desert dust haze, ACES, and bloom for glass and neon.
    /// Runs after <c>DayNightLightingController</c> so night lighting stays intact.
    /// </summary>
    [DefaultExecutionOrder(80)]
    public sealed class FabioBot19GoldenHourLighting : MonoBehaviour
    {
        public const string ProfileAssetPath = "Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset";
        public const float DefaultGoldenHour = 18f;
        public const float EveningStartHour = 16.25f;
        public const float EveningEndHour = 19f;
        public const float MorningStartHour = 5.75f;
        public const float MorningEndHour = 8f;

        [SerializeField] private VolumeProfile profile;
        [SerializeField] private float sunPitch = 14f;
        [SerializeField] private float eveningYaw = -32f;
        [SerializeField] private float morningYaw = 148f;
        [SerializeField] private float sunIntensity = 2.05f;
        [SerializeField] private float sunTemperature = 3400f;
        [SerializeField] private float fogDensity = 0.0024f;

        private Volume _volume;
        private Volume _sceneVolume;
        private VolumeProfile _runtimeProfile;
        private Bloom _bloom;
        private ColorAdjustments _color;
        private WhiteBalance _whiteBalance;
        private SplitToning _splitToning;
        private Light _sun;
        private Material _skyboxInstance;
        private bool _ownsSkybox;
        private bool _ownsRuntimeProfile;

        private void Awake()
        {
            EnsureVolume();
            ResolveSun();
            EnsureSkyboxInstance();
        }

        private void OnEnable()
        {
            Apply();
        }

        private void LateUpdate()
        {
            Apply();
        }

        private void OnDestroy()
        {
            if (_ownsRuntimeProfile && _runtimeProfile != null)
                Destroy(_runtimeProfile);
            if (_ownsSkybox && _skyboxInstance != null)
                Destroy(_skyboxInstance);
        }

        public void EnsureVolume()
        {
            if (_volume != null)
                return;

            _sceneVolume = FindSceneGoldenVolume();
            if (_sceneVolume != null)
            {
                _volume = _sceneVolume;
                _volume.isGlobal = true;
                _volume.priority = 8f;
                _volume.weight = 1f;
                if (_volume.profile != null)
                {
                    _runtimeProfile = _volume.profile;
                    CacheOverrides();
                    EnableMainCameraPostProcessing();
                    return;
                }
            }

            _volume = GetComponent<Volume>();
            if (_volume == null)
                _volume = gameObject.AddComponent<Volume>();

            _volume.isGlobal = true;
            _volume.priority = 8f;
            _volume.weight = 1f;

            VolumeProfile source = profile;
            if (source != null)
                _runtimeProfile = Instantiate(source);
            else
                _runtimeProfile = CreateRuntimeProfile();
            _ownsRuntimeProfile = true;

            _runtimeProfile.name = "FabioBot19_GoldenHourProfile (Runtime)";
            _volume.profile = _runtimeProfile;
            CacheOverrides();
            EnableMainCameraPostProcessing();
        }

        public static VolumeProfile CreateRuntimeProfile()
        {
            var created = ScriptableObject.CreateInstance<VolumeProfile>();
            created.name = "FabioBot19_GoldenHourProfile";

            var tone = created.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.ACES);

            var bloom = created.Add<Bloom>(true);
            bloom.threshold.Override(0.95f);
            bloom.intensity.Override(0.28f);
            bloom.scatter.Override(0.72f);
            bloom.highQualityFiltering.Override(true);
            bloom.tint.Override(new Color(1f, 0.96f, 0.88f));
            bloom.clamp.Override(65472f);

            var color = created.Add<ColorAdjustments>(true);
            color.postExposure.Override(0.08f);
            color.contrast.Override(10f);
            color.saturation.Override(8f);
            color.colorFilter.Override(new Color(1f, 0.94f, 0.86f));

            var whiteBalance = created.Add<WhiteBalance>(true);
            whiteBalance.temperature.Override(10f);
            whiteBalance.tint.Override(-2f);

            var split = created.Add<SplitToning>(true);
            split.shadows.Override(new Color(0.42f, 0.48f, 0.62f));
            split.highlights.Override(new Color(0.58f, 0.52f, 0.40f));
            split.balance.Override(-8f);

            var vignette = created.Add<Vignette>(true);
            vignette.intensity.Override(0.14f);
            vignette.smoothness.Override(0.38f);
            vignette.color.Override(new Color(0.08f, 0.07f, 0.10f));

            return created;
        }

        public static float GoldenHourFactor(float hours)
        {
            hours = RepeatHours(hours);
            float evening = WindowFactor(hours, EveningStartHour, DefaultGoldenHour, EveningEndHour);
            float morning = WindowFactor(hours, MorningStartHour, 6.75f, MorningEndHour);
            return Mathf.Max(evening, morning);
        }

        public static bool IsNightHour(float hours)
        {
            hours = RepeatHours(hours);
            return hours >= 19f || hours < 6f;
        }

        private void Apply()
        {
            float hours;
            bool hasClock = TryReadClock(out hours);
            bool night = hasClock && IsNightHour(hours);
            float golden = hasClock ? GoldenHourFactor(hours) : 1f;

            ApplyVolume(golden, night, hasClock);

            if (night)
            {
                Gabagool.Art.CC0.Cc0GoldenHourHdri.RestoreNightSky();
                return;
            }

            if (!hasClock || golden > 0.001f)
                ApplyGoldenLighting(hasClock ? golden : 1f, hours, hasClock);
            else
                ApplyDayHaze();

            Gabagool.Art.CC0.Cc0GoldenHourHdri.ApplyGoldenSky(hasClock ? golden : 1f);
        }

        private void ApplyVolume(float golden, bool night, bool hasClock)
        {
            if (_volume == null)
                EnsureVolume();

            if (night)
            {
                // VegasNightVolume owns night bloom/ACES at priority 20.
                SetGoldenVolumeWeight(0f);
                return;
            }

            SetGoldenVolumeWeight(1f);
            float bloom = hasClock ? Mathf.Lerp(0.18f, 0.28f, golden) : 0.28f;
            float warmth = hasClock ? Mathf.Lerp(0.35f, 1f, golden) : 1f;

            if (_bloom != null)
            {
                _bloom.intensity.Override(bloom);
                _bloom.threshold.Override(Mathf.Lerp(1.05f, 0.95f, golden));
            }

            if (_color != null)
            {
                _color.postExposure.Override(Mathf.Lerp(0.04f, 0.08f, warmth));
                _color.saturation.Override(Mathf.Lerp(6f, 8f, warmth));
                _color.colorFilter.Override(Color.Lerp(new Color(1f, 0.98f, 0.95f), new Color(1f, 0.94f, 0.86f), warmth));
            }

            if (_whiteBalance != null)
                _whiteBalance.temperature.Override(Mathf.Lerp(2f, 10f, warmth));

            if (_splitToning != null)
            {
                _splitToning.shadows.Override(Color.Lerp(new Color(0.48f, 0.50f, 0.54f), new Color(0.42f, 0.48f, 0.62f), warmth));
                _splitToning.highlights.Override(Color.Lerp(new Color(0.52f, 0.51f, 0.48f), new Color(0.58f, 0.52f, 0.40f), warmth));
            }
        }

        private void ApplyGoldenLighting(float golden, float hours, bool hasClock)
        {
            ResolveSun();
            bool morning = hasClock && hours >= MorningStartHour && hours < MorningEndHour;
            float yaw = morning ? morningYaw : eveningYaw;

            if (_sun != null)
            {
                Quaternion goldenRot = Quaternion.Euler(sunPitch, yaw, 0f);
                _sun.transform.rotation = Quaternion.Slerp(_sun.transform.rotation, goldenRot, golden);
                _sun.useColorTemperature = true;
                _sun.colorTemperature = Mathf.Lerp(_sun.colorTemperature, sunTemperature, golden);
                _sun.color = Color.Lerp(_sun.color, new Color(1f, 0.78f, 0.52f), golden);
                _sun.intensity = Mathf.Lerp(_sun.intensity, sunIntensity, golden);
                _sun.shadows = LightShadows.Soft;
                _sun.shadowStrength = 0.92f;
                _sun.shadowBias = 0.04f;
                _sun.shadowNormalBias = 0.32f;
                RenderSettings.sun = _sun;
            }

            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = Color.Lerp(RenderSettings.ambientSkyColor, new Color(0.38f, 0.52f, 0.78f), golden);
            RenderSettings.ambientEquatorColor = Color.Lerp(RenderSettings.ambientEquatorColor, new Color(0.55f, 0.48f, 0.42f), golden);
            RenderSettings.ambientGroundColor = Color.Lerp(RenderSettings.ambientGroundColor, new Color(0.22f, 0.16f, 0.12f), golden);
            RenderSettings.ambientIntensity = Mathf.Lerp(RenderSettings.ambientIntensity, 1.05f, golden);

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogColor = Color.Lerp(RenderSettings.fogColor, new Color(0.72f, 0.64f, 0.54f), golden);
            RenderSettings.fogDensity = Mathf.Lerp(RenderSettings.fogDensity, fogDensity, golden);

            BindSkybox();
            ApplySkybox(golden);
        }

        private void ApplyDayHaze()
        {
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            if (RenderSettings.fogDensity < 0.0012f)
                RenderSettings.fogDensity = 0.0016f;
        }

        private void ApplySkybox(float golden)
        {
            if (_skyboxInstance == null)
                return;

            if (_skyboxInstance.HasProperty("_SkyTint"))
                _skyboxInstance.SetColor("_SkyTint", Color.Lerp(_skyboxInstance.GetColor("_SkyTint"), new Color(0.55f, 0.62f, 0.82f), golden));
            if (_skyboxInstance.HasProperty("_GroundColor"))
                _skyboxInstance.SetColor("_GroundColor", Color.Lerp(_skyboxInstance.GetColor("_GroundColor"), new Color(0.42f, 0.32f, 0.24f), golden));
            if (_skyboxInstance.HasProperty("_Exposure"))
                _skyboxInstance.SetFloat("_Exposure", Mathf.Lerp(_skyboxInstance.GetFloat("_Exposure"), 1.05f, golden));
            if (_skyboxInstance.HasProperty("_AtmosphereThickness"))
                _skyboxInstance.SetFloat("_AtmosphereThickness", Mathf.Lerp(_skyboxInstance.GetFloat("_AtmosphereThickness"), 1.2f, golden));
            if (_skyboxInstance.HasProperty("_Tint"))
                _skyboxInstance.SetColor("_Tint", Color.Lerp(_skyboxInstance.GetColor("_Tint"), new Color(0.78f, 0.62f, 0.48f), golden));
        }

        private void CacheOverrides()
        {
            if (_runtimeProfile == null)
                return;
            _runtimeProfile.TryGet(out _bloom);
            _runtimeProfile.TryGet(out _color);
            _runtimeProfile.TryGet(out _whiteBalance);
            _runtimeProfile.TryGet(out _splitToning);
        }

        private void SetGoldenVolumeWeight(float weight)
        {
            if (_volume != null)
                _volume.weight = weight;
            if (_sceneVolume != null && _sceneVolume != _volume)
                _sceneVolume.weight = weight;
        }

        private static Volume FindSceneGoldenVolume()
        {
            Volume[] volumes = FindObjectsByType<Volume>(FindObjectsSortMode.None);
            for (int i = 0; i < volumes.Length; i++)
            {
                Volume volume = volumes[i];
                if (volume == null || !volume.isGlobal)
                    continue;
                VolumeProfile shared = volume.sharedProfile;
                if (shared != null && (shared.name.Contains("GoldenHour") || shared.name.Contains("FabioBot19")))
                    return volume;
            }

            return null;
        }

        private void ResolveSun()
        {
            if (_sun != null)
                return;

            Light[] lights = FindObjectsByType<Light>(FindObjectsSortMode.None);
            for (int i = 0; i < lights.Length; i++)
            {
                if (lights[i] != null && lights[i].type == LightType.Directional)
                {
                    _sun = lights[i];
                    return;
                }
            }
        }

        private void EnsureSkyboxInstance()
        {
            BindSkybox();
        }

        private void BindSkybox()
        {
            Material source = RenderSettings.skybox;
            if (source == null)
                return;
            if (_skyboxInstance == source)
                return;
            if (source.name.Contains("TimeOfDay") || source.name.Contains("FabioBot19"))
            {
                _skyboxInstance = source;
                _ownsSkybox = false;
                return;
            }

            _skyboxInstance = new Material(source) { name = source.name + " (FabioBot19)" };
            RenderSettings.skybox = _skyboxInstance;
            _ownsSkybox = true;
        }

        private static bool TryReadClock(out float hours)
        {
            hours = DefaultGoldenHour;
            if (TimeOfDayManager.Instance == null)
                return false;
            hours = TimeOfDayManager.Instance.TimeOfDayHours;
            return true;
        }

        private static float WindowFactor(float hours, float start, float peak, float end)
        {
            if (hours < start || hours > end)
                return 0f;
            if (hours <= peak)
                return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(start, peak, hours));
            return Mathf.SmoothStep(1f, 0f, Mathf.InverseLerp(peak, end, hours));
        }

        private static float RepeatHours(float hours)
        {
            hours %= 24f;
            if (hours < 0f)
                hours += 24f;
            return hours;
        }

        private static void EnableMainCameraPostProcessing()
        {
            Camera cam = Camera.main;
            if (cam == null)
                return;

            var data = cam.GetComponent<UniversalAdditionalCameraData>();
            if (data == null)
                data = cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
            data.renderPostProcessing = true;
        }
    }
}
