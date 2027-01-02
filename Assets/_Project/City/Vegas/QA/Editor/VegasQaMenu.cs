#if UNITY_EDITOR
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Runs the Ricky-bot-19 Vegas QA aggregate validator.
/// Menu: Tools > Gabagool > Vegas QA > Validate Current Checkout
/// </summary>
public static class VegasQaMenu
{
    const string Script = "Assets/_Project/City/Vegas/QA/Tools/validate_vegas.py";

    [MenuItem("Tools/Gabagool/Vegas QA/Validate Current Checkout")]
    public static void ValidateFromMenu()
    {
        string report = Run(Script, "--json-out Assets/_Project/City/Data/vegas/qa/last_run.json");
        EditorUtility.DisplayDialog("Vegas QA", Trim(report), "OK");
        UnityEngine.Debug.Log(report);
    }

    [MenuItem("Tools/Gabagool/Vegas QA/Write Validation Status")]
    public static void WriteStatusFromMenu()
    {
        string report = Run("Assets/_Project/City/Vegas/QA/Tools/write_status.py", "");
        EditorUtility.DisplayDialog("Vegas QA", Trim(report), "OK");
        UnityEngine.Debug.Log(report);
    }

    static string Run(string script, string extra)
    {
        if (!File.Exists(script))
            return "FAIL: missing " + script;
        var start = new ProcessStartInfo
        {
            FileName = "python3",
            Arguments = string.IsNullOrEmpty(extra) ? script : script + " " + extra,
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
                report += "\nFAIL: validator exited " + process.ExitCode;
            return report;
        }
    }

    static string Trim(string report)
    {
        if (string.IsNullOrEmpty(report))
            return "(empty report)";
        return report.Length <= 1500 ? report : report.Substring(0, 1500) + "\n...";
    }
}
#endif
