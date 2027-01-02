#if UNITY_EDITOR
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class VegasTerrainMenus
{
    const string ScenePath = "Assets/_Project/City/Vegas/Terrain/Scenes/Vegas_Terrain.unity";
    const string BuildScript = "Assets/_Project/City/Vegas/Terrain/Pipeline/build_terrain.py";
    const string ValidateScript = "Assets/_Project/City/Vegas/Terrain/Pipeline/validate_terrain.py";

    [MenuItem("Tools/Gabagool/Vegas Terrain/Open Terrain Scene")]
    public static void OpenScene()
    {
        if (!File.Exists(ScenePath))
        {
            EditorUtility.DisplayDialog("Vegas terrain", "Missing " + ScenePath, "OK");
            return;
        }
        EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Additive);
    }

    [MenuItem("Tools/Gabagool/Vegas Terrain/Rebuild From DEM")]
    public static void Rebuild()
    {
        RunPython(BuildScript);
    }

    [MenuItem("Tools/Gabagool/Vegas Terrain/Validate")]
    public static void Validate()
    {
        RunPython(ValidateScript);
    }

    static void RunPython(string script)
    {
        if (!File.Exists(script))
        {
            UnityEngine.Debug.LogError("Missing " + script);
            return;
        }
        var start = new ProcessStartInfo
        {
            FileName = "python3",
            Arguments = script,
            WorkingDirectory = Directory.GetCurrentDirectory(),
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
        };
        using (var process = Process.Start(start))
        {
            if (process == null)
                return;
            string stdout = process.StandardOutput.ReadToEnd();
            string stderr = process.StandardError.ReadToEnd();
            process.WaitForExit();
            UnityEngine.Debug.Log(stdout);
            if (!string.IsNullOrEmpty(stderr))
                UnityEngine.Debug.LogWarning(stderr);
        }
    }
}
#endif
