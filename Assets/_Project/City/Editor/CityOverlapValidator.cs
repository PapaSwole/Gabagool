#if UNITY_EDITOR
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Reports building-building and road-through-building overlaps in the committed
/// Vegas cell scenes. Menu: Tools > Gabagool > Validate Vegas 1:1 > Building Overlaps
/// </summary>
public static class CityOverlapValidator
{
    const string Script = "Tools/CityPipeline/vegas/validate_overlaps.py";

    [MenuItem("Tools/Gabagool/Validate Vegas 1:1/Building Overlaps")]
    public static void ValidateFromMenu()
    {
        string report = Validate();
        EditorUtility.DisplayDialog("Gabagool building overlaps", report, "OK");
        UnityEngine.Debug.Log(report);
    }

    public static string Validate()
    {
        if (!File.Exists(Script))
            return "FAIL: missing " + Script;
        var start = new ProcessStartInfo
        {
            FileName = "python3",
            Arguments = Script,
            WorkingDirectory = Directory.GetCurrentDirectory(),
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
        };
        using (var process = Process.Start(start))
        {
            if (process == null)
                return "FAIL: could not start python3";
            string stdout = process.StandardOutput.ReadToEnd();
            string stderr = process.StandardError.ReadToEnd();
            process.WaitForExit();
            string report = string.IsNullOrEmpty(stdout) ? stderr : stdout;
            if (process.ExitCode != 0 && !report.Contains("FAIL:"))
                report += "\nFAIL: overlap validator exited " + process.ExitCode;
            return report;
        }
    }
}
#endif
