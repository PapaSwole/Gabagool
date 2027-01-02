#if UNITY_EDITOR
using System.Diagnostics;
using System.IO;
using UnityEditor;
using UnityEngine;
using Debug = UnityEngine.Debug;

namespace Gabagool.Interiors.LA.QA.Editor
{
    /// <summary>
    /// Editor front-end for the license-free Python validator. CI runs the same script.
    /// </summary>
    public static class LAInteriorQaMenu
    {
        const string ValidatorRelative = "Assets/_Project/Interiors/LA/QA/validate_la_interiors.py";

        [MenuItem("Tools/Gabagool/LA Interiors/Run Python QA Validator")]
        public static void ValidateAll()
        {
            string projectRoot = Directory.GetParent(Application.dataPath).FullName;
            string script = Path.Combine(projectRoot, ValidatorRelative);
            if (!File.Exists(script))
            {
                Debug.LogError("[LAInteriorQa] Missing validator at " + ValidatorRelative);
                return;
            }

            var start = new ProcessStartInfo
            {
                FileName = "python3",
                Arguments = "\"" + script + "\" --self-test",
                WorkingDirectory = projectRoot,
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                CreateNoWindow = true
            };

            using (Process process = Process.Start(start))
            {
                string stdout = process.StandardOutput.ReadToEnd();
                string stderr = process.StandardError.ReadToEnd();
                process.WaitForExit();
                if (!string.IsNullOrEmpty(stdout))
                    Debug.Log(stdout);
                if (!string.IsNullOrEmpty(stderr))
                    Debug.LogWarning(stderr);

                if (process.ExitCode == 0)
                    Debug.Log("[LAInteriorQa] Validation passed.");
                else
                    Debug.LogError("[LAInteriorQa] Validation failed with exit " + process.ExitCode);
            }
        }
    }
}
#endif
