using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Gabagool.World;

namespace Gabagool.City
{
    /// <summary>
    /// Day, golden-hour, and night URP look for the Vegas valley.
    /// HDRI sky, ACES, neon bloom, desert haze, SSAO-friendly grading.
    /// </summary>
    [DefaultExecutionOrder(90)]
    public sealed class VegasLightingRig : MonoBehaviour
    {
        public const float NightStartHour = 19f;
        public const float NightEndHour = 6f;

        private Volume _dayVolume;
        private Volume _nightVolume;
        private VolumeProfile _dayProfile;
        private VolumeProfile _nightProfile;
        private Bloom _dayBloom;
        private Bloom _nightBloom;
        private Light _sun;
        private Material _daySky;
        private Material _nightSky;
        private Material _goldenSky;
        private Texture _dayHdri;
        private Texture _nightHdri;
        private Texture _goldenHdri;
        private float _nextGiUpdate;

        private void Awake()
        {
            LoadHdri();
            BuildSkies();
            BuildVolumes();
            ResolveSun();
            EnableCameraPost();
        }

        private void LateUpdate()
        {
            float hours = ReadHours();
            float night = NightFactor(hours);
            float golden = GoldenFactor(hours);
            ApplyPreset(hours, night, golden);
        }

        private void OnDestroy()
        {
            if (_dayProfile != null)
                Destroy(_dayProfile);
            if (_nightProfile != null)
                Destroy(_nightProfile);
            if (_daySky != null)
                Destroy(_daySky);
            if (_nightSky != null)
                Destroy(_nightSky);
            if (_goldenSky != null)
                Destroy(_goldenSky);
        }

        private void ApplyPreset(float hours, float night, float golden)
        {
            if (_dayVolume != null)
                _dayVolume.weight = 1f - night;
            if (_nightVolume != null)
                _nightVolume.weight = night;

            if (_dayBloom != null)
                _dayBloom.intensity.Override(Mathf.Lerp(0.16f, 0.28f, golden));
            if (_nightBloom != null)
            {
                _nightBloom.intensity.Override(Mathf.Lerp(0.55f, 0.95f, night));
                _nightBloom.threshold.Override(Mathf.Lerp(0.78f, 0.62f, night));
            }

            ApplySun(hours, night, golden);
            ApplySky(night, golden);
            ApplyHaze(night, golden);
        }

        private void ApplySun(float hours, float night, float golden)
        {
            ResolveSun();
            if (_sun == null)
                return;

            float pitch = night > 0.5f ? -18f : Mathf.Lerp(62f, 14f, golden);
            float yaw = hours >= 12f ? -32f : 148f;
            _sun.transform.rotation = Quaternion.Euler(pitch, yaw, 0f);
            _sun.useColorTemperature = true;
            _sun.colorTemperature = night > 0.5f ? 7200f : Mathf.Lerp(5600f, 3400f, golden);
            _sun.intensity = night > 0.5f ? 0.16f : Mathf.Lerp(1.85f, 2.05f, golden);
            _sun.shadows = LightShadows.Soft;
            _sun.shadowStrength = night > 0.5f ? 0.55f : 0.92f;
            _sun.shadowBias = 0.04f;
            _sun.shadowNormalBias = 0.32f;
            RenderSettings.sun = _sun;
        }

        private void ApplySky(float night, float golden)
        {
            Material sky = _daySky;
            float exposure = 1.08f;
            Color tint = new Color(1f, 0.98f, 0.94f);
            if (night > 0.55f && _nightSky != null)
            {
                sky = _nightSky;
                exposure = 0.72f;
                tint = new Color(0.72f, 0.78f, 1f);
            }
            else if (golden > 0.2f && _goldenSky != null)
            {
                sky = _goldenSky;
                exposure = Mathf.Lerp(1.05f, 1.12f, golden);
                tint = Color.Lerp(new Color(1f, 0.96f, 0.90f), new Color(1f, 0.88f, 0.74f), golden);
            }

            if (sky == null)
                return;

            if (sky.HasProperty("_Exposure"))
                sky.SetFloat("_Exposure", exposure);
            if (sky.HasProperty("_Tint"))
                sky.SetColor("_Tint", tint);

            if (RenderSettings.skybox != sky)
            {
                RenderSettings.skybox = sky;
                RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
            }

            if (Time.unscaledTime >= _nextGiUpdate)
            {
                DynamicGI.UpdateEnvironment();
                _nextGiUpdate = Time.unscaledTime + 2.5f;
            }
        }

        private void ApplyHaze(float night, float golden)
        {
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            if (night > 0.55f)
            {
                RenderSettings.fogColor = new Color(0.08f, 0.09f, 0.14f);
                RenderSettings.fogDensity = 0.0018f;
                RenderSettings.ambientMode = AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = new Color(0.10f, 0.12f, 0.22f);
                RenderSettings.ambientEquatorColor = new Color(0.16f, 0.12f, 0.14f);
                RenderSettings.ambientGroundColor = new Color(0.04f, 0.03f, 0.04f);
                RenderSettings.ambientIntensity = 0.85f;
            }
            else
            {
                RenderSettings.fogColor = Color.Lerp(new Color(0.76f, 0.70f, 0.60f), new Color(0.72f, 0.64f, 0.54f), golden);
                RenderSettings.fogDensity = Mathf.Lerp(0.00115f, 0.0024f, golden);
                RenderSettings.ambientMode = AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = Color.Lerp(new Color(0.46f, 0.62f, 0.88f), new Color(0.38f, 0.52f, 0.78f), golden);
                RenderSettings.ambientEquatorColor = Color.Lerp(new Color(0.62f, 0.56f, 0.46f), new Color(0.55f, 0.48f, 0.42f), golden);
                RenderSettings.ambientGroundColor = new Color(0.24f, 0.18f, 0.12f);
                RenderSettings.ambientIntensity = 1.05f;
            }
        }

        private void BuildVolumes()
        {
            _dayProfile = CreateDayProfile();
            _nightProfile = CreateNightProfile();
            _dayVolume = CreateVolume("VegasDayVolume", _dayProfile, 24f);
            _nightVolume = CreateVolume("VegasNightVolume_Bot18", _nightProfile, 26f);
            _dayProfile.TryGet(out _dayBloom);
            _nightProfile.TryGet(out _nightBloom);
        }

        private Volume CreateVolume(string name, VolumeProfile profile, float priority)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            Volume volume = go.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = priority;
            volume.weight = 1f;
            volume.profile = profile;
            return volume;
        }

        public static VolumeProfile CreateDayProfile()
        {
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            profile.name = "Vegas_DayProfile";
            var tone = profile.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.ACES);
            var bloom = profile.Add<Bloom>(true);
            bloom.threshold.Override(1.05f);
            bloom.intensity.Override(0.16f);
            bloom.scatter.Override(0.68f);
            bloom.highQualityFiltering.Override(true);
            var color = profile.Add<ColorAdjustments>(true);
            color.postExposure.Override(0.12f);
            color.contrast.Override(8f);
            color.saturation.Override(6f);
            color.colorFilter.Override(new Color(1f, 0.96f, 0.88f));
            var wb = profile.Add<WhiteBalance>(true);
            wb.temperature.Override(8f);
            var split = profile.Add<SplitToning>(true);
            split.shadows.Override(new Color(0.42f, 0.48f, 0.62f));
            split.highlights.Override(new Color(0.62f, 0.54f, 0.40f));
            return profile;
        }

        public static VolumeProfile CreateNightProfile()
        {
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            profile.name = "Vegas_NightProfile";
            var tone = profile.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.ACES);
            var bloom = profile.Add<Bloom>(true);
            bloom.threshold.Override(0.62f);
            bloom.intensity.Override(0.95f);
            bloom.scatter.Override(0.78f);
            bloom.highQualityFiltering.Override(true);
            bloom.tint.Override(new Color(1f, 0.92f, 0.82f));
            var color = profile.Add<ColorAdjustments>(true);
            color.postExposure.Override(-0.18f);
            color.contrast.Override(14f);
            color.saturation.Override(14f);
            color.colorFilter.Override(new Color(0.78f, 0.82f, 1f));
            var wb = profile.Add<WhiteBalance>(true);
            wb.temperature.Override(-10f);
            var vignette = profile.Add<Vignette>(true);
            vignette.intensity.Override(0.26f);
            vignette.smoothness.Override(0.34f);
            return profile;
        }

        private void LoadHdri()
        {
            _dayHdri = Resources.Load<Texture>("VegasLighting/syferfontein_1d_clear_puresky_2k");
            _nightHdri = Resources.Load<Texture>("VegasLighting/qwantani_night_puresky_2k");
            _goldenHdri = Resources.Load<Texture>("VegasLighting/qwantani_sunset_puresky_2k");
        }

        private void BuildSkies()
        {
            Shader shader = Shader.Find("Gabagool/Panoramic Skybox");
            if (shader == null)
                shader = Shader.Find("Skybox/Panoramic");
            if (shader == null)
                return;

            _daySky = MakeSky(shader, "Vegas_DaySky", _dayHdri, 1.08f, Color.white);
            _nightSky = MakeSky(shader, "Vegas_NightSky", _nightHdri, 0.72f, new Color(0.75f, 0.80f, 1f));
            _goldenSky = MakeSky(shader, "Vegas_GoldenSky", _goldenHdri != null ? _goldenHdri : _dayHdri, 1.05f, new Color(1f, 0.92f, 0.82f));
        }

        private static Material MakeSky(Shader shader, string name, Texture hdri, float exposure, Color tint)
        {
            var mat = new Material(shader) { name = name };
            if (hdri != null && mat.HasProperty("_Tex"))
                mat.SetTexture("_Tex", hdri);
            if (mat.HasProperty("_MainTex") && hdri != null)
                mat.SetTexture("_MainTex", hdri);
            if (mat.HasProperty("_Exposure"))
                mat.SetFloat("_Exposure", exposure);
            if (mat.HasProperty("_Tint"))
                mat.SetColor("_Tint", tint);
            return mat;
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

        private static void EnableCameraPost()
        {
            Camera cam = Camera.main;
            if (cam == null)
                return;
            var data = cam.GetComponent<UniversalAdditionalCameraData>();
            if (data == null)
                data = cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
            data.renderPostProcessing = true;
        }

        private static float ReadHours()
        {
            if (TimeOfDayManager.Instance != null)
                return TimeOfDayManager.Instance.TimeOfDayHours;
            return 18f;
        }

        public static float NightFactor(float hours)
        {
            hours = RepeatHours(hours);
            if (hours >= NightStartHour || hours < NightEndHour)
                return 1f;
            if (hours >= 18f && hours < NightStartHour)
                return Mathf.InverseLerp(18f, NightStartHour, hours);
            if (hours >= NightEndHour && hours < 7f)
                return 1f - Mathf.InverseLerp(NightEndHour, 7f, hours);
            return 0f;
        }

        public static float GoldenFactor(float hours)
        {
            hours = RepeatHours(hours);
            if (hours >= 16.25f && hours <= 19f)
            {
                if (hours <= 18f)
                    return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(16.25f, 18f, hours));
                return Mathf.SmoothStep(1f, 0f, Mathf.InverseLerp(18f, 19f, hours));
            }

            return 0f;
        }

        private static float RepeatHours(float hours)
        {
            hours %= 24f;
            if (hours < 0f)
                hours += 24f;
            return hours;
        }
    }
}
