#if UNITY_EDITOR
using System.IO;
using System.Text;
using Gabagool.Homes.LA;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Homes.Vegas.SetA.Editor
{
    public static class VegasHomeValidator
    {
        static readonly string[] RequiredPrefabs =
        {
            "Home_Summerlin_A", "Home_Summerlin_B", "Home_Summerlin_C",
            "Home_Henderson_A", "Home_Henderson_B",
            "Home_Ranch_A", "Home_Ranch_B"
        };

        [MenuItem("Tools/Gabagool/Vegas Homes/Validate Set A")]
        public static void ValidateMenu()
        {
            string report = Validate();
            Debug.Log(report);
            if (report.Contains("FAIL"))
                throw new System.Exception(report);
        }

        public static void ValidateBatch()
        {
            string report = Validate();
            Debug.Log(report);
            if (report.Contains("FAIL"))
                EditorApplication.Exit(1);
        }

        public static string Validate()
        {
            var sb = new StringBuilder();
            int fails = 0, passes = 0;
            void Check(bool ok, string msg)
            {
                if (ok) { passes++; sb.AppendLine("PASS " + msg); }
                else { fails++; sb.AppendLine("FAIL " + msg); }
            }

            const string catalog = "Assets/_Project/Homes/Vegas/SetA/vegas_homes_catalog_setA.json";
            Check(File.Exists(catalog), "catalog exists");
            if (File.Exists(catalog))
            {
                string json = File.ReadAllText(catalog);
                Check(json.Contains("summerlin_tract"), "catalog lists Summerlin tract");
                Check(json.Contains("henderson_mediterranean"), "catalog lists Henderson Mediterranean");
                Check(json.Contains("mid_century_ranch"), "catalog lists mid-century ranch");
                Check(json.Contains("heading_deg"), "catalog has heading_deg");
                Check(json.Contains("footprint_m"), "catalog has footprint_m");
                Check(json.Contains("clear_footprint"), "catalog has clear footprint polygon");
                Check(json.Contains("vegas.json"), "catalog references vegas.json");
                Check(json.Contains("36.17005"), "catalog origin lat is Fremont Street");
                Check(json.Contains("-115.14155"), "catalog origin lon is Fremont Street");
                Check(!json.Contains("fallback-strip"), "catalog does not use Strip fallback");
            }

            VegasHomeGeoreference.Frame frame = VegasHomeGeoreference.Load(
                Directory.GetParent(Application.dataPath).FullName);
            Check(System.Math.Abs(frame.originLat - 36.17005) < 1e-6, "georeference origin lat is Fremont Street");
            Check(System.Math.Abs(frame.originLon - (-115.14155)) < 1e-6, "georeference origin lon is Fremont Street");
            Check(VegasHomeGeoreference.StripCheckPointMatches(frame, out float stripX, out float stripZ),
                "Strip check point 36.1147,-115.1728 maps to x=-2811.556 z=-6141.754 (got " + stripX + "," + stripZ + ")");

            for (int i = 0; i < RequiredPrefabs.Length; i++)
            {
                string id = RequiredPrefabs[i];
                string path = "Assets/_Project/Homes/Vegas/SetA/Prefabs/" + id + ".prefab";
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                Check(prefab != null, "prefab " + id);
                if (prefab == null)
                    continue;
                Check(prefab.GetComponent<VegasHomeInstance>() != null, id + " VegasHomeInstance");
                Check(prefab.GetComponent<LaHomeInteriorCuller>() != null, id + " LA Core interior culler");
                Check(prefab.GetComponent<LaHomeTint>() != null, id + " LA Core tint");
                Check(prefab.GetComponentInChildren<LaHomeEntryMarker>(true) != null, id + " LA Core entry");
                Check(prefab.GetComponentInChildren<LaHomeLotMarker>(true) != null, id + " LA Core lot");
                Transform interior = prefab.transform.Find("Interior");
                Check(interior != null && !interior.gameObject.activeSelf, id + " interior starts disabled");
                Check(prefab.GetComponentsInChildren<MeshCollider>(true).Length == 0, id + " no mesh colliders");
                LODGroup lod = prefab.GetComponentInChildren<LODGroup>(true);
                Check(lod != null && lod.GetLODs().Length >= 3, id + " LOD0/1/2");
            }

            sb.AppendLine("RESULT " + passes + " passed, " + fails + " failed");
            return sb.ToString();
        }
    }
}
#endif
