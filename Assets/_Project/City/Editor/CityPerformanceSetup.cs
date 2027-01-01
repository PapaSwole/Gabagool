#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Gabagool.City;

/// <summary>
/// Editor menus that install streaming, apply import/render budgets, and keep
/// regenerated city content on the same performance settings.
/// </summary>
public static class CityPerformanceSetup
{
    const string PcRpPath = "Assets/Settings/PC_RPAsset.asset";
    const string MobileRpPath = "Assets/Settings/Mobile_RPAsset.asset";
    const string PcRendererPath = "Assets/Settings/PC_Renderer.asset";
    const string MobileRendererPath = "Assets/Settings/Mobile_Renderer.asset";
    const string BootstrapPath = "Assets/_Project/City/City_Bootstrap.unity";

    [MenuItem("Tools/Gabagool/Performance/Install Streamer In Open Scene")]
    public static void InstallStreamerInOpenScene()
    {
        CityCellStreamer existing = Object.FindAnyObjectByType<CityCellStreamer>();
        if (existing != null)
        {
            Selection.activeObject = existing.gameObject;
            EditorUtility.DisplayDialog("Gabagool Performance", "CityCellStreamer is already in the open scene(s).", "OK");
            return;
        }

        var go = new GameObject("CityPerformance");
        go.AddComponent<CityCellStreamer>();
        go.AddComponent<CityRenderBudget>();
        Undo.RegisterCreatedObjectUndo(go, "Install City Streamer");
        Selection.activeObject = go;
        EditorSceneManager.MarkAllScenesDirty();
        EditorUtility.DisplayDialog(
            "Gabagool Performance",
            "Added CityPerformance with CityCellStreamer and CityRenderBudget.\n\n" +
            "Play the scene. Nearby cells load additively. Do not also additive-open every cell scene.\n" +
            "See Assets/_Project/PERFORMANCE.md.",
            "OK");
    }

    [MenuItem("Tools/Gabagool/Performance/Install Streamer In City_Bootstrap")]
    public static void InstallStreamerInBootstrap()
    {
        var scene = EditorSceneManager.OpenScene(BootstrapPath, OpenSceneMode.Single);
        InstallStreamerInOpenScene();
        EditorSceneManager.SaveScene(scene);
    }

    [MenuItem("Tools/Gabagool/Performance/Add City Scenes To Build Settings")]
    public static void AddCityScenesToBuildSettings()
    {
        int added = AddCityScenesToBuildSettingsSilent();
        EditorUtility.DisplayDialog("Gabagool Performance", "Build Settings now include city scenes. Added " + added + " new entries.", "OK");
    }

    public static int AddCityScenesToBuildSettingsSilent()
    {
        var scenes = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
        var known = new HashSet<string>();
        for (int i = 0; i < scenes.Count; i++)
            known.Add(scenes[i].path);

        int added = 0;
        foreach (string path in EnumerateCityScenePaths())
        {
            if (!known.Add(path))
                continue;
            scenes.Add(new EditorBuildSettingsScene(path, true));
            added++;
        }

        EditorBuildSettings.scenes = scenes.ToArray();
        return added;
    }

    [MenuItem("Tools/Gabagool/Performance/Apply All Performance Settings")]
    public static void ApplyAll()
    {
        CityStreamingCatalogBuilder.Rebuild();
        int scenes = AddCityScenesToBuildSettingsSilent();
        int materials = EnableGpuInstancingOnSharedMaterials();
        int textures = ApplyTextureImportBudgets();
        int audio = ApplyAudioImportBudgets();
        int meshes = DisableMeshReadWrite();
        int batched = ApplyStaticBatchingFlags();
        ApplyUrpBudgets();
        ApplyQualityStreaming();
        EnsureCityLayers();
        AssetDatabase.SaveAssets();
        EditorUtility.DisplayDialog(
            "Gabagool Performance",
            "Catalog rebuilt.\n" +
            "Build scenes added: " + scenes + "\n" +
            "Materials instanced: " + materials + "\n" +
            "Textures updated: " + textures + "\n" +
            "Audio clips updated: " + audio + "\n" +
            "Meshes read/write off: " + meshes + "\n" +
            "Prefabs given Batching Static: " + batched + "\n" +
            "URP / quality / layers applied.",
            "OK");
    }

    [MenuItem("Tools/Gabagool/Performance/Apply URP And Quality Budgets")]
    public static void ApplyUrpAndQualityMenu()
    {
        ApplyUrpBudgets();
        ApplyQualityStreaming();
        EnsureCityLayers();
        AssetDatabase.SaveAssets();
        EditorUtility.DisplayDialog("Gabagool Performance", "URP, quality streaming, and city layers applied.", "OK");
    }

    [MenuItem("Tools/Gabagool/Performance/Quality/Potato")]
    public static void ApplyPotato() { CityQualityPresets.Apply(CityQualityTier.Potato); }

    [MenuItem("Tools/Gabagool/Performance/Quality/Low")]
    public static void ApplyLow() { CityQualityPresets.Apply(CityQualityTier.Low); }

    [MenuItem("Tools/Gabagool/Performance/Quality/Medium")]
    public static void ApplyMedium() { CityQualityPresets.Apply(CityQualityTier.Medium); }

    [MenuItem("Tools/Gabagool/Performance/Quality/High")]
    public static void ApplyHigh() { CityQualityPresets.Apply(CityQualityTier.High); }

    public static void ApplyUrpBudgets()
    {
        ApplyUrpAsset(PcRpPath, shadowDistance: 90f, cascades: 4, additionalLights: 2, additionalShadows: false, residentDrawer: true);
        ApplyUrpAsset(MobileRpPath, shadowDistance: 35f, cascades: 1, additionalLights: 1, additionalShadows: false, residentDrawer: false);
        SetRendererForwardPlus(PcRendererPath);
        SetRendererForwardPlus(MobileRendererPath);
    }

    static void ApplyUrpAsset(string path, float shadowDistance, int cascades, int additionalLights, bool additionalShadows, bool residentDrawer)
    {
        var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
        if (asset == null)
            return;

        asset.maxAdditionalLightsCount = additionalLights;
        asset.supportsHDR = true;
        asset.gpuResidentDrawerMode = residentDrawer
            ? GPUResidentDrawerMode.InstancedDrawing
            : GPUResidentDrawerMode.Disabled;
        SerializedObject so = new SerializedObject(asset);
        SetBool(so, "m_UseSRPBatcher", true);
        SetFloat(so, "m_ShadowDistance", shadowDistance);
        SetInt(so, "m_ShadowCascadeCount", cascades);
        SetBool(so, "m_AdditionalLightShadowsSupported", additionalShadows);
        SetBool(so, "m_GPUResidentDrawerEnableOcclusionCullingInCameras", residentDrawer);
        SetFloat(so, "m_SmallMeshScreenPercentage", residentDrawer ? 1.5f : 0f);
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(asset);
    }

    static void SetRendererForwardPlus(string path)
    {
        var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(path);
        if (renderer == null)
            return;
        SerializedObject so = new SerializedObject(renderer);
        SerializedProperty mode = so.FindProperty("m_RenderingMode");
        if (mode != null)
            mode.intValue = 1; // Forward+
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(renderer);
    }

    static void ApplyQualityStreaming()
    {
        QualitySettings.streamingMipmapsActive = true;
        SerializedObject so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset")[0]);
        SerializedProperty levels = so.FindProperty("m_QualitySettings");
        if (levels != null)
        {
            for (int i = 0; i < levels.arraySize; i++)
            {
                SerializedProperty level = levels.GetArrayElementAtIndex(i);
                SerializedProperty streaming = level.FindPropertyRelative("streamingMipmapsActive");
                if (streaming != null)
                    streaming.boolValue = true;
            }
        }
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    public static void EnsureCityLayers()
    {
        SerializedObject tagManager = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
        SerializedProperty layers = tagManager.FindProperty("layers");
        SetLayer(layers, CityRenderBudget.LayerBuilding, "CityBuilding");
        SetLayer(layers, CityRenderBudget.LayerDressing, "CityDressing");
        SetLayer(layers, CityRenderBudget.LayerStreetLight, "CityStreetLight");
        SetLayer(layers, CityRenderBudget.LayerCharacter, "CityCharacter");
        tagManager.ApplyModifiedPropertiesWithoutUndo();
    }

    static void SetLayer(SerializedProperty layers, int index, string name)
    {
        if (layers == null || index < 0 || index >= layers.arraySize)
            return;
        SerializedProperty slot = layers.GetArrayElementAtIndex(index);
        if (string.IsNullOrEmpty(slot.stringValue))
            slot.stringValue = name;
    }

    public static int EnableGpuInstancingOnSharedMaterials()
    {
        int changed = 0;
        string[] guids = AssetDatabase.FindAssets("t:Material", new[] { "Assets/_Project" });
        for (int i = 0; i < guids.Length; i++)
        {
            string path = AssetDatabase.GUIDToAssetPath(guids[i]);
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null || mat.enableInstancing)
                continue;
            mat.enableInstancing = true;
            EditorUtility.SetDirty(mat);
            changed++;
        }
        return changed;
    }

    public static int ApplyTextureImportBudgets()
    {
        int changed = 0;
        string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/_Project" });
        for (int i = 0; i < guids.Length; i++)
        {
            string path = AssetDatabase.GUIDToAssetPath(guids[i]);
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null)
                continue;

            bool dirty = false;
            if (!importer.mipmapEnabled)
            {
                importer.mipmapEnabled = true;
                dirty = true;
            }
            if (!importer.streamingMipmaps)
            {
                importer.streamingMipmaps = true;
                dirty = true;
            }
            if (importer.maxTextureSize > 1024)
            {
                importer.maxTextureSize = 1024;
                dirty = true;
            }
            if (importer.textureCompression == TextureImporterCompression.Uncompressed)
            {
                importer.textureCompression = TextureImporterCompression.Compressed;
                dirty = true;
            }
            if (importer.isReadable)
            {
                importer.isReadable = false;
                dirty = true;
            }

            if (!dirty)
                continue;
            importer.SaveAndReimport();
            changed++;
        }
        return changed;
    }

    public static int ApplyAudioImportBudgets()
    {
        int changed = 0;
        string[] guids = AssetDatabase.FindAssets("t:AudioClip", new[] { "Assets/_Project" });
        for (int i = 0; i < guids.Length; i++)
        {
            string path = AssetDatabase.GUIDToAssetPath(guids[i]);
            var importer = AssetImporter.GetAtPath(path) as AudioImporter;
            if (importer == null)
                continue;

            AudioImporterSampleSettings settings = importer.defaultSampleSettings;
            bool longClip = path.IndexOf("/Ambience/", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                            path.IndexOf("loop", System.StringComparison.OrdinalIgnoreCase) >= 0;
            settings.compressionFormat = AudioCompressionFormat.Vorbis;
            settings.quality = longClip ? 0.45f : 0.6f;
            settings.loadType = longClip ? AudioClipLoadType.Streaming : AudioClipLoadType.CompressedInMemory;
            importer.defaultSampleSettings = settings;
            importer.SaveAndReimport();
            changed++;
        }
        return changed;
    }

    public static int ApplyStaticBatchingFlags()
    {
        int changed = 0;
        string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { "Assets/_Project/City" });
        for (int i = 0; i < guids.Length; i++)
        {
            string path = AssetDatabase.GUIDToAssetPath(guids[i]);
            var root = PrefabUtility.LoadPrefabContents(path);
            bool dirty = false;
            var transforms = root.GetComponentsInChildren<Transform>(true);
            for (int t = 0; t < transforms.Length; t++)
            {
                GameObject go = transforms[t].gameObject;
                StaticEditorFlags flags = GameObjectUtility.GetStaticEditorFlags(go);
                if ((flags & StaticEditorFlags.BatchingStatic) != 0)
                    continue;
                if (flags == 0)
                    continue;
                GameObjectUtility.SetStaticEditorFlags(go, flags | StaticEditorFlags.BatchingStatic);
                dirty = true;
            }

            if (dirty)
            {
                PrefabUtility.SaveAsPrefabAsset(root, path);
                changed++;
            }
            PrefabUtility.UnloadPrefabContents(root);
        }
        return changed;
    }

    public static int DisableMeshReadWrite()
    {
        int changed = 0;
        string[] guids = AssetDatabase.FindAssets("t:Model", new[] { "Assets/_Project" });
        for (int i = 0; i < guids.Length; i++)
        {
            string path = AssetDatabase.GUIDToAssetPath(guids[i]);
            var importer = AssetImporter.GetAtPath(path) as ModelImporter;
            if (importer == null || !importer.isReadable)
                continue;
            importer.isReadable = false;
            importer.SaveAndReimport();
            changed++;
        }
        return changed;
    }

    static IEnumerable<string> EnumerateCityScenePaths()
    {
        string[] roots =
        {
            "Assets/_Project/City/Vegas",
            "Assets/_Project/City/Fremont"
        };
        for (int r = 0; r < roots.Length; r++)
        {
            if (!Directory.Exists(roots[r]))
                continue;
            string[] files = Directory.GetFiles(roots[r], "*.unity", SearchOption.AllDirectories);
            for (int i = 0; i < files.Length; i++)
                yield return files[i].Replace('\\', '/');
        }
    }

    static void SetBool(SerializedObject so, string name, bool value)
    {
        SerializedProperty property = so.FindProperty(name);
        if (property != null)
            property.boolValue = value;
    }

    static void SetInt(SerializedObject so, string name, int value)
    {
        SerializedProperty property = so.FindProperty(name);
        if (property != null)
            property.intValue = value;
    }

    static void SetFloat(SerializedObject so, string name, float value)
    {
        SerializedProperty property = so.FindProperty(name);
        if (property != null)
            property.floatValue = value;
    }
}
#endif
