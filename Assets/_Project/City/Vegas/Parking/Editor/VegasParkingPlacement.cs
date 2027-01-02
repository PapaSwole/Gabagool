#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City.Vegas.Parking.Editor
{
    /// <summary>
    /// Places garage and arrival prefabs from parking_manifest.json.
    /// Surface lots live as combined meshes in Vegas_Parking.unity.
    /// </summary>
    public static class VegasParkingPlacement
    {
        const string ManifestPath = "Assets/_Project/City/Data/vegas/parking/parking_manifest.json";
        const string ScenePath = "Assets/_Project/City/Vegas/Parking/Scenes/Vegas_Parking.unity";

        [MenuItem("Tools/Gabagool/Vegas/Parking/Open Parking Scene")]
        public static void OpenScene()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Additive);
        }

        [MenuItem("Tools/Gabagool/Vegas/Parking/Place Prefabs In Open Scene")]
        public static void PlaceInOpenScene()
        {
            int n = Place(SceneManager.GetActiveScene());
            EditorUtility.DisplayDialog("Vegas Parking", "Placed " + n + " parking prefabs.", "OK");
        }

        public static int Place(Scene scene)
        {
            if (!File.Exists(ManifestPath))
            {
                Debug.LogError("[Vegas Parking] Missing " + ManifestPath);
                return 0;
            }

            VegasParkingGeoref.Frame frame = VegasParkingGeoref.Resolve();
            string json = File.ReadAllText(ManifestPath);
            var parent = GameObject.Find("Vegas_Parking_Prefabs");
            if (parent == null)
                parent = new GameObject("Vegas_Parking_Prefabs");

            int placed = 0;
            // Lightweight parse: split item objects by "id"
            string[] chunks = json.Split(new[] { "\"id\":" }, System.StringSplitOptions.None);
            for (int i = 1; i < chunks.Length; i++)
            {
                string chunk = chunks[i];
                string id = ReadString(chunk);
                string prefab = ReadField(chunk, "prefab");
                string kind = ReadField(chunk, "kind");
                if (string.IsNullOrEmpty(prefab) || prefab.EndsWith(".unity"))
                    continue;
                if (kind == "surface")
                    continue;
                if (!TryFloat(chunk, "lat", out float lat) || !TryFloat(chunk, "lon", out float lon))
                    continue;
                TryFloat(chunk, "heading_deg", out float heading);

                GameObject asset = AssetDatabase.LoadAssetAtPath<GameObject>(prefab);
                if (asset == null)
                {
                    Debug.LogWarning("[Vegas Parking] Missing prefab " + prefab);
                    continue;
                }

                Transform existing = parent.transform.Find(id);
                GameObject instance = existing != null
                    ? existing.gameObject
                    : (GameObject)PrefabUtility.InstantiatePrefab(asset, scene);
                instance.name = id;
                instance.transform.SetParent(parent.transform, true);
                instance.transform.SetPositionAndRotation(
                    VegasParkingGeoref.LatLonToWorld(lat, lon, frame),
                    VegasParkingGeoref.HeadingRotation(heading));
                placed++;
            }

            EditorSceneManager.MarkSceneDirty(scene);
            Debug.Log("[Vegas Parking] Placed " + placed + " using " + frame.Source);
            return placed;
        }

        static string ReadString(string chunk)
        {
            int a = chunk.IndexOf('"');
            if (a < 0) return "";
            int b = chunk.IndexOf('"', a + 1);
            return b < 0 ? "" : chunk.Substring(a + 1, b - a - 1);
        }

        static string ReadField(string chunk, string key)
        {
            string token = "\"" + key + "\":";
            int i = chunk.IndexOf(token);
            if (i < 0) return "";
            int a = chunk.IndexOf('"', i + token.Length);
            if (a < 0) return "";
            int b = chunk.IndexOf('"', a + 1);
            return b < 0 ? "" : chunk.Substring(a + 1, b - a - 1);
        }

        static bool TryFloat(string chunk, string key, out float value)
        {
            value = 0f;
            string token = "\"" + key + "\":";
            int i = chunk.IndexOf(token);
            if (i < 0) return false;
            int start = i + token.Length;
            int end = start;
            while (end < chunk.Length && "0123456789-+.eE".IndexOf(chunk[end]) >= 0)
                end++;
            return float.TryParse(chunk.Substring(start, end - start).Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out value);
        }
    }
}
#endif
