#if UNITY_EDITOR
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Gabagool.City.Vegas.Parking.Editor
{
    public static class VegasParkingValidator
    {
        [MenuItem("Tools/Gabagool/Vegas/Parking/Validate Clearance")]
        public static void ValidateFromMenu()
        {
            string report = Validate();
            EditorUtility.DisplayDialog("Vegas parking clearance", report, "OK");
            UnityEngine.Debug.Log(report);
        }

        public static void ValidateBatch()
        {
            string report = Validate();
            UnityEngine.Debug.Log(report);
            if (!report.Contains("\"ok\": true") && !report.Contains("ok True"))
                EditorApplication.Exit(1);
        }

        public static string Validate()
        {
            string script = "Assets/_Project/City/Vegas/Parking/Pipeline/validate.py";
            if (!File.Exists(script))
                return "Missing " + script;
            var psi = new ProcessStartInfo
            {
                FileName = "python3",
                Arguments = script,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                UseShellExecute = false
            };
            using (var proc = Process.Start(psi))
            {
                string stdout = proc.StandardOutput.ReadToEnd();
                string stderr = proc.StandardError.ReadToEnd();
                proc.WaitForExit();
                return stdout + stderr + "\nexit " + proc.ExitCode;
            }
        }
    }
}
#endif
