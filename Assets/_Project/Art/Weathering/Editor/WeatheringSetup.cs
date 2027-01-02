#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Gabagool.Art.Weathering;

/// <summary>
/// Editor menus that keep SSAO on the PC renderer and city volumes, and that
/// can stamp the weathering shader onto selected Lit materials.
/// </summary>
[InitializeOnLoad]
public static class WeatheringSetup
{
    const string PcRendererPath = "Assets/Settings/PC_Renderer.asset";
    const string DayProfilePath = "Assets/_Project/City/Lighting/City_DayProfile.asset";
    const string NightProfilePath = "Assets/_Project/City/Lighting/City_NightProfile.asset";
    const string GoldenHourProfilePath = "Assets/_Project/City/Lighting/FabioBot19/FabioBot19_GoldenHourProfile.asset";

    static WeatheringSetup()
    {
        WeatheringLayer.PushGlobals();
    }

    [MenuItem("Tools/Gabagool/Weathering/Enable SSAO And Push Layer")]
    public static void EnableSsaoAndPush()
    {
        WeatheringLayer.PushGlobals();
        EnablePcSsao();
        EnsureProfileSsao(DayProfilePath);
        EnsureProfileSsao(NightProfilePath);
        EnsureProfileSsao(GoldenHourProfilePath);
        AssetDatabase.SaveAssets();
        Debug.Log("[Weathering] SSAO enabled on PC renderer and city volumes. Weathering globals pushed.");
    }

    [MenuItem("Tools/Gabagool/Weathering/Apply Layer To Selected Lit Materials")]
    public static void ApplyToSelected()
    {
        Shader shader = Shader.Find(WeatheringLayer.LitShaderName);
        if (shader == null)
        {
            Debug.LogError("[Weathering] Shader Gabagool/Lit Weathering is missing.");
            return;
        }

        int changed = 0;
        foreach (var obj in Selection.objects)
        {
            var mat = obj as Material;
            if (mat == null || mat.shader == null) continue;
            if (mat.shader.name != WeatheringLayer.UrpLitShaderName) continue;
            Undo.RecordObject(mat, "Apply Weathering Layer");
            Texture baseMap = mat.HasProperty("_BaseMap") ? mat.GetTexture("_BaseMap") : null;
            Texture bump = mat.HasProperty("_BumpMap") ? mat.GetTexture("_BumpMap") : null;
            Texture mask = mat.HasProperty("_MetallicGlossMap") ? mat.GetTexture("_MetallicGlossMap") : null;
            Texture occ = mat.HasProperty("_OcclusionMap") ? mat.GetTexture("_OcclusionMap") : null;
            Color color = mat.HasProperty("_BaseColor") ? mat.GetColor("_BaseColor") : Color.white;
            mat.shader = shader;
            if (baseMap != null) mat.SetTexture("_BaseMap", baseMap);
            if (bump != null) mat.SetTexture("_BumpMap", bump);
            if (mask != null) mat.SetTexture("_MetallicGlossMap", mask);
            if (occ != null) mat.SetTexture("_OcclusionMap", occ);
            mat.SetColor("_BaseColor", color);
            mat.enableInstancing = true;
            EditorUtility.SetDirty(mat);
            changed++;
        }
        Debug.Log("[Weathering] Applied lit weathering shader to " + changed + " material(s).");
    }

    public static void EnablePcSsao()
    {
        var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(PcRendererPath);
        if (renderer == null) return;
        SerializedObject so = new SerializedObject(renderer);
        SerializedProperty features = so.FindProperty("m_RendererFeatures");
        if (features == null) return;
        for (int i = 0; i < features.arraySize; i++)
        {
            var feature = features.GetArrayElementAtIndex(i).objectReferenceValue as ScriptableRendererFeature;
            if (feature == null) continue;
            if (feature.GetType().Name.IndexOf("AmbientOcclusion", System.StringComparison.OrdinalIgnoreCase) < 0)
                continue;
            feature.SetActive(true);
            SerializedObject fso = new SerializedObject(feature);
            SerializedProperty active = fso.FindProperty("m_Active");
            if (active != null) active.boolValue = true;
            fso.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(feature);
        }
        EditorUtility.SetDirty(renderer);
    }

    public static void EnsureProfileSsao(string path)
    {
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
        if (profile == null) return;
        if (!profile.TryGet(out ScreenSpaceAmbientOcclusionVolumeOverride ssao))
            ssao = profile.Add<ScreenSpaceAmbientOcclusionVolumeOverride>(true);
        WeatheringRuntime.ApplySsao(ssao);
        EditorUtility.SetDirty(profile);
        EditorUtility.SetDirty(ssao);
    }
}
#endif
