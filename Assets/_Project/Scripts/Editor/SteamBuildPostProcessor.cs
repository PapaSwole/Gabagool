using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using Gabagool.Core;

namespace Gabagool.Editor
{
    public class SteamBuildPostProcessor : IPostprocessBuildWithReport
    {
        public int callbackOrder => 0;

        public void OnPostprocessBuild(BuildReport report)
        {
            if (report.summary.result != BuildResult.Succeeded)
                return;

            string outputDir = Path.GetDirectoryName(report.summary.outputPath);
            if (string.IsNullOrEmpty(outputDir)) return;

            string destFile = Path.Combine(outputDir, "steam_appid.txt");
            string projectRootFile = Path.Combine(Directory.GetCurrentDirectory(), "steam_appid.txt");

            if (File.Exists(projectRootFile))
            {
                File.Copy(projectRootFile, destFile, overwrite: true);
            }
            else
            {
                File.WriteAllText(destFile, GameConfig.SteamAppId.ToString());
            }

            Debug.Log($"[Gabagool][Steam] Copied steam_appid.txt ({GameConfig.SteamAppId}) to {destFile}");
        }
    }
}
