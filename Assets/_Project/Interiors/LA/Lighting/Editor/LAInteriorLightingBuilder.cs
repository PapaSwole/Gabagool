#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Gabagool.Interiors.LA.Lighting;

namespace Gabagool.Interiors.LA.Lighting.Editor
{
    /// <summary>
    /// Rebuilds committed lighting YAML from code so a licensed Editor can refresh
    /// volume profiles, probe rigs, and baked-light settings after import.
    /// </summary>
    public static class LAInteriorLightingBuilder
    {
        public const string Root = "Assets/_Project/Interiors/LA/Lighting";
        public const string CatalogPath = Root + "/Presets/LAInteriorLightingCatalog.asset";

        static readonly string[] Categories =
        {
            "Bank", "SyndicateBackroom", "Nightclub", "Bar", "Restaurant",
            "Retail", "Office", "Warehouse", "SupplyHub",
            "Casino", "Showroom", "Buffet", "WeddingChapel", "PawnShop"
        };

        [MenuItem("Tools/Gabagool/LA Interiors/Build Lighting Presets")]
        public static void Build()
        {
            EnsureFolders();
            var presets = new LAInteriorLightingPreset[Categories.Length];
            for (int i = 0; i < Categories.Length; i++)
            {
                presets[i] = BuildPreset(Categories[i]);
            }

            LAInteriorLightingCatalog catalog = LoadOrCreate<LAInteriorLightingCatalog>(CatalogPath);
            catalog.presets = presets;
            EditorUtility.SetDirty(catalog);

            BuildRig("S", new Vector3(6f, 3.6f, 8f), 2);
            BuildRig("M", new Vector3(10f, 3.6f, 14f), 3);
            BuildRig("L", new Vector3(16f, 7.2f, 24f), 4);
            BuildCasinoRig("S", new Vector3(6f, 3.6f, 8f), 4, 3);
            BuildCasinoRig("M", new Vector3(10f, 3.6f, 14f), 8, 4);
            BuildCasinoRig("L", new Vector3(16f, 3.6f, 24f), 12, 6);

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[LAInteriorLightingBuilder] Built lighting presets, catalog, and S/M/L probe rigs.");
        }

        [MenuItem("Tools/Gabagool/LA Interiors/Apply Lighting To Selected Kit")]
        public static void ApplyToSelection()
        {
            GameObject selected = Selection.activeGameObject;
            if (selected == null)
            {
                Debug.LogWarning("[LAInteriorLightingBuilder] Select a kit root first.");
                return;
            }

            LAInteriorLightingApplier applier = selected.GetComponent<LAInteriorLightingApplier>();
            if (applier == null)
                applier = Undo.AddComponent<LAInteriorLightingApplier>(selected);

            applier.Apply();
            EditorUtility.SetDirty(selected);
        }

        static void EnsureFolders()
        {
            CreateFolder("Assets/_Project/Interiors", "LA");
            CreateFolder("Assets/_Project/Interiors/LA", "Lighting");
            CreateFolder(Root, "Profiles");
            CreateFolder(Root, "Prefabs");
            CreateFolder(Root, "Settings");
            CreateFolder(Root, "Presets");
            CreateFolder(Root, "Runtime");
            CreateFolder(Root, "Editor");
            CreateFolder(Root, "Resources");
            CreateFolder(Root + "/Resources", "GabagoolLA");
        }

        static void CreateFolder(string parent, string name)
        {
            string path = parent + "/" + name;
            if (!AssetDatabase.IsValidFolder(path))
                AssetDatabase.CreateFolder(parent, name);
        }

        static LAInteriorLightingPreset BuildPreset(string category)
        {
            string profilePath = Root + "/Profiles/LA_Interior_" + category + ".asset";
            VolumeProfile profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(profilePath);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, profilePath);
            }

            TuneProfile(profile, category);
            EditorUtility.SetDirty(profile);

            string presetPath = Root + "/Presets/LA_Interior_" + category + "_Lighting.asset";
            LAInteriorLightingPreset preset = LoadOrCreate<LAInteriorLightingPreset>(presetPath);
            preset.categoryName = category;
            preset.volumeProfile = profile;
            ApplyCategoryTuning(preset, category);
            EditorUtility.SetDirty(preset);
            return preset;
        }

        static void TuneProfile(VolumeProfile profile, string category)
        {
            Tonemapping tone = GetOrAdd<Tonemapping>(profile);
            tone.active = true;
            tone.mode.Override(TonemappingMode.ACES);

            Bloom bloom = GetOrAdd<Bloom>(profile);
            bloom.active = true;
            bloom.threshold.Override(category == "Nightclub" || category == "Bar" ? 0.82f : 0.95f);
            bloom.intensity.Override(category == "Nightclub" ? 0.42f : category == "Bar" ? 0.32f : 0.18f);
            bloom.scatter.Override(0.7f);
            bloom.highQualityFiltering.Override(true);

            ColorAdjustments color = GetOrAdd<ColorAdjustments>(profile);
            color.active = true;
            color.postExposure.Override(ExposureFor(category));
            color.contrast.Override(ContrastFor(category));
            color.saturation.Override(SaturationFor(category));
            color.colorFilter.Override(FilterFor(category));

            WhiteBalance white = GetOrAdd<WhiteBalance>(profile);
            white.active = true;
            white.temperature.Override(TemperatureFor(category));
            white.tint.Override(0f);

            Vignette vignette = GetOrAdd<Vignette>(profile);
            vignette.active = true;
            vignette.intensity.Override(category == "SyndicateBackroom" || category == "Nightclub" ? 0.22f : 0.12f);
            vignette.smoothness.Override(0.4f);
        }

        static T GetOrAdd<T>(VolumeProfile profile) where T : VolumeComponent
        {
            if (!profile.TryGet(out T component))
                component = profile.Add<T>(true);
            return component;
        }

        static void ApplyCategoryTuning(LAInteriorLightingPreset preset, string category)
        {
            preset.bakedLightColor = FilterFor(category);
            preset.bakedLightIntensity = category == "Retail" || category == "Office" || category == "Bank" ? 1.55f : 1.25f;
            preset.bakedLightTemperature = 6500f + TemperatureFor(category) * 40f;
            preset.maxRealtimeLights = RealtimeCap(category);
            preset.reflectionIntensity = category == "Bank" || category == "Retail" || category == "Showroom" ? 1.05f : 0.9f;
            preset.probeSpacing = category == "Casino" ? 1.6f : 2f;
            preset.ceilingHeight = category == "Casino" ? 3.2f : 3.6f;
            preset.ambientSkyColor = FilterFor(category) * 0.45f;
            preset.ambientEquatorColor = FilterFor(category) * 0.32f;
            preset.ambientGroundColor = new Color(0.14f, 0.13f, 0.12f);
        }

        static float ExposureFor(string category)
        {
            switch (category)
            {
                case "Nightclub": return -0.12f;
                case "Casino": return -0.06f;
                case "SyndicateBackroom": return -0.08f;
                case "Warehouse":
                case "SupplyHub": return 0.02f;
                case "Retail":
                case "Office":
                case "Bank": return 0.12f;
                default: return 0.06f;
            }
        }

        static float ContrastFor(string category)
        {
            return category == "Nightclub" || category == "Casino" ? 12f : 8f;
        }

        static float SaturationFor(string category)
        {
            return category == "Nightclub" ? 16f : category == "Casino" || category == "Bar" ? 10f : 4f;
        }

        static Color FilterFor(string category)
        {
            switch (category)
            {
                case "Bank": return new Color(0.92f, 0.96f, 1f);
                case "SyndicateBackroom": return new Color(1f, 0.86f, 0.70f);
                case "Nightclub": return new Color(0.92f, 0.78f, 1f);
                case "Bar": return new Color(1f, 0.88f, 0.72f);
                case "Restaurant": return new Color(1f, 0.93f, 0.82f);
                case "Office": return new Color(0.94f, 0.97f, 1f);
                case "Warehouse": return new Color(0.90f, 0.93f, 0.96f);
                case "SupplyHub": return new Color(0.96f, 0.94f, 0.86f);
                case "Casino": return new Color(1f, 0.86f, 0.68f);
                case "Showroom": return new Color(1f, 0.94f, 0.86f);
                case "Buffet": return new Color(1f, 0.92f, 0.78f);
                case "WeddingChapel": return new Color(1f, 0.93f, 0.84f);
                case "PawnShop": return new Color(1f, 0.90f, 0.76f);
                default: return new Color(1f, 0.97f, 0.92f);
            }
        }

        static float TemperatureFor(string category)
        {
            switch (category)
            {
                case "Bank":
                case "Office": return -8f;
                case "Nightclub": return 6f;
                case "Bar":
                case "SyndicateBackroom": return 14f;
                case "Restaurant": return 10f;
                case "Casino": return 16f;
                case "Buffet":
                case "WeddingChapel": return 10f;
                case "PawnShop": return 8f;
                default: return 2f;
            }
        }

        static int RealtimeCap(string category)
        {
            switch (category)
            {
                case "Casino": return 6;
                case "Showroom":
                case "Nightclub": return 4;
                case "Bar":
                case "Buffet":
                case "WeddingChapel": return 3;
                default: return 2;
            }
        }

        static void BuildCasinoRig(string sizeId, Vector3 footprint, int bakedCount, int realtimeCap)
        {
            BuildRig("Casino_" + sizeId, footprint, realtimeCap, bakedCount, 2.9f);
        }

        static void BuildRig(string sizeId, Vector3 footprint, int realtimeCap)
        {
            int bakedCount = sizeId == "S" ? 2 : sizeId == "M" ? 4 : 6;
            BuildRig(sizeId, footprint, realtimeCap, bakedCount, Mathf.Min(3.3f, footprint.y - 0.3f));
        }

        static void BuildRig(string sizeId, Vector3 footprint, int realtimeCap, int bakedCount, float lightY)
        {
            string path = Root + "/Prefabs/LA_InteriorLightRig_" + sizeId + ".prefab";
            var root = new GameObject("LA_InteriorLightRig_" + sizeId);
            try
            {
                var applier = root.AddComponent<LAInteriorLightingApplier>();
                LAInteriorLightingCatalog catalog = AssetDatabase.LoadAssetAtPath<LAInteriorLightingCatalog>(CatalogPath);

                var volumeGo = new GameObject("CategoryVolume");
                volumeGo.transform.SetParent(root.transform, false);
                volumeGo.transform.localPosition = new Vector3(0f, footprint.y * 0.5f, footprint.z * 0.5f);
                var volume = volumeGo.AddComponent<Volume>();
                volume.isGlobal = false;
                volume.priority = 10f;
                volume.blendDistance = 0.75f;
                var box = volumeGo.AddComponent<BoxCollider>();
                box.isTrigger = true;
                box.size = footprint + new Vector3(0.4f, 0.4f, 0.4f);

                var probeGo = new GameObject("LightProbeGroup");
                probeGo.transform.SetParent(root.transform, false);
                var probes = probeGo.AddComponent<LightProbeGroup>();
                probes.probePositions = BuildProbeGrid(footprint);

                var reflectionGo = new GameObject("ReflectionProbe");
                reflectionGo.transform.SetParent(root.transform, false);
                reflectionGo.transform.localPosition = new Vector3(0f, footprint.y * 0.5f, footprint.z * 0.5f);
                var reflection = reflectionGo.AddComponent<ReflectionProbe>();
                reflection.mode = UnityEngine.Rendering.ReflectionProbeMode.Baked;
                reflection.size = footprint;
                reflection.boxProjection = true;
                reflection.resolution = sizeId.EndsWith("L") ? 256 : 128;
                reflection.intensity = 1f;

                bool casino = sizeId.StartsWith("Casino_");
                for (int i = 0; i < bakedCount; i++)
                {
                    var lightGo = new GameObject((casino ? "BakedPool_" : "BakedCeiling_") + i);
                    lightGo.transform.SetParent(root.transform, false);
                    float z = footprint.z * ((i + 1f) / (bakedCount + 1f));
                    float x = 0f;
                    if (casino)
                    {
                        int cols = sizeId.EndsWith("S") ? 2 : sizeId.EndsWith("M") ? 3 : 4;
                        int col = i % cols;
                        int row = i / cols;
                        int rows = Mathf.Max(1, (bakedCount + cols - 1) / cols);
                        x = ((col + 0.5f) / cols - 0.5f) * (footprint.x - 1.2f);
                        z = 0.8f + (footprint.z - 1.6f) * ((row + 0.5f) / rows);
                    }

                    lightGo.transform.localPosition = new Vector3(x, lightY, z);
                    Light light = lightGo.AddComponent<Light>();
                    light.type = LightType.Point;
                    light.lightmapBakeType = LightmapBakeType.Baked;
                    light.range = casino ? 4.2f : sizeId.EndsWith("S") ? 6f : 8f;
                    light.intensity = casino ? 1.85f : 1.4f;
                    light.shadows = LightShadows.Soft;
                    lightGo.isStatic = true;
                }

                var fillGo = new GameObject("RealtimeFill");
                fillGo.transform.SetParent(root.transform, false);
                fillGo.transform.localPosition = new Vector3(0f, 2.4f, footprint.z * 0.35f);
                Light fill = fillGo.AddComponent<Light>();
                fill.type = LightType.Point;
                fill.lightmapBakeType = LightmapBakeType.Mixed;
                fill.range = 7f;
                fill.intensity = 0.85f;
                fill.shadows = LightShadows.Soft;

                SerializedObject so = new SerializedObject(applier);
                so.FindProperty("catalog").objectReferenceValue = catalog;
                so.FindProperty("volume").objectReferenceValue = volume;
                so.FindProperty("reflectionProbe").objectReferenceValue = reflection;
                so.FindProperty("maxRealtimeLights").intValue = realtimeCap;
                so.ApplyModifiedPropertiesWithoutUndo();

                PrefabUtility.SaveAsPrefabAsset(root, path);
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        static Vector3[] BuildProbeGrid(Vector3 footprint)
        {
            var positions = new System.Collections.Generic.List<Vector3>();
            float spacing = 2f;
            int nx = Mathf.Max(2, Mathf.RoundToInt(footprint.x / spacing) + 1);
            int nz = Mathf.Max(2, Mathf.RoundToInt(footprint.z / spacing) + 1);
            float[] heights = footprint.y > 4f ? new[] { 1.2f, 2.6f, 5.2f } : new[] { 1.2f, 2.6f };
            for (int iz = 0; iz < nz; iz++)
            {
                float z = Mathf.Lerp(0.6f, footprint.z - 0.6f, nz == 1 ? 0.5f : iz / (float)(nz - 1));
                for (int ix = 0; ix < nx; ix++)
                {
                    float x = Mathf.Lerp(-footprint.x * 0.5f + 0.6f, footprint.x * 0.5f - 0.6f, nx == 1 ? 0.5f : ix / (float)(nx - 1));
                    for (int iy = 0; iy < heights.Length; iy++)
                        positions.Add(new Vector3(x, heights[iy], z));
                }
            }

            return positions.ToArray();
        }

        static T LoadOrCreate<T>(string path) where T : ScriptableObject
        {
            T asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset != null)
                return asset;

            asset = ScriptableObject.CreateInstance<T>();
            string dir = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir) && !Directory.Exists(dir))
                Directory.CreateDirectory(dir);
            AssetDatabase.CreateAsset(asset, path);
            return asset;
        }
    }
}
#endif
