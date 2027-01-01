#if UNITY_EDITOR
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Validates Ring 0 additive cells, spawn/taxi markers, and street dressing.
/// Menu: Tools > Gabagool > Validate Vegas 1:1 > Ring 0 Downtown
/// </summary>
public static class VegasCityValidator
{
    const string ScenePath = "Assets/_Project/City/Vegas/Vegas_R00/Vegas_R00_District.unity";
    const string CellFolder = "Assets/_Project/City/Vegas/Vegas_R00/Cells";
    const string LayoutPath = "Assets/_Project/City/Data/ring00_layout.json";

    [MenuItem("Tools/Gabagool/Validate Vegas 1:1/Ring 0 Downtown")]
    public static void ValidateFromMenu()
    {
        string report = Validate();
        EditorUtility.DisplayDialog("Gabagool Vegas Ring 0", report, "OK");
        Debug.Log(report);
    }

    public static string Validate()
    {
        var sb = new StringBuilder();
        int pass = 0, fail = 0;
        void Check(bool ok, string label)
        {
            if (ok) pass++; else fail++;
            sb.AppendLine((ok ? "PASS: " : "FAIL: ") + label);
        }

        Check(File.Exists(LayoutPath), "Ring 0 layout exists");
        Check(File.Exists(ScenePath), "Ring 0 district scene exists");
        Check(File.Exists("Assets/_Project/City/Data/vegas_manifest.json"), "vegas_manifest exists");
        Check(Directory.Exists(CellFolder), "Ring 0 cell folder exists");

        if (File.Exists(ScenePath))
        {
            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Additive);
            try
            {
                Check(FindInScene(scene, "Main Camera") == null, "district has no Main Camera");
                Check(FindInScene(scene, "Directional Light") == null, "district has no Directional Light");
                Check(FindInScene(scene, "SpawnPoint") != null, "district has SpawnPoint");
                Check(FindInScene(scene, "FastTravel_Marker") != null, "district has taxi FastTravel_Marker");
            }
            finally
            {
                if (scene.IsValid()) EditorSceneManager.CloseScene(scene, true);
            }
        }

        if (Directory.Exists(CellFolder))
        {
            string[] cells = Directory.GetFiles(CellFolder, "Vegas_R00_Cell_*.unity");
            Check(cells.Length > 0, "Ring 0 cell scenes exist (" + cells.Length + ")");
            bool street = false, dress = false, sign = false;
            foreach (string cellPath in cells)
            {
                Scene cell = EditorSceneManager.OpenScene(cellPath, OpenSceneMode.Additive);
                try
                {
                    Check(FindInScene(cell, "Main Camera") == null, Path.GetFileName(cellPath) + " has no Main Camera");
                    if (FindPrefixInScene(cell, "Street_") != null) street = true;
                    if (FindInScene(cell, "Dressing") != null) dress = true;
                    if (FindPrefixInScene(cell, "street_sign_") != null) sign = true;
                }
                finally
                {
                    if (cell.IsValid()) EditorSceneManager.CloseScene(cell, true);
                }
            }
            Check(street, "a cell has streets");
            Check(dress, "a cell has dressing");
            Check(sign, "a cell has OSM street name signs");
        }

        sb.AppendLine(fail == 0 ? "All checks passed (" + pass + ")." : fail + " check(s) failed, " + pass + " passed.");
        return sb.ToString();
    }

    static GameObject FindInScene(Scene scene, string name)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            Transform match = FindNamed(root.transform, name);
            if (match != null) return match.gameObject;
        }
        return null;
    }

    static GameObject FindPrefixInScene(Scene scene, string prefix)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            Transform match = FindPrefix(root.transform, prefix);
            if (match != null) return match.gameObject;
        }
        return null;
    }

    static Transform FindNamed(Transform root, string name)
    {
        if (root.name == name) return root;
        foreach (Transform child in root)
        {
            Transform match = FindNamed(child, name);
            if (match != null) return match;
        }
        return null;
    }

    static Transform FindPrefix(Transform root, string prefix)
    {
        if (root.name.StartsWith(prefix)) return root;
        foreach (Transform child in root)
        {
            Transform match = FindPrefix(child, prefix);
            if (match != null) return match;
        }
        return null;
    }
}
#endif
