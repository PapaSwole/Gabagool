using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Gabagool.World;

namespace Gabagool.Editor
{
    /// <summary>
    /// Writes the suggested URP Volume profile for night neon bloom.
    /// Runtime play still works without this asset: VegasNightVolume builds the
    /// same profile in memory.
    /// </summary>
    public static class VegasNightVolumeProfileMenu
    {
        [MenuItem("Gabagool/Create Vegas Night Volume Profile")]
        public static void CreateProfileMenu()
        {
            VolumeProfile profile = CreateOrUpdateAsset();
            Selection.activeObject = profile;
            EditorGUIUtility.PingObject(profile);
            EditorUtility.DisplayDialog(
                "Gabagool Volume",
                "Wrote " + VegasNightVolume.ProfileAssetPath + ".\n\n" +
                "Suggested night values:\n" +
                "• Bloom threshold 0.85, scatter 0.72, intensity ~0.9\n" +
                "• ACES tonemapping\n" +
                "• Mild saturation / vignette\n\n" +
                "Assign it to a global Volume, or leave VegasNightVolume to drive bloom from the clock.",
                "OK");
        }

        public static VolumeProfile CreateOrUpdateAsset()
        {
            const string folder = "Assets/_Project/Settings";
            if (!AssetDatabase.IsValidFolder("Assets/_Project"))
                AssetDatabase.CreateFolder("Assets", "_Project");
            if (!AssetDatabase.IsValidFolder(folder))
                AssetDatabase.CreateFolder("Assets/_Project", "Settings");

            string path = VegasNightVolume.ProfileAssetPath;
            VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, path);
            }

            Configure(profile);
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Gabagool] Vegas night Volume profile ready at " + path);
            return profile;
        }

        public static void Configure(VolumeProfile profile)
        {
            if (profile == null) return;

            Bloom bloom = GetOrAdd<Bloom>(profile);
            bloom.active = true;
            bloom.threshold.Override(0.85f);
            bloom.intensity.Override(0.9f);
            bloom.scatter.Override(0.72f);
            bloom.highQualityFiltering.Override(true);
            bloom.clamp.Override(65472f);
            bloom.tint.Override(Color.white);

            Tonemapping tone = GetOrAdd<Tonemapping>(profile);
            tone.active = true;
            tone.mode.Override(TonemappingMode.ACES);

            ColorAdjustments color = GetOrAdd<ColorAdjustments>(profile);
            color.active = true;
            color.saturation.Override(14f);
            color.contrast.Override(8f);
            color.postExposure.Override(-0.1f);
            color.colorFilter.Override(new Color(1f, 0.96f, 1.02f));

            Vignette vignette = GetOrAdd<Vignette>(profile);
            vignette.active = true;
            vignette.intensity.Override(0.22f);
            vignette.smoothness.Override(0.4f);
            vignette.color.Override(new Color(0.05f, 0.02f, 0.08f));
        }

        private static T GetOrAdd<T>(VolumeProfile profile) where T : VolumeComponent
        {
            if (!profile.TryGet(out T component))
            {
                component = profile.Add<T>(true);
                AssetDatabase.AddObjectToAsset(component, profile);
            }
            return component;
        }
    }
}
