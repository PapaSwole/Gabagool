#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Interiors.LA.Homes
{
    /// <summary>
    /// Rebuilds Vegas-valley home kits: stucco ranch, Summerlin/Henderson
    /// two-story, Strip condo, desert modern, and Spanish Trail estate.
    /// Does not rebuild Homes/LA Set A houses.
    /// </summary>
    public static class LAHomeInteriorBuilder
    {
        [MenuItem("Tools/Gabagool/LA Interiors/Build Home Interiors")]
        public static void BuildMenu()
        {
            BuildHomeInteriors();
        }

        public static void BuildHomeInteriors()
        {
            string project = Directory.GetParent(Application.dataPath).FullName;
            string script = Path.Combine(project, "Assets/_Project/Interiors/LA/Homes/Editor/build_la_homes.py");
            var start = new System.Diagnostics.ProcessStartInfo
            {
                FileName = "python3",
                Arguments = "\"" + script + "\"",
                WorkingDirectory = project,
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true
            };
            using (var proc = System.Diagnostics.Process.Start(start))
            {
                string stdout = proc.StandardOutput.ReadToEnd();
                string stderr = proc.StandardError.ReadToEnd();
                proc.WaitForExit();
                if (proc.ExitCode != 0)
                    throw new System.Exception("Home generator failed:\n" + stdout + "\n" + stderr);
                Debug.Log("[LA Homes] " + stdout.Trim());
            }

            AssetDatabase.Refresh();
        }
    }
}
#endif
